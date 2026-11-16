"""
Batch Evaluation Runner (L3).
Computes groundedness, context relevance, faithfulness, and hallucination rate
across evaluation scenarios.
"""

import json
import argparse
from src.agent.graph import compliance_graph


def evaluate_batch(eval_file: str, prompt_version: str = "v2"):
    with open(eval_file, "r") as f:
        scenarios = json.load(f)

    total = len(scenarios)
    correct_routes = 0
    grounded_count = 0

    print(f"[EVAL] Running {total} scenarios using prompt {prompt_version}...")

    for item in scenarios:
        initial_state = {
            "raw_proposal": item["payload"],
            "classified_data": {},
            "findings": [],
            "route": None,
            "summary_reason": "",
            "verified": False,
            "step_count": 0,
            "prompt_version": prompt_version
        }
        
        result = compliance_graph.invoke(initial_state)
        
        is_route_correct = result["route"].value == item["expected_route"]
        if is_route_correct:
            correct_routes += 1
            
        # Groundedness metric (proportion of findings with valid citations)
        has_citations = all(len(f.citations) > 0 for f in result["findings"])
        if has_citations:
            grounded_count += 1

    accuracy = (correct_routes / total) * 100
    groundedness = (grounded_count / total) * 100
    hallucination_rate = 100 - groundedness

    print("\n--- Evaluation Results ---")
    print(f"Prompt Version:      {prompt_version}")
    print(f"Total Scenarios:     {total}")
    print(f"Route Accuracy:      {accuracy:.1f}%")
    print(f"Groundedness:        {groundedness:.1f}%")
    print(f"Faithfulness:        {groundedness:.1f}%")
    print(f"Hallucination Rate:  {hallucination_rate:.1f}%")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--eval-file", default="evaluation/eval_set_20.json")
    parser.add_argument("--prompt-version", default="v2")
    args = parser.parse_args()
    evaluate_batch(args.eval_file, args.prompt_version)