from dataclasses import replace
from decimal import Decimal
from implement_actions_in_code.contract import ActionProposal, Actor, ActionStatus, EvidenceRecord
from implement_actions_in_code.core import ActionService
from implement_actions_in_code.evidence import evidence_fixture

def proposal(amount="25.00", **kw):
    d=dict(action_id="CREDIT-001", correlation_id="CORR-001", customer_id="SYNTH-CUST-001", amount=amount, currency="USD", reason="service recovery", created_at=100, expires_at=200, evidence_id="EVIDENCE-01")
    d.update(kw); return ActionProposal(**d)
def actor(**kw):
    d=dict(actor_id="operator-1", role="billing_operator", scopes=frozenset({"credit:write"}), customer_ids=frozenset({"SYNTH-CUST-001"})); d.update(kw); return Actor(**d)
def run(p=None, a=None, e=None, clock=110):
    service=ActionService(clock=lambda:clock); result=service.execute(p or proposal(), a or actor(), e or evidence_fixture()); return service,result

def test_unauthorized_role_scope_and_owner_do_not_mutate():
    for bad in (actor(role="viewer"), actor(scopes=frozenset()), actor(customer_ids=frozenset())):
        service,result=run(a=bad); assert result.status == ActionStatus.BLOCKED and service.state.mutation_count == 0

def test_stale_proposal_blocked():
    service,result=run(clock=201); assert result.status == ActionStatus.BLOCKED and result.reason == "proposal_expired"
    assert service.state.mutation_count == 0

def test_per_action_and_daily_budget_blocked():
    service,result=run(p=proposal(amount="100.01")); assert result.status == ActionStatus.BLOCKED
    service=ActionService(clock=lambda:110); service.policy=replace(service.policy,daily_budget=Decimal("20.00"))
    result=service.execute(proposal(),actor(),evidence_fixture())
    assert result.status == ActionStatus.BLOCKED and result.reason == "daily_budget_exceeded" and service.state.mutation_count == 0

def test_duplicate_replay_is_ignored_and_mutates_once():
    service=ActionService(clock=lambda:110); p=proposal()
    first=service.execute(p,actor(),evidence_fixture()); second=service.execute(p,actor(),evidence_fixture())
    assert first.status == ActionStatus.COMMITTED and second.status == ActionStatus.DUPLICATE_IGNORED
    assert service.state.balance(p.customer_id) == Decimal("25.00") and service.state.mutation_count == 1

def test_malformed_and_agent_generated_evidence_rejected():
    service,result=run(p=proposal(amount="NaN")); assert result.status == ActionStatus.FAILED and service.state.mutation_count == 0
    bad=EvidenceRecord("EVIDENCE-01","agent_generated",True,"sha256:made-up")
    service,result=run(e=bad); assert result.status == ActionStatus.UNRESOLVED and service.state.mutation_count == 0

def test_evidence_id_mismatch_unresolved():
    service,result=run(e=evidence_fixture("EVIDENCE-OTHER")); assert result.status == ActionStatus.UNRESOLVED and service.state.mutation_count == 0

def test_privacy_trace_redacts_customer_id():
    service,result=run(); serialized=repr(service.trace.records)
    assert "SYNTH-CUST-001" not in serialized and "customer_ref" in serialized

def test_execution_window_and_payload_caps():
    service,result=run(clock=161); assert result.status == ActionStatus.BLOCKED and result.reason == "execution_window_exceeded"
    service,result=run(p=proposal(reason="x"*300)); assert result.status == ActionStatus.FAILED and service.state.mutation_count == 0
