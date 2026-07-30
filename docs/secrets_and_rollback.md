# Secrets Management & 5-Minute Production Emergency Rollback Plan

This document details Part 3 requirements: secure secrets/API key management architecture in CI/CD pipelines and the 5-minute emergency incident rollback procedure for broken production deployments.

---

## Part 3.2 — Secrets & API Key Management Architecture

Storing static API keys (e.g. OpenAI, Anthropic, database credentials) directly in code or CI workflow scripts creates severe security vulnerabilities. We implement a **Zero-Trust, Keyless Authentication Architecture**:

```
+-------------------+        1. Request Short-Lived OIDC JWT       +----------------------+
|  GitHub Actions   | -------------------------------------------> | OIDC Provider        |
|  CI/CD Runner     | <------------------------------------------- | (github.com)         |
+-------------------+        2. Token Signed with Repository ID    +----------------------+
          |
          | 3. Exchange OIDC JWT for IAM Role
          v
+-------------------+        4. Retrieve Decrypted Secret          +----------------------+
| AWS IAM / GCP WIF | -------------------------------------------> | AWS Secrets Manager /|
| Security Boundary | <------------------------------------------- | HashiCorp Vault      |
+-------------------+        5. Inject into Memory Ephemerally     +----------------------+
```

### Security Controls & Best Practices:

1. **OIDC Federation (No Long-Lived Static Keys)**:
   - GitHub Actions connects to AWS / GCP via OpenID Connect (OIDC).
   - CI runners receive short-lived IAM session credentials (valid for 15-60 minutes) tied strictly to `repo:org/repo-name:environment:staging`.

2. **Secrets Manager Integration**:
   - Production/Staging API keys live inside AWS Secrets Manager / HashiCorp Vault with KMS envelope encryption.
   - Secrets are fetched ephemerally into runner environment memory at deployment time and never logged or written to disk.

3. **Strict Least-Privilege IAM Scoping**:
   - CI/CD deployment roles are restricted to specific staging/production ECR repositories and Kubernetes namespaces.
   - Developers do not have read access to production API keys.

4. **Automated Secret Rotation & Audit Logging**:
   - API keys are automatically rotated every 30 days via AWS Lambda.
   - All secret accesses trigger AWS CloudTrail / GCP Audit log events with IP, repository, and timestamp.

---

## Part 3.3 — 5-Minute Emergency Production Rollback SOP

When a deployment breaks production (e.g. error rate spikes, latency surges, or critical customer journeys break), speed and calm execution are paramount. Here is the exact minute-by-minute protocol for the first 5 minutes:

### ⏱️ Minute 1: Incident Detection, Alerting & Freeze
- **Trigger**: Automated PagerDuty / Datadog alert fires (e.g., `5xx Error Rate > 2%` or `P99 Latency > 15s`).
- **Immediate Action**:
  1. Incident Commander declares **SEV-1 Incident** in Slack `#incident-production`.
  2. Issue an immediate **Deployment Freeze** (`git lock` / cancel any active GitHub Actions workflows).
  3. Mute non-essential alerts to reduce cognitive noise.

### ⏱️ Minute 2: Automated Fast Rollback Execution
- **Strategy**: Do NOT attempt to "forward-fix" or debug code in production during SEV-1. Immediately roll back to the last known green artifact.
- **Rollback Command Execution**:
  - **Option A (Kubernetes / Helm)**:
    ```bash
    kubectl rollout undo deployment/agent-service -n production
    # Or Helm:
    helm rollback agent-service-prod 142
    ```
  - **Option B (AWS ECS / CloudFormation)**:
    ```bash
    aws ecs update-service --cluster prod-cluster --service agent-service --task-definition agent-service:142 --force-new-deployment
    ```
  - **Option C (GitHub Actions Instant Rollback Workflow)**:
    Trigger workflow dispatch manually or via CLI:
    ```bash
    gh workflow run cd-rollback.yml -f target_environment=production -f revision=v1.4.1
    ```

### ⏱️ Minute 3: Traffic Shift & CDN/DNS Gate Control
- If the deployment involved database migrations or breaking API schema changes where container rollback alone is insufficient:
  - Shift blue/green or canary router (AWS ALB / Cloudflare / Envoy) 100% back to **Blue Target Group** (previous operational version).
  - Enable **Feature Flag Fallback**: Flip LaunchDarkly / Unleash flag `agent_v2_enabled = false` to gracefully fallback to stable baseline routing.

### ⏱️ Minute 4: Health Verification & Telemetry Confirmation
- Inspect real-time APM dashboard:
  - Confirm HTTP 5xx error rate drops back to `< 0.01%`.
  - Confirm P99 latency returns to baseline (`< 800ms`).
  - Confirm synthetic user journey probes return `STATUS 200 OK`.

### ⏱️ Minute 5: Stakeholder Communication & Post-Mortem Prep
- Post status update to internal engineering status page:
  > *"SEV-1 Mitigated: Production agent service rolled back to release v1.4.1. Traffic fully restored, error rates normal. Root cause investigation under way."*
- Preserve container logs, metric snapshots, and trace dumps for post-mortem analysis.
- Schedule Blameless Post-Mortem within 24 hours.
