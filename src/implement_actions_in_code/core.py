from __future__ import annotations
from datetime import datetime, timezone
from decimal import Decimal
from typing import Callable
from .contract import ActionProposal, ActionResult, ActionStatus, Actor, EvidenceRecord
from .evidence import TraceRecorder
from .policy import CreditPolicy
from .state import LedgerState

class ActionService:
    """Application trust boundary: proposal is validated before protected mutation."""
    MAX_PAYLOAD_CHARS = 2048
    MAX_EXECUTION_SECONDS = 60

    def __init__(self, policy: CreditPolicy | None = None, state: LedgerState | None = None,
                 clock: Callable[[], int] | None = None) -> None:
        self.policy = policy or CreditPolicy()
        self.state = state or LedgerState()
        self.clock = clock or (lambda: int(datetime.now(timezone.utc).timestamp()))
        self.trace = TraceRecorder()

    def execute(self, proposal: ActionProposal, actor: Actor, evidence: EvidenceRecord,
                *, simulated_timeout: bool = False) -> ActionResult:
        # Bound input and validate contract before any authorization or side effect.
        try:
            if len(repr(proposal)) > self.MAX_PAYLOAD_CHARS:
                raise ValueError("payload_too_large")
            proposal.validate()
        except (ValueError, TypeError) as exc:
            return self._result(proposal, ActionStatus.FAILED, str(exc))

        self.trace.add(correlation_id=proposal.correlation_id, action_id=proposal.action_id,
                       event="proposal_received", status="proposed", reason="untrusted_proposal",
                       customer_id=proposal.customer_id, evidence_id=proposal.evidence_id)

        try:
            evidence.validate()
            if evidence.evidence_id != proposal.evidence_id:
                return self._result(proposal, ActionStatus.UNRESOLVED, "evidence_id_mismatch")
        except (ValueError, PermissionError) as exc:
            return self._result(proposal, ActionStatus.UNRESOLVED, str(exc))

        now = self.clock()
        if now > proposal.expires_at:
            return self._result(proposal, ActionStatus.BLOCKED, "proposal_expired")
        if now - proposal.created_at > self.MAX_EXECUTION_SECONDS and now <= proposal.expires_at:
            return self._result(proposal, ActionStatus.BLOCKED, "execution_window_exceeded")

        decision = self.policy.authorize(actor, proposal)
        if not decision.allowed:
            return self._result(proposal, ActionStatus.BLOCKED, decision.reason)

        day_key = datetime.fromtimestamp(now, timezone.utc).strftime("%Y-%m-%d")
        amount = proposal.amount_decimal()
        with self.state.lock:
            # Idempotency is checked immediately before budget reservation and mutation.
            existing = self.state.completed.get(proposal.action_id)
            if existing is not None:
                duplicate = ActionResult(ActionStatus.DUPLICATE_IGNORED, proposal.action_id,
                                         proposal.correlation_id, "idempotency_key_already_committed",
                                         existing.amount, existing.balance_after, proposal.evidence_id)
                self._trace_result(proposal, duplicate)
                return duplicate
            spent = self.state.spent_by_day.get(day_key, Decimal("0.00"))
            if spent + amount > self.policy.daily_budget:
                return self._result(proposal, ActionStatus.BLOCKED, "daily_budget_exceeded")
            if simulated_timeout:
                return self._result(proposal, ActionStatus.TIMED_OUT, "executor_timeout_before_commit")
            # Single atomic in-memory mutation under the state lock.
            new_balance = self.state.balance(proposal.customer_id) + amount
            self.state.balances[proposal.customer_id] = new_balance
            self.state.spent_by_day[day_key] = spent + amount
            self.state.mutation_count += 1
            result = ActionResult(ActionStatus.COMMITTED, proposal.action_id, proposal.correlation_id,
                                  "credit_committed", str(amount), str(new_balance), proposal.evidence_id)
            self.state.completed[proposal.action_id] = result
        self._trace_result(proposal, result)
        return result

    def _result(self, proposal: ActionProposal, status: ActionStatus, reason: str) -> ActionResult:
        result = ActionResult(status, getattr(proposal, "action_id", "unknown"),
                              getattr(proposal, "correlation_id", "unknown"), reason,
                              evidence_id=getattr(proposal, "evidence_id", None))
        self._trace_result(proposal, result)
        return result

    def _trace_result(self, proposal: ActionProposal, result: ActionResult) -> None:
        self.trace.add(correlation_id=result.correlation_id, action_id=result.action_id,
                       event="action_result", status=result.status.value, reason=result.reason,
                       customer_id=getattr(proposal, "customer_id", None), evidence_id=result.evidence_id)
