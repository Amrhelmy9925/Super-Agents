"""Offline tests for the mock customer support tools."""

from __future__ import annotations

import asyncio
import copy
import json
import sys
import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR / "src"))

from support_agents import tools  # noqa: E402


class ToolTests(unittest.TestCase):
    def setUp(self) -> None:
        self.original_orders = copy.deepcopy(tools.ORDERS_DB)

    def tearDown(self) -> None:
        tools.ORDERS_DB.clear()
        tools.ORDERS_DB.update(copy.deepcopy(self.original_orders))

    def invoke(self, tool, payload: dict | None = None) -> str:
        return asyncio.run(tool.on_invoke_tool(None, json.dumps(payload or {})))

    def test_lookup_order_returns_known_order(self) -> None:
        result = json.loads(self.invoke(tools.lookup_order, {"args": {"order_id": " A123-456 "}}))
        self.assertEqual(result["order_id"], "A123-456")
        self.assertEqual(result["order_status"], "WAITING_FOR_PAYMENT")

    def test_require_order_id_rejects_invalid_id(self) -> None:
        with self.assertRaisesRegex(ValueError, "Invalid order_id format"):
            tools._require_order_id("BAD")
        with self.assertRaisesRegex(ValueError, "Missing required argument"):
            tools._require_order_id("  ")

    def test_cancel_order_updates_status(self) -> None:
        result = self.invoke(tools.cancel_order, {"args": {"order_id": "A123-457"}})
        self.assertIn("CANCELLED", result)
        self.assertEqual(tools.ORDERS_DB["A123-457"]["order_status"], "CANCELLED")

    def test_static_tools_return_expected_content(self) -> None:
        faq = self.invoke(tools.FAQ_retrieval)
        self.assertIn("Q1:", faq)
        self.assertIn("A1:", faq)
        self.assertEqual(
            self.invoke(tools.check_payment_methods),
            tools.PAYMENT_METHODS,
        )
        self.assertIn("Complaint intake started", self.invoke(tools.raise_complaint))


if __name__ == "__main__":
    unittest.main()
