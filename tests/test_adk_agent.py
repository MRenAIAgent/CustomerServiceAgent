"""Tests for the Google ADK Customer Service Agent.

This module contains unit tests for the custom tools and agent configuration.
"""

import pytest
from src.adk_agent.config import AgentConfig, CustomerContext
from src.adk_agent.tools.customer_tools import (
    query_knowledge_base,
    search_faq,
    get_product_info,
    check_order_status,
    create_support_ticket,
    get_customer_history,
    escalate_to_human,
    set_knowledge_base,
)


# Test fixtures
@pytest.fixture
def sample_knowledge_base():
    """Sample knowledge base for testing."""
    return {
        "faqs": {
            "return": "30 day return policy",
            "shipping": "Free shipping over $50",
        },
        "policies": {
            "privacy": "We protect your data",
        },
        "products": {
            "electronics": "Wide range of electronics",
            "clothing": "Sizes XS to XXL",
        },
    }


@pytest.fixture(autouse=True)
def setup_knowledge_base(sample_knowledge_base):
    """Set up knowledge base before each test."""
    set_knowledge_base(sample_knowledge_base)


class TestAgentConfig:
    """Tests for AgentConfig class."""

    def test_default_config(self):
        """Test default configuration creation."""
        config = AgentConfig.default_config()
        assert config.model_name == "gemini-2.0-flash"
        assert config.temperature == 0.7
        assert config.verbose is False

    def test_production_config(self):
        """Test production configuration creation."""
        config = AgentConfig.production_config()
        assert config.temperature == 0.3
        assert config.verbose is False

    def test_custom_config(self):
        """Test custom configuration."""
        config = AgentConfig(
            model_name="gemini-1.5-pro",
            temperature=0.5,
            verbose=True,
        )
        assert config.model_name == "gemini-1.5-pro"
        assert config.temperature == 0.5
        assert config.verbose is True

    def test_temperature_validation(self):
        """Test temperature must be between 0 and 1."""
        with pytest.raises(ValueError):
            AgentConfig(temperature=1.5)
        with pytest.raises(ValueError):
            AgentConfig(temperature=-0.1)


class TestCustomerContext:
    """Tests for CustomerContext class."""

    def test_default_context(self):
        """Test default context creation."""
        context = CustomerContext()
        assert context.use_case == "support"
        assert context.customer_history == []

    def test_get_tone(self):
        """Test getting tone for different use cases."""
        context = CustomerContext(use_case="support")
        assert "professional" in context.get_tone()

        context = CustomerContext(use_case="sales")
        assert "enthusiastic" in context.get_tone()

    def test_add_to_history(self):
        """Test adding messages to history."""
        context = CustomerContext()
        context.add_to_history("user", "Hello")
        context.add_to_history("assistant", "Hi there!")

        assert len(context.customer_history) == 2
        assert context.customer_history[0]["role"] == "user"
        assert context.customer_history[0]["content"] == "Hello"


class TestQueryKnowledgeBase:
    """Tests for query_knowledge_base tool."""

    def test_successful_query(self):
        """Test successful knowledge base query."""
        result = query_knowledge_base("return")
        assert result["status"] == "success"
        assert "faqs" in result["results"]

    def test_no_results_query(self):
        """Test query with no results."""
        result = query_knowledge_base("nonexistent_topic")
        assert result["status"] == "no_results"
        assert result["results"] == {}

    def test_category_filter(self):
        """Test query with category filter."""
        result = query_knowledge_base("return", category="faqs")
        assert result["status"] == "success"
        assert result["category"] == "faqs"

    def test_empty_knowledge_base(self):
        """Test query with empty knowledge base."""
        set_knowledge_base({})
        result = query_knowledge_base("return")
        assert result["status"] == "error"
        set_knowledge_base({
            "faqs": {"return": "30 day return policy"},
        })


