# Video Interview Presentation Script & Talking Points Guide

> 📹 **Submission Requirement**: This document provides the exact slide-by-slide structure, talking points, code walkthrough notes, and spoken transcript for recording your mandatory video interview submission.

---

## Video Overview & Timing Structure (Target Duration: 5 - 7 Minutes)

| Segment | Topic | Target Time | Key Goal |
| :--- | :--- | :--- | :--- |
| **Intro** | Introduction & Problem Context | 0:00 - 0:45 | Set the stage: cost, debugging, and deployment in agentic AI. |
| **Part 1** | Token Cost Optimization | 0:45 - 2:30 | Present 3 strategies, code walkthrough, benchmark results (96.95% reduction). |
| **Part 2** | Production Agent Debugging | 2:30 - 4:15 | Explain step-by-step triage, trace IDs, 3 failure modes & defenses. |
| **Part 3** | CI/CD, Secrets & 5-Min Rollback | 4:15 - 5:45 | Detail GitHub Actions, OIDC keyless auth, and 5-min emergency rollback SOP. |
| **Outro** | Conclusion & Closing | 5:45 - 6:30 | Wrap up with summary of technical depth and engineering discipline. |

---

## Section-by-Section Spoken Transcript

### 🎬 Introduction (0:00 - 0:45)

**[Screen: Show GitHub Repo Home / README.md]**

**Spoken Script:**
> *"Hi everyone! In this technical walkthrough, I'm presenting my end-to-end implementation for the AI Engineering technical assessment covering three critical areas in production AI systems: Token and Cost Optimization, Production Debugging under pressure, and Deployment Discipline with CI/CD.*
>
> *Agent-based workflows in production frequently suffer from three major bottlenecks: ballooning LLM token costs, non-deterministic flaky failures across multi-step chains, and risky deployments. In this project, I built a fully runnable reference codebase that addresses all three challenges with concrete code, benchmark evidence, structured telemetry, and automated CI/CD pipelines. Let's dive in!"*

---

### ⚡ Part 1: Token/Cost Optimization (0:45 - 2:30)

**[Screen: Open `src/cost_optimization/benchmark.py` and display benchmark output table]**

**Spoken Script:**
> *"Let's start with Part 1: Token Cost Optimization. The scenario is a multi-turn enterprise agent pipeline consuming roughly 100,000 input tokens per query—making it slow, expensive, and non-viable at scale.*
>
> *To solve this without sacrificing answer quality, I implemented three concrete optimization techniques:*
>
> 1. **Semantic Chunk Routing & Context Pruning**: Instead of dumping 75,000 tokens of raw documents into the context window, we chunk documents into 300-word blocks and dynamically extract only the Top-K most relevant chunks based on query term scores. This cut document context tokens from ~28,000 down to 1,350 tokens—a 95.2% reduction.
> 2. **Hierarchical Summarization & Sliding Window**: Instead of preserving unbounded dialogue history, we dynamically summarize older turns into concise state facts while keeping only the last 2 turns verbatim. This reduced conversation history tokens by over 70%.
> 3. **Tool Payload Compression**: We strip null fields, redundant metadata, and unnecessary formatting keys from JSON tool outputs, reducing tool payload size by over 56%.
>
> *As you can see on screen in our live benchmark results, total input tokens dropped from 70,498 down to just 2,149 tokens per query—achieving a **96.95% token reduction**. For a 10,000-query monthly workload on GPT-4o, this slashes API costs from $1,762 down to $53—saving over $1,700 every 10k queries while reducing prefill latency from 6 seconds down to 0.18 seconds."*

---

### 🔍 Part 2: Production Agent Debugging (2:30 - 4:15)

**[Screen: Open `src/debugging/repro_flaky_pipeline.py` and `docs/debugging_guide.md`]**

**Spoken Script:**
> *"Moving to Part 2: Production Debugging. The problem statement describes a multi-step agent workflow that intermittently fails—sometimes timing out, sometimes returning malformed output, and sometimes silently succeeding with wrong data.*
>
> *When debugging an intermittent issue like this under pressure, my step-by-step process is:*
>
> * **Step 1: Telemetry & Correlation ID Lookup**: First, I never guess root causes. Every agent request carries a unified `trace_id` propagated across all step spans. Using structured JSON logs with `structlog`, I pull the exact trace in Datadog or OpenTelemetry to see which node failed or exceeded latency budgets.
> * **Step 2: Isolating the 3 Failure Modes**:
>   - For **Timeouts**: We trace duration per span. Timeouts usually happen during tool HTTP calls or LLM prefill stalls. We isolate this using strict per-step timeouts (`asyncio.wait_for`) and Circuit Breakers.
>   - For **Malformed Output**: When the LLM leaks markdown backticks or omits JSON keys, our telemetry captures the exact `schema_validation_error`. We resolve this with defensive regex cleanup, Pydantic pre-validators, and `json_repair` fallbacks.
>   - For **Silent Success with Wrong Data**: This is the most dangerous failure mode. To catch it, we implement **Ground-Truth Assertion Guards**. Before emitting the final answer, we programmatically validate that generated metrics match raw tool data within tolerance bounds. If an LLM hallucinates a revenue figure, the assertion guard catches it instantly before reaching the end user.*
>
> *In `repro_flaky_pipeline.py`, you can see runnable reproductions of all three failure modes being isolated and handled cleanly."*

---

### 🚀 Part 3: CI/CD, Secrets & 5-Minute Rollback Plan (4:15 - 5:45)

**[Screen: Open `.github/workflows/ci.yml`, `cd.yml`, and `docs/secrets_and_rollback.md`]**

**Spoken Script:**
> *"Finally, Part 3 covers deployment discipline, secrets handling, and incident recovery.*
>
> * **CI/CD Pipeline**: In `.github/workflows/ci.yml`, every push and pull request runs automated code formatting checks with `black`, static linting with `flake8`, type checking with `mypy`, unit testing with `pytest`, and a token regression benchmark. Merging to `main` triggers `.github/workflows/cd.yml`, which deploys to staging and runs post-deployment synthetic smoke tests.
> * **Secrets Management**: We never store static long-lived API keys in repository secrets. Instead, we use **OIDC Keyless Authentication** to exchange short-lived GitHub JWT tokens for scoped IAM roles in AWS Secrets Manager or HashiCorp Vault. Keys are fetched into memory ephemerally at runtime and automatically rotated every 30 days.
> * **5-Minute Emergency Rollback Plan**: If a deployment breaks production:
>   - **Minute 1**: PagerDuty alert fires. Incident Commander declares SEV-1 and issues an immediate deployment freeze.
>   - **Minute 2**: Never forward-fix under pressure. Execute an automated instant rollback command (`kubectl rollout undo` or `aws ecs update-service`) to revert to the previous green container tag.
>   - **Minute 3**: Shift traffic router (ALB/Cloudflare) 100% back to the stable Blue target group and flip feature flags off.
>   - **Minute 4**: Verify APM telemetry—confirm 5xx errors drop back to zero and P99 latency normalizes.
>   - **Minute 5**: Communicate status update to internal stakeholders and schedule a blameless post-mortem within 24 hours."*

---

### 🎯 Conclusion (5:45 - 6:30)

**[Screen: Return to README summary table]**

**Spoken Script:**
> *"To summarize: we've built a system that reduces token costs by nearly 97%, isolates and self-heals intermittent agent failures with structured telemetry, and enforces zero-trust CI/CD with a 5-minute production rollback runbook.*
>
> *All code, test suites, and documentation are committed in this GitHub repository. Thank you for your time, and I look forward to discussing this in detail!"*
