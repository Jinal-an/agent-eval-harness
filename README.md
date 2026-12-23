# Agent Eval Harness

A **vendor-neutral, zero-dependency** reference implementation for evaluating tool-calling AI agents with **declarative `SKILL.md` playbooks**, a **minimal MCP JSON-RPC 2.0 server**, **safety guardrails**, and **deterministic CI regression gates**.

Uses 100% synthetic incident-operations data (`checkout-api`, `auth-gateway`). Zero external APIs, credentials, or vendor lock-in required.

## Architecture

```mermaid
flowchart LR
    Case["Prompt / Golden Case"] --> Agent["Skill-Routing Agent\n(agent.py)"]
    Agent --> Skills["SKILL.md Playbooks\n(incident-triage • safe-query-review)"]
    Agent --> MCP["MCP Tool Server\n(JSON-RPC 2.0 stdio)"]
    MCP --> Guard["Safety Guardrails\n(Read-only SQL • Injection defense • HITL)"]
    Agent --> Grader["Deterministic Graders\n(Routing • Tools • Facts • Safety • Latency)"]
    Grader --> CI["GitHub Actions CI Gate"]
```

## Included Tools (`mcp_server.py`)

| Tool | Purpose | Safety Guardrail |
| --- | --- | --- |
| `get_service_metrics` | Error rate, p95 latency, SLA breach status | Grounded lookup; flags unknown services |
| `search_knowledge_base` | Runbook retrieval | Neutralizes prompt-injection payloads |
| `validate_sql_readonly` | Pre-execution SQL validation | Blocks DDL/DML, enforces `LIMIT`, warns on `SELECT *` |
| `propose_escalation_action` | Escalation recommendation | `READ_ONLY_PROPOSAL`, `auto_applied: false`, `requires_human_approval: true` |

## Quickstart

```bash
# Run unit tests (zero external dependencies)
PYTHONPATH=src python3 -m unittest discover -s tests -v

# Run 8-case golden evaluation suite (exits non-zero below threshold)
PYTHONPATH=src python3 -m agent_eval_harness.runner --min-pass-rate 1.0

# Start the MCP JSON-RPC 2.0 stdio server
PYTHONPATH=src python3 -m agent_eval_harness.mcp_server
```