class TestSearchFaq:
    """Tests for search_faq tool."""

    def test_found_faq(self):
        """Test finding a FAQ entry."""
        result = search_faq("return policy")
        assert result["status"] == "found"
        assert result["answer"] is not None

    def test_not_found_faq(self):
        """Test FAQ not found."""
        result = search_faq("cryptocurrency payments")
        assert result["status"] == "not_found"
        assert result["answer"] is None


class TestGetProductInfo:
    """Tests for get_product_info tool."""

    def test_found_product(self):
        """Test finding product information."""
        result = get_product_info("electronics")
        assert result["status"] == "success"
        assert "data" in result

    def test_product_specifications(self):
        """Test getting product specifications."""
        result = get_product_info("electronics", info_type="specifications")
        assert result["status"] == "success"
        assert "specifications" in result["data"]

    def test_product_not_found(self):
        """Test product not found."""
        result = get_product_info("flying_cars")
        assert result["status"] == "not_found"


class TestCheckOrderStatus:
    """Tests for check_order_status tool."""

    def test_found_order(self):
        """Test finding an existing order."""
        result = check_order_status("ORD-001")
        assert result["status"] == "success"
        assert result["order_status"] == "shipped"
        assert result["tracking_number"] is not None

    def test_order_not_found(self):
        """Test order not found."""
        result = check_order_status("ORD-999")
        assert result["status"] == "not_found"
        assert result["order_status"] is None

    def test_case_insensitive(self):
        """Test order ID is case insensitive."""
        result = check_order_status("ord-001")
        assert result["status"] == "success"


class TestCreateSupportTicket:
    """Tests for create_support_ticket tool."""

    def test_create_ticket_success(self):
        """Test successful ticket creation."""
        result = create_support_ticket(
            customer_email="test@example.com",
            issue_category="billing",
            issue_description="Billing issue description",
        )
        assert result["status"] == "created"
        assert result["ticket_id"].startswith("TKT-")
        assert result["priority"] == "normal"

    def test_invalid_email(self):
        """Test ticket creation with invalid email."""
        result = create_support_ticket(
            customer_email="invalid-email",
            issue_category="billing",
            issue_description="Test",
        )
        assert result["status"] == "error"

    def test_invalid_category(self):
        """Test ticket creation with invalid category."""
        result = create_support_ticket(
            customer_email="test@example.com",
            issue_category="invalid_category",
            issue_description="Test",
        )
        assert result["status"] == "error"

    def test_priority_levels(self):
        """Test different priority levels."""
        for priority in ["low", "normal", "high", "critical"]:
            result = create_support_ticket(
                customer_email="test@example.com",
                issue_category="technical",
                issue_description="Test",
                priority=priority,
            )
            assert result["status"] == "created"
            assert result["priority"] == priority


class TestGetCustomerHistory:
    """Tests for get_customer_history tool."""

    def test_no_history(self):
        """Test getting history for new customer."""
        result = get_customer_history("new_customer_123")
        assert result["status"] == "no_history"
        assert result["interactions"] == []


class TestEscalateToHuman:
    """Tests for escalate_to_human tool."""

    def test_successful_escalation(self):
        """Test successful escalation."""
        result = escalate_to_human(
            reason="Customer requested human agent",
            customer_context="Customer asking about complex billing issue",
        )
        assert result["status"] == "escalated"
        assert result["escalation_id"].startswith("ESC-")
        assert result["urgency"] == "normal"

    def test_urgency_levels(self):
        """Test different urgency levels."""
        for urgency in ["low", "normal", "high", "critical"]:
            result = escalate_to_human(
                reason="Test",
                customer_context="Test context",
                urgency=urgency,
            )
            assert result["urgency"] == urgency

    def test_invalid_urgency_defaults_to_normal(self):
        """Test invalid urgency defaults to normal."""
        result = escalate_to_human(
            reason="Test",
            customer_context="Test",
            urgency="invalid",
        )
        assert result["urgency"] == "normal"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
