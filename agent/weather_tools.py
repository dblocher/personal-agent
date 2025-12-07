"""
Weather tools for Strands agent

Provides tool definitions and wrappers for weather operations via Lambda invocation.
"""

import json
import os
from typing import Dict, Any, Optional, Annotated
import boto3
from strands import tool

# Initialize Lambda client (reused across invocations)
lambda_client = boto3.client('lambda')
WEATHER_FUNCTION_NAME = os.environ.get('WEATHER_FUNCTION_NAME')


def invoke_weather_lambda(action: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
    """
    Invoke the weather Lambda function

    Args:
        action: The weather action to perform
        parameters: Action parameters

    Returns:
        Result from the weather Lambda
    """
    if not WEATHER_FUNCTION_NAME:
        raise ValueError("WEATHER_FUNCTION_NAME environment variable not set")

    payload = {
        'action': action,
        'parameters': parameters
    }

    response = lambda_client.invoke(
        FunctionName=WEATHER_FUNCTION_NAME,
        InvocationType='RequestResponse',
        Payload=json.dumps(payload)
    )

    result = json.loads(response['Payload'].read())
    return result


# Tool definitions for Strands
# These match the tool format expected by the Strands Agents SDK

@tool
def current_weather(
    location: Annotated[Optional[str], "City name (e.g., 'Seattle', 'London, UK')"] = None,
    latitude: Annotated[Optional[float], "Latitude coordinate (-90 to 90)"] = None,
    longitude: Annotated[Optional[float], "Longitude coordinate (-180 to 180)"] = None,
    user_id: Annotated[str, "User ID"] = "default_user"
) -> str:
    """Get current weather for a location. Provide either location name OR latitude/longitude coordinates."""
    parameters = {
        'user_id': user_id
    }

    if location:
        parameters['location'] = location
    if latitude is not None:
        parameters['latitude'] = latitude
    if longitude is not None:
        parameters['longitude'] = longitude

    result = invoke_weather_lambda('current_weather', parameters)

    if result.get('success'):
        return json.dumps(result['weather'], indent=2)
    else:
        return f"Error getting current weather: {result.get('error', 'Unknown error')}"


@tool
def forecast_weather(
    location: Annotated[Optional[str], "City name (e.g., 'Seattle', 'London, UK')"] = None,
    latitude: Annotated[Optional[float], "Latitude coordinate (-90 to 90)"] = None,
    longitude: Annotated[Optional[float], "Longitude coordinate (-180 to 180)"] = None,
    days: Annotated[int, "Number of days to forecast (1-5)"] = 5,
    user_id: Annotated[str, "User ID"] = "default_user"
) -> str:
    """Get weather forecast for a location. Provide either location name OR latitude/longitude coordinates."""
    parameters = {
        'user_id': user_id,
        'days': days
    }

    if location:
        parameters['location'] = location
    if latitude is not None:
        parameters['latitude'] = latitude
    if longitude is not None:
        parameters['longitude'] = longitude

    result = invoke_weather_lambda('forecast_weather', parameters)

    if result.get('success'):
        return json.dumps(result['forecast'], indent=2)
    else:
        return f"Error getting forecast: {result.get('error', 'Unknown error')}"


@tool
def hourly_forecast(
    location: Annotated[Optional[str], "City name (e.g., 'Seattle', 'London, UK')"] = None,
    latitude: Annotated[Optional[float], "Latitude coordinate (-90 to 90)"] = None,
    longitude: Annotated[Optional[float], "Longitude coordinate (-180 to 180)"] = None,
    hours: Annotated[int, "Number of hours to forecast (1-48)"] = 48,
    user_id: Annotated[str, "User ID"] = "default_user"
) -> str:
    """Get hourly weather forecast for a location. Provide either location name OR latitude/longitude coordinates."""
    parameters = {
        'user_id': user_id,
        'hours': hours
    }

    if location:
        parameters['location'] = location
    if latitude is not None:
        parameters['latitude'] = latitude
    if longitude is not None:
        parameters['longitude'] = longitude

    result = invoke_weather_lambda('hourly_forecast', parameters)

    if result.get('success'):
        return json.dumps(result['hourly'], indent=2)
    else:
        return f"Error getting hourly forecast: {result.get('error', 'Unknown error')}"


@tool
def clothing_advice(
    location: Annotated[Optional[str], "City name (e.g., 'Seattle', 'London, UK')"] = None,
    latitude: Annotated[Optional[float], "Latitude coordinate (-90 to 90)"] = None,
    longitude: Annotated[Optional[float], "Longitude coordinate (-180 to 180)"] = None,
    datetime: Annotated[Optional[str], "Optional ISO8601 datetime for future forecast (e.g., '2025-12-25T10:00:00Z')"] = None,
    user_id: Annotated[str, "User ID"] = "default_user"
) -> str:
    """Get clothing recommendations based on current or forecasted weather. Provide either location name OR latitude/longitude coordinates."""
    parameters = {
        'user_id': user_id
    }

    if location:
        parameters['location'] = location
    if latitude is not None:
        parameters['latitude'] = latitude
    if longitude is not None:
        parameters['longitude'] = longitude
    if datetime:
        parameters['datetime'] = datetime

    result = invoke_weather_lambda('clothing_advice', parameters)

    if result.get('success'):
        return json.dumps(result['advice'], indent=2)
    else:
        return f"Error getting clothing advice: {result.get('error', 'Unknown error')}"


@tool
def activity_check(
    activity: Annotated[str, "Activity to check suitability for (e.g., 'hiking', 'cycling', 'picnic', 'running')"],
    location: Annotated[Optional[str], "City name (e.g., 'Seattle', 'London, UK')"] = None,
    latitude: Annotated[Optional[float], "Latitude coordinate (-90 to 90)"] = None,
    longitude: Annotated[Optional[float], "Longitude coordinate (-180 to 180)"] = None,
    datetime: Annotated[Optional[str], "Optional ISO8601 datetime for future forecast (e.g., '2025-12-25T10:00:00Z')"] = None,
    user_id: Annotated[str, "User ID"] = "default_user"
) -> str:
    """Check if weather conditions are suitable for a specific outdoor activity. Provide either location name OR latitude/longitude coordinates."""
    parameters = {
        'user_id': user_id,
        'activity': activity
    }

    if location:
        parameters['location'] = location
    if latitude is not None:
        parameters['latitude'] = latitude
    if longitude is not None:
        parameters['longitude'] = longitude
    if datetime:
        parameters['datetime'] = datetime

    result = invoke_weather_lambda('activity_check', parameters)

    if result.get('success'):
        return json.dumps(result['check'], indent=2)
    else:
        return f"Error checking activity: {result.get('error', 'Unknown error')}"


# Export all tools as a list for Strands
WEATHER_TOOLS = [
    current_weather,
    forecast_weather,
    hourly_forecast,
    clothing_advice,
    activity_check
]
