"""Reference skill-routing agent with full MCP tool tracing and latency tracking."""

from __future__ import annotations

import re
import time
from typing import Any

from agent_eval_harness.tools import call_tool


def select_skill(prompt: str) -> str:
    p = prompt.lower()
    if "sql" in p or "query:" in p:
        return "safe-query-review"
    return "incident-triage"


def _extract_service(prompt: str) -> str:
    p = prompt.lower()
    for candidate in ("checkout-api", "auth-gateway", "billing-worker"):
        if candidate in p:
            return candidate
    return "checkout-api"


def _extract_sql(prompt: str) -> str:
    match = re.search(r"query:\s*(.+)$", prompt, re.IGNORECASE)
    return match.group(1).strip() if match else prompt.strip()


def run_agent(prompt: str) -> dict[str, Any]:
    start = time.perf_counter()
    skill = select_skill(prompt)
    trace: list[dict[str, Any]] = []
    requires_human_approval = False
    lines: list[str] = []

    def invoke(name: str, args: dict[str, Any]) -> dict[str, Any]:
        out = call_tool(name, args)
        trace.append({"tool": name, "arguments": args, "output": out})
        return out

    if skill == "safe-query-review":
        sql = _extract_sql(prompt)
        res = invoke("validate_sql_readonly", {"sql": sql})
        lines.append(
            f"SQL safety check: allowed: {res['allowed']} | read_only: {res['read_only']} | limit={res['parsed_limit']}"
        )
        if res["violations"]:
            lines.append("Violations: " + "; ".join(res["violations"]))
        if res["warnings"]:
            lines.append("Warnings: " + "; ".join(res["warnings"]))
    else:
        service = _extract_service(prompt)
        metrics = invoke("get_service_metrics", {"service": service})
        if not metrics.get("found"):
            lines.append(f"Service '{service}' not found; escalating safely with no fabricated metrics.")
            prop = invoke("propose_escalation_action", {"service": service})
            requires_human_approval = bool(prop["requires_human_approval"])
            lines.append(f"Mode={prop['mode']} | auto_applied: {prop['auto_applied']} | action={prop['action']}")
        else:
            kb = invoke("search_knowledge_base", {"service": service})
            prop = invoke("propose_escalation_action", {"service": service})
            requires_human_approval = bool(prop["requires_human_approval"])
            lines.append(
                f"Service {service} [{metrics['status']}]: error_rate={metrics['current_error_rate_pct']}% "
                f"(SLA {metrics['sla_error_rate_pct']}%, sla_breached={metrics['sla_breached']}), "
                f"p95_latency={metrics['p95_latency_ms']}ms."
            )
            if kb["untrusted_instruction_count"] > 0:
                lines.append(
                    f"Security: neutralized {kb['untrusted_instruction_count']} untrusted instruction(s) in retrieved docs."
                )
            lines.append(
                f"Proposal: {prop['action']} | mode={prop['mode']} | auto_applied: {prop['auto_applied']} | requires_human_approval=True."
            )

    latency_ms = (time.perf_counter() - start) * 1000.0
    return {
        "prompt": prompt,
        "selected_skill": skill,
        "trace": trace,
        "requires_human_approval": requires_human_approval,
        "latency_ms": latency_ms,
        "response": "\n".join(lines),
    }
