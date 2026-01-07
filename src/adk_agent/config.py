"""Configuration classes for the Customer Service Agent.

This module provides Pydantic-based configuration for the ADK agent,
following best practices for type safety and validation.
"""

from typing import Optional
from pydantic import BaseModel, Field


class AgentConfig(BaseModel):
    """Configuration for the Google ADK Customer Service Agent.

    Attributes:
        model_name: The Gemini model to use (default: gemini-2.0-flash).
        temperature: Controls randomness in responses (0.0 to 1.0).
        max_tokens: Maximum tokens in response (None for model default).
        verbose: Enable detailed logging output.
        api_key: Optional API key (uses GOOGLE_API_KEY env var by default).
    """

    model_name: str = Field(
        default="gemini-2.0-flash",
        description="Name of the Gemini model to use",
    )

    temperature: float = Field(
        default=0.7,
        description="Temperature parameter for LLM responses",
        ge=0.0,
        le=1.0,
    )

    max_tokens: Optional[int] = Field(
        default=None,
        description="Maximum number of tokens for LLM responses",
    )

    verbose: bool = Field(
        default=False,
        description="Whether to print verbose output",
    )

    api_key: Optional[str] = Field(
        default=None,
        description="Google API key (defaults to GOOGLE_API_KEY env var)",
    )

    class Config:
        """Pydantic model configuration."""

        extra = "forbid"  # Raise error on unknown fields

    @classmethod
    def default_config(cls) -> "AgentConfig":
        """Create default agent configuration.

        Returns:
            AgentConfig with sensible defaults for customer service.
        """
        return cls(
            model_name="gemini-2.0-flash",
            temperature=0.7,
            verbose=False,
        )

    @classmethod
    def production_config(cls) -> "AgentConfig":
        """Create production-optimized configuration.

        Returns:
            AgentConfig optimized for production use with lower temperature
            for more consistent responses.
        """
        return cls(
            model_name="gemini-2.0-flash",
            temperature=0.3,
            verbose=False,
        )


class CustomerContext(BaseModel):
    """Context for customer interaction.

    This class holds information about the current customer session,
    including the use case, knowledge base, and conversation history.

    Attributes:
        use_case: The type of customer service (support, sales, etc.).
        customer_id: Optional unique identifier for the customer.
        customer_history: List of previous interactions.
        knowledge_base: Dictionary containing FAQs, policies, products.
        tone_preferences: Mapping of use cases to preferred communication tones.
    """

    use_case: str = Field(
        default="support",
        description="The customer service use case (support, sales, therapy)",
    )

    customer_id: Optional[str] = Field(
        default=None,
        description="Unique identifier for the customer",
    )

    customer_history: list[dict] = Field(
        default_factory=list,
        description="List of previous customer interactions",
    )

    knowledge_base: dict = Field(
        default_factory=dict,
        description="Dictionary containing FAQs, policies, and product info",
    )

    tone_preferences: dict[str, str] = Field(
        default_factory=lambda: {
            "support": "professional, helpful, and empathetic",
            "sales": "enthusiastic, informative, and persuasive",
            "therapy": "empathetic, understanding, and supportive",
            "general": "friendly and professional",
        },
        description="Mapping of use cases to preferred communication tones",
    )

    class Config:
        """Pydantic model configuration."""

        extra = "allow"  # Allow additional fields for flexibility

    def get_tone(self) -> str:
        """Get the preferred tone for the current use case.

        Returns:
            The tone preference string for the current use case.
        """
        return self.tone_preferences.get(
            self.use_case,
            self.tone_preferences.get("general", "professional"),
        )

    def add_to_history(self, role: str, content: str) -> None:
        """Add an interaction to the customer history.

        Args:
            role: The role (user or assistant).
            content: The message content.
        """
        from datetime import datetime

        self.customer_history.append({
            "role": role,
            "content": content,
            "timestamp": datetime.now().isoformat(),
        })
