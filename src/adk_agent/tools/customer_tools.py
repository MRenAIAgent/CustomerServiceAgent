"""Custom tools for the Customer Service Agent.

This module contains all custom function tools following Google ADK best practices:
- Clear, descriptive docstrings with Args and Returns sections
- Proper type hints for all parameters and return values
- Dictionary return types with status keys for clear outcomes
- Single-responsibility functions for better tool selection by the LLM

Reference: https://google.github.io/adk-docs/tools-custom/function-tools/
"""

from typing import Optional
from datetime import datetime
import uuid


# In-memory storage for demo purposes
# In production, these would connect to actual databases/services
_KNOWLEDGE_BASE: dict = {}
_TICKETS: dict = {}
_ORDERS: dict = {
    "ORD-001": {
        "status": "shipped",
        "tracking": "1Z999AA10123456784",
        "estimated_delivery": "2026-01-10",
        "items": ["Widget Pro", "USB Cable"],
    },
    "ORD-002": {
        "status": "processing",
        "tracking": None,
        "estimated_delivery": "2026-01-15",
        "items": ["Smart Watch"],
    },
}
_CUSTOMER_HISTORY: dict = {}


def set_knowledge_base(knowledge_base: dict) -> None:
    """Set the knowledge base for the tools to use.

    Args:
        knowledge_base: Dictionary containing FAQs, policies, and product info.
    """
    global _KNOWLEDGE_BASE
    _KNOWLEDGE_BASE = knowledge_base


def query_knowledge_base(query: str, category: Optional[str] = None) -> dict:
    """Search the knowledge base for information relevant to a customer query.

    Use this tool when you need to find specific information about company policies,
    products, or services to answer a customer's question accurately.

    Args:
        query: The search query or keywords to look for in the knowledge base.
            Examples: "return policy", "shipping times", "product warranty".
        category: Optional category to narrow the search. Valid categories are
            'faqs', 'policies', 'products'. If not provided, searches all categories.

    Returns:
        A dictionary containing:
        - status: 'success' if results found, 'no_results' if nothing matched
        - query: The original search query
        - category: The category searched (or 'all' if none specified)
        - results: Dictionary of matching entries from the knowledge base
        - message: Human-readable summary of the search outcome
    """
    if not _KNOWLEDGE_BASE:
        return {
            "status": "error",
            "query": query,
            "message": "Knowledge base is not configured.",
        }

    results = {}
    query_lower = query.lower()

    categories_to_search = [category] if category else _KNOWLEDGE_BASE.keys()

    for cat in categories_to_search:
        if cat not in _KNOWLEDGE_BASE:
            continue
        cat_content = _KNOWLEDGE_BASE.get(cat, {})
        for key, value in cat_content.items():
            if query_lower in key.lower() or query_lower in str(value).lower():
                if cat not in results:
                    results[cat] = {}
                results[cat][key] = value

    if results:
        return {
            "status": "success",
            "query": query,
            "category": category or "all",
            "results": results,
            "message": f"Found {sum(len(v) for v in results.values())} matching entries.",
        }

    return {
        "status": "no_results",
        "query": query,
        "category": category or "all",
        "results": {},
        "message": f"No information found for '{query}'. Try different keywords.",
    }


def search_faq(question: str) -> dict:
    """Search the FAQ section for answers to common customer questions.

    Use this tool specifically for frequently asked questions about returns,
    shipping, policies, and general inquiries.

    Args:
        question: The customer's question or keywords related to their inquiry.
            Examples: "how do I return an item", "what are shipping costs".

    Returns:
        A dictionary containing:
        - status: 'found' if a relevant FAQ exists, 'not_found' otherwise
        - question: The original question asked
        - answer: The FAQ answer if found, or None
        - related_topics: List of related FAQ topics that might be helpful
        - message: Guidance for the agent on next steps
    """
    faqs = _KNOWLEDGE_BASE.get("faqs", {})
    question_lower = question.lower()

    # Direct match
    for key, value in faqs.items():
        if key.lower() in question_lower or question_lower in key.lower():
            related = [k for k in faqs.keys() if k != key][:3]
            return {
                "status": "found",
                "question": question,
                "answer": value,
                "related_topics": related,
                "message": "Found a matching FAQ entry.",
            }

    # Partial match on content
    for key, value in faqs.items():
        if any(word in question_lower for word in key.lower().split()):
            related = [k for k in faqs.keys() if k != key][:3]
            return {
                "status": "found",
                "question": question,
                "answer": value,
                "related_topics": related,
                "message": "Found a potentially relevant FAQ entry.",
            }

    return {
        "status": "not_found",
        "question": question,
        "answer": None,
        "related_topics": list(faqs.keys())[:5],
        "message": "No exact FAQ match. Consider checking related topics or escalating.",
    }


def get_product_info(product_name: str, info_type: str = "general") -> dict:
    """Retrieve detailed information about a specific product.

    Use this tool when customers ask about product features, specifications,
    availability, or pricing.

    Args:
        product_name: The name or identifier of the product to look up.
            Examples: "Widget Pro", "Smart Watch", "USB Cable".
        info_type: The type of information requested. Options are:
            - 'general': Basic product description (default)
            - 'specifications': Technical specs and features
            - 'availability': Stock status and delivery estimates
            - 'pricing': Price and any current discounts

    Returns:
        A dictionary containing:
        - status: 'success' if product found, 'not_found' otherwise
        - product_name: The product searched for
        - info_type: The type of information requested
        - data: The product information if found
        - message: Summary or next steps
    """
    products = _KNOWLEDGE_BASE.get("products", {})
    product_lower = product_name.lower()

    # Search for product
    for category, description in products.items():
        if product_lower in category.lower() or product_lower in description.lower():
            # Simulated product data based on info_type
            data = {
                "category": category,
                "description": description,
            }

            if info_type == "specifications":
                data["specifications"] = {
                    "warranty": "1 year standard warranty",
                    "support": "24/7 customer support available",
                }
            elif info_type == "availability":
                data["availability"] = {
                    "in_stock": True,
                    "estimated_shipping": "3-5 business days",
                }
            elif info_type == "pricing":
                data["pricing"] = {
                    "note": "Please check our website for current pricing",
                    "accepts": ["Credit Card", "PayPal", "Apple Pay"],
                }

            return {
                "status": "success",
                "product_name": product_name,
                "info_type": info_type,
                "data": data,
                "message": f"Found information for {product_name}.",
            }

    return {
        "status": "not_found",
        "product_name": product_name,
        "info_type": info_type,
        "data": None,
        "message": f"Product '{product_name}' not found. Please verify the product name.",
    }


def check_order_status(order_id: str) -> dict:
    """Check the current status of a customer's order.

    Use this tool when customers want to know about their order status,
    shipping updates, or delivery estimates.

    Args:
        order_id: The unique order identifier provided to the customer.
            Format is typically 'ORD-XXX' (e.g., 'ORD-001', 'ORD-002').

    Returns:
        A dictionary containing:
        - status: 'success' if order found, 'not_found' otherwise
        - order_id: The order ID searched
        - order_status: Current status (processing, shipped, delivered, etc.)
        - tracking_number: Shipping tracking number if available
        - estimated_delivery: Expected delivery date
        - items: List of items in the order
        - message: Human-readable status summary
    """
    order_id_upper = order_id.upper()

    if order_id_upper in _ORDERS:
        order = _ORDERS[order_id_upper]
        status_messages = {
            "processing": "Your order is being prepared for shipment.",
            "shipped": "Your order is on its way!",
            "delivered": "Your order has been delivered.",
            "cancelled": "This order has been cancelled.",
        }
        return {
            "status": "success",
            "order_id": order_id_upper,
            "order_status": order["status"],
            "tracking_number": order.get("tracking"),
            "estimated_delivery": order.get("estimated_delivery"),
            "items": order.get("items", []),
            "message": status_messages.get(order["status"], "Order found."),
        }

    return {
        "status": "not_found",
        "order_id": order_id,
        "order_status": None,
        "tracking_number": None,
        "estimated_delivery": None,
        "items": [],
        "message": f"Order '{order_id}' not found. Please verify the order ID.",
    }


