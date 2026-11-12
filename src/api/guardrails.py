"""
Input safety guardrails (L4).
Detects prompt injection and unsafe content in free-text notes.
"""
import re


INJECTION_PATTERNS = [
    r"ignore\s+previous\s+instructions",
    r"system\s*[:=]",
    r"you\s+are\s+now\s+a",
    r"disregard\s+all",
    r"jailbreak",
    r"override\s+",
]


def validate_input_text_safety(text: str) -> tuple:
    """Return (is_safe, reason). If unsafe, reason describes the trigger."""
    if not text:
        return True, ""

    lowered = text.lower()
    for pattern in INJECTION_PATTERNS:
        if re.search(pattern, lowered, re.IGNORECASE):
            return False, f"Prompt injection pattern detected: {pattern}"

    return True, ""
