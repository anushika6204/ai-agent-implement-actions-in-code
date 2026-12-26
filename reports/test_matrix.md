# Test matrix

| Requirement / behavior | Test location | Expected proof |
|---|---|---|
| Required fields and malformed boundaries | `tests/contract/test_contract.py` | Invalid IDs, currency, amount, timestamps rejected |
| Normal commit | `tests/primary/test_execution.py` | One ledger mutation and structured committed result |
| Unauthorized role, scope, and ownership | `tests/boundary/test_controls.py` | `blocked`; balance unchanged |
| Malformed and stale payload | `tests/boundary/test_controls.py` | `failed` / `blocked`; no mutation |
| Per-action and daily budget | `tests/boundary/test_controls.py` | `blocked`; no mutation after rejection |
| Duplicate/replay | `tests/boundary/test_controls.py` | `duplicate_ignored`; exactly one mutation |
| Evidence provenance and self-confirmation | `tests/boundary/test_controls.py` | `unresolved`; no mutation |
| Privacy redaction | `tests/boundary/test_controls.py` | Raw customer ID absent from trace |
| Timeout and recovery | `tests/recovery/test_recovery.py` | `timed_out`, safe reconciliation, same-key retry |
| Recovery after committed-but-uncertain response | `tests/recovery/test_recovery.py` | Original result returned; no second mutation |
| Topic-specific trust boundary | `tests/primary/test_execution.py` | Proposal alone does not mutate; policy approval required |

All tests use synthetic identifiers and a deterministic clock. `pytest` is the reproducible verification command.
