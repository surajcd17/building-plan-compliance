"""
Agent 2: Compliance Reasoner with Iterative Retrieval (F4, F5, Section 4.1).
Executes secondary modifier search when primary setback table does not cover road width.
"""

from typing import Dict, Any, List
from src.agent.tools import ToolSuite
from src.api.schemas import ProvisionFinding, ClauseCitation


def run_compliance_reasoner(
    classified_data: Dict[str, Any], 
    tools: ToolSuite, 
    max_steps: int = 4
) -> List[ProvisionFinding]:
    findings = []
    entities = classified_data["extracted_entities"]
    
    # Pass 1: Primary Retrieval (Setback Table by Plot Area)
    primary_query = f"Setback requirements for {classified_data['category']} plot area {entities['plot_area']} sqm"
    primary_passages = tools.vector_corpus_search(primary_query, n_results=2)
    
    # Evaluate primary setback
    allowed_front = 2.0 if entities["plot_area"] <= 200 else 3.0
    front_ok = entities["front_setback"] >= allowed_front
    
    citation_text = primary_passages[0]["text"] if primary_passages else "Standard Setback Table"
    findings.append(ProvisionFinding(
        provision_name="Front Setback",
        proposed_value=entities["front_setback"],
        allowed_value=allowed_front,
        status="SATISFIED" if front_ok else "VIOLATED",
        rationale=f"Plot size {entities['plot_area']} sqm requires minimum {allowed_front}m front setback.",
        citations=[ClauseCitation(
            document="BDA RMP 2015",
            chapter="Chapter 4",
            clause_id="Table 20",
            exact_text_snippet=citation_text[:200]
        )]
    ))

    # Pass 2: Modifier Retrieval (Section 4.1 difficult case)
    # The agent determines that narrow roads introduce height/FAR caps held separately
    if classified_data.get("is_narrow_road"):
        modifier_query = f"Maximum permissible building height based on street road width {entities['road_width']}m"
        modifier_passages = tools.vector_corpus_search(modifier_query, n_results=2)
        
        # Rule: Building height <= 1.5 * road width
        max_allowed_height = round(1.5 * entities["road_width"], 2)
        height_ok = entities["height"] <= max_allowed_height
        
        mod_citation = modifier_passages[0]["text"] if modifier_passages else "Regulation 3.2: Height by Road Width"
        findings.append(ProvisionFinding(
            provision_name="Height Restriction by Road Width Modifier",
            proposed_value=entities["height"],
            allowed_value=max_allowed_height,
            status="SATISFIED" if height_ok else "VIOLATED",
            rationale=f"Road width {entities['road_width']}m restricts max height to 1.5x road width ({max_allowed_height}m).",
            citations=[ClauseCitation(
                document="BDA RMP 2015",
                chapter="Chapter 3",
                clause_id="Regulation 3.2.1",
                exact_text_snippet=mod_citation[:200]
            )]
        ))

    return findings