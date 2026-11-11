"""
Published Data Contracts and Validation Schemas (F1, F2, D1).
Defines schema, range, categorical, and cross-field validation rules
for the Building Plan Compliance Pre-Check Service.
"""

from enum import Enum
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field, model_validator
import uuid
from datetime import datetime, timezone


class LandUseZone(str, Enum):
    RESIDENTIAL_MAIN = "residential_main"
    RESIDENTIAL_MIXED = "residential_mixed"
    COMMERCIAL_CENTRAL = "commercial_central"
    COMMERCIAL_BUSINESS = "commercial_business"
    MUTATION_CORRIDOR = "mutation_corridor"
    COMMERCIAL_AXIS = "commercial_axis"
    INDUSTRIAL_GENERAL = "industrial_general"
    INDUSTRIAL_HITECH = "industrial_hitech"
    PUBLIC_SEMI_PUBLIC = "public_semi_public"
    UNCLASSIFIED = "unclassified"


class ComplianceDecision(str, Enum):
    CLEAR_FOR_SUBMISSION = "clear-for-submission"
    REVISE_AND_RECHECK = "revise-and-recheck"
    SPECIALIST_REVIEW = "specialist-review"


class BuildingProposalRequest(BaseModel):
    """External ingestion data contract (F1, D1)."""
    proposal_id: str = Field(
        default_factory=lambda: str(uuid.uuid4()),
        description="Unique proposal identifier assigned if omitted"
    )
    applicant_name: str = Field(..., min_length=2, max_length=100)
    jurisdiction: str = Field(default="BBMP", description="Target municipality (BBMP / BDA)")
    zone: LandUseZone = Field(..., description="Zoning designation per master plan")
    
    # Quantitative Site & Building Dimensions
    plot_area_sqm: float = Field(..., gt=0.0, description="Total plot area in square metres")
    plot_frontage_m: float = Field(..., gt=0.0, description="Plot width facing the street in metres")
    abutting_road_width_m: float = Field(..., gt=0.0, description="Width of the abutting public road in metres")
    proposed_height_m: float = Field(..., gt=0.0, description="Total proposed building height in metres")
    proposed_floors: int = Field(..., gt=0, le=100, description="Number of habitable floors including ground floor")
    total_builtup_area_sqm: float = Field(..., gt=0.0, description="Total built-up floor area across all floors")
    ground_coverage_sqm: float = Field(..., gt=0.0, description="Ground plinth area")
    
    # Proposed Setbacks (in metres)
    proposed_setback_front_m: float = Field(..., ge=0.0)
    proposed_setback_rear_m: float = Field(..., ge=0.0)
    proposed_setback_left_m: float = Field(..., ge=0.0)
    proposed_setback_right_m: float = Field(..., ge=0.0)
    
    # Access and Parking
    parking_bays_provided: int = Field(default=0, ge=0)
    free_text_notes: Optional[str] = Field(
        default="", 
        max_length=2000, 
        description="Architectural or context notes subjected to injection defense"
    )

    @model_validator(mode="after")
    def validate_cross_field_rules(self) -> "BuildingProposalRequest":
        """Enforces physical and geometric constraints across attributes (F2, D1)."""
        # Ground coverage cannot exceed total plot area
        if self.ground_coverage_sqm > self.plot_area_sqm:
            raise ValueError(
                f"Ground coverage ({self.ground_coverage_sqm} sqm) cannot exceed "
                f"total plot area ({self.plot_area_sqm} sqm)."
            )
        
        # Total built-up area cannot be less than ground coverage
        if self.total_builtup_area_sqm < self.ground_coverage_sqm:
            raise ValueError(
                f"Total built-up area ({self.total_builtup_area_sqm} sqm) cannot be "
                f"less than ground coverage ({self.ground_coverage_sqm} sqm)."
            )

        # Average floor height physical plausibility check
        avg_floor_height = self.proposed_height_m / self.proposed_floors
        if avg_floor_height < 2.4:
            raise ValueError(
                f"Implausible floor height ({avg_floor_height:.2f} m/floor). Minimum "
                f"habitable ceiling height per bye-laws is 2.4 m."
            )
        if avg_floor_height > 6.0:
            raise ValueError(
                f"Implausible floor height ({avg_floor_height:.2f} m/floor) exceeds 6.0 m standard."
            )

        # Setback vs Frontage geometry check
        total_side_setbacks = self.proposed_setback_left_m + self.proposed_setback_right_m
        if total_side_setbacks >= self.plot_frontage_m:
            raise ValueError(
                f"Combined side setbacks ({total_side_setbacks} m) equal or exceed "
                f"plot frontage ({self.plot_frontage_m} m)."
            )

        return self


class ClauseCitation(BaseModel):
    """Citation metadata referencing retrieved corpus provisions (F5, A3)."""
    document: str = Field(..., description="Source document (e.g. BDA RMP 2015 / BBMP 2003)")
    chapter: Optional[str] = None
    clause_id: str = Field(..., description="Clause, Table, or Regulation identifier")
    exact_text_snippet: str = Field(..., description="Retrieved passage backing the finding")


class ProvisionFinding(BaseModel):
    """Compliance finding per regulated provision (F5)."""
    provision_name: str = Field(..., description="Parameter tested (e.g., FAR, Front Setback, Height by Road Width)")
    proposed_value: Any
    allowed_value: Any
    status: str = Field(..., description="SATISFIED | VIOLATED | NOT_APPLICABLE | ESCALATED")
    rationale: str
    citations: List[ClauseCitation] = Field(default_factory=list)


class ComplianceReport(BaseModel):
    """Final assessment envelope returned to callers or architect review (F5, F6, F7)."""
    run_id: str
    proposal_id: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    route: ComplianceDecision
    summary_reason: str
    findings: List[ProvisionFinding] = Field(default_factory=list)
    prompt_version: str = Field(default="v1")
    total_tokens: int = 0
    estimated_cost_usd: float = 0.0
    latency_ms: float = 0.0
    escalation_reason: Optional[str] = None


class JobSubmissionResponse(BaseModel):
    """Immediate 202 Accepted response containing run tracking ID (A4)."""
    run_id: str
    status: str = "QUEUED"
    poll_endpoint: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class QuarantineRecord(BaseModel):
    """Audit schema for malformed submissions rejected at the ingestion boundary (D1)."""
    quarantine_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    received_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    raw_payload: Dict[str, Any]
    validation_errors: List[Dict[str, Any]]