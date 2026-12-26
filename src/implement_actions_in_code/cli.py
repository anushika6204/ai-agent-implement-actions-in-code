import json
from .contract import ActionProposal, Actor
from .core import ActionService
from .evidence import evidence_fixture

def main() -> None:
    service = ActionService(clock=lambda: 1_800_000_000)
    actor = Actor("operator-demo", "billing_operator", frozenset({"credit:write"}), frozenset({"SYNTH-CUST-001"}))
    valid = ActionProposal("CREDIT-1001", "CORR-1001", "SYNTH-CUST-001", "25.00", "USD",
                           "Service recovery credit", 1_800_000_000, 1_800_000_060, "EVIDENCE-01")
    blocked = ActionProposal("CREDIT-1002", "CORR-1002", "SYNTH-CUST-001", "125.00", "USD",
                             "Over-limit demonstration", 1_800_000_000, 1_800_000_060, "EVIDENCE-02")
    for proposal in (valid, blocked):
        result = service.execute(proposal, actor, evidence_fixture(proposal.evidence_id))
        print(json.dumps(result.to_dict(), sort_keys=True))
    print(json.dumps({"trace_records": len(service.trace.records),
                      "ledger_mutations": service.state.mutation_count}, sort_keys=True))
