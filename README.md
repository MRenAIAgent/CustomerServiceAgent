# Customer Service Agent (Google ADK)

A production-ready customer service agent built using [Google's Agent Development Kit (ADK)](https://google.github.io/adk-docs/). This implementation demonstrates best practices for building AI agents with custom tools.

## Features

- **Custom Tools**: Fully documented function tools following ADK best practices
- **Knowledge Base Integration**: Query FAQs, policies, and product information
- **Order Tracking**: Check order status and tracking information
- **Support Tickets**: Create and manage support tickets
- **Human Escalation**: Seamlessly escalate complex issues to human agents
- **Streaming Responses**: Real-time response streaming via SSE
- **Session Management**: Conversation history and session reset capabilities
- **FastAPI Integration**: Production-ready REST API

## Project Structure

```
CustomerServiceAgent/
├── src/
│   ├── adk_agent/
│   │   ├── __init__.py          # Module exports
│   │   ├── agent.py             # Main CustomerServiceAgent class
│   │   ├── config.py            # Configuration classes
│   │   └── tools/
│   │       ├── __init__.py      # Tool exports
│   │       └── customer_tools.py # Custom function tools
│   ├── adk_api.py               # FastAPI application
│   └── __init__.py
├── requirements.txt
└── README.md
```

## Installation

1. Clone the repository:
   ```bash
   git clone <repository-url>
   cd CustomerServiceAgent
   ```

2. Create a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

4. Set up environment variables:
   ```bash
   # Create .env file in src/ directory
   echo "GOOGLE_API_KEY=your_google_api_key" > src/.env
   ```

## Usage

### Start the API Server

```bash
uvicorn src.adk_api:app --reload --host 0.0.0.0 --port 8000
```

### API Endpoints

#### Chat (POST /chat)
```bash
curl -X POST "http://localhost:8000/chat" \
     -H "Content-Type: application/json" \
     -d '{"message": "What is your return policy?"}'
```

#### Streaming Chat (POST /chat/stream)
```bash
curl -X POST "http://localhost:8000/chat/stream" \
     -H "Content-Type: application/json" \
     -d '{"message": "Tell me about your products"}'
```

#### Reset Session (POST /session/reset)
```bash
curl -X POST "http://localhost:8000/session/reset"
```

#### Get History (GET /history)
```bash
curl "http://localhost:8000/history"
```

#### Health Check (GET /health)
```bash
curl "http://localhost:8000/health"
```

### Programmatic Usage

```python
import asyncio
from src.adk_agent import CustomerServiceAgent, CustomerContext, AgentConfig

async def main():
    # Create context with knowledge base
    context = CustomerContext(
        use_case="support",
        knowledge_base={
            "faqs": {
                "return": "30 day return policy",
                "shipping": "Free shipping over $50",
            }
        }
    )

    # Create agent
    config = AgentConfig.default_config()
    agent = CustomerServiceAgent(context, config)

    # Handle a message
    response = await agent.handle_message("What is your return policy?")
    print(response)

    # Stream a response
    async for chunk in agent.handle_message_stream("Tell me about shipping"):
        print(chunk, end="", flush=True)

asyncio.run(main())
```

## Custom Tools

The agent includes several custom tools following ADK best practices:

### Tool Design Principles

1. **Clear Docstrings**: Each tool has comprehensive docstrings that the LLM uses to decide when and how to use the tool.

2. **Type Hints**: All parameters and return values have proper type hints.

3. **Dictionary Returns**: Tools return dictionaries with `status` keys for clear outcomes.

4. **Single Responsibility**: Each tool performs one specific task.

### Available Tools

| Tool | Description |
|------|-------------|
| `query_knowledge_base` | Search knowledge base for relevant information |
| `search_faq` | Find answers to frequently asked questions |
| `get_product_info` | Retrieve product details and specifications |
| `check_order_status` | Look up order tracking and delivery status |
| `create_support_ticket` | Create tickets for issues requiring follow-up |
| `get_customer_history` | Retrieve customer interaction history |
| `escalate_to_human` | Transfer conversation to human agent |

### Creating Custom Tools

```python
def my_custom_tool(param1: str, param2: int = 10) -> dict:
    """Brief description of what this tool does.

    Use this tool when [specific conditions when LLM should use it].

    Args:
        param1: Description of param1 with examples.
        param2: Description of param2. Default is 10.

    Returns:
        A dictionary containing:
        - status: 'success' or 'error'
        - data: The result data
        - message: Human-readable summary
    """
    # Implementation
    return {
        "status": "success",
        "data": {"param1": param1, "param2": param2},
        "message": "Tool executed successfully.",
    }
```

## Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `GOOGLE_API_KEY` | Google API key for Gemini | Required |
| `GEMINI_MODEL` | Model to use | `gemini-2.0-flash` |
| `AGENT_TEMPERATURE` | Response temperature | `0.7` |
| `AGENT_VERBOSE` | Enable verbose logging | `false` |

### AgentConfig Options

```python
config = AgentConfig(
    model_name="gemini-2.0-flash",  # Gemini model
    temperature=0.7,                 # Response creativity (0.0-1.0)
    max_tokens=None,                 # Max response tokens
    verbose=False,                   # Verbose logging
)
```

## Best Practices Implemented

1. **Async-First Design**: All agent methods are async for better scalability
2. **Structured Responses**: Tools return dictionaries with status keys
3. **Comprehensive Docstrings**: LLM-friendly documentation for tool selection
4. **Type Safety**: Pydantic models and type hints throughout
5. **Session Management**: Proper conversation state handling
6. **Error Handling**: Graceful error handling with informative messages
7. **Modular Architecture**: Clean separation of concerns

## References

- [Google ADK Documentation](https://google.github.io/adk-docs/)
- [ADK Custom Tools Guide](https://google.github.io/adk-docs/tools-custom/)
- [ADK Function Tools](https://google.github.io/adk-docs/tools-custom/function-tools/)
- [Google ADK GitHub](https://github.com/google/adk-python)

## License

MIT License
