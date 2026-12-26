# Critical architecture review

## Tempting but unsafe design

A naive executor accepts `(action_id, amount, authorized=True)` from the agent and treats the boolean as sufficient authorization. This collapses proposal, policy decision, and execution into one trust domain. A prompt instruction or fabricated boolean could then trigger a protected mutation; it also omits ownership, scope, payload freshness, independent evidence, and aggregate budget checks.

## Trade-off

This implementation performs deterministic application checks on every call and uses a lock around idempotency, budget accounting, and ledger mutation. The design is easy to inspect and test, but the in-memory lock only coordinates threads in one process. It is not a distributed transaction and does not provide durable exactly-once semantics.

## Implemented improvement

The application boundary independently verifies evidence provenance and rejects `agent_generated` evidence. The executor's idempotency check occurs under the same lock as budget reservation and ledger mutation. A regression test verifies that generated evidence cannot produce a mutation and that replay cannot increase the balance.

## Assumptions and limitations

- The actor object is assumed to have been authenticated by a trusted upstream identity layer; this demo does not implement authentication.
- The policy is static and deterministic; real systems require versioned policy governance and atomic budget reservation in durable storage.
- The adapter is in-memory, single-process, and atomic. It cannot demonstrate a real network timeout after a remote commit.
- Evidence digest is a synthetic provenance marker, not cryptographic verification of a real external record.
- Time checks use an injected clock and do not interrupt a blocking provider call.

## Residual risks and next production controls

A multi-instance deployment could race unless the durable store enforces a unique action ID and atomically reserves budget with the mutation. A compromised identity provider could issue an overprivileged actor. A real evidence source could be stale or incorrect. Production rollout should add authenticated claims, database transactions, policy version audit, operator approval for high-risk credits, durable reconciliation, and independent monitoring. Those are intentionally not simulated as additional product features here.
