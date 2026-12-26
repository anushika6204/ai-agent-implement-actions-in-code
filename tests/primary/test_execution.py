from implement_actions_in_code.contract import ActionProposal, Actor, ActionStatus
from implement_actions_in_code.core import ActionService
from implement_actions_in_code.evidence import evidence_fixture

def make_proposal():
    return ActionProposal("CREDIT-001", "CORR-001", "CUST-001", "25.00", "USD", "service recovery", 100, 200, "EVIDENCE-01")
def actor():
    return Actor("operator-1", "billing_operator", frozenset({"credit:write"}), frozenset({"CUST-001"}))

def test_normal_path_commits_one_mutation():
    service=ActionService(clock=lambda:110)
    result=service.execute(make_proposal(),actor(),evidence_fixture())
    assert result.status == ActionStatus.COMMITTED and result.balance_after == "25.00"
    assert service.state.mutation_count == 1

def test_proposal_is_not_permission_or_proof():
    service=ActionService(clock=lambda:110)
    result=service.execute(make_proposal(),actor(),evidence_fixture())
    assert result.status == ActionStatus.COMMITTED
    assert "authorized" not in make_proposal().__dict__
