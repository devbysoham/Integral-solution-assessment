# AI Engineering Technical Assessment: Cost Optimization, Debugging & CI/CD Pipelines

[![CI Pipeline](https://github.com/example/ai-engineering-assessment/actions/workflows/ci.yml/badge.svg)](https://github.com/example/ai-engineering-assessment/actions)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

A production-ready reference repository demonstrating technical depth in **cost-aware AI systems engineering**, **production agent debugging under pressure**, and **deployment discipline**.

---

## 📌 Executive Summary & Key Results

| Assignment Section | Engineering Solution | Empirical Result / Output |
| :--- | :--- | :--- |
| **Part 1: Token Cost Optimization** | Semantic Chunk RAG Routing + Hierarchical Summarization + Tool Payload Trimming | **96.95% Token Reduction** (70,498 ➔ 2,149 tokens)<br>**$1,708 saved per 10k queries** |
| **Part 2: Production Debugging** | Structured JSON Telemetry + Trace ID Context Propagation + Ground-Truth Assertion Guards | Isolated & caught **Timeouts**, **Malformed JSON**, and **Silent Hallucinations** |
| **Part 3: CI/CD & Deployment** | GitHub Actions Workflow + OIDC Keyless Auth + 5-Minute Incident Rollback SOP | Automated Lint/Test on PR, Staging Deploy on Merge, **5-Min Emergency Rollback Runbook** |
| **Video Submission Kit** | Complete Turn-by-Turn Video Interview Script & Presentation Guide | Ready for recording: [docs/video_interview_script.md](docs/video_interview_script.md) |

---

## 🚀 Quickstart & Runnable Benchmark Commands

### 1. Installation

```bash
# Clone the repository
git clone https://github.com/your-username/ai-engineering-assessment.git
cd ai-engineering-assessment

# Install dependencies
pip install -r requirements.txt
```

### 2. Run Token Cost Optimization Benchmark (Part 1)

```bash
PYTHONPATH=. python src/cost_optimization/benchmark.py
```

### 3. Run Production Flaky Pipeline Debugger (Part 2)

```bash
PYTHONPATH=. python src/debugging/repro_flaky_pipeline.py
```

### 4. Run Automated Test Suite (CI/CD Verification)

```bash
PYTHONPATH=. pytest
```

---

## ⚡ Part 1 — Token & Cost Optimization

### Problem Statement
An agent-based enterprise pipeline consumes ~100,000 input tokens per query due to verbose system prompts, raw document dumps, uncompressed conversation history, and bloated tool outputs.

### Implemented Optimization Strategies (`src/cost_optimization/optimized_agent.py`)

1. **Selective Semantic Chunk Routing & Context Pruning (RAG)**:
   - *Implementation*: Chunks large documents into 300-word blocks, scores relevance against user query terms, and retrieves only top-$K$ chunks.
   - *Impact*: Cuts document payload tokens by **95.2%** (from 27,974 down to 1,351 tokens).
   - *Quality Trade-off*: Negligible loss of answer quality when Top-K covers query scope; mitigated by query expansion heuristics.

2. **Hierarchical Summarization & Token Sliding Window**:
   - *Implementation*: System prompt stripped of redundant boilerplate. Dialogue turns prior to the last $N=2$ turns are summarized into key state facts.
   - *Impact*: Cuts conversation history tokens by **70.6%** (from 2,071 down to 608 tokens).
   - *Quality Trade-off*: Slight loss of verbatim nuances in turns >3 steps back, but core state and entity facts are preserved.

3. **Tool Output Payload Compression & Schema Delta Trimming**:
   - *Implementation*: Recursively removes null fields, empty arrays, redundant metadata wrappers, and compresses JSON formatting whitespace.
   - *Impact*: Cuts tool output tokens by **56.5%** (from 324 down to 141 tokens).
   - *Quality Trade-off*: Zero semantic loss; removes non-informational boilerplate.

### Benchmark Results Table (`cl100k_base` Tokenizer)

```
                 Token Count Breakdown: Baseline vs. Optimized                 
+-----------------------------------------------------------------------------+
| Pipeline Component   | Baseline Tokens | Optimized Tokens | Token Reduction |
|----------------------+-----------------+------------------+-----------------|
| System Prompt        |          40,109 |               28 |          -99.9% |
| Document Context     |          27,974 |            1,351 |          -95.2% |
| Conversation History |           2,071 |              608 |          -70.6% |
| Tool Output Data     |             324 |              141 |          -56.5% |
| User Query           |              19 |               19 |           -0.0% |
| TOTAL INPUT PAYLOAD  |          70,498 |            2,149 |         -96.95% |
+-----------------------------------------------------------------------------+
                                                                               
                    Financial & Performance Metrics Impact                     
+-----------------------------------------------------------------------------+
| Metric               | Baseline      | Optimized     | Net Improvement      |
|----------------------+---------------+---------------+----------------------|
| Avg Tokens / Query   | 70,498 tokens | 2,149 tokens  | 96.95% reduction     |
| Estimated Cost       | $1,762.45     | $53.72        | $1,708.73 saved      |
| (10,000 queries)     |               |               | (95%+)               |
| Est. TTFT / Prefill  | ~5.99 seconds | ~0.18 seconds | ~5.81s faster        |
| Latency              |               |               |                      |
+-----------------------------------------------------------------------------+
```

---

## 🔍 Part 2 — Debugging Multi-Step Agent Workflows

Detailed Playbook: [docs/debugging_guide.md](docs/debugging_guide.md)

### Step-by-Step Diagnostic Framework

```
[User Request] ──> (Trace ID Generated)
                         │
                         ├──> Node 1: Intent Router [SPAN 1]
                         ├──> Node 2: Tool Fetcher  [SPAN 2] ──> Catch Timeouts (asyncio.wait_for)
                         ├──> Node 3: Synthesis     [SPAN 3] ──> Repair Malformed JSON
                         └──> Node 4: Validation    [SPAN 4] ──> Ground-Truth Assertion Guard
```

1. **Step 1: Telemetry & Trace ID Triage**: Filter logs in Datadog/CloudWatch by unified `trace_id`. Inspect DAG span durations and step status codes.
2. **Step 2: Failure Isolation**:
   - **Timeouts**: Identify stuck HTTP socket reads or LLM prefill stalls (`duration_ms > timeout_limit`). Mitigated via per-step timeouts and Circuit Breakers.
   - **Malformed Output**: Identify unescaped quotes or markdown backticks (````json`). Mitigated via regex stripping, Pydantic pre-validators, and `json_repair`.
   - **Silent Wrong Data**: Identify semantic hallucination. Mitigated via **Ground-Truth Assertion Guards** comparing LLM numbers directly against raw tool payloads.

---

## 🚀 Part 3 — CI/CD, Secrets Management & Rollback Plan

Detailed Guide: [docs/secrets_and_rollback.md](docs/secrets_and_rollback.md)

### 1. CI/CD Pipeline Configuration

- **`ci.yml`**: Runs `black --check`, `flake8`, `mypy`, `pytest`, and token benchmark regression checks on every `push` and `pull_request`.
- **`cd.yml`**: Deploys to `staging` environment upon merge to `main`, executing synthetic post-deploy smoke tests.

### 2. Secrets & API Key Handling
- **OIDC Keyless Authentication**: GitHub Actions runner uses OpenID Connect to exchange short-lived JWT tokens for temporary IAM roles in AWS/GCP.
- **No Static Keys**: Zero hardcoded secrets in repository or GitHub Secret variables. Secrets fetched ephemerally into memory from AWS Secrets Manager / HashiCorp Vault with 30-day automated rotation.

### 3. 5-Minute Production Emergency Rollback SOP

| Minute | Action Item | Command / Protocol |
| :---: | :--- | :--- |
| **Minute 1** | Alert & Incident Lock | PagerDuty alert fires. IC declares SEV-1 and issues immediate deployment freeze. |
| **Minute 2** | Fast Automated Rollback | Revert to last green container tag: `kubectl rollout undo deployment/agent-service` |
| **Minute 3** | Traffic Re-routing | Shift Cloudflare/ALB router 100% back to Blue target group; disable feature flags. |
| **Minute 4** | Telemetry Health Check | Confirm HTTP 5xx error rate drops to <0.01% and P99 latency returns to normal. |
| **Minute 5** | Stakeholder Update | Post incident mitigation update to status page; schedule blameless post-mortem. |

---

## 📹 Video Interview Recording Kit

The complete script, slide layout, talking points, and timing guide for recording your video interview submission is available in:
👉 **[docs/video_interview_script.md](docs/video_interview_script.md)**

---

## 📁 Repository Directory Layout

```
.
├── .github/
│   └── workflows/
│       ├── ci.yml                     # Continuous Integration workflow (Lint, Test, Benchmark)
│       └── cd.yml                     # Continuous Deployment workflow (Staging deploy & Smoke test)
├── docs/
│   ├── debugging_guide.md             # Part 2: Step-by-step production agent debugging playbook
│   ├── secrets_and_rollback.md        # Part 3: Secrets architecture & 5-minute rollback SOP
│   └── video_interview_script.md      # Mandatory Video Interview spoken transcript & recording guide
├── src/
│   ├── cost_optimization/             # Part 1: Token & cost optimization engine
│   │   ├── __init__.py
│   │   ├── baseline_agent.py          # ~100k token baseline agent simulator
│   │   ├── optimized_agent.py         # Optimized agent (RAG, Summarization, Payload compression)
│   │   └── benchmark.py               # Runnable tiktoken benchmark & metrics comparison
│   └── debugging/                     # Part 2: Production debugging framework
│       ├── __init__.py
│       ├── telemetry_logger.py        # Structured JSON logger with trace_id propagation
│       └── repro_flaky_pipeline.py    # Runnable reproduction & defense harness for flaky pipelines
├── tests/                             # Test Suite
│   ├── test_cost_optimization.py
│   └── test_debugging_pipeline.py
├── pyproject.toml                     # Python package metadata & tool configuration
├── requirements.txt                   # Dependency definitions
└── README.md                          # Project Documentation
```
