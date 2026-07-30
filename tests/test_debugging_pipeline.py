"""
Unit Tests for Debugging Pipeline & Resiliency Harness
"""

import pytest
from src.debugging.repro_flaky_pipeline import FlakyAgentPipeline


def test_pipeline_successful_execution():
    pipeline = FlakyAgentPipeline(failure_mode="none")
    result = pipeline.execute_pipeline("Analyze Cloud Corp Q3")
    assert result["status"] == "SUCCESS"
    assert result["data"]["revenue_millions"] == 1450.5
    assert result["data"]["ebitda_margin_pct"] == 34.2


def test_pipeline_timeout_isolation():
    pipeline = FlakyAgentPipeline(failure_mode="timeout")
    result = pipeline.execute_pipeline("Analyze Cloud Corp Q3")
    assert result["status"] == "FAILED"
    assert "TimeoutError" in result["error"]


def test_pipeline_malformed_output_catch():
    pipeline = FlakyAgentPipeline(failure_mode="malformed")
    result = pipeline.execute_pipeline("Analyze Cloud Corp Q3")
    assert result["status"] == "FAILED"
    assert "Malformed Output Failure" in result["error"] or "ValueError" in result["error"]


def test_pipeline_silent_wrong_data_assertion_catch():
    pipeline = FlakyAgentPipeline(failure_mode="silent_wrong_data")
    result = pipeline.execute_pipeline("Analyze Cloud Corp Q3")
    assert result["status"] == "FAILED"
    assert "Silent Wrong Data Defected" in result["error"] or "AssertionError" in result["error"]
