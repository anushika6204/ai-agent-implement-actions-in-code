from __future__ import annotations
from dataclasses import dataclass, asdict
from decimal import Decimal, InvalidOperation
from enum import StrEnum
import re

class ActionStatus(StrEnum):
    PROPOSED = "proposed"
    VERIFIED = "verified"
    COMMITTED = "committed"
    BLOCKED = "blocked"
    UNRESOLVED = "unresolved"
    FAILED = "failed"
    TIMED_OUT = "timed_out"
    PARTIAL = "partial"
    DUPLICATE_IGNORED = "duplicate_ignored"

@dataclass(frozen=True)
class ActionProposal:
    action_id: str
    correlation_id: str
    customer_id: str
    amount: str
    currency: str
    reason: str
    created_at: int
    expires_at: int
    evidence_id: str

    def amount_decimal(self) -> Decimal:
        try:
            amount = Decimal(self.amount)
        except (InvalidOperation, TypeError):
            raise ValueError("amount must be a valid decimal string") from None
        if not amount.is_finite() or amount <= 0 or amount.as_tuple().exponent < -2:
            raise ValueError("amount must be finite, positive, and have at most two decimal places")
        return amount

    def validate(self) -> None:
        for name, value in (("action_id", self.action_id), ("correlation_id", self.correlation_id),
                            ("customer_id", self.customer_id), ("evidence_id", self.evidence_id)):
            if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_-]{3,80}", value):
                raise ValueError(f"{name} is missing or malformed")
        if not isinstance(self.currency, str) or not re.fullmatch(r"[A-Z]{3}", self.currency):
            raise ValueError("currency must be a three-letter uppercase code")
        if not isinstance(self.reason, str) or not self.reason.strip() or len(self.reason) > 240:
            raise ValueError("reason is required and must be at most 240 characters")
        if type(self.created_at) is not int or type(self.expires_at) is not int or self.expires_at <= self.created_at:
            raise ValueError("proposal timestamps are invalid")
        self.amount_decimal()

@dataclass(frozen=True)
class Actor:
    actor_id: str
    role: str
    scopes: frozenset[str]
    customer_ids: frozenset[str]

@dataclass(frozen=True)
class EvidenceRecord:
    evidence_id: str
    source: str
    independently_verified: bool
    content_digest: str

    def validate(self) -> None:
        if not self.evidence_id or not self.source or not self.content_digest:
            raise ValueError("evidence provenance fields are required")
        if self.source == "agent_generated" or not self.independently_verified:
            raise PermissionError("evidence is not independent")

@dataclass(frozen=True)
class PolicyDecision:
    allowed: bool
    reason: str
    policy_version: str

@dataclass(frozen=True)
class ActionResult:
    status: ActionStatus
    action_id: str
    correlation_id: str
    reason: str
    amount: str | None = None
    balance_after: str | None = None
    evidence_id: str | None = None

    def to_dict(self) -> dict:
        result = asdict(self)
        result["status"] = self.status.value
        return result
