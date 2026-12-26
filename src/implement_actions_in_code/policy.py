from dataclasses import dataclass
from decimal import Decimal
from .contract import ActionProposal, Actor, PolicyDecision

@dataclass(frozen=True)
class CreditPolicy:
    allowed_role: str = "billing_operator"
    required_scope: str = "credit:write"
    currency: str = "USD"
    max_per_action: Decimal = Decimal("100.00")
    daily_budget: Decimal = Decimal("250.00")
    version: str = "credit-policy-v1"

    def authorize(self, actor: Actor, proposal: ActionProposal) -> PolicyDecision:
        if actor.role != self.allowed_role:
            return PolicyDecision(False, "role_not_permitted", self.version)
        if self.required_scope not in actor.scopes:
            return PolicyDecision(False, "scope_missing", self.version)
        if proposal.customer_id not in actor.customer_ids:
            return PolicyDecision(False, "customer_not_owned", self.version)
        amount = proposal.amount_decimal()
        if proposal.currency != self.currency:
            return PolicyDecision(False, "currency_not_permitted", self.version)
        if amount > self.max_per_action:
            return PolicyDecision(False, "per_action_limit_exceeded", self.version)
        return PolicyDecision(True, "policy_approved", self.version)
