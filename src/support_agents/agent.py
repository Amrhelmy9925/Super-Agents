"""Baseline customer support agent and single-turn runner."""

from __future__ import annotations

import asyncio

from agents import Agent, Runner

from .config import get_model
from .tools import (
    FAQ_retrieval,
    cancel_order,
    check_payment_methods,
    lookup_order,
    raise_complaint,
)

NAME = "Baseline Support Agent"

BASELINE_SYSTEM_PROMPT = """\
You are a customer-support assistant for order-related requests.

You have access to the following tools:
- lookup_order: Look up details for a specific order by its order number.
- raise_complaint: Start a complaint intake process for the customer.
- check_payment_methods: List the accepted payment methods.
- cancel_order: Cancel an order by its order number.
- FAQ_retrieval: Look up an FAQ question and answer pair.

Guidelines:
- Always ask for any missing required information (such as Order Number) before calling a tool.
- Call exactly one tool at a time.
- Keep your answers concise and user-friendly.
- Never list the tools you have access to in your response.
"""


def build_baseline_agent() -> Agent:
    """Construct the baseline support agent with the full mock tool set."""
    return Agent(
        name=NAME,
        instructions=BASELINE_SYSTEM_PROMPT,
        tools=[
            lookup_order,
            raise_complaint,
            check_payment_methods,
            cancel_order,
            FAQ_retrieval,
        ],
        model=get_model(),
    )


async def run_once(agent: Agent, user_input: str) -> str:
    """Run a single-turn agent interaction and return the final output."""
    result = await Runner.run(agent, user_input)
    return str(result.final_output)


if __name__ == "__main__":
    async def _main() -> None:
        questions = [
            "What are your customer service hours?",
            "I need to raise a complaint, as I am not happy with my order.",
            "I need to understand my order status, the order number is 123-456.",
            "I need to understand my order status, the order number is A123-456.",
            "I need to cancel my order, the order number is A123-456.",
            "What is the status of my order, the order number is A123-456.",
            "I need to know how to pay for my order.",
        ]

        agent = build_baseline_agent()
        for question in questions:
            print("-" * 40)
            print(f"User > {question}")
            try:
                output = await run_once(agent, question)
                print("Agent >", output)
            except Exception as error:
                print(f"Error > {error}")

    asyncio.run(_main())
