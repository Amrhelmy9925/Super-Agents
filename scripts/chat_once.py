"""Send one customer-support question through the model endpoint."""

from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR / "src"))

from agents import Agent, Runner  # noqa: E402

from support_agents.config import get_model  # noqa: E402
from support_agents.tools import FAQ_retrieval  # noqa: E402


async def run(question: str) -> str:
    """Ask one FAQ question through the configured model."""
    agent = Agent(
        name="SupportAssistant",
        instructions="Answer the customer's question using the FAQ tool when needed.",
        tools=[FAQ_retrieval],
        model=get_model(),
    )
    result = await Runner.run(agent, question)
    return str(result.final_output)


def main() -> None:
    parser = argparse.ArgumentParser(description="Ask one support question through the model endpoint.")
    parser.add_argument(
        "question",
        nargs="?",
        default="What are your customer service hours?",
    )
    args = parser.parse_args()
    print(asyncio.run(run(args.question)))


if __name__ == "__main__":
    main()
