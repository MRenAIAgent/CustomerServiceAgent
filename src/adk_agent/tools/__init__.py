"""Custom tools for the Customer Service Agent.

This module exports all custom tools that can be used with the ADK agent.
Each tool follows ADK best practices with proper docstrings and type hints.
"""

from .customer_tools import (
    query_knowledge_base,
    search_faq,
    get_product_info,
    check_order_status,
    create_support_ticket,
    get_customer_history,
    escalate_to_human,
)

__all__ = [
    "query_knowledge_base",
    "search_faq",
    "get_product_info",
    "check_order_status",
    "create_support_ticket",
    "get_customer_history",
    "escalate_to_human",
]
