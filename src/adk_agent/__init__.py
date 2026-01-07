"""Google ADK Customer Service Agent module.

This module provides a customer service agent built with Google's Agent Development Kit (ADK).
It includes custom tools for knowledge base queries, sentiment analysis, and ticket management.
"""

from .agent import CustomerServiceAgent, create_customer_service_agent
from .config import AgentConfig, CustomerContext

__all__ = [
    "CustomerServiceAgent",
    "create_customer_service_agent",
    "AgentConfig",
    "CustomerContext",
]
