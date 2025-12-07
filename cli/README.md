# Personal Assistant Agent CLI

Interactive command-line interface for the Personal Assistant Agent.

## Installation

The CLI uses a Python virtual environment to avoid conflicts with system packages.

### Quick Setup (Recommended)

```bash
cd cli
./setup.sh
source venv/bin/activate
```

### Manual Setup

```bash
cd cli
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

## Configuration

First, ensure you're logged in to AWS SSO:

```bash
aws sso login --profile your-profile
export AWS_PROFILE=your-profile
```

Then configure the CLI with your API Gateway endpoint:

```bash
python agent_cli.py configure
```

You'll be prompted for:
- **API Gateway endpoint**: The URL from the SAM deployment output
- **AWS region**: The region where your agent is deployed (default: us-east-1)

## Usage

### Check Configuration

```bash
python agent_cli.py info
```

### Test Connection

```bash
python agent_cli.py test
```

### Interactive Chat Mode

```bash
python agent_cli.py chat
```

This starts an interactive session where you can have a conversation with the agent. Type `exit`, `quit`, or `q` to end the session.

### Single Query Mode

```bash
python agent_cli.py chat "What's on my calendar today?"
```

## Troubleshooting

### 403 Access Denied

If you get a 403 error:
1. Check that your AWS SSO session is active: `aws sts get-caller-identity`
2. Re-login if needed: `aws sso login --profile your-profile`
3. Verify your IAM permissions allow executing the API Gateway

### Connection Errors

If you get connection errors:
1. Verify the endpoint URL is correct: `python agent_cli.py info`
2. Check that the agent is deployed: `sam list stack-outputs`
3. Reconfigure if needed: `python agent_cli.py configure`
