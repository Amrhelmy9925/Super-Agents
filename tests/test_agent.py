"""Offline tests for agent construction and composition."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR / "src"))

from support_agents.agent import build_baseline_agent  # noqa: E402
from support_agents.router import (  # noqa: E402
    build_guardrailed_triage_agent_with_guardrails,
    build_handoff_tool_pattern,
    build_triage_routed_agents,
)


class AgentConstructionTests(unittest.TestCase):
    def test_baseline_agent_registers_all_tools(self) -> None:
        agent = build_baseline_agent()
        self.assertEqual(
            {tool.name for tool in agent.tools},
            {
                "lookup_order",
                "cancel_order",
                "raise_complaint",
                "check_payment_methods",
                "FAQ_retrieval",
            },
        )

    def test_handoff_tool_pattern_exposes_specialist(self) -> None:
        agent = build_handoff_tool_pattern()
        self.assertEqual(
            {tool.name for tool in agent.tools},
            {"check_payment_methods", "knowledge_assistant"},
        )

    def test_triage_router_has_specialist_handoffs(self) -> None:
        agent = build_triage_routed_agents()
        self.assertEqual(
            [handoff.name for handoff in agent.handoffs],
            ["OrdersAgent", "ComplaintsAgent"],
        )
        self.assertIn(
            "knowledge_assistant",
            {tool.name for tool in agent.tools},
        )

    def test_guardrailed_agent_blocks_parallel_guardrail_execution(self) -> None:
        agent = build_guardrailed_triage_agent_with_guardrails()
        self.assertEqual(len(agent.input_guardrails), 1)
        self.assertFalse(agent.input_guardrails[0].run_in_parallel)


if __name__ == "__main__":
    unittest.main()
