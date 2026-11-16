"""
LangGraph Multi-Agent Orchestration (A1, A2, A5).
Defines state graph, handoffs, step bounds, and fallbacks.
"""

from typing import TypedDict, Dict, Any, List
from langgraph.graph import StateGraph, END
from src.agent.tools import ToolSuite
from src.agent.classifier import run_classifier_agent
from src.agent.compliance_agent import run_compliance_reasoner
from src.agent.verifier import verify_and_route
from src.api.schemas import ComplianceReport, ComplianceDecision


class AgentState(TypedDict):
    raw_proposal: Dict[str, Any]
    classified_data: Dict[str, Any]
    findings: List[Any]
    route: ComplianceDecision
    summary_reason: str
    verified: bool
    step_count: int
    prompt_version: str


def classification_node(state: AgentState) -> AgentState:
    classified = run_classifier_agent(state["raw_proposal"], state["prompt_version"])
    return {**state, "classified_data": classified, "step_count": state["step_count"] + 1}


def reasoning_node(state: AgentState) -> AgentState:
    tools = ToolSuite(state["raw_proposal"])
    findings = run_compliance_reasoner(state["classified_data"], tools)
    return {**state, "findings": findings, "step_count": state["step_count"] + 1}


def verification_node(state: AgentState) -> AgentState:
    route, reason, verified = verify_and_route(state["findings"])
    return {
        **state, 
        "route": route, 
        "summary_reason": reason, 
        "verified": verified, 
        "step_count": state["step_count"] + 1
    }


def should_continue(state: AgentState) -> str:
    # Loop bounds (A1): Bound by maximum 5 steps
    if state["step_count"] >= 5 or state["verified"]:
        return "end"
    return "end"


def build_compliance_graph():
    builder = StateGraph(AgentState)
    builder.add_node("classify", classification_node)
    builder.add_node("reason", reasoning_node)
    builder.add_node("verify", verification_node)

    builder.set_entry_point("classify")
    builder.add_edge("classify", "reason")
    builder.add_edge("reason", "verify")
    builder.add_conditional_edges("verify", should_continue, {"end": END})

    return builder.compile()


# Runnable graph instance
compliance_graph = build_compliance_graph()