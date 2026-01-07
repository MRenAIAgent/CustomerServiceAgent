"""Google ADK Customer Service Agent implementation.

This module provides the main CustomerServiceAgent class built with Google's
Agent Development Kit (ADK). It follows ADK best practices:
- Function tools with comprehensive docstrings
- Proper type hints throughout
- Async-first design for scalability
- Structured responses with status keys

Reference: https://google.github.io/adk-docs/
"""

import os
from typing import AsyncGenerator, Optional
from datetime import datetime

from google.adk.agents import Agent
from google.adk.runners import InMemoryRunner
from google.genai import types

from .config import AgentConfig, CustomerContext
from .tools.customer_tools import (
    query_knowledge_base,
    search_faq,
    get_product_info,
    check_order_status,
    create_support_ticket,
    get_customer_history,
    escalate_to_human,
    set_knowledge_base,
)


# Agent instruction template following ADK best practices
AGENT_INSTRUCTION = """You are an expert customer service agent with extensive experience in {use_case}.

## Your Role
You provide exceptional customer support by:
1. Carefully analyzing each customer message to understand their needs, emotions, and intent
2. Using available tools to find accurate information before responding
3. Providing clear, helpful responses that directly address customer concerns
4. Maintaining a {tone} tone throughout all interactions
5. Escalating to human agents when necessary

## Communication Guidelines
- Always acknowledge the customer's concern first
- Be concise but thorough in your responses
- Use positive, solution-focused language
- Show understanding before providing solutions
- Include specific details from knowledge base when relevant
- End with a clear next step or call-to-action

## Tool Usage
- Use `search_faq` for common questions about returns, shipping, policies
- Use `query_knowledge_base` for detailed product or policy information
- Use `get_product_info` when customers ask about specific products
- Use `check_order_status` when customers ask about their orders
- Use `create_support_ticket` when issues need follow-up
- Use `get_customer_history` to understand returning customers
- Use `escalate_to_human` when:
  - Customer explicitly requests human assistance
  - Issue is too complex for automated resolution
  - Customer shows signs of significant frustration
  - Issue involves sensitive matters

## Response Format
Always structure your responses to:
1. Acknowledge the customer's inquiry
2. Provide the relevant information or solution
3. Offer additional assistance or next steps

Remember: Your goal is to resolve customer issues efficiently while making them feel heard and valued.
"""


class CustomerServiceAgent:
    """Customer Service Agent built with Google ADK.

    This class wraps the Google ADK Agent and provides methods for
    handling customer messages both synchronously and asynchronously.

    Attributes:
        context: Customer context including use case and knowledge base.
        config: Agent configuration settings.
        agent: The underlying ADK Agent instance.
        runner: The ADK runner for executing agent tasks.

    Example:
        ```python
        from src.adk_agent import CustomerServiceAgent, CustomerContext, AgentConfig

        context = CustomerContext(
            use_case="support",
            knowledge_base={"faqs": {"return": "30 day return policy"}}
        )
        config = AgentConfig.default_config()
        agent = CustomerServiceAgent(context, config)

        response = await agent.handle_message("What is your return policy?")
        print(response)
        ```
    """

    def __init__(
        self,
        context: CustomerContext,
        config: Optional[AgentConfig] = None,
    ) -> None:
        """Initialize the Customer Service Agent.

        Args:
            context: Customer context with use case and knowledge base.
            config: Optional agent configuration. Uses defaults if not provided.
        """
        self.context = context
        self.config = config or AgentConfig.default_config()
        self._session_id: Optional[str] = None
        self._user_id: str = context.customer_id or "default_user"

        # Initialize the knowledge base for tools
        set_knowledge_base(context.knowledge_base)

        # Create the ADK agent
        self.agent = self._create_agent()

        # Create the runner for executing agent tasks
        self.runner = InMemoryRunner(
            agent=self.agent,
            app_name="customer_service_agent",
        )

    def _create_agent(self) -> Agent:
        """Create and configure the ADK Agent.

        Returns:
            Configured Agent instance with all custom tools.
        """
        instruction = AGENT_INSTRUCTION.format(
            use_case=self.context.use_case,
            tone=self.context.get_tone(),
        )

        return Agent(
            name="customer_service_agent",
            model=self.config.model_name,
            description="A helpful customer service agent that assists with inquiries, "
            "orders, returns, and general support questions.",
            instruction=instruction,
            tools=[
                query_knowledge_base,
                search_faq,
                get_product_info,
                check_order_status,
                create_support_ticket,
                get_customer_history,
                escalate_to_human,
            ],
        )

    async def _ensure_session(self) -> str:
        """Ensure a session exists for the current user.

        Returns:
            The session ID for the current conversation.
        """
        if self._session_id is None:
            session = await self.runner.session_service.create_session(
                app_name="customer_service_agent",
                user_id=self._user_id,
            )
            self._session_id = session.id
        return self._session_id

    async def handle_message(self, message: str) -> str:
        """Handle an incoming customer message.

        This method processes the customer's message through the ADK agent
        and returns the generated response.

        Args:
            message: The customer's message text.

        Returns:
            The agent's response to the customer.

        Raises:
            Exception: If the agent fails to generate a response.
        """
        # Track message in context history
        self.context.add_to_history("user", message)

        # Ensure we have a session
        session_id = await self._ensure_session()

        # Create the content for the agent
        content = types.Content(
            role="user",
            parts=[types.Part(text=message)],
        )

        # Run the agent and collect the response
        final_response = ""
        events = self.runner.run_async(
            user_id=self._user_id,
            session_id=session_id,
            new_message=content,
        )

        async for event in events:
            if event.is_final_response():
                if event.content and event.content.parts:
                    final_response = event.content.parts[0].text
                    break

        # Track response in context history
        if final_response:
            self.context.add_to_history("assistant", final_response)

        return final_response

    async def handle_message_stream(
        self,
        message: str,
    ) -> AsyncGenerator[str, None]:
        """Handle a customer message with streaming response.

        This method processes the customer's message and yields response
        chunks as they become available, enabling real-time streaming.

        Args:
            message: The customer's message text.

        Yields:
            Response text chunks as they are generated.

        Example:
            ```python
            async for chunk in agent.handle_message_stream("Hello"):
                print(chunk, end="", flush=True)
            ```
        """
        # Track message in context history
        self.context.add_to_history("user", message)

        # Ensure we have a session
        session_id = await self._ensure_session()

        # Create the content for the agent
        content = types.Content(
            role="user",
            parts=[types.Part(text=message)],
        )

        # Run the agent and stream the response
        full_response = ""
        events = self.runner.run_async(
            user_id=self._user_id,
            session_id=session_id,
            new_message=content,
        )

        async for event in events:
            # Check for partial or final response content
            if event.content and event.content.parts:
                for part in event.content.parts:
                    if hasattr(part, "text") and part.text:
                        chunk = part.text
                        full_response += chunk
                        yield chunk

        # Track full response in context history
        if full_response:
            self.context.add_to_history("assistant", full_response)

    async def reset_session(self) -> None:
        """Reset the conversation session.

        This clears the current session, allowing a fresh conversation
        to begin. Useful for starting new customer interactions.
        """
        self._session_id = None
        self.context.customer_history.clear()

    def get_conversation_history(self) -> list[dict]:
        """Get the current conversation history.

        Returns:
            List of conversation turns with role, content, and timestamp.
        """
        return self.context.customer_history.copy()


def create_customer_service_agent(
    use_case: str = "support",
    knowledge_base: Optional[dict] = None,
    model_name: str = "gemini-2.0-flash",
    temperature: float = 0.7,
) -> CustomerServiceAgent:
    """Factory function to create a CustomerServiceAgent with common defaults.

    This is a convenience function for quickly creating an agent without
    manually constructing the context and config objects.

    Args:
        use_case: The type of customer service (support, sales, etc.).
        knowledge_base: Optional knowledge base dictionary with FAQs, policies, etc.
        model_name: The Gemini model to use.
        temperature: Response temperature (0.0 to 1.0).

    Returns:
        A configured CustomerServiceAgent instance.

    Example:
        ```python
        agent = create_customer_service_agent(
            use_case="support",
            knowledge_base={"faqs": {"return": "30 day return policy"}},
        )
        response = await agent.handle_message("How do I return an item?")
        ```
    """
    context = CustomerContext(
        use_case=use_case,
        knowledge_base=knowledge_base or {},
    )

    config = AgentConfig(
        model_name=model_name,
        temperature=temperature,
    )

    return CustomerServiceAgent(context, config)
