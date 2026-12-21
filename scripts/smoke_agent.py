"""Smoke test the baseline agent through the configured model endpoint."""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR / "src"))

from support_agents.agent import build_baseline_agent, run_once  # noqa: E402


def check(label: str, condition: bool) -> bool:
    print(("PASS " if condition else "FAIL ") + label)
    return condition


async def main() -> None:
    agent = build_baseline_agent()
    expected_tools = {
        "lookup_order",
        "cancel_order",
        "raise_complaint",
        "check_payment_methods",
        "FAQ_retrieval",
    }
    found_tools = {getattr(tool, "name", str(tool)) for tool in agent.tools}
    results = [check("Tools registered", found_tools == expected_tools)]

    answer_one = await run_once(agent, "What payment methods do you accept?")
    print("Q1 >", (answer_one or "").strip().replace("\n", " ")[:160])
    results.append(check("Run returns output (Q1)", bool(answer_one and answer_one.strip())))

    answer_two = await run_once(
        agent,
        "I need my order status, my order number is A123-456.",
    )
    print("Q2 >", (answer_two or "").strip().replace("\n", " ")[:160])
    results.append(check("Run returns output (Q2)", bool(answer_two and answer_two.strip())))

    if not all(results):
        raise SystemExit(1)


if __name__ == "__main__":
    asyncio.run(main())
