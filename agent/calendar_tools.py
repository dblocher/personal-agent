"""
Calendar tools for Strands agent

Provides tool definitions and wrappers for calendar operations via Lambda invocation.
"""

import json
import os
from typing import Dict, Any, Optional, Annotated
import boto3
from strands import tool

# Initialize Lambda client (reused across invocations)
lambda_client = boto3.client('lambda')
CALENDAR_FUNCTION_NAME = os.environ.get('CALENDAR_FUNCTION_NAME')


def invoke_calendar_lambda(action: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
    """
    Invoke the calendar Lambda function

    Args:
        action: The calendar action to perform
        parameters: Action parameters

    Returns:
        Result from the calendar Lambda
    """
    if not CALENDAR_FUNCTION_NAME:
        raise ValueError("CALENDAR_FUNCTION_NAME environment variable not set")

    payload = {
        'action': action,
        'parameters': parameters
    }

    response = lambda_client.invoke(
        FunctionName=CALENDAR_FUNCTION_NAME,
        InvocationType='RequestResponse',
        Payload=json.dumps(payload)
    )

    result = json.loads(response['Payload'].read())
    return result


# Tool definitions for Strands
# These match the tool format expected by the Strands Agents SDK

@tool
def create_event(
    title: Annotated[str, "Event title"],
    start_time: Annotated[str, "Start time in ISO8601 format (e.g., '2025-12-25T10:00:00Z')"],
    end_time: Annotated[str, "End time in ISO8601 format"],
    description: Annotated[Optional[str], "Optional event description"] = None,
    location: Annotated[Optional[str], "Optional event location"] = None,
    reminder_minutes: Annotated[Optional[int], "Optional reminder minutes before event (0-10080)"] = None,
    recurrence: Annotated[str, "Recurrence type: 'none', 'daily', 'weekly', or 'monthly'"] = "none",
    user_id: Annotated[str, "User ID"] = "default_user"
) -> str:
    """Create a new calendar event."""
    parameters = {
        'user_id': user_id,
        'title': title,
        'start_time': start_time,
        'end_time': end_time,
    }

    if description:
        parameters['description'] = description
    if location:
        parameters['location'] = location
    if reminder_minutes is not None:
        parameters['reminder_minutes'] = reminder_minutes
    if recurrence:
        parameters['recurrence'] = recurrence

    result = invoke_calendar_lambda('create_event', parameters)

    if result.get('success'):
        return json.dumps(result['event'], indent=2)
    else:
        return f"Error creating event: {result.get('error', 'Unknown error')}"


@tool
def list_events(
    start_date: Annotated[Optional[str], "Optional start date filter in ISO8601 format"] = None,
    end_date: Annotated[Optional[str], "Optional end date filter in ISO8601 format"] = None,
    limit: Annotated[int, "Maximum number of events to return (1-1000)"] = 100,
    user_id: Annotated[str, "User ID"] = "default_user"
) -> str:
    """List calendar events, optionally filtered by date range."""
    parameters = {
        'user_id': user_id,
        'limit': limit
    }

    if start_date:
        parameters['start_date'] = start_date
    if end_date:
        parameters['end_date'] = end_date

    result = invoke_calendar_lambda('list_events', parameters)

    if result.get('success'):
        events = result.get('events', [])
        count = result.get('count', 0)
        return json.dumps({
            'count': count,
            'events': events
        }, indent=2)
    else:
        return f"Error listing events: {result.get('error', 'Unknown error')}"


@tool
def get_event(
    event_id: Annotated[str, "The event ID to retrieve"],
    user_id: Annotated[str, "User ID"] = "default_user"
) -> str:
    """Get details of a specific calendar event."""
    parameters = {
        'user_id': user_id,
        'event_id': event_id
    }

    result = invoke_calendar_lambda('get_event', parameters)

    if result.get('success'):
        return json.dumps(result['event'], indent=2)
    else:
        return f"Error getting event: {result.get('error', 'Unknown error')}"


@tool
def update_event(
    event_id: Annotated[str, "The event ID to update"],
    title: Annotated[Optional[str], "Optional new title"] = None,
    start_time: Annotated[Optional[str], "Optional new start time in ISO8601 format"] = None,
    end_time: Annotated[Optional[str], "Optional new end time in ISO8601 format"] = None,
    description: Annotated[Optional[str], "Optional new description"] = None,
    location: Annotated[Optional[str], "Optional new location"] = None,
    reminder_minutes: Annotated[Optional[int], "Optional new reminder minutes"] = None,
    recurrence: Annotated[Optional[str], "Optional new recurrence type"] = None,
    user_id: Annotated[str, "User ID"] = "default_user"
) -> str:
    """Update an existing calendar event."""
    parameters = {
        'user_id': user_id,
        'event_id': event_id
    }

    if title is not None:
        parameters['title'] = title
    if start_time is not None:
        parameters['start_time'] = start_time
    if end_time is not None:
        parameters['end_time'] = end_time
    if description is not None:
        parameters['description'] = description
    if location is not None:
        parameters['location'] = location
    if reminder_minutes is not None:
        parameters['reminder_minutes'] = reminder_minutes
    if recurrence is not None:
        parameters['recurrence'] = recurrence

    result = invoke_calendar_lambda('update_event', parameters)

    if result.get('success'):
        return json.dumps(result['event'], indent=2)
    else:
        return f"Error updating event: {result.get('error', 'Unknown error')}"


@tool
def delete_event(
    event_id: Annotated[str, "The event ID to delete"],
    user_id: Annotated[str, "User ID"] = "default_user"
) -> str:
    """Delete a calendar event."""
    parameters = {
        'user_id': user_id,
        'event_id': event_id
    }

    result = invoke_calendar_lambda('delete_event', parameters)

    if result.get('success'):
        deleted = result.get('deleted', False)
        if deleted:
            return f"Successfully deleted event {event_id}"
        else:
            return f"Event {event_id} not found"
    else:
        return f"Error deleting event: {result.get('error', 'Unknown error')}"


@tool
def search_events(
    query: Annotated[str, "Search query string"],
    limit: Annotated[int, "Maximum number of results (1-1000)"] = 100,
    user_id: Annotated[str, "User ID"] = "default_user"
) -> str:
    """Search calendar events by title or description."""
    parameters = {
        'user_id': user_id,
        'query': query,
        'limit': limit
    }

    result = invoke_calendar_lambda('search_events', parameters)

    if result.get('success'):
        events = result.get('events', [])
        count = result.get('count', 0)
        return json.dumps({
            'count': count,
            'events': events
        }, indent=2)
    else:
        return f"Error searching events: {result.get('error', 'Unknown error')}"


# Export all tools as a list for Strands
CALENDAR_TOOLS = [
    create_event,
    list_events,
    get_event,
    update_event,
    delete_event,
    search_events
]
