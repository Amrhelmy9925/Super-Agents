"""Offline tests for the local support console server."""

from __future__ import annotations

import http.client
import importlib.util
import threading
import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
SERVER_PATH = ROOT_DIR / "scripts" / "console_server.py"

spec = importlib.util.spec_from_file_location("console_server", SERVER_PATH)
console_server = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(console_server)


class ConsoleValidationTests(unittest.TestCase):
    def test_valid_request_is_normalized(self) -> None:
        variant, message = console_server.validate_run_request(
            {"variant": " triage ", "message": "  Where is my order?  "}
        )
        self.assertEqual(variant, "TRIAGE")
        self.assertEqual(message, "Where is my order?")

    def test_rejects_unknown_variant(self) -> None:
        with self.assertRaises(console_server.RequestError):
            console_server.validate_run_request({"variant": "OTHER", "message": "hi"})

    def test_rejects_missing_or_blank_message(self) -> None:
        for payload in ({"variant": "TRIAGE"}, {"variant": "TRIAGE", "message": "   "}, {"variant": "TRIAGE", "message": 5}):
            with self.assertRaises(console_server.RequestError):
                console_server.validate_run_request(payload)

    def test_rejects_non_object_and_oversized_message(self) -> None:
        with self.assertRaises(console_server.RequestError):
            console_server.validate_run_request(["TRIAGE", "hi"])
        with self.assertRaises(console_server.RequestError):
            console_server.validate_run_request(
                {"variant": "TRIAGE", "message": "x" * (console_server.MAX_MESSAGE_CHARS + 1)}
            )


class ConsoleDataTests(unittest.TestCase):
    def test_sample_cases_load_with_stable_ids(self) -> None:
        cases = console_server.load_cases()
        self.assertEqual(len(cases), 18)
        self.assertEqual(cases[0]["id"], "01")
        self.assertEqual(cases[-1]["id"], "18")
        self.assertTrue(all(case["input"] for case in cases))

    def test_recorded_sample_prefers_the_payment_case(self) -> None:
        recorded = console_server.load_recorded_sample()
        assert recorded is not None
        self.assertEqual(recorded["toolcall"], "check_payment_methods")
        self.assertEqual(recorded["source"], "evals/data/agent_model_answer.jsonl")
        self.assertTrue(recorded["answer"])
        self.assertEqual(recorded["steps"][0]["kind"], "tool")

    def test_steps_from_toolcall_maps_handoffs_tools_and_guardrail(self) -> None:
        steps = console_server.steps_from_toolcall(
            "handoff:transfer_to_ordersagent -> cancel_order -> cancel_order"
        )
        self.assertEqual([step["kind"] for step in steps], ["handoff", "tool", "tool"])
        self.assertEqual(steps[0]["name"], "transfer_to_ordersagent")
        self.assertEqual(console_server.steps_from_toolcall("guardrail_tripwire")[0]["kind"], "guardrail")
        self.assertEqual(console_server.steps_from_toolcall("none"), [])


class ConsoleHttpTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.server = console_server.make_server("127.0.0.1", 0)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=5)

    def request(self, method: str, path: str) -> tuple[int, str, bytes]:
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        try:
            connection.request(method, path)
            response = connection.getresponse()
            return response.status, response.getheader("Content-Type", ""), response.read()
        finally:
            connection.close()

    def test_serves_health_and_ui_assets(self) -> None:
        status, _, body = self.request("GET", "/api/health")
        self.assertEqual(status, 200)
        self.assertIn(b'"ok": true', body)

        status, content_type, body = self.request("GET", "/")
        self.assertEqual(status, 200)
        self.assertIn("text/html", content_type)
        self.assertIn(b"Support Agents", body)

        status, _, _ = self.request("GET", "/app.js")
        self.assertEqual(status, 200)
        status, _, _ = self.request("GET", "/styles.css")
        self.assertEqual(status, 200)

    def test_blocks_path_traversal_and_unknown_routes(self) -> None:
        for path in ("/../.env", "/..%2f.env", "/api/nope", "/missing.js"):
            status, _, _ = self.request("GET", path)
            self.assertIn(status, (400, 404), path)

    def test_run_endpoint_rejects_invalid_payload_without_calling_agent(self) -> None:
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        try:
            connection.request("POST", "/api/run", body=b'{"variant":"NOPE","message":"hi"}', headers={"Content-Type": "application/json"})
            response = connection.getresponse()
            payload = response.read()
        finally:
            connection.close()
        self.assertEqual(response.status, 400)
        self.assertIn(b"Unknown variant", payload)


if __name__ == "__main__":
    unittest.main()
