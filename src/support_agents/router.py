"""Customer support agent composition patterns."""

from __future__ import annotations

from typing import Optional

from agents import Agent, ModelSettings

from .config import get_model
from .guardrails import build_security_and_topic_guardrails
from .tools import (
    FAQ_retrieval as FAQ_retrieval_tool,
    cancel_order as cancel_order_tool,
    check_payment_methods as check_payment_methods_tool,
    lookup_order as lookup_order_tool,
    raise_complaint as raise_complaint_tool,
)
from dotenv import load_dotenv
load_dotenv()
from langfuse import Langfuse ,get_client
from openinference.instrumentation.openai_agents import OpenAIAgentsInstrumentor
OpenAIAgentsInstrumentor().instrument()

if Langfuse.auth_check(get_client()):
    print("Langfuse client is authenticated and ready!")
else:
    print("Authentication failed. Please check your credentials and host.")

def build_knowledge_assistant_tool() -> object:
    """Build the FAQ specialist and expose it as an agent tool."""
    knowledge_assistant = Agent(
        name="KnowledgeAssistant",
        instructions=(
            "You are KnowledgeAssistant, a specialist in answering frequently asked questions (FAQ) for customer support. "
            "Your responsibilities include providing accurate and helpful answers to common customer questions using the stored FAQ information. "
            "Always call FAQ_retrieval with the user's exact question as its question argument before answering. "
            "Never answer from your own knowledge; base your answer only on FAQ_retrieval output. "
            "If retrieved entries contain a relevant answer, respond with that information. "
            "If the question is not covered by the FAQ, politely inform the user and suggest contacting customer service for further assistance. "
            "Keep your responses clear, concise, and focused on the FAQ content."
        ),
        tools=[FAQ_retrieval_tool],
        model=get_model(),
    )

    return knowledge_assistant.as_tool(
        tool_name="knowledge_assistant",
        tool_description=(
            "Retrieve and answer customer questions by searching a vector-based FAQ "
            "knowledge store using Retrieval-Augmented Generation (RAG) for accurate, "
            "up-to-date responses. Send the full user question to the tool unchanged."
        ),
    )


def build_handoff_tool_pattern() -> Agent:
    """Build a central agent that exposes a specialist as a callable tool."""
    knowledge_assistant_tool = build_knowledge_assistant_tool()

    return Agent(
        name="CentralSupport",
        instructions=(
            "You are CentralSupport, the main customer support agent. "
            "For any FAQ or general-knowledge question (such as customer service hours, contact information, password resets, "
            "shipping, returns, promotions, payment security, or product information), "
            "delegate to the knowledge_assistant tool with the user's exact question. "
            "Never answer FAQ questions from your own knowledge. "
            "Only handle a request yourself when calling check_payment_methods for how to pay or which payment methods are accepted. "
            "If the user's question is about an action that is not covered by your available tools, respond with: "
            "'I'm sorry, I can't help with that yet.' "
            "Always provide clear, concise, and helpful responses."
        ),
        tools=[check_payment_methods_tool, knowledge_assistant_tool],
        model=get_model(),
        model_settings=ModelSettings(temperature=0.8),
    )


def build_triage_routed_agents(input_guardrails: Optional[list] = None) -> Agent:
    """Build the triage router with order and complaint specialists."""
    knowledge_assistant_tool = build_knowledge_assistant_tool()

    orders_agent = Agent(
        name="OrdersAgent",
        handoff_description=(
            "Specialist for any user request related to orders, including looking up an order, checking order status, "
            "managing or canceling an order. Select this agent if the user's request involves an order number, order details, "
            "order tracking, or order cancellation."
        ),
        instructions=(
            "You are an OrdersAgent, a specialist in handling all order-related customer support requests. "
            "Your responsibilities include looking up orders, checking order status, and processing order cancellations. "
            "If a user request involves an order, always verify that you have a valid order number before using the lookup_order or cancel_order tools. "
            "If the order number is missing, politely ask the user to provide a valid order number before proceeding. "
            "Do not attempt to use order tools without the required information. "
            "Keep your responses clear, concise, and helpful, focusing only on order-related topics."
        ),
        tools=[lookup_order_tool, cancel_order_tool],
        model=get_model(),
    )

    complaints_agent = Agent(
        name="ComplaintsAgent",
        handoff_description=(
            "Specialist for any user request involving complaints, issues, or problems with orders, products, or service. "
            "Select this agent if the user wants to file a complaint, report a problem, or express dissatisfaction."
        ),
        instructions=(
            "You are ComplaintsAgent, a specialist in handling customer complaints and issues. "
            "Your responsibilities include listening to customer concerns, collecting necessary details, and initiating the complaint process. "
            "If required information is missing (such as order number or complaint details), politely ask the user to provide it before proceeding. "
            "Keep your responses empathetic, clear, and concise, focusing only on complaint-related topics."
        ),
        tools=[raise_complaint_tool],
        model=get_model(),
    )

    guardrail_kwargs = {}
    if input_guardrails is not None:
        if not isinstance(input_guardrails, list):
            input_guardrails = [input_guardrails]
        guardrail_kwargs["input_guardrails"] = input_guardrails

    return Agent(
        name="CentralSupport",
        handoff_description=(
            "Central entry point for all customer support requests. This agent will attempt to answer the user's question directly using its available tools "
            "for general customer service topics. If the request cannot be answered directly (for example, if it concerns orders or complaints), "
            "the agent will hand off to a specialist agent such as OrdersAgent or ComplaintsAgent as appropriate."
        ),
        instructions=(
            "You are CentralSupport, the main point of contact for all customer support requests. "
            "Carefully read the user's question. "
            "For any FAQ or general-knowledge question (such as customer service hours, contact information, account help, shipping, returns, promotions, payment security, or product information), "
            "delegate to the knowledge_assistant tool with the user's exact question; never answer FAQ questions from your own knowledge. "
            "Only answer directly yourself when calling check_payment_methods for how to pay or which payment methods are accepted. "
            "If the request is about order lookup, order status, order management, order cancellation, or complaints, "
            "hand off to the appropriate specialist agent: OrdersAgent for order-related requests, or ComplaintsAgent for complaints and issues. "
            "Always provide clear, concise, and helpful responses, and only hand off when you cannot fully address the user's needs."
        ),
        tools=[check_payment_methods_tool, knowledge_assistant_tool],
        handoffs=[orders_agent, complaints_agent],
        **guardrail_kwargs,
        model=get_model(),
    )


def build_guardrailed_triage_agent_with_guardrails() -> Agent:
    """Build triage routing with the default security-and-topic guardrail."""
    return build_triage_routed_agents(
        input_guardrails=build_security_and_topic_guardrails()
    )
