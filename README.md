# Personal Assistant Agent

An AWS Bedrock Strands-based personal assistant agent with calendar, todo, and weather management capabilities.

## Features

- **Calendar Management**: Create, view, update, and delete calendar events with reminders
- **Todo List**: Manage tasks with priorities, due dates, tags, and status tracking
- **Weather Intelligence**: Get current weather, forecasts, and smart recommendations for outdoor activities and clothing
- **AppConfig Integration**: Update Bedrock model version without redeployment
- **Content Moderation**: Bedrock Guardrails for filtering toxic content and custom word blocking

## Architecture

Built using:
- **AWS Bedrock** - Nova Premier / Claude models for intelligent responses
- **Strands Agents SDK** - Agent orchestration framework
- **Model Context Protocol (MCP)** - Tool integration standard
- **AWS Lambda** - Serverless compute (agent + 3 MCP servers)
- **Amazon DynamoDB** - Data storage (calendar, todos, weather cache)
- **AWS AppConfig** - Dynamic configuration management
- **AWS SAM** - Infrastructure as code and deployment

### Architecture Diagram

```
┌─────────────────────────────────────────────────────────────┐
│              Strands Agent Lambda (Nova Premier)             │
│  - Conversational AI with calendar/todo/weather tools       │
│  - Model ID from AppConfig (hot-swappable)                  │
└─────────────┬───────────────────────────────────────────────┘
              │
              │ Direct Lambda Invocation
              │
    ┌─────────┴─────────┬─────────────┬──────────────┐
    │                   │             │              │
┌───▼────────┐  ┌──────▼──────┐  ┌──▼──────────┐
│ Calendar   │  │    Todo     │  │  Weather    │
│ Lambda     │  │   Lambda    │  │  Lambda     │
└─────┬──────┘  └──────┬──────┘  └──────┬──────┘
      │                │                │
      │                │                │
┌─────▼────────────────▼────────────────▼──────────┐
│          Amazon DynamoDB                          │
│  - calendar-events                                │
│  - todo-items                                     │
│  - weather-cache (5-min TTL)                      │
└───────────────────────────────────────────────────┘
```

## Quick Start

### Prerequisites

- **AWS CLI** configured with SSO
- **Python 3.12+**
- **AWS SAM CLI** (`pip install aws-sam-cli`)
- **Active AWS SSO session**
- **OpenWeather API Key** (free at https://openweathermap.org/api)

### Initial Deployment

1. **Login to AWS SSO**:
```bash
aws sso login --profile your-profile
export AWS_PROFILE=your-profile
```

2. **Deploy the infrastructure**:
```bash
sam build
sam deploy --guided
```

During guided deployment, you'll be prompted for:
- Stack name (e.g., `personal-agent`)
- AWS Region (e.g., `us-east-1`)
- OpenWeather API Key (optional, can update later)
- Bedrock Model ID (default: `us.amazon.nova-premier-v1:0`)

3. **Update OpenWeather API Key** (if not provided during deploy):
```bash
cd scripts
./update-openweather-key.sh
```

4. **Configure the CLI tool**:
```bash
cd cli
pip install -r requirements.txt
python agent_cli.py configure
# Enter the API Gateway endpoint from SAM deploy outputs
```

5. **Start chatting**:
```bash
python agent_cli.py chat
```

### Example Usage

**Interactive Mode**:
```bash
$ python agent_cli.py chat

You: What's on my calendar tomorrow?
Assistant: Let me check your calendar for tomorrow...

[Shows upcoming events]

You: What's the weather in Columbus?
Assistant: Let me check the current weather in Columbus...

[Shows weather with clothing recommendations]

You: Add a task to buy groceries
Assistant: I'll create that task for you...

[Creates task with confirmation]
```

**Single Query Mode**:
```bash
python agent_cli.py chat "Should I bring an umbrella tomorrow?"
```

## Configuration Management

### Updating Bedrock Model (Without Redeployment)

Change the AI model used by the agent without redeploying code:

```bash
cd scripts
./update-bedrock-model.sh
```

Available models:
- `us.amazon.nova-premier-v1:0` (default) - Most capable
- `us.amazon.nova-pro-v1:0` - Balanced performance
- `us.anthropic.claude-3-5-sonnet-20241022-v2:0` - Claude 3.5 Sonnet
- `anthropic.claude-sonnet-4-5-20250929-v1:0` - Claude Sonnet 4.5

See [docs/APPCONFIG.md](docs/APPCONFIG.md) for details.

### Updating OpenWeather API Key

```bash
cd scripts
./update-openweather-key.sh
```

## Project Structure

```
personal-agent/
├── agent/                      # Strands agent Lambda
│   ├── handler.py              # Main Lambda handler
│   ├── appconfig_helper.py     # AppConfig integration
│   ├── calendar_tools.py       # Calendar tool wrappers
│   ├── todo_tools.py           # Todo tool wrappers
│   ├── weather_tools.py        # Weather tool wrappers
│   ├── system_prompt.txt       # Agent system prompt
│   └── requirements.txt
├── mcp-servers/                # MCP server implementations
│   ├── calendar/               # Calendar management
│   │   ├── handler.py
│   │   ├── models.py
│   │   └── requirements.txt
│   ├── todo/                   # Todo management
│   │   ├── handler.py
│   │   ├── models.py
│   │   └── requirements.txt
│   └── weather/                # Weather + recommendations
│       ├── handler.py
│       ├── openweather_client.py
│       ├── recommendations.py
│       ├── models.py
│       └── requirements.txt
├── cli/                        # Interactive CLI tool
│   ├── agent_cli.py            # CLI interface
│   ├── config.py               # Configuration management
│   └── requirements.txt
├── scripts/                    # Deployment helpers
│   ├── update-bedrock-model.sh
│   └── update-openweather-key.sh
├── docs/                       # Documentation
│   └── APPCONFIG.md            # AppConfig usage guide
├── template.yaml               # SAM infrastructure
└── README.md
```

## Features in Detail

### Calendar Management
- Create events with reminders
- List events by date range
- Search events by keywords
- Update event details
- Delete events
- Time zone support (ISO8601)

### Todo List
- Create tasks with priorities (low, medium, high, urgent)
- Set due dates and tags
- Track status (pending, in_progress, completed)
- Search and filter tasks
- Mark tasks as completed

### Weather Intelligence
- Current weather conditions
- 5-day forecasts
- Hourly forecasts (48 hours)
- Clothing recommendations based on temperature, wind, and conditions
- Activity suitability checks (cycling, hiking, etc.)
- Weather caching (5-minute TTL to reduce API costs)

## Cost Estimates

Estimated monthly costs for moderate usage (500 interactions/month):

| Service | Usage | Monthly Cost |
|---------|-------|--------------|
| AWS Lambda | 4 functions, ~2000 invocations | ~$1.00 |
| Amazon DynamoDB | Pay-per-request | ~$2.00 |
| AWS Bedrock (Nova Premier) | 500 queries | ~$25.00 |
| API Gateway | 2000 requests | ~$0.01 |
| AWS AppConfig | ~1000 retrievals | ~$0.01 |
| OpenWeather API | Free tier | $0 |
| **Total** | | **~$28/month** |

**Cost Optimization Tips**:
- Use Nova Pro or Claude Haiku for routine queries (~60% cheaper)
- Archive old calendar events/todos to reduce storage
- Weather caching reduces OpenWeather API calls

## Documentation

- **[docs/APPCONFIG.md](docs/APPCONFIG.md)** - AppConfig integration and model updates
- **[docs/GUARDRAILS.md](docs/GUARDRAILS.md)** - Bedrock Guardrails configuration and testing
- **[DEPLOYMENT.md](DEPLOYMENT.md)** - Detailed deployment guide
- **[IMPLEMENTATION_PLAN.md](IMPLEMENTATION_PLAN.md)** - Architecture and design decisions

## Development

### Local Testing

```bash
# Invoke agent locally
sam local invoke StrandsAgentFunction -e events/test_event.json

# Start API locally
sam local start-api
```

### Running Tests

```bash
# Unit tests
pytest tests/unit

# Integration tests (requires deployed stack)
pytest tests/integration
```

### Redeployment

```bash
sam build
sam deploy  # Uses saved configuration from samconfig.toml
```

## Troubleshooting

### Agent not responding
- Check CloudWatch logs: `/aws/lambda/<stack-name>-strands-agent`
- Verify AWS SSO session is active: `aws sts get-caller-identity`

### Weather API 401 errors
- Update OpenWeather API key: `./scripts/update-openweather-key.sh`
- Force Lambda cold start to pick up new key (see APPCONFIG.md)

### CLI connection issues
- Verify endpoint URL: `python agent_cli.py info`
- Check API Gateway auth: AWS IAM permissions required

## Security

- **API Gateway**: IAM authentication (AWS SigV4)
- **DynamoDB**: Encryption at rest enabled
- **Secrets Manager**: Encrypted storage for OpenWeather API key
- **Lambda**: Least privilege IAM roles

## Contributing

This is a personal project, but feel free to fork and adapt for your own use.

## License

MIT
