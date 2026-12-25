"""CLI runner for support agent evaluation datasets."""

from __future__ import annotations

import argparse
import asyncio
import json
import uuid
from pathlib import Path
from typing import Any, Dict, List

from agents import Runner
from agents.exceptions import InputGuardrailTripwireTriggered
from agents.items import (
    HandoffCallItem,
    HandoffOutputItem,
    ItemHelpers,
    MessageOutputItem,
    ToolCallItem,
    ToolCallOutputItem,
)
from agents.run import RunConfig

from . import router
from .config import ROOT_DIR
from .tools import reset_orders_db

DEFAULT_DATASET = ROOT_DIR / "evals" / "data" / "sample_02.jsonl"
DEFAULT_OUTPUT = ROOT_DIR / "evals" / "data" / "agent_model_answer.jsonl"


def _extract_model_toolcall(record: Dict[str, Any]) -> str:
    """Return the observed tool/handoff sequence for a record."""
    if record.get("model_toolcall"):
        return str(record["model_toolcall"])

    trace = record.get("trace") or record.get("steps") or []
    if isinstance(trace, str):
        try:
            trace = json.loads(trace)
        except json.JSONDecodeError:
            trace = []

    toolcall_sequence: List[str] = []
    if isinstance(trace, list):
        for step in trace:
            if not isinstance(step, dict):
                continue
            tool_name = step.get("tool_name") or step.get("tool")
            if tool_name:
                toolcall_sequence.append(str(tool_name))
            handoff_name = step.get("handoff_to") or step.get("handoff")
            if handoff_name:
                toolcall_sequence.append(f"handoff:{handoff_name}")

    return " -> ".join(toolcall_sequence) if toolcall_sequence else "none"


def write_agent_model_answers(records: List[Dict[str, Any]], output_path: str | Path) -> None:
    """Write evaluation results as Promptfoo-compatible JSONL."""
    destination = Path(output_path).expanduser()
    if not destination.is_absolute():
        destination = (Path.cwd() / destination).resolve()
    destination.parent.mkdir(parents=True, exist_ok=True)

    try:
        with destination.open("w", encoding="utf-8") as output:
            for record in records:
                item = {
                    "input": record.get("input", ""),
                    "expected_answer": record.get("expected_answer"),
                    "expected_tool": record.get("expected_tool"),
                    "expected_category": record.get("expected_category"),
                    "model_answer": record.get("model_answer", ""),
                    "model_toolcall": _extract_model_toolcall(record),
                }
                output.write(json.dumps({"item": item}, ensure_ascii=False) + "\n")
    except OSError as error:
        print(f"Error while writing agent results to {destination}: {error}")


def load_tests(path: str | Path) -> List[Dict[str, Any]]:
    """Read evaluation cases from a JSONL file."""
    cases: List[Dict[str, Any]] = []
    source = Path(path)
    with source.open("r", encoding="utf-8") as dataset:
        for line in dataset:
            stripped = line.strip()
            if not stripped:
                continue
            try:
                data = json.loads(stripped)
            except json.JSONDecodeError as error:
                print(f"Warning: Skipping malformed line in {source}: {error}")
                continue

            item = data.get("item", {})
            if not isinstance(item, dict):
                continue
            cases.append(
                {
                    "user": item.get("input", ""),
                    "expected_tool": item.get("expected_tool"),
                    "expected_answer": item.get("expected_answer"),
                    "expected_category": item.get("expected_category"),
                }
            )
    return cases


def build_agent_for_variant(variant: str, routers_module=router):
    """Build the selected agent composition variant."""
    normalized = variant.upper()
    if normalized == "TRIAGE":
        return routers_module.build_triage_routed_agents()
    if normalized == "AGENT_AS_TOOL":
        return routers_module.build_handoff_tool_pattern()
    if normalized == "GUARDRAIL":
        return routers_module.build_guardrailed_triage_agent_with_guardrails()
    raise ValueError("Unknown variant; use TRIAGE, GUARDRAIL, or AGENT_AS_TOOL")


