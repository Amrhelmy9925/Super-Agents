"""Mock customer support tools for the support agents."""

from __future__ import annotations

import json
import re
from typing import Dict, Optional, TypedDict

from agents import RunContextWrapper, function_tool


class OrderLookupArgs(TypedDict):
    """Arguments required for looking up an order."""

    order_id: str


class OrderDetails(TypedDict):
    """Stored details for a mock order."""

    order_id: str
    order_status: str
    order_date: str
    order_total: float


ORDERS_DB: Dict[str, OrderDetails] = {
    "A123-456": {
        "order_id": "A123-456",
        "order_status": "WAITING_FOR_PAYMENT",
        "order_date": "2025-09-05",
        "order_total": 100.00,
    },
    "A123-457": {
        "order_id": "A123-457",
        "order_status": "IN_TRANSIT",
        "order_date": "2025-09-05",
        "order_total": 100.00,
    },
    "A123-458": {
        "order_id": "A123-458",
        "order_status": "DELIVERED",
        "order_date": "2025-09-05",
        "order_total": 100.00,
    },
}


def _require_order_id(order_id: Optional[str]) -> str:
    """Return a normalized order ID or raise ``ValueError``."""
    normalized = str(order_id).strip() if order_id is not None else ""
    if not normalized:
        raise ValueError("Missing required argument: order_id")
    if not re.fullmatch(r"A\d{3}-\d{3}", normalized):
        raise ValueError("Invalid order_id format; expected A123-456")
    return normalized


@function_tool
def lookup_order(ctx: RunContextWrapper, args: OrderLookupArgs) -> str:
    """Look up a mock order by its order ID."""
    order_id = _require_order_id(args["order_id"])
    if order_id not in ORDERS_DB:
        raise ValueError(f"Order {order_id} not found")

    order = ORDERS_DB[order_id]
    return json.dumps(
        {
            "order_id": order["order_id"],
            "order_status": order["order_status"],
            "order_date": order["order_date"],
            "order_total": order["order_total"],
        }
    )


@function_tool
def raise_complaint(ctx: RunContextWrapper) -> str:
    """Start a mock customer complaint intake."""
    return "Complaint intake started. A support specialist will follow up via your account email."


PAYMENT_METHODS = "Accepted payment methods: Visa, Mastercard, Amex, PayPal."


@function_tool
def check_payment_methods(ctx: RunContextWrapper) -> str:
    """List accepted payment methods."""
    return PAYMENT_METHODS


class CancelOrderArgs(TypedDict):
    """Arguments required for canceling an order."""

    order_id: str


@function_tool
def cancel_order(ctx: RunContextWrapper, args: CancelOrderArgs) -> str:
    """Cancel a mock order by its order ID."""
    order_id = _require_order_id(args["order_id"])
    if order_id not in ORDERS_DB:
        raise ValueError(f"Order {order_id} not found")

    order = ORDERS_DB[order_id]
    order["order_status"] = "CANCELLED"
    return (
        f"Cancellation initiated for order {order_id}. "
        f"The order status is now {order['order_status']}."
    )


FAQ_DATA = [
    {
        "question": "What are your customer service hours?",
        "answer": "Our customer service is available Monday to Friday, 9am–5pm PT.",
    },
    {
        "question": "How can I contact customer support?",
        "answer": "You can reach us at support@example.com or call +1-800-000-0000.",
    },
    {
        "question": "How do I reset my account password?",
        "answer": "To reset your password, visit the login page and click on 'Forgot Password'. Follow the instructions sent to your email.",
    },
    {
        "question": "Where can I track my order?",
        "answer": "You can track your order by logging into your account and visiting the 'Orders' section.",
    },
    {
        "question": "What payment methods do you accept?",
        "answer": "We accept Visa, Mastercard, Amex, and PayPal.",
    },
    {
        "question": "How do I cancel my order?",
        "answer": "To cancel your order, please log in to your account, go to 'Orders', select the order, and click 'Cancel'.",
    },
    {
        "question": "Can I change my shipping address after placing an order?",
        "answer": "If your order has not shipped, you can update your shipping address in the 'Orders' section of your account.",
    },
    {
        "question": "How long does delivery take?",
        "answer": "Standard delivery takes 3–5 business days after your order is processed.",
    },
    {
        "question": "Do you offer international shipping?",
        "answer": "Yes, we offer international shipping to select countries. Please see our shipping policy for details.",
    },
    {
        "question": "What is your return policy?",
        "answer": "You can return most items within 30 days of delivery for a full refund. Please visit our returns page for instructions.",
    },
]


@function_tool
def FAQ_retrieval(ctx: RunContextWrapper) -> str:
    """Return the static customer service FAQ."""
    try:
        faq_lines = []
        for index, item in enumerate(FAQ_DATA, 1):
            faq_lines.append(
                f"Q{index}: {item['question']}\nA{index}: {item['answer']}\n"
            )
        return "\n".join(faq_lines)
    except Exception as error:
        print(f"[ERROR] FAQ retrieval failed: {error}")
        return "Sorry, we are unable to retrieve the FAQ at this time. Please try again later."
