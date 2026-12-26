from dataclasses import dataclass, field
from decimal import Decimal
from threading import RLock
from .contract import ActionResult

@dataclass
class LedgerState:
    balances: dict[str, Decimal] = field(default_factory=dict)
    spent_by_day: dict[str, Decimal] = field(default_factory=dict)
    completed: dict[str, ActionResult] = field(default_factory=dict)
    mutation_count: int = 0
    lock: RLock = field(default_factory=RLock, repr=False)

    def balance(self, customer_id: str) -> Decimal:
        return self.balances.get(customer_id, Decimal("0.00"))
