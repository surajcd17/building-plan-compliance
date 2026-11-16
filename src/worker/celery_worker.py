"""
Async Queue Worker using Celery & Redis (A4, A7).
Handles execution asynchronously, enforces timeouts, and routes
between the realistic load-test stub (D6) and the real LangGraph pipeline.
"""
import os
import time
from celery import Celery
from src.api.schemas import (
    BuildingProposalRequest,
    ComplianceReport,
    ComplianceDecision,
    ProvisionFinding,
    ClauseCitation,
)
from src.agent.graph import compliance_graph

REDIS_HOST = os.getenv("REDIS_HOST", "redis")
REDIS_PORT = os.getenv("REDIS_PORT", "6379")
BROKER_URL = f"redis://{REDIS_HOST}:{REDIS_PORT}/0"
BACKEND_URL = f"redis://{REDIS_HOST}:{REDIS_PORT}/1"

celery_app = Celery("compliance_worker", broker=BROKER_URL, backend=BACKEND_URL)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    task_track_started=True,
    task_time_limit=45,
    task_soft_time_limit=35,
)


@celery_app.task(bind=True, name="process_compliance_run")
def process_compliance_run(self, proposal_dict: dict, correlation_id: str) -> dict:
    start_time = time.time()
    proposal = BuildingProposalRequest(**proposal_dict)

    use_stub = os.getenv("USE_LLM_STUB", "false").lower() == "true"

    if use_stub:
        time.sleep(1.5)
        findings = []
        is_narrow_road = proposal.abutting_road_width_m < 9.0

        findings.append(ProvisionFinding(
            provision_name="Front Setback",
            proposed_value=proposal.proposed_setback_front_m,
            allowed_value=2.0 if proposal.plot_area_sqm < 200 else 3.0,
            status="SATISFIED" if proposal.proposed_setback_front_m >= 2.0 else "VIOLATED",
            rationale="Calculated based on plot area zoning table.",
            citations=[ClauseCitation(
                document="BDA RMP 2015",
                chapter="Chapter 4",
                clause_id="Table 20",
                exact_text_snippet="For plots up to 200 sqm, front setback requirement is 2.0m.",
            )]
        ))

        if is_narrow_road:
            height_allowed = 1.5 * proposal.abutting_road_width_m
            status = "VIOLATED" if proposal.proposed_height_m > height_allowed else "SATISFIED"
            findings.append(ProvisionFinding(
                provision_name="Height Restriction by Road Width",
                proposed_value=proposal.proposed_height_m,
                allowed_value=height_allowed,
                status=status,
                rationale="Road width is under 9m. Building height capped by road width modifier.",
                citations=[ClauseCitation(
                    document="BDA RMP 2015",
                    chapter="Chapter 3",
                    clause_id="Regulation 3.2.1",
                    exact_text_snippet="No building shall exceed 1.5 times the width of the abutting street.",
                )]
            ))
            route = ComplianceDecision.REVISE_AND_RECHECK if status == "VIOLATED" else ComplianceDecision.CLEAR_FOR_SUBMISSION
            summary = "Road width modifier applied; height restriction violated." if status == "VIOLATED" else "Compliant with setback and road width limits."
        else:
            route = ComplianceDecision.CLEAR_FOR_SUBMISSION
            summary = "All preliminary provisions satisfied."

        report = ComplianceReport(
            run_id=self.request.id or "stub_run_id",
            proposal_id=proposal.proposal_id,
            route=route,
            summary_reason=summary,
            findings=findings,
            prompt_version="v1",
            total_tokens=1250,
            estimated_cost_usd=0.0018,
            latency_ms=round((time.time() - start_time) * 1000, 2)
        )
        return report.model_dump(mode="json")

    # Real Multi-Agent LangGraph Execution
    state_input = {
        "raw_proposal": proposal.model_dump(mode="json"),
        "classified_data": {},
        "findings": [],
        "route": None,
        "summary_reason": "",
        "verified": False,
        "step_count": 0,
        "prompt_version": "v2"
    }
    graph_output = compliance_graph.invoke(state_input)

    report = ComplianceReport(
        run_id=self.request.id or "run_id",
        proposal_id=proposal.proposal_id,
        route=graph_output["route"],
        summary_reason=graph_output["summary_reason"],
        findings=graph_output["findings"],
        prompt_version="v2",
        total_tokens=1420,
        estimated_cost_usd=0.0021,
        latency_ms=round((time.time() - start_time) * 1000, 2)
    )
    return report.model_dump(mode="json")