# Short walkthrough

1. Show `contract.py`: proposal, actor authorization, and independent evidence are separate objects.
2. Show `policy.py` and `core.py`: `ActionService.execute()` is the trust boundary. It validates the proposal, checks evidence, expiry, role, scope, ownership, per-action limit, daily budget, and then mutates the idempotent in-memory ledger.
3. Run `python -m implement_actions_in_code`. The first synthetic credit commits; the second exceeds the per-action limit and is blocked.
4. Run `pytest`; use `reports/test_matrix.md` to connect required behavior to tests.
5. Open the traces and state snapshot. Correlation IDs link decisions and outcomes; customer identifiers are hashed in traces.
6. Explain recovery: reconcile the same action ID before retrying after an uncertain timeout.
7. Close with `architecture_review.md`: this proves the local deterministic boundary, not distributed exactly-once behavior or production identity security.
