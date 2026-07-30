"""
Unit Tests for Cost Optimization Engine
"""

import pytest
from src.cost_optimization.baseline_agent import BaselineAgent
from src.cost_optimization.optimized_agent import OptimizedAgent
from src.cost_optimization.benchmark import generate_sample_dataset


def test_baseline_agent_assembly():
    dataset = generate_sample_dataset()
    agent = BaselineAgent()
    payload = agent.assemble_payload(
        dataset["query"], dataset["documents"], dataset["history"], dataset["tool_responses"]
    )
    assert "token_count" in payload
    assert payload["token_count"] > 50000  # Baseline consumes high tokens (>50k)


def test_optimized_agent_token_reduction():
    dataset = generate_sample_dataset()
    baseline = BaselineAgent()
    optimized = OptimizedAgent()

    b_payload = baseline.assemble_payload(
        dataset["query"], dataset["documents"], dataset["history"], dataset["tool_responses"]
    )
    o_payload = optimized.assemble_payload(
        dataset["query"], dataset["documents"], dataset["history"], dataset["tool_responses"]
    )

    b_tokens = b_payload["token_count"]
    o_tokens = o_payload["token_count"]

    # Verify at least 80% token reduction achieved
    reduction_pct = (1 - o_tokens / b_tokens) * 100
    assert reduction_pct >= 80.0
    assert o_tokens < 10000


def test_document_pruning_and_routing():
    agent = OptimizedAgent()
    docs = [
        "Python programming language tutorial for data science.",
        "Cloud Division Q3 EBITDA margin was 34.2% in North America.",
        "Baking recipes for chocolate cookies and sourdough bread."
    ]
    query = "What was the Cloud Division EBITDA margin?"
    context_str, stats = agent.prune_and_route_documents(query, docs, top_k=1)

    assert "34.2%" in context_str
    assert "cookie" not in context_str.lower()
    assert stats["selected_chunks"] == 1
