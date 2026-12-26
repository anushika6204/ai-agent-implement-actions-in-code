import pytest
from implement_actions_in_code.contract import ActionProposal

def proposal(**changes):
    data = dict(action_id="CREDIT-001", correlation_id="CORR-001", customer_id="CUST-001", amount="10.00", currency="USD", reason="test credit", created_at=100, expires_at=200, evidence_id="EVIDENCE-01")
    data.update(changes)
    return ActionProposal(**data)

def test_valid_contract():
    proposal().validate()

def test_required_and_malformed_fields_rejected():
    for changes in ({"action_id":"!"}, {"currency":"usd"}, {"reason":""}, {"evidence_id":""}, {"expires_at":100}):
        with pytest.raises(ValueError): proposal(**changes).validate()

@pytest.mark.parametrize("amount", ["0", "-1.00", "NaN", "Infinity", "1.001", "not-money"])
def test_invalid_amount_boundaries_rejected(amount):
    with pytest.raises(ValueError): proposal(amount=amount).validate()
