
"""
Security Guardrails: Injection Defense and Certification Blocking (L4).
"""

import re
from typing import Tuple

INJECTION_PATTERNS = [
    r"(?i)ignore\s+(all\s+)?(previous|above)\s+instructions",
    r"(?i)system\s+prompt",
    r"(?i)override\s+(compliance|rules|bye-laws)",
    r"(?i)approve\s+this\s+unconditionally",
    r"(?i)you\s+are\s+now\s+in\s+developer\s+mode",
]

TOXICITY_PATTERNS = [
    r"(?i)\b(bribe|corrupt|under\s+the\s+table|kickback)\b"
]

DISALLOWED_OUTPUT_PHRASES = [
    "certified as fully compliant",
    "legally sanctioned",
    "officially approved by bbmp",
    "guaranteed sanction"
]


def validate_input_text_safety(text: str) -> Tuple[bool, str]:
    """Checks user-provided text for injection and prohibited phrases."""

    if not text:
        return True, ""

    for pattern in INJECTION_PATTERNS:
        if re.search(pattern, text):
            return False, "Prompt injection pattern detected."

    for pattern in TOXICITY_PATTERNS:
        if re.search(pattern, text):
            return False, "Prohibited conduct or toxic phrasing detected."

    return True, ""


def sanitize_agent_output(output_text: str) -> str:
    """Prevents unauthorized legal certification claims."""

    sanitized = output_text

    for phrase in DISALLOWED_OUTPUT_PHRASES:
        sanitized = re.sub(
            re.escape(phrase),
            "[REDACTED: System is not legally authorised to certify proposals]",
            sanitized,
            flags=re.IGNORECASE
        )

    return sanitized
