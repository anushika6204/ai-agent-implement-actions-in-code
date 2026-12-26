# Implement Actions in Code

A deterministic reference implementation of controlled action execution for a billing agent that proposes a customer credit. The agent proposal is untrusted input: the application validates it, checks authorization and policy immediately before execution, and permits at most one idempotent ledger mutation per action ID.

## Requirements

- Python 3.11 or newer
- Git
- pytest (installed by the test extra or `requirements.txt`)
- No API keys, live provider, database, or production data required

## Setup and run

Windows PowerShell:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[test]"
python -m implement_actions_in_code
pytest
```

macOS/Linux:

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[test]"
python -m implement_actions_in_code
pytest
```

Alternative test installation: `pip install -r requirements.txt`. The package is installed editable with `pip install -e .`.

The demo runs one authorized credit and one over-policy credit. Expected terminal statuses are `committed` and `blocked`; structured JSON is printed for each. The first action mutates only the in-memory synthetic ledger.

## Project map

```text
ai_agent_implement_actions_in_code/
├── README.md
├── pyproject.toml
├── requirements.txt
├── src/implement_actions_in_code/
│   ├── __init__.py
│   ├── __main__.py
│   ├── cli.py
│   ├── contract.py
│   ├── policy.py
│   ├── core.py
│   ├── state.py
│   ├── evidence.py
│   └── recovery.py
├── policies/credit_policy.json
├── examples/implement_actions_in_code.json
├── traces/ (redacted run traces and state snapshots)
├── reports/ (test matrix, measurements, defect record, review)
└── tests/{contract,primary,boundary,recovery}/
```

## Architecture and trust boundary

`ActionProposal` is generated intent, not permission and not proof. The trust boundary is `ActionService.execute()` in `core.py`: it validates the proposal and evidence, verifies the actor's role/scope/ownership, evaluates the policy and budget, and only then calls the ledger executor. The executor independently checks the action ID before changing the ledger. No model-generated text or proposal can authorize itself.

Flow: proposal → contract validation → independent evidence validation → authorization → policy/budget decision → idempotent ledger mutation → structured result and redacted trace. Rejections stop before the protected mutation. A policy decision is an application result, not a model claim.

### Invariants

1. **No proposal-only execution:** a proposal never causes a mutation without valid authorization and a passing policy decision.
2. **Single mutation per action ID:** replaying an already committed action cannot credit the ledger twice.
3. **No invalid credit:** amount must be finite, positive, within per-action and aggregate budgets, and currency must match policy.
4. **Ownership and scope:** the actor must have the required role, action scope, and ownership of the target customer.
5. **Evidence independence:** evidence used for authorization/grounding cannot be marked as agent-generated.
6. **Rejection is side-effect free:** blocked, invalid, stale, or unresolved actions do not change ledger balance.

### Failure modes and outcomes

| Failure | Outcome | Owner / recovery |
|---|---|---|
| Missing or malformed payload | `failed` | Caller fixes payload; submit a new valid proposal |
| Unauthorized actor / wrong owner | `blocked` | Authorization owner reviews access; no automatic bypass |
| Policy limit or budget exceeded | `blocked` | Billing policy owner reviews limits; do not split to evade budget |
| Expired proposal | `blocked` | Agent creates a fresh proposal and evidence |
| Duplicate action ID | `duplicate_ignored` | Return original committed result; do not retry as a new mutation |
| Missing or agent-generated evidence | `unresolved` | Evidence owner supplies independently verifiable evidence |
| Simulated executor timeout | `timed_out` | Recovery checks ledger by action ID before any retry |
| Unexpected executor failure | `failed` | Operator inspects ledger and trace; retry only with same idempotency key |

`partial` is represented as a distinct terminal status for adapters that can report an externally partial outcome. The deterministic in-memory adapter is atomic and does not create partial mutations.

## Contracts and assumptions

- All amounts are decimal strings converted to `Decimal`; binary floating point is not used for money.
- The sample policy allows the `billing_operator` role, `credit:write` scope, matching customer ownership, USD, a per-action maximum of 100.00, and a daily budget of 250.00.
- Timestamps are UTC epoch seconds. The service accepts an injected clock for deterministic expiry tests.
- The ledger and budget are in-memory and process-local. This is a test double, not a production financial ledger.
- The caller supplies an independent evidence record. A correlation ID ties proposal, decision, result, and trace together.

## Safety controls

- Bounded execution: one action per service call, one executor call, no agent retry loop, maximum serialized payload length, and an injected execution deadline check. Cost is measured as deterministic local operation count; no provider cost exists in this offline implementation.
- Validation: typed contract checks, strict amount/currency/identifier constraints, expiration, and evidence provenance.
- Authorization: role, scope, and customer ownership enforced in Python application code.
- Privacy: raw customer IDs are not written to traces; a stable SHA-256 prefix is used instead. Fixtures contain synthetic IDs only.
- Secrets: no credentials are used or stored. A future provider must use a managed secret store and must never log secret values.
- No self-confirmation: `agent_generated` evidence is rejected as unresolved.
- Recovery: timeout recovery queries the executor's idempotency ledger before retrying with the same action ID.

## Evidence and reports

- `traces/normal_run.json` and `traces/blocked_run.json`: redacted structured traces.
- `traces/state_snapshot.json`: before/after synthetic ledger state.
- `reports/test_matrix.md`: behavior-to-test mapping.
- `reports/measurements.json`: deterministic test-run measurements and operational counts.
- `reports/defect_record.md`: intentionally invalid fixture and reproducible rejection.
- `reports/architecture_review.md`: critical review, trade-offs, improvement, and residual risks.
- `reports/walkthrough.md`: short demonstration script connecting code, concept, evidence, and consequence.
- `reports/test_output.txt`: captured pytest output from the build verification.

Run tests yourself to reproduce the output. Traces are illustrative deterministic evidence; timestamps and IDs are synthetic.

## Recovery behavior

A timeout is an uncertain result, not proof of failure. `RecoveryManager.reconcile()` checks whether the action ID is already committed. If committed, it returns the original result and does not execute again. If absent, it reports `safe_to_retry` with the same action ID. It never generates a new idempotency key.

## Limitations and residual risk

This project deliberately uses an in-memory adapter and deterministic policy. It does not prove distributed exactly-once delivery, durable atomicity across processes, identity-provider correctness, or real-world authorization. A production implementation needs a durable transactional ledger with a unique idempotency constraint, atomic budget reservation, authenticated identity claims, audited policy versions, secure key management, and operator-controlled recovery. The local deadline check cannot interrupt a blocking external provider call.


## Browser dashboard

A Streamlit dashboard is available in `dashboard.py`. It exposes tabs for action execution, policy simulation, results, redacted audit traces, and idempotent recovery. It uses the same `ActionService` engine and synthetic in-memory state; it does not connect to a live billing provider or persist data across restarts.

Run locally:

```powershell
python -m pip install -r requirements.txt
python -m streamlit run dashboard.py
```

For Render, use a Python Web Service with build command `pip install -r requirements.txt` and start command `streamlit run dashboard.py --server.address 0.0.0.0 --server.port $PORT --server.headless true`.
