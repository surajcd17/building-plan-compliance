
"""
Quarantine Handler for Ingestion Boundary Rejections (F2, D1).
"""

import os
from typing import Dict, Any, List
from datetime import datetime, timezone

from src.api.schemas import QuarantineRecord

QUARANTINE_DIR = os.getenv(
    "QUARANTINE_DIR",
    "./quarantine_records"
)


def quarantine_bad_request(
    raw_payload: Dict[str, Any],
    validation_errors: List[Dict[str, Any]]
) -> str:

    os.makedirs(QUARANTINE_DIR, exist_ok=True)

    record = QuarantineRecord(
        received_at=datetime.now(timezone.utc),
        raw_payload=raw_payload,
        validation_errors=validation_errors
    )

    file_path = os.path.join(
        QUARANTINE_DIR,
        f"{record.quarantine_id}.json"
    )

    with open(file_path, "w", encoding="utf-8") as f:
        f.write(record.model_dump_json(indent=2))

    return record.quarantine_id
