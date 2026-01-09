"""
Personal Assistant Agent Lambda Handler

Strands agent with calendar management capabilities.
"""

import json
import logging
import os
from pathlib import Path

from strands import Agent
from strands.models import BedrockModel

from calendar_tools import CALENDAR_TOOLS
from todo_tools import TODO_TOOLS
from weather_tools import WEATHER_TOOLS
from appconfig_helper import get_bedrock_model_id

logger = logging.getLogger()
logger.setLevel(os.environ.get('LOG_LEVEL', 'INFO'))


def load_system_prompt():
    """Load the system prompt from file"""
    prompt_file = Path(__file__).parent / 'system_prompt.txt'
    with open(prompt_file, 'r') as f:
        return f.read().strip()


# Initialize the Strands agent (reused across invocations)
# This uses the Bedrock Claude model with calendar tools
agent = None


def get_agent():
    """Get or create the Strands agent instance"""
    global agent
    if agent is None:
        # Retrieve model ID from AppConfig (with fallback to env var)
        model_id = get_bedrock_model_id()
        region = os.environ.get('BEDROCK_REGION', 'us-east-1')
        guardrail_id = os.environ.get('BEDROCK_GUARDRAIL_ID')
        guardrail_version = os.environ.get('BEDROCK_GUARDRAIL_VERSION')
        system_prompt = load_system_prompt()

        logger.info(f"Initializing Strands agent with model {model_id}")
        if guardrail_id:
            logger.info(f"Using Bedrock Guardrail {guardrail_id} version {guardrail_version}")

        # Configure BedrockModel with guardrail parameters
        model_params = {
            'model_id': model_id,
            'region_name': region
        }

        if guardrail_id and guardrail_version:
            model_params['guardrail_id'] = guardrail_id
            model_params['guardrail_version'] = guardrail_version

        agent = Agent(
            model=BedrockModel(**model_params),
            tools=CALENDAR_TOOLS + TODO_TOOLS + WEATHER_TOOLS,
            system_prompt=system_prompt
        )

    return agent


def lambda_handler(event, context):
    """
    Lambda handler for the Strands agent

    Expects:
    {
        "body": "{\"message\": \"user message here\"}"
    }

    Returns:
    {
        "statusCode": 200,
        "headers": {"Content-Type": "application/json"},
        "body": "{\"response\": \"agent response\"}"
    }
    """
    logger.info(f"Received event: {json.dumps(event)}")

    try:
        # Parse the incoming request
        body = json.loads(event.get('body', '{}'))
        user_message = body.get('message', '')

        if not user_message:
            return {
                'statusCode': 400,
                'headers': {
                    'Content-Type': 'application/json'
                },
                'body': json.dumps({
                    'error': 'Missing message field in request body'
                })
            }

        logger.info(f"User message: {user_message}")

        # Get the agent and run it
        agent_instance = get_agent()

        # Call the agent with the user message (it's callable)
        result = agent_instance(user_message)

        # Extract the final response text from AgentResult
        response_text = str(result)

        logger.info(f"Agent response: {response_text}")

        return {
            'statusCode': 200,
            'headers': {
                'Content-Type': 'application/json'
            },
            'body': json.dumps({
                'response': response_text
            })
        }

    except json.JSONDecodeError as e:
        logger.error(f"JSON decode error: {e}")
        return {
            'statusCode': 400,
            'headers': {
                'Content-Type': 'application/json'
            },
            'body': json.dumps({
                'error': 'Invalid JSON in request body'
            })
        }

    except Exception as e:
        logger.error(f"Unexpected error: {e}", exc_info=True)
        return {
            'statusCode': 500,
            'headers': {
                'Content-Type': 'application/json'
            },
            'body': json.dumps({
                'error': f'Internal server error: {str(e)}'
            })
        }
