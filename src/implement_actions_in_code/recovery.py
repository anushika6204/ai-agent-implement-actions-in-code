from dataclasses import dataclass
from .contract import ActionResult
from .state import LedgerState

@dataclass(frozen=True)
class RecoveryDecision:
    status: str
    action_id: str
    original_result: ActionResult | None
    instruction: str

class RecoveryManager:
    def __init__(self, state: LedgerState) -> None:
        self.state = state

    def reconcile(self, action_id: str) -> RecoveryDecision:
        with self.state.lock:
            original = self.state.completed.get(action_id)
            if original is not None:
                return RecoveryDecision("already_committed", action_id, original,
                                         "Return the original result; do not execute again.")
            return RecoveryDecision("safe_to_retry", action_id, None,
                                    "Retry only with the same action_id after checking external state.")
