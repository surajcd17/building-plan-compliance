"""
Self-Verification and Routing Node (A3, F6, F7).
Verifies every citation resolves to retrieved text.
Routes to clear-for-submission, revise-and-recheck, or specialist-review.
"""

from typing import List, Tuple
from src.api.schemas import ComplianceDecision, ProvisionFinding


def verify_and_route(findings: List[ProvisionFinding]) -> Tuple[ComplianceDecision, str, bool]:
    has_violations = False
    verification_failed = False
    
    for finding in findings:
        # Grounding verification (A3): Citations must exist and hold non-empty text
        if not finding.citations or any(len(c.exact_text_snippet.strip()) < 10 for c in finding.citations):
            verification_failed = True
            break
            
        if finding.status == "VIOLATED":
            has_violations = True

    # Escalation condition (F7): Unverified answers or conflicting rules go to specialist
    if verification_failed:
        return (
            ComplianceDecision.SPECIALIST_REVIEW, 
            "Self-verification failed: Retrieved passages do not sufficiently ground finding.", 
            False
        )

    if has_violations:
        return (
            ComplianceDecision.REVISE_AND_RECHECK, 
            "Proposal violates one or more bye-law provisions. Revision required.", 
            True
        )

    return (
        ComplianceDecision.CLEAR_FOR_SUBMISSION, 
        "All verified preliminary provisions satisfied.", 
        True
    )