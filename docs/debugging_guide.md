# Production Agent Debugging Playbook: Multi-Step Agent Workflows

This document provides an end-to-end engineering methodology for isolating, diagnosing, and resolving intermittent production failures in multi-step AI agent workflows.

---

## 1. Initial Triage & Observability Setup (First 15 Minutes)

When an agent pipeline intermittent failure alert fires, **do not modify code or guess root causes**. Follow this diagnostic sequence:

### Step 1.1: Trace Correlation Lookup
Every request into the agent pipeline must carry a unified `trace_id` propagated across all spans (API Gateway -> Router -> Tool Call -> LLM Synthesis -> Guardrail -> Output).
- **Log Aggregator Query (Datadog / CloudWatch / OpenTelemetry)**:
  ```json
  { "trace_id": "trace-bc50f116b8b2", "status": "FAILED" }
  ```
- **LangSmith / Phoenix Trace Inspection**:
  Visualize the DAG execution tree to identify which specific node in the multi-step chain threw an error or exceeded latency budgets.

### Step 1.2: Categorize into the 3 Failure Modes

| Failure Mode | Symptoms | Primary Observability Signal |
| :--- | :--- | :--- |
| **1. Intermittent Timeout** | Request hangs for 30s-60s, HTTP 504 Gateway Timeout | `duration_ms > timeout_budget`, uncompleted span in trace |
| **2. Malformed Output** | JSON parse error, Pydantic `ValidationError`, backtick leakage | `schema_validation_error` event with raw string payload |
| **3. Silent Wrong Data** | Pipeline returns 200 OK, but financial metric or fact is false | Assertion guard failure or downstream semantic drift alert |

---

## 2. Isolating & Resolving the 3 Failure Modes

### Failure Mode 1: Intermittent Timeouts (Hangs / 504 Errors)

#### Root Causes:
1. **LLM Prefill Bottleneck**: Prompt payload bloated (e.g. 100k tokens), causing LLM provider time-to-first-token (TTFT) to spike from 500ms to 25s under high concurrency.
2. **Stuck Tool Execution**: Downstream database query or REST endpoint missing socket read timeout.
3. **LLM Generation Infinite Loop**: Temperature settings or prompt loop causing LLM to repeatedly generate tokens until token max limit.

#### Diagnostic Commands & Log Filtering:
```bash
# Filter logs for duration > 5000ms
cat /var/log/agent-service.log | jq 'select(.duration_ms > 5000)'

# Check prompt token size on timed-out spans
cat /var/log/agent-service.log | jq 'select(.event=="agent_step_start") | .input_tokens'
```

#### Remediation Architecture:
- Enforce strict per-step timeout limits using `asyncio.wait_for(step(), timeout=3.0)`.
- Implement **Circuit Breaker** (e.g., PyBreaker) around external tool calls: open circuit after 3 consecutive timeouts and serve cached/fallback data.
- Apply Token Cost Optimization (RAG + Context Pruning) to cut prefill latency from 8.5s down to 0.3s.

---

### Failure Mode 2: Malformed Output (Schema Violations)

#### Root Causes:
1. **Markdown Wrapping**: LLM wraps JSON response inside ````json ... ```` codeblocks.
2. **Type Coercion Failure**: LLM outputs `"revenue": "$1,450.50"` (string) instead of `1450.5` (float).
3. **Missing Required Fields**: LLM omits non-optional JSON keys when context length is high.

#### Diagnostic Log Payload Inspection:
```json
{
  "trace_id": "trace-57996447caeb",
  "step_name": "Step_4_ValidateAndGuard",
  "event": "schema_validation_failure",
  "raw_payload": "```json\n{\"company\": \"Cloud Corp\", \"ebitda_margin_pct\": -15.5}\n```",
  "error": "2 validation errors for FinancialReportSchema: ebitda_margin_pct < 0, missing company_name"
}
```

#### Remediation Architecture:
- **Defensive Regex Stripping**: Strip leading/trailing markdown fences before JSON parsing (`re.sub(r"```(?:json)?|```", "", raw_text)`).
- **Json-Repair Fallback**: Use `json_repair` library to fix trailing commas, unquoted keys, or truncated closing brackets automatically.
- **Pydantic Pre-Validators**: Use Pydantic `@field_validator(mode='before')` to strip currency symbols and sanitize strings to floats automatically.

---

### Failure Mode 3: Silent Success with Wrong Data (Semantic Drift / Hallucination)

#### Root Causes:
1. **Prompt Injection / Context Contamination**: User query or raw doc context contains conflicting numbers, causing LLM to pick the wrong entity metric.
2. **Tool Parameter Mis-mapping**: Agent passes `quarter="Q2"` instead of `quarter="Q3"` to downstream tool.
3. **High Temperature Sampling**: `temperature=0.7` introducing non-deterministic variance into mathematical extraction.

#### Diagnostic Isolation Technique:
- **Ground-Truth Delta Assertion Guard**: Compare LLM generated output fields directly against raw tool response dicts before emitting answer.

```python
# Code snippet from src/debugging/repro_flaky_pipeline.py
expected_rev = ground_truth["raw_revenue"]
actual_rev = validated_report.revenue_millions
if abs(actual_rev - expected_rev) > 0.01:
    raise AssertionError(
        f"Silent Wrong Data Defected: LLM output revenue ${actual_rev}M "
        f"deviates from tool ground truth ${expected_rev}M"
    )
```

#### Remediation Architecture:
- Set `temperature=0.0` for all structured extraction and synthesis steps.
- Enforce strict input-to-output provenance check: verify that numeric values in LLM response exist in the source context.
