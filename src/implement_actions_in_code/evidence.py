from __future__ import annotations
from dataclasses import dataclass
from hashlib import sha256
from .contract import EvidenceRecord

@dataclass
class TraceRecorder:
    records: list[dict]

    def __init__(self) -> None:
        self.records = []

    @staticmethod
    def customer_fingerprint(customer_id: str) -> str:
        return sha256(customer_id.encode("utf-8")).hexdigest()[:12]

    def add(self, *, correlation_id: str, action_id: str, event: str, status: str,
            reason: str, customer_id: str | None = None, evidence_id: str | None = None) -> None:
        record = {"correlation_id": correlation_id, "action_id": action_id, "event": event,
                  "status": status, "reason": reason}
        if customer_id is not None:
            record["customer_ref"] = self.customer_fingerprint(customer_id)
        if evidence_id is not None:
            record["evidence_id"] = evidence_id
        self.records.append(record)

def evidence_fixture(evidence_id: str = "EVIDENCE-01") -> EvidenceRecord:
    return EvidenceRecord(evidence_id, "billing_case_system", True, "sha256:synthetic-case-record")
