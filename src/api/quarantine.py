"""
Quarantine module for malformed submissions rejected at the ingestion boundary (D1).
"""
import json
import os
import uuid
from datetime import datetime, timezone


def quarantine_bad_request(raw_body: dict, errors: list) -> str:
    """Persist a rejected request to the quarantine log and return its ID."""
    quarantine_id = str(uuid.uuid4())
    record = {
        "quarantine_id": quarantine_id,
        "received_at": datetime.now(timezone.utc).isoformat(),
        "raw_payload": raw_body,
        "validation_errors": errors,
    }
    quarantine_dir = os.getenv("QUARANTINE_DIR", "quarantine_records")
    os.makedirs(quarantine_dir, exist_ok=True)
    path = os.path.join(quarantine_dir, f"{quarantine_id}.json")
    with open(path, "w") as f:
        json.dump(record, f, indent=2)
    return quarantine_id
