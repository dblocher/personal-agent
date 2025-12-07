"""
Calendar Lambda Handler

Provides calendar management functions that can be called directly by the Strands agent.
No API Gateway - uses direct Lambda invocation.
"""

import json
import logging
import os
from typing import Dict, Any

from models import (
    CreateEventRequest,
    UpdateEventRequest,
    ListEventsRequest,
    GetEventRequest,
    DeleteEventRequest,
    SearchEventsRequest
)
from db import CalendarDB

logger = logging.getLogger()
logger.setLevel(os.environ.get('LOG_LEVEL', 'INFO'))

# Initialize DB client (reused across Lambda invocations)
db = CalendarDB()


def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Main Lambda handler for calendar operations

    Expects event format:
    {
        "action": "create_event" | "list_events" | "get_event" | "update_event" | "delete_event" | "search_events",
        "parameters": { ... action-specific parameters ... }
    }
    """
    logger.info(f"Received event: {json.dumps(event)}")

    action = event.get('action')
    parameters = event.get('parameters', {})

    try:
        if action == 'create_event':
            return create_event(parameters)
        elif action == 'list_events':
            return list_events(parameters)
        elif action == 'get_event':
            return get_event(parameters)
        elif action == 'update_event':
            return update_event(parameters)
        elif action == 'delete_event':
            return delete_event(parameters)
        elif action == 'search_events':
            return search_events(parameters)
        else:
            return {
                'success': False,
                'error': f"Unknown action: {action}"
            }

    except Exception as e:
        logger.error(f"Error processing {action}: {str(e)}", exc_info=True)
        return {
            'success': False,
            'error': str(e)
        }


def create_event(parameters: Dict[str, Any]) -> Dict[str, Any]:
    """Create a new calendar event"""
    try:
        request = CreateEventRequest(**parameters)

        event = db.create_event(
            user_id=request.user_id,
            title=request.title,
            start_time=request.start_time,
            end_time=request.end_time,
            description=request.description,
            location=request.location,
            reminder_minutes=request.reminder_minutes,
            recurrence=request.recurrence
        )

        return {
            'success': True,
            'event': event.model_dump()
        }

    except ValueError as e:
        return {
            'success': False,
            'error': f"Validation error: {str(e)}"
        }


def list_events(parameters: Dict[str, Any]) -> Dict[str, Any]:
    """List calendar events"""
    try:
        request = ListEventsRequest(**parameters)

        events = db.list_events(
            user_id=request.user_id,
            start_date=request.start_date,
            end_date=request.end_date,
            limit=request.limit
        )

        return {
            'success': True,
            'events': [event.model_dump() for event in events],
            'count': len(events)
        }

    except ValueError as e:
        return {
            'success': False,
            'error': f"Validation error: {str(e)}"
        }


def get_event(parameters: Dict[str, Any]) -> Dict[str, Any]:
    """Get a specific event"""
    try:
        request = GetEventRequest(**parameters)

        event = db.get_event(
            user_id=request.user_id,
            event_id=request.event_id
        )

        if event:
            return {
                'success': True,
                'event': event.model_dump()
            }
        else:
            return {
                'success': False,
                'error': 'Event not found'
            }

    except ValueError as e:
        return {
            'success': False,
            'error': f"Validation error: {str(e)}"
        }


def update_event(parameters: Dict[str, Any]) -> Dict[str, Any]:
    """Update an existing event"""
    try:
        request = UpdateEventRequest(**parameters)

        # Build updates dict with only provided fields
        updates = {}
        if request.title is not None:
            updates['title'] = request.title
        if request.description is not None:
            updates['description'] = request.description
        if request.start_time is not None:
            updates['start_time'] = request.start_time
        if request.end_time is not None:
            updates['end_time'] = request.end_time
        if request.location is not None:
            updates['location'] = request.location
        if request.reminder_minutes is not None:
            updates['reminder_minutes'] = request.reminder_minutes
        if request.recurrence is not None:
            updates['recurrence'] = request.recurrence

        event = db.update_event(
            user_id=request.user_id,
            event_id=request.event_id,
            **updates
        )

        if event:
            return {
                'success': True,
                'event': event.model_dump()
            }
        else:
            return {
                'success': False,
                'error': 'Event not found'
            }

    except ValueError as e:
        return {
            'success': False,
            'error': f"Validation error: {str(e)}"
        }


def delete_event(parameters: Dict[str, Any]) -> Dict[str, Any]:
    """Delete an event"""
    try:
        request = DeleteEventRequest(**parameters)

        deleted = db.delete_event(
            user_id=request.user_id,
            event_id=request.event_id
        )

        return {
            'success': True,
            'deleted': deleted
        }

    except ValueError as e:
        return {
            'success': False,
            'error': f"Validation error: {str(e)}"
        }


def search_events(parameters: Dict[str, Any]) -> Dict[str, Any]:
    """Search events by query"""
    try:
        request = SearchEventsRequest(**parameters)

        events = db.search_events(
            user_id=request.user_id,
            query=request.query,
            limit=request.limit
        )

        return {
            'success': True,
            'events': [event.model_dump() for event in events],
            'count': len(events)
        }

    except ValueError as e:
        return {
            'success': False,
            'error': f"Validation error: {str(e)}"
        }
