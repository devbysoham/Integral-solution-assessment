"""
Flaky Agent Pipeline Debugger & Defensive Harness
--------------------------------------------------
Simulates and isolates the 3 primary agent failure modes:
1. Intermittent Timeout (HTTP/LLM prefill stall).
2. Malformed Output (Schema violation / raw markdown backticks).
3. Silent Wrong Data (Semantic hallucination / bad financial metric).

Demonstrates diagnostic isolation using Trace IDs and automated self-healing mitigations.
"""

import time
import random
import json
import re
from typing import Dict, Any
from pydantic import BaseModel, Field, ValidationError
from src.debugging.telemetry_logger import AgentTelemetryContext


class FinancialReportSchema(BaseModel):
    company_name: str
    quarter: str
    revenue_millions: float = Field(..., gt=0)
    ebitda_margin_pct: float = Field(..., ge=0, le=100)
    risk_level: str


class FlakyAgentPipeline:
    def __init__(self, failure_mode: str = "none"):
        """
        failure_mode: 'timeout', 'malformed', 'silent_wrong_data', or 'none'
        """
        self.failure_mode = failure_mode

    def step_1_parse_query(self, ctx: AgentTelemetryContext, query: str) -> Dict[str, Any]:
        with ctx.start_span("Step_1_ParseQuery") as span:
            span.log_event("query_received", {"raw_query": query})
            return {"parsed_intent": "financial_analysis", "target": "Cloud Corp Q3"}

    def step_2_fetch_tool_data(self, ctx: AgentTelemetryContext, parsed_intent: Dict[str, Any]) -> Dict[str, Any]:
        with ctx.start_span("Step_2_FetchToolData") as span:
            if self.failure_mode == "timeout":
                span.log_event("tool_call_initiated", {"endpoint": "https://api.internal/financials", "timeout_sec": 2.0})
                time.sleep(2.5)  # Triggers timeout
                raise TimeoutError("HTTP 504 Gateway Timeout: Data fetch service failed to respond within 2.0s")

            span.log_event("tool_call_completed", {"status": 200, "payload_bytes": 1420})
            return {
                "raw_revenue": 1450.5,
                "raw_ebitda": 496.07,
                "period": "Q3 2026",
                "entity": "Cloud Corp"
            }

    def step_3_llm_structured_synthesis(
        self, ctx: AgentTelemetryContext, raw_data: Dict[str, Any]
    ) -> str:
        with ctx.start_span("Step_3_LLMSynthesis") as span:
            if self.failure_mode == "malformed":
                # Returns malformed JSON with markdown backticks and bad keys
                malformed_json = (
                    "```json\n"
                    "{\n"
                    '  "company": "Cloud Corp",\n'  # Invalid key: 'company' instead of 'company_name'
                    '  "quarter": "Q3",\n'
                    '  "revenue_millions": "1,450.50",\n'  # Invalid type: String instead of Float
                    '  "ebitda_margin_pct": -15.5\n'  # Invalid value out of range
                    "}\n"
                    "```"
                )
                span.log_event("llm_raw_output_captured", {"raw_output": malformed_json})
                return malformed_json

            if self.failure_mode == "silent_wrong_data":
                # Silently hallucinations wrong revenue numbers without breaking JSON schema
                hallucinated_json = json.dumps({
                    "company_name": "Cloud Corp",
                    "quarter": "Q3",
                    "revenue_millions": 99999.9,  # Hallucinated wrong value!
                    "ebitda_margin_pct": 34.2,
                    "risk_level": "Low"
                })
                span.log_event("llm_raw_output_captured", {"raw_output": hallucinated_json})
                return hallucinated_json

            # Clean expected output
            clean_json = json.dumps({
                "company_name": "Cloud Corp",
                "quarter": "Q3",
                "revenue_millions": 1450.5,
                "ebitda_margin_pct": 34.2,
                "risk_level": "Low"
            })
            span.log_event("llm_raw_output_captured", {"raw_output": clean_json})
            return clean_json

    def step_4_validate_and_guard(
        self, ctx: AgentTelemetryContext, raw_llm_output: str, ground_truth: Dict[str, Any]
    ) -> FinancialReportSchema:
        with ctx.start_span("Step_4_ValidateAndGuard") as span:
            # 1. Clean Markdown backticks if present (Defensive Repair)
            cleaned_str = re.sub(r"```(?:json)?\s*|\s*```", "", raw_llm_output).strip()

            # 2. Strict Schema Parsing
            try:
                data_dict = json.loads(cleaned_str)
                # Key remap heuristic fallback
                if "company" in data_dict and "company_name" not in data_dict:
                    data_dict["company_name"] = data_dict.pop("company")
                if isinstance(data_dict.get("revenue_millions"), str):
                    data_dict["revenue_millions"] = float(data_dict["revenue_millions"].replace(",", ""))

                validated_report = FinancialReportSchema(**data_dict)
            except (json.JSONDecodeError, ValidationError) as e:
                span.log_event("schema_validation_failure", {"error": str(e), "raw_payload": raw_llm_output})
                raise ValueError(f"Malformed Output Failure: LLM output failed schema contract: {e}")

            # 3. Ground-Truth Semantic Assertion Guard (Detect Silent Wrong Data)
            expected_rev = ground_truth["raw_revenue"]
            actual_rev = validated_report.revenue_millions
            if abs(actual_rev - expected_rev) > 0.01:
                span.log_event(
                    "semantic_hallucination_detected",
                    {"expected": expected_rev, "actual": actual_rev, "deviation": abs(actual_rev - expected_rev)}
                )
                raise AssertionError(
                    f"Silent Wrong Data Defected: LLM output revenue ${actual_rev}M "
                    f"deviates from tool ground truth ${expected_rev}M"
                )

            span.log_event("assertion_guard_passed", {"report": validated_report.model_dump()})
            return validated_report

    def execute_pipeline(self, query: str) -> Dict[str, Any]:
        ctx = AgentTelemetryContext()
        print(f"\n--- EXECUTING PIPELINE [Mode: {self.failure_mode.upper()} | TraceID: {ctx.trace_id}] ---")

        try:
            intent = self.step_1_parse_query(ctx, query)
            raw_tool_data = self.step_2_fetch_tool_data(ctx, intent)
            llm_output = self.step_3_llm_structured_synthesis(ctx, raw_tool_data)
            final_report = self.step_4_validate_and_guard(ctx, llm_output, raw_tool_data)
            return {"status": "SUCCESS", "trace_id": ctx.trace_id, "data": final_report.model_dump()}
        except Exception as err:
            return {"status": "FAILED", "trace_id": ctx.trace_id, "error": f"{type(err).__name__}: {str(err)}"}


if __name__ == "__main__":
    # Test all modes to demonstrate failure isolation
    for mode in ["none", "timeout", "malformed", "silent_wrong_data"]:
        pipeline = FlakyAgentPipeline(failure_mode=mode)
        result = pipeline.execute_pipeline("Analyze Cloud Corp Q3 financial performance.")
        print(f"RESULT [{mode}]: {result}\n")
