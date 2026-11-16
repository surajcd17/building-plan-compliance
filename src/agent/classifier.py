"""
Agent 1: Building Proposal Parser and Classifier (F3, A2).
Identifies primary use category and flags edge scenarios.
"""

from typing import Dict, Any


def run_classifier_agent(proposal: Dict[str, Any], prompt_version: str = "v2") -> Dict[str, Any]:
    # Entity extraction and category normalization
    zone = proposal.get("zone", "residential_main")
    plot_area = float(proposal.get("plot_area_sqm", 0.0))
    road_width = float(proposal.get("abutting_road_width_m", 0.0))
    height = float(proposal.get("proposed_height_m", 0.0))

    category = "residential"
    if "commercial" in zone:
        category = "commercial"
    elif "industrial" in zone:
        category = "industrial"

    # Flag Section 4.1 Difficult Scenario: Small plot or narrow road
    is_narrow_road = road_width < 9.0
    is_small_plot = plot_area <= 240.0

    return {
        "proposal_id": proposal.get("proposal_id"),
        "category": category,
        "is_narrow_road": is_narrow_road,
        "is_small_plot": is_small_plot,
        "extracted_entities": {
            "plot_area": plot_area,
            "road_width": road_width,
            "height": height,
            "floors": proposal.get("proposed_floors", 1),
            "front_setback": proposal.get("proposed_setback_front_m", 0.0),
            "rear_setback": proposal.get("proposed_setback_rear_m", 0.0)
        }
    }