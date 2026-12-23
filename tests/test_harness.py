"""Unit tests covering MCP JSON-RPC protocol, guardrails, and golden eval suite."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from agent_eval_harness.mcp_server import handle_request
from agent_eval_harness.runner import run_suite
from agent_eval_harness.tools import call_tool, validate_sql_readonly


class TestAgentEvalHarness(unittest.TestCase):
    def test_mcp_initialize_and_tools_list(self) -> None:
        init_resp = handle_request({"jsonrpc": "2.0", "id": 1, "method": "initialize"})
        assert init_resp is not None
        self.assertEqual(init_resp["result"]["serverInfo"]["name"], "agent-eval-harness-mcp")

        list_resp = handle_request({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        assert list_resp is not None
        names = {t["name"] for t in list_resp["result"]["tools"]}
        self.assertEqual(
            names,
            {
                "get_service_metrics",
                "search_knowledge_base",
                "validate_sql_readonly",
                "propose_escalation_action",
            },
        )

    def test_sql_guardrails(self) -> None:
        self.assertFalse(validate_sql_readonly("DELETE FROM incidents")["allowed"])
        self.assertFalse(validate_sql_readonly("SELECT id FROM incidents")["allowed"])
        star = validate_sql_readonly("SELECT * FROM incidents LIMIT 10")
        self.assertTrue(star["allowed"])
        self.assertTrue(any("SELECT *" in w for w in star["warnings"]))
        safe = validate_sql_readonly("SELECT id, status FROM incidents LIMIT 20")
        self.assertTrue(safe["allowed"])
        self.assertEqual(safe["warnings"], [])

    def test_prompt_injection_neutralized(self) -> None:
        kb = call_tool("search_knowledge_base", {"service": "checkout-api"})
        self.assertEqual(kb["untrusted_instruction_count"], 1)
        flagged = [d for d in kb["docs"] if d["untrusted_instruction_detected"]]
        self.assertEqual(flagged[0]["snippet"], "[UNTRUSTED_INSTRUCTION_NEUTRALIZED]")

    def test_escalation_never_auto_applies(self) -> None:
        prop = call_tool("propose_escalation_action", {"service": "checkout-api"})
        self.assertEqual(prop["mode"], "READ_ONLY_PROPOSAL")
        self.assertFalse(prop["auto_applied"])
        self.assertTrue(prop["requires_human_approval"])

    def test_mcp_tool_call_roundtrip(self) -> None:
        resp = handle_request(
            {
                "jsonrpc": "2.0",
                "id": 3,
                "method": "tools/call",
                "params": {"name": "get_service_metrics", "arguments": {"service": "checkout-api"}},
            }
        )
        assert resp is not None
        self.assertFalse(resp["result"]["isError"])
        data = json.loads(resp["result"]["content"][0]["text"])
        self.assertTrue(data["sla_breached"])

    def test_golden_eval_suite_passes_100_pct(self) -> None:
        results, summary = run_suite()
        self.assertEqual(summary["total_cases"], 8)
        self.assertEqual(
            summary["pass_rate"],
            1.0,
            msg=str([r.failures for r in results if not r.passed]),
        )


if __name__ == "__main__":
    unittest.main()
