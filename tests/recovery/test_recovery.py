from implement_actions_in_code.contract import ActionProposal, Actor, ActionStatus
from implement_actions_in_code.core import ActionService
from implement_actions_in_code.evidence import evidence_fixture
from implement_actions_in_code.recovery import RecoveryManager

def setup():
    service=ActionService(clock=lambda:110)
    p=ActionProposal("CREDIT-REC","CORR-REC","CUST-REC","15.00","USD","recovery test",100,200,"EVIDENCE-REC")
    a=Actor("operator","billing_operator",frozenset({"credit:write"}),frozenset({"CUST-REC"}))
    return service,p,a,evidence_fixture("EVIDENCE-REC")

def test_timeout_then_reconcile_and_retry_same_key():
    service,p,a,e=setup(); result=service.execute(p,a,e,simulated_timeout=True)
    assert result.status == ActionStatus.TIMED_OUT
    assert RecoveryManager(service.state).reconcile(p.action_id).status == "safe_to_retry"
    committed=service.execute(p,a,e); assert committed.status == ActionStatus.COMMITTED and service.state.mutation_count == 1

def test_uncertain_response_after_commit_reconciles_without_second_mutation():
    service,p,a,e=setup(); original=service.execute(p,a,e)
    decision=RecoveryManager(service.state).reconcile(p.action_id)
    assert decision.status == "already_committed" and decision.original_result == original
    assert service.state.mutation_count == 1
