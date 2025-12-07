"""
DynamoDB operations for Calendar MCP Server
"""

import os
import uuid
from datetime import datetime
from typing import List, Optional, Dict, Any
import boto3
from boto3.dynamodb.conditions import Key, Attr
from botocore.exceptions import ClientError

from models import CalendarEvent, RecurrenceType


class CalendarDB:
    """DynamoDB interface for calendar events"""

    def __init__(self, table_name: Optional[str] = None):
        """
        Initialize DynamoDB client

        Args:
            table_name: DynamoDB table name (defaults to env var CALENDAR_TABLE_NAME)
        """
        self.dynamodb = boto3.resource('dynamodb')
        self.table_name = table_name or os.environ.get('CALENDAR_TABLE_NAME')
        if not self.table_name:
            raise ValueError("CALENDAR_TABLE_NAME environment variable not set")
        self.table = self.dynamodb.Table(self.table_name)

    def create_event(
        self,
        user_id: str,
        title: str,
        start_time: str,
        end_time: str,
        description: Optional[str] = None,
        location: Optional[str] = None,
        reminder_minutes: Optional[int] = None,
        recurrence: RecurrenceType = RecurrenceType.NONE
    ) -> CalendarEvent:
        """
        Create a new calendar event

        Args:
            user_id: User ID
            title: Event title
            start_time: Start time (ISO8601)
            end_time: End time (ISO8601)
            description: Optional event description
            location: Optional location
            reminder_minutes: Optional reminder minutes before event
            recurrence: Recurrence type

        Returns:
            Created CalendarEvent
        """
        event_id = str(uuid.uuid4())
        now = datetime.utcnow().isoformat() + 'Z'

        event_data = {
            'user_id': user_id,
            'event_id': event_id,
            'title': title,
            'start_time': start_time,
            'end_time': end_time,
            'created_at': now,
            'updated_at': now,
            'recurrence': recurrence.value if isinstance(recurrence, RecurrenceType) else recurrence
        }

        # Add optional fields
        if description:
            event_data['description'] = description
        if location:
            event_data['location'] = location
        if reminder_minutes is not None:
            event_data['reminder_minutes'] = reminder_minutes

        try:
            self.table.put_item(Item=event_data)
            return CalendarEvent(**event_data)
        except ClientError as e:
            raise Exception(f"Failed to create event: {e.response['Error']['Message']}")

    def get_event(self, user_id: str, event_id: str) -> Optional[CalendarEvent]:
        """
        Get a specific event

        Args:
            user_id: User ID
            event_id: Event ID

        Returns:
            CalendarEvent or None if not found
        """
        try:
            response = self.table.get_item(
                Key={'user_id': user_id, 'event_id': event_id}
            )
            item = response.get('Item')
            return CalendarEvent(**item) if item else None
        except ClientError as e:
            raise Exception(f"Failed to get event: {e.response['Error']['Message']}")

    def list_events(
        self,
        user_id: str,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        limit: int = 100
    ) -> List[CalendarEvent]:
        """
        List events for a user, optionally filtered by date range

        Args:
            user_id: User ID
            start_date: Optional start date filter (ISO8601)
            end_date: Optional end date filter (ISO8601)
            limit: Maximum number of results

        Returns:
            List of CalendarEvent objects
        """
        try:
            # Use GSI for time-based queries if date filter is provided
            if start_date or end_date:
                query_params = {
                    'IndexName': 'user_id-start_time-index',
                    'KeyConditionExpression': Key('user_id').eq(user_id),
                    'Limit': limit
                }

                if start_date and end_date:
                    query_params['KeyConditionExpression'] &= Key('start_time').between(start_date, end_date)
                elif start_date:
                    query_params['KeyConditionExpression'] &= Key('start_time').gte(start_date)
                elif end_date:
                    query_params['KeyConditionExpression'] &= Key('start_time').lte(end_date)

                response = self.table.query(**query_params)
            else:
                # Query all events for user
                response = self.table.query(
                    KeyConditionExpression=Key('user_id').eq(user_id),
                    Limit=limit
                )

            items = response.get('Items', [])
            return [CalendarEvent(**item) for item in items]
        except ClientError as e:
            raise Exception(f"Failed to list events: {e.response['Error']['Message']}")

    def update_event(
        self,
        user_id: str,
        event_id: str,
        **updates
    ) -> Optional[CalendarEvent]:
        """
        Update an existing event

        Args:
            user_id: User ID
            event_id: Event ID
            **updates: Fields to update

        Returns:
            Updated CalendarEvent or None if not found
        """
        # First, check if event exists
        existing = self.get_event(user_id, event_id)
        if not existing:
            return None

        # Build update expression
        update_expr_parts = []
        expr_attr_names = {}
        expr_attr_values = {}

        # Always update the updated_at timestamp
        updates['updated_at'] = datetime.utcnow().isoformat() + 'Z'

        for idx, (key, value) in enumerate(updates.items()):
            if value is not None:
                attr_name = f"#attr{idx}"
                attr_value = f":val{idx}"
                update_expr_parts.append(f"{attr_name} = {attr_value}")
                expr_attr_names[attr_name] = key

                # Handle enum values
                if isinstance(value, RecurrenceType):
                    expr_attr_values[attr_value] = value.value
                else:
                    expr_attr_values[attr_value] = value

        if not update_expr_parts:
            return existing

        update_expression = "SET " + ", ".join(update_expr_parts)

        try:
            response = self.table.update_item(
                Key={'user_id': user_id, 'event_id': event_id},
                UpdateExpression=update_expression,
                ExpressionAttributeNames=expr_attr_names,
                ExpressionAttributeValues=expr_attr_values,
                ReturnValues='ALL_NEW'
            )
            return CalendarEvent(**response['Attributes'])
        except ClientError as e:
            raise Exception(f"Failed to update event: {e.response['Error']['Message']}")

    def delete_event(self, user_id: str, event_id: str) -> bool:
        """
        Delete an event

        Args:
            user_id: User ID
            event_id: Event ID

        Returns:
            True if deleted, False if not found
        """
        try:
            response = self.table.delete_item(
                Key={'user_id': user_id, 'event_id': event_id},
                ReturnValues='ALL_OLD'
            )
            return 'Attributes' in response
        except ClientError as e:
            raise Exception(f"Failed to delete event: {e.response['Error']['Message']}")

    def search_events(
        self,
        user_id: str,
        query: str,
        limit: int = 100
    ) -> List[CalendarEvent]:
        """
        Search events by title or description

        Args:
            user_id: User ID
            query: Search query string
            limit: Maximum number of results

        Returns:
            List of matching CalendarEvent objects
        """
        try:
            # Query all events for user and filter client-side
            # Note: For production, consider using Elasticsearch or similar for better search
            response = self.table.query(
                KeyConditionExpression=Key('user_id').eq(user_id),
                Limit=limit
            )

            items = response.get('Items', [])
            query_lower = query.lower()

            # Filter by title or description containing query
            matching_items = [
                item for item in items
                if query_lower in item.get('title', '').lower()
                or query_lower in item.get('description', '').lower()
            ]

            return [CalendarEvent(**item) for item in matching_items]
        except ClientError as e:
            raise Exception(f"Failed to search events: {e.response['Error']['Message']}")
