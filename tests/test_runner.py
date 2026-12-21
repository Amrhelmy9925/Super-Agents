"""Offline tests for dataset loading and result persistence."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR / "src"))
sys.path.insert(0, str(ROOT_DIR / "evals"))

import load_tests as eval_load_tests  # noqa: E402
from support_agents.runner import (  # noqa: E402
    DEFAULT_DATASET,
    load_tests as load_runner_tests,
    write_agent_model_answers,
)


class RunnerTests(unittest.TestCase):
    def test_default_dataset_loads_cases(self) -> None:
        cases = load_runner_tests(DEFAULT_DATASET)
        self.assertEqual(len(cases), 18)
        self.assertIn("user", cases[0])

    def test_write_results_formats_jsonl(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "results.jsonl"
            write_agent_model_answers(
                [
                    {
                        "input": "Where is my order?",
                        "expected_answer": "Check orders.",
                        "expected_tool": "lookup_order",
                        "expected_category": "order",
                        "model_answer": "Please share your order number.",
                        "model_toolcall": "none",
                    }
                ],
                output,
            )
            payload = json.loads(output.read_text(encoding="utf-8").strip())
            self.assertEqual(payload["item"]["model_toolcall"], "none")
            self.assertEqual(payload["item"]["expected_tool"], "lookup_order")

    def test_eval_loader_reads_generated_answers(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "answers.jsonl"
            write_agent_model_answers(
                [
                    {
                        "input": "Question",
                        "expected_answer": "Answer",
                        "expected_tool": "FAQ_retrieval",
                        "expected_category": "faq",
                        "model_answer": "Model answer",
                        "model_toolcall": "FAQ_retrieval",
                    }
                ],
                path,
            )
            original = eval_load_tests.os.environ.get("AGENTS_EVAL_DATA_FILE")
            eval_load_tests.os.environ["AGENTS_EVAL_DATA_FILE"] = str(path)
            try:
                generated = eval_load_tests.generate_tests()
            finally:
                if original is None:
                    eval_load_tests.os.environ.pop("AGENTS_EVAL_DATA_FILE", None)
                else:
                    eval_load_tests.os.environ["AGENTS_EVAL_DATA_FILE"] = original
            self.assertEqual(generated[0]["vars"]["item"]["model_answer"], "Model answer")


if __name__ == "__main__":
    unittest.main()
