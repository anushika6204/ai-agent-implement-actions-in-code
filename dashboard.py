from __future__ import annotations

import json
import time
import uuid
import streamlit as st

from implement_actions_in_code import ActionProposal, ActionService, Actor, EvidenceRecord
from implement_actions_in_code.evidence import evidence_fixture
from implement_actions_in_code.recovery import RecoveryManager

st.set_page_config(page_title="Action Control Center", page_icon="🛡️", layout="wide")
if "service" not in st.session_state:
    st.session_state.service = ActionService()
if "results" not in st.session_state:
    st.session_state.results = []
service: ActionService = st.session_state.service

st.title("🛡️ Action Control Center")
st.caption("Controlled action execution · Policy-first · Idempotent · Synthetic demo only")
with st.sidebar:
    st.subheader("Runtime status")
    st.success("Engine initialized")
    st.metric("Ledger mutations", service.state.mutation_count)
    st.metric("Completed action IDs", len(service.state.completed))
    st.caption("Synthetic data only. State resets when the app restarts.")

tabs = st.tabs(["Execute action", "Policy checks", "Results", "Audit traces", "Recovery"])
with tabs[0]:
    st.subheader("Propose a customer credit")
    st.info("A proposal is untrusted input. The engine validates evidence, authorization, policy limits and idempotency before changing the in-memory ledger.")
    with st.form("execute_action_form"):
        c1, c2 = st.columns(2)
        with c1:
            action_id = st.text_input("Action ID", value=f"ACTION-{uuid.uuid4().hex[:8].upper()}")
            correlation_id = st.text_input("Correlation ID", value=f"CORR-{uuid.uuid4().hex[:8].upper()}")
            customer_id = st.text_input("Customer ID", value="CUST-001")
            amount = st.text_input("Credit amount (USD)", value="25.00")
        with c2:
            reason = st.text_input("Reason", value="Service issue compensation")
            evidence_id = st.text_input("Evidence ID", value="EVIDENCE-01")
            role = st.selectbox("Actor role", ["billing_operator", "support_agent", "admin"])
            owns_customer = st.checkbox("Actor owns this customer", value=True)
        independent = st.checkbox("Evidence is independently verified", value=True)
        simulated_timeout = st.checkbox("Simulate executor timeout before commit", value=False)
        submitted = st.form_submit_button("Validate and execute", type="primary", use_container_width=True)
    if submitted:
        now = int(time.time())
        actor = Actor("DEMO-OPERATOR", role, frozenset({"credit:write"}), frozenset({customer_id}) if owns_customer else frozenset())
        evidence = evidence_fixture(evidence_id) if independent else EvidenceRecord(evidence_id, "agent_generated", False, "sha256:demo")
        try:
            proposal = ActionProposal(action_id, correlation_id, customer_id, amount, "USD", reason, now, now + 300, evidence_id)
            result = service.execute(proposal, actor, evidence, simulated_timeout=simulated_timeout)
            st.session_state.results.insert(0, result.to_dict())
            st.subheader("Execution result")
            if result.status.value == "committed":
                st.success(f"Action committed · USD {result.amount} · balance USD {result.balance_after}")
            else:
                st.warning(f"{result.status.value}: {result.reason}")
            st.json(result.to_dict())
        except Exception as exc:
            st.error(f"Could not process the form: {exc}")

with tabs[1]:
    st.subheader("Policy simulator")
    st.write("Check the current policy without mutating the ledger.")
    p1, p2 = st.columns(2)
    with p1:
        check_amount = st.number_input("Proposed amount (USD)", min_value=0.01, value=25.0, step=5.0)
        check_currency = st.selectbox("Currency", ["USD", "EUR", "INR"])
    with p2:
        check_role = st.selectbox("Role to evaluate", ["billing_operator", "support_agent", "admin"], key="check_role")
        check_owner = st.checkbox("Customer ownership matches", value=True, key="check_owner")
    if st.button("Run policy check", use_container_width=True):
        now = int(time.time())
        proposal = ActionProposal("POLICY-CHECK-01", "POLICY-CORR-01", "CUST-001", f"{check_amount:.2f}", check_currency, "Policy simulator check", now, now + 300, "EVIDENCE-01")
        actor = Actor("POLICY-REVIEWER", check_role, frozenset({"credit:write"}), frozenset({"CUST-001"}) if check_owner else frozenset())
        decision = service.policy.authorize(actor, proposal)
        if decision.allowed:
            st.success(f"Allowed · {decision.policy_version}")
        else:
            st.error(f"Blocked · {decision.reason}")
        st.json({"allowed": decision.allowed, "reason": decision.reason, "policy_version": decision.policy_version, "max_per_action": str(service.policy.max_per_action), "daily_budget": str(service.policy.daily_budget)})

with tabs[2]:
    st.subheader("Execution results")
    st.metric("Successful ledger mutations", service.state.mutation_count)
    st.metric("Tracked results in this browser session", len(st.session_state.results))
    if st.session_state.results:
        st.dataframe(st.session_state.results, use_container_width=True, hide_index=True)
    else:
        st.caption("No actions executed in this session yet.")
    st.subheader("Synthetic ledger balances")
    st.json({key: str(value) for key, value in service.state.balances.items()} or {"status": "No balances yet"})

with tabs[3]:
    st.subheader("Redacted audit traces")
    st.caption("Customer IDs are represented by SHA-256 fingerprints.")
    if service.trace.records:
        st.dataframe(service.trace.records, use_container_width=True, hide_index=True)
        st.download_button("Download trace JSON", json.dumps(service.trace.records, indent=2), "action-traces.json", "application/json")
    else:
        st.caption("No trace events yet.")

with tabs[4]:
    st.subheader("Idempotent recovery")
    recovery_id = st.text_input("Action ID to reconcile", value="")
    if st.button("Reconcile action", disabled=not recovery_id.strip(), use_container_width=True):
        decision = RecoveryManager(service.state).reconcile(recovery_id.strip())
        st.write(f"**Status:** {decision.status}")
        st.write(decision.instruction)
        if decision.original_result:
            st.json(decision.original_result.to_dict())
        else:
            st.warning("No committed result found. If retrying, reuse the exact same action ID.")
    st.caption("Recovery never invents a new idempotency key or retries automatically.")

st.divider()
st.caption("Educational reference app · No live provider, persistent database, or production financial operations.")
