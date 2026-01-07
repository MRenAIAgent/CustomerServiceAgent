"""FastAPI application for the Google ADK Customer Service Agent.

This module provides REST API endpoints for interacting with the
customer service agent built on Google ADK.

Endpoints:
    POST /chat - Send a message and receive a response
    POST /chat/stream - Send a message and receive streaming response
    POST /session/reset - Reset the conversation session
    GET /history - Get conversation history
    GET /health - Health check endpoint

Usage:
    uvicorn src.adk_api:app --reload
"""

import os
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from dotenv import load_dotenv

from .adk_agent import (
    CustomerServiceAgent,
    CustomerContext,
    AgentConfig,
)


# Load environment variables
load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))


# Global agent instance
_agent: CustomerServiceAgent | None = None


def get_agent() -> CustomerServiceAgent:
    """Get or create the customer service agent instance.

    Returns:
        The singleton CustomerServiceAgent instance.

    Raises:
        RuntimeError: If agent initialization fails.
    """
    global _agent

    if _agent is None:
        # Initialize context with knowledge base
        context = CustomerContext(
            use_case="support",
            knowledge_base={
                "faqs": {
                    "return": "Our return policy allows returns within 30 days of purchase. "
                    "Items must be in original condition with tags attached.",
                    "shipping": "We ship worldwide with delivery times of 3-5 business days "
                    "for domestic orders and 7-14 days for international orders.",
                    "refund": "Refunds are processed within 5-7 business days after we "
                    "receive your returned item.",
                    "exchange": "Exchanges can be made within 30 days. Visit our website "
                    "or contact support to initiate an exchange.",
                    "warranty": "All products come with a 1-year manufacturer warranty "
                    "covering defects in materials and workmanship.",
                },
                "policies": {
                    "privacy": "We protect your data and never share it with third parties "
                    "without your explicit consent.",
                    "terms": "Our terms of service ensure fair usage of our platform. "
                    "See our website for full details.",
                    "cancellation": "Orders can be cancelled within 1 hour of placement. "
                    "After that, please wait for delivery and initiate a return.",
                },
                "products": {
                    "electronics": "We offer a wide range of electronic products including "
                    "smartphones, tablets, laptops, and accessories.",
                    "clothing": "Our clothing line includes sizes XS to XXL with free "
                    "size exchanges within 30 days.",
                    "home": "Home products include furniture, decor, and kitchen items "
                    "with assembly instructions included.",
                },
            },
        )

        # Get configuration - use environment variable for API key
        config = AgentConfig(
            model_name=os.getenv("GEMINI_MODEL", "gemini-2.0-flash"),
            temperature=float(os.getenv("AGENT_TEMPERATURE", "0.7")),
            verbose=os.getenv("AGENT_VERBOSE", "false").lower() == "true",
        )

        _agent = CustomerServiceAgent(context, config)

    return _agent


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager for startup/shutdown events."""
    # Startup: Initialize the agent
    try:
        get_agent()
        print("Customer Service Agent initialized successfully")
    except Exception as e:
        print(f"Warning: Agent initialization failed: {e}")

    yield

    # Shutdown: Cleanup if needed
    print("Shutting down Customer Service Agent")


# Create FastAPI application
app = FastAPI(
    title="Customer Service API (Google ADK)",
    description="A customer service chatbot API built with Google ADK",
    version="2.0.0",
    lifespan=lifespan,
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Request/Response models
class ChatMessage(BaseModel):
    """Request model for chat endpoints."""

    message: str = Field(
        ...,
        description="The customer's message",
        min_length=1,
        max_length=4000,
        examples=["What is your return policy?"],
    )


class ChatResponse(BaseModel):
    """Response model for chat endpoint."""

    response: str = Field(
        ...,
        description="The agent's response to the customer",
    )
    status: str = Field(
        default="success",
        description="Status of the request",
    )


class HistoryResponse(BaseModel):
    """Response model for conversation history."""

    history: list[dict] = Field(
        default_factory=list,
        description="List of conversation turns",
    )
    count: int = Field(
        default=0,
        description="Number of messages in history",
    )


class HealthResponse(BaseModel):
    """Response model for health check."""

    status: str = Field(
        default="healthy",
        description="Service health status",
    )
    agent_ready: bool = Field(
        default=False,
        description="Whether the agent is initialized",
    )


@app.post("/chat", response_model=ChatResponse)
async def chat(chat_message: ChatMessage) -> ChatResponse:
    """Send a message to the customer service agent.

    This endpoint processes the customer's message and returns
    the agent's response.

    Args:
        chat_message: The customer's message.

    Returns:
        The agent's response.

    Raises:
        HTTPException: If message processing fails.
    """
    try:
        agent = get_agent()
        response = await agent.handle_message(chat_message.message)
        return ChatResponse(response=response, status="success")
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to process message: {str(e)}",
        )


@app.post("/chat/stream")
async def chat_stream(chat_message: ChatMessage) -> StreamingResponse:
    """Send a message and receive a streaming response.

    This endpoint processes the customer's message and streams
    the agent's response in real-time using Server-Sent Events.

    Args:
        chat_message: The customer's message.

    Returns:
        StreamingResponse with SSE format.
    """
    async def generate() -> AsyncGenerator[str, None]:
        try:
            agent = get_agent()
            async for chunk in agent.handle_message_stream(chat_message.message):
                yield f"data: {chunk}\n\n"
            yield "data: [DONE]\n\n"
        except Exception as e:
            yield f"data: Error: {str(e)}\n\n"

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        },
    )


@app.post("/session/reset")
async def reset_session() -> dict:
    """Reset the conversation session.

    This clears the conversation history and starts a fresh session.

    Returns:
        Confirmation of session reset.
    """
    try:
        agent = get_agent()
        await agent.reset_session()
        return {"status": "success", "message": "Session reset successfully"}
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to reset session: {str(e)}",
        )


@app.get("/history", response_model=HistoryResponse)
async def get_history() -> HistoryResponse:
    """Get the conversation history.

    Returns:
        The list of messages in the current conversation.
    """
    try:
        agent = get_agent()
        history = agent.get_conversation_history()
        return HistoryResponse(history=history, count=len(history))
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get history: {str(e)}",
        )


@app.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    """Check the health of the service.

    Returns:
        Health status including agent readiness.
    """
    agent_ready = _agent is not None
    return HealthResponse(status="healthy", agent_ready=agent_ready)


# Additional utility endpoints
@app.get("/")
async def root() -> dict:
    """Root endpoint with API information."""
    return {
        "name": "Customer Service API",
        "version": "2.0.0",
        "framework": "Google ADK",
        "endpoints": {
            "chat": "POST /chat - Send a message",
            "stream": "POST /chat/stream - Streaming response",
            "reset": "POST /session/reset - Reset session",
            "history": "GET /history - Get conversation history",
            "health": "GET /health - Health check",
        },
    }
