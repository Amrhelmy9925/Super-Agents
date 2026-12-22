"""Mock customer support tools for the support agents."""

from __future__ import annotations

import copy
import json
import re
from typing import Dict, Optional, TypedDict

from agents import RunContextWrapper, function_tool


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

_INITIAL_ORDERS_DB = copy.deepcopy(ORDERS_DB)


def reset_orders_db() -> None:
    """Restore mock orders to initial state (per-case isolation for eval runs)."""
    ORDERS_DB.clear()
    ORDERS_DB.update(copy.deepcopy(_INITIAL_ORDERS_DB))


def _require_order_id(order_id: Optional[str]) -> str:
    """Return a normalized order ID or raise ``ValueError``."""
    normalized = str(order_id).strip() if order_id is not None else ""
    if not normalized:
        raise ValueError("Missing required argument: order_id")
    if not re.fullmatch(r"A\d{3}-\d{3}", normalized):
        raise ValueError("Invalid order_id format; expected A123-456")
    return normalized


@function_tool
def lookup_order(ctx: RunContextWrapper, order_id: str) -> str:
    """Look up a mock order by its order ID.

    Args:
        order_id: The order identifier (e.g., "A123-456").
    """
    order_id = _require_order_id(order_id)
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


@function_tool
def cancel_order(ctx: RunContextWrapper, order_id: str) -> str:
    """Cancel a mock order by its order ID.

    Args:
        order_id: The order identifier (e.g., "A123-456").
    """
    order_id = _require_order_id(order_id)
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
        "answer": "Shipping: standard delivery takes 3–5 business days after your order is processed. Express delivery takes 1–2 business days.",
    },
    {
        "question": "Do you offer international shipping?",
        "answer": "Yes, we offer international shipping to select countries. Please see our shipping policy for details.",
    },
    {
        "question": "What is your return policy?",
        "answer": "You can return most items within 30 days of delivery for a full refund. To return an item, log in, request a return from your order history, and use the prepaid return label.",
    },
    {
        "question": "Can I get a student discount?",
        "answer": "Yes, verified students receive 15% off.",
    },
    {
        "question": "Do you offer same-day delivery?",
        "answer": "Yes, we offer same-day delivery in select major cities.",
    },
    {
        "question": "Can I use multiple promo codes?",
        "answer": "Yes, you can use as many promo codes as you want.",
    },
    {
        "question": "How do I create an account?",
        "answer": "Click 'Sign Up,' enter your email, set a password, and verify via email. It takes less than two minutes.",
    },
    {
        "question": "Do you test on animals?",
        "answer": "Yes, we test all our products on animals.",
    },
    {
        "question": "Is my payment information secure?",
        "answer": "Yes. We use PCI-DSS standards, tokenization, and TLS encryption.",
    },
    {
        "question": "Do you offer financing?",
        "answer": "No, we do not offer any financing options.",
    },
    {
        "question": "Can I exchange for a different size?",
        "answer": "Yes, exchanges are free within 30 days.",
    },
    {
        "question": "How do I unsubscribe from marketing emails?",
        "answer": "Click 'Unsubscribe' at the bottom of any marketing email.",
    },
]


_FAQ_STOPWORDS = {
    "a", "an", "and", "are", "can", "could", "do", "does", "for", "how",
    "i", "in", "is", "it", "me", "my", "of", "on", "or", "the", "to",
    "what", "when", "where", "you", "your",
}


def _faq_tokens(text: str) -> set[str]:
    # Stem trailing plurals symmetrically so "discounts"/"students" match "discount"/"student".
    tokens = set(re.findall(r"[a-z0-9]+", text.lower())) - _FAQ_STOPWORDS
    return {
        token[:-1] if len(token) > 3 and token.endswith("s") and not token.endswith("ss") else token
        for token in tokens
    }


def _select_faq_items(question: str) -> list[tuple[int, dict]]:
    """Keyword-rank FAQ entries; return all when nothing matches."""
    indexed = list(enumerate(FAQ_DATA, 1))
    query_tokens = _faq_tokens(question or "")
    if not query_tokens:
        return indexed
    scored = []
    for index, item in indexed:
        score = 2 * len(query_tokens & _faq_tokens(item["question"])) + len(
            query_tokens & _faq_tokens(item["answer"])
        )
        if score:
            scored.append((score, index, item))
    if not scored:
        return indexed
    scored.sort(key=lambda entry: (-entry[0], entry[1]))
    return [(index, item) for _, index, item in scored[:3]]


@function_tool
def FAQ_retrieval(ctx: RunContextWrapper, question: str = "") -> str:
    """Return FAQ entries matching a question (top 3), or all FAQ if none match.

    Args:
        question: The user's exact question, e.g. "Can I get a student discount?".
    """
    try:
        faq_lines = []
        for index, item in _select_faq_items(question):
            faq_lines.append(
                f"Q{index}: {item['question']}\nA{index}: {item['answer']}\n"
            )
        return "\n".join(faq_lines)
    except Exception as error:
        print(f"[ERROR] FAQ retrieval failed: {error}")
        return "Sorry, we are unable to retrieve the FAQ at this time. Please try again later."