async def run_suite(
    variant: str,
    tests_path: str | Path,
    routers_module=router,
    output_path: str | Path = DEFAULT_OUTPUT,
) -> None:
    """Run one agent variant against a dataset and persist results."""
    agent = build_agent_for_variant(variant, routers_module)
    cases = load_tests(tests_path)
    run_config = RunConfig(
        workflow_name=f"Support Agents {variant}",
        group_id=str(uuid.uuid4()),
    )
    records: List[Dict[str, Any]] = []

    for index, case in enumerate(cases, start=1):
        reset_orders_db()
        user_message = case["user"]
        print("\n" + "-" * 40)
        print(f"Example {index}")
        print(f"User > {user_message}")

        model_answer_text = ""
        toolcall_parts: List[str] = []

        try:
            result = await Runner.run(agent, user_message, max_turns=10, run_config=run_config)
            for item in getattr(result, "new_items", []):
                agent_name = (
                    getattr(item.agent, "name", "Agent")
                    if hasattr(item, "agent")
                    else "Agent"
                )
                if isinstance(item, MessageOutputItem):
                    text = ItemHelpers.text_message_output(item) or ""
                    print(f"[OUTPUT] {agent_name} > {text}")
                    if text:
                        model_answer_text = text
                elif isinstance(item, ToolCallItem):
                    name = getattr(getattr(item, "raw_item", None), "name", "tool")
                    arguments = getattr(getattr(item, "raw_item", None), "arguments", None)
                    print(f"[TOOLCALL] {agent_name} > {name} args={arguments}")
                    if name:
                        toolcall_parts.append(str(name))
                elif isinstance(item, ToolCallOutputItem):
                    print(f"[TOOL RESULT] > {item.output}")
                elif isinstance(item, HandoffCallItem):
                    target = getattr(getattr(item, "raw_item", None), "name", "handoff")
                    print(f"[HANDOFF REQUEST] {agent_name} is requesting a handoff to {target}")
                    if target:
                        toolcall_parts.append(f"handoff:{target}")
                elif isinstance(item, HandoffOutputItem):
                    source = item.source_agent.name if getattr(item, "source_agent", None) else "Unknown"
                    target = item.target_agent.name if getattr(item, "target_agent", None) else "Unknown"
                    print(f"[HANDOFF COMPLETE] {source} -> {target}")
        except InputGuardrailTripwireTriggered:
            print("[GUARDRAIL] Tripwire triggered")
            model_answer_text = "[GUARDRAIL] Tripwire triggered"
            toolcall_parts.append("guardrail_tripwire")
        except Exception as error:
            print(f"Error > {error}")
            model_answer_text = f"[ERROR] {error}"
            toolcall_parts.append("error")

        records.append(
            {
                "input": user_message,
                "expected_tool": case.get("expected_tool"),
                "expected_answer": case.get("expected_answer"),
                "expected_category": case.get("expected_category"),
                "model_answer": model_answer_text,
                "model_toolcall": " -> ".join(toolcall_parts) if toolcall_parts else "none",
            }
        )

    write_agent_model_answers(records, output_path)
    print(f"Results written to: {Path(output_path).resolve()}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Run customer support agent evaluation cases.")
    parser.add_argument(
        "--variant",
        required=True,
        choices=["TRIAGE", "GUARDRAIL", "AGENT_AS_TOOL"],
    )
    parser.add_argument("--dataset", default=str(DEFAULT_DATASET))
    parser.add_argument("--output", default=str(DEFAULT_OUTPUT))
    args = parser.parse_args()

    try:
        asyncio.run(
            run_suite(
                args.variant,
                tests_path=args.dataset,
                output_path=args.output,
            )
        )
    finally:
        from langfuse import get_client

        get_client().flush()


if __name__ == "__main__":
    main()
