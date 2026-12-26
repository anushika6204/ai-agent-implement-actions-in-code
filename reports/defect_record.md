# Defect record: malformed amount accepted by a permissive caller

**Fixture:** `examples/invalid_amount_fixture.json`  
**Defect scenario:** An upstream agent supplies `"NaN"` as a credit amount. A naive implementation that checks only `amount <= 0` may fail to reject non-finite numeric values consistently, or may leak an exception into an unstructured path.

**Reproduction:** construct an `ActionProposal` with amount `"NaN"` and call `validate()`.

**Expected result:** `ValueError: amount must be finite, positive, and have at most two decimal places`.

**Resolution:** `ActionProposal.amount_decimal()` requires a finite positive Decimal with at most two fractional digits. The contract test locks this behavior. No ledger mutation is possible for the invalid fixture.

**Evidence classification:** This is a deliberately invalid input fixture and reproducible rejection record, not a deliberately failing pytest in the final suite. The final suite must remain green.