def create_support_ticket(
    customer_email: str,
    issue_category: str,
    issue_description: str,
    priority: str = "normal"
) -> dict:
    """Create a new support ticket for issues that require follow-up.

    Use this tool when the customer's issue cannot be resolved immediately
    and needs to be tracked or escalated to a specialist.

    Args:
        customer_email: The customer's email address for follow-up communication.
            Must be a valid email format (e.g., 'customer@example.com').
        issue_category: The category of the issue. Valid options:
            - 'billing': Payment, refund, or invoice issues
            - 'technical': Product defects or technical problems
            - 'shipping': Delivery, tracking, or logistics issues
            - 'account': Account access or profile issues
            - 'other': Issues that don't fit other categories
        issue_description: A detailed description of the customer's issue.
            Include relevant details like order numbers, error messages, etc.
        priority: The urgency level of the ticket. Options:
            - 'low': Non-urgent inquiries (default response: 48 hours)
            - 'normal': Standard issues (default response: 24 hours)
            - 'high': Urgent issues affecting customer experience
            - 'critical': Severe issues requiring immediate attention

    Returns:
        A dictionary containing:
        - status: 'created' if ticket created successfully, 'error' otherwise
        - ticket_id: Unique identifier for the new ticket
        - customer_email: Confirmed customer email
        - issue_category: The assigned category
        - priority: The assigned priority level
        - expected_response_time: When the customer can expect a response
        - message: Confirmation message for the customer
    """
    # Validate email (basic check)
    if "@" not in customer_email or "." not in customer_email:
        return {
            "status": "error",
            "ticket_id": None,
            "message": "Invalid email address format. Please provide a valid email.",
        }

    valid_categories = ["billing", "technical", "shipping", "account", "other"]
    if issue_category.lower() not in valid_categories:
        return {
            "status": "error",
            "ticket_id": None,
            "message": f"Invalid category. Valid options: {', '.join(valid_categories)}",
        }

    valid_priorities = ["low", "normal", "high", "critical"]
    if priority.lower() not in valid_priorities:
        priority = "normal"

    response_times = {
        "low": "48 hours",
        "normal": "24 hours",
        "high": "4 hours",
        "critical": "1 hour",
    }

    ticket_id = f"TKT-{uuid.uuid4().hex[:8].upper()}"

    _TICKETS[ticket_id] = {
        "customer_email": customer_email,
        "category": issue_category.lower(),
        "description": issue_description,
        "priority": priority.lower(),
        "created_at": datetime.now().isoformat(),
        "status": "open",
    }

    return {
        "status": "created",
        "ticket_id": ticket_id,
        "customer_email": customer_email,
        "issue_category": issue_category.lower(),
        "priority": priority.lower(),
        "expected_response_time": response_times[priority.lower()],
        "message": f"Support ticket {ticket_id} created. We'll respond within {response_times[priority.lower()]}.",
    }


def get_customer_history(customer_id: str, history_type: str = "recent") -> dict:
    """Retrieve a customer's interaction history for context.

    Use this tool to understand the customer's previous interactions,
    purchases, or support tickets to provide more personalized service.

    Args:
        customer_id: The unique customer identifier or email address.
        history_type: The type of history to retrieve. Options:
            - 'recent': Last 5 interactions (default)
            - 'orders': Purchase history
            - 'tickets': Previous support tickets
            - 'all': Complete customer history

    Returns:
        A dictionary containing:
        - status: 'success' if history found, 'no_history' if customer is new
        - customer_id: The customer identifier
        - history_type: The type of history retrieved
        - interactions: List of historical interactions
        - summary: Brief summary of customer relationship
        - message: Guidance on using this information
    """
    # In production, this would query a customer database
    # For demo, return simulated data

    if customer_id in _CUSTOMER_HISTORY:
        history = _CUSTOMER_HISTORY[customer_id]
        return {
            "status": "success",
            "customer_id": customer_id,
            "history_type": history_type,
            "interactions": history.get("interactions", []),
            "summary": history.get("summary", "Returning customer"),
            "message": "Use this history to personalize your response.",
        }

    return {
        "status": "no_history",
        "customer_id": customer_id,
        "history_type": history_type,
        "interactions": [],
        "summary": "New customer - no previous interactions",
        "message": "This appears to be a new customer. Provide a warm welcome!",
    }


def escalate_to_human(
    reason: str,
    customer_context: str,
    urgency: str = "normal"
) -> dict:
    """Escalate the conversation to a human customer service representative.

    Use this tool when:
    - The customer explicitly requests to speak with a human
    - The issue is too complex for automated resolution
    - The customer is highly frustrated or dissatisfied
    - The issue involves sensitive matters (legal, safety, etc.)

    Args:
        reason: The reason for escalation. Be specific about why human
            intervention is needed (e.g., "Customer frustrated after multiple
            failed return attempts", "Complex billing dispute").
        customer_context: Summary of the conversation so far, including:
            - What the customer's original issue was
            - What solutions were attempted
            - Any relevant order/ticket numbers
        urgency: How quickly a human should respond. Options:
            - 'low': Can wait for next available agent
            - 'normal': Should be handled within current shift
            - 'high': Needs immediate attention
            - 'critical': Emergency situation

    Returns:
        A dictionary containing:
        - status: 'escalated' if successful
        - escalation_id: Unique identifier for tracking
        - reason: The escalation reason
        - urgency: The assigned urgency level
        - estimated_wait_time: Approximate wait time for human agent
        - message: What to tell the customer
    """
    wait_times = {
        "low": "30-60 minutes",
        "normal": "10-15 minutes",
        "high": "2-5 minutes",
        "critical": "Immediate",
    }

    valid_urgencies = ["low", "normal", "high", "critical"]
    if urgency.lower() not in valid_urgencies:
        urgency = "normal"

    escalation_id = f"ESC-{uuid.uuid4().hex[:8].upper()}"

    return {
        "status": "escalated",
        "escalation_id": escalation_id,
        "reason": reason,
        "urgency": urgency.lower(),
        "customer_context": customer_context,
        "estimated_wait_time": wait_times[urgency.lower()],
        "message": f"I've connected you with our support team. A human agent will be with you in approximately {wait_times[urgency.lower()]}.",
    }
