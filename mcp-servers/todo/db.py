"""
DynamoDB operations for Todo tasks
"""

import os
from datetime import datetime
from typing import Dict, List, Optional
import uuid
import boto3
from boto3.dynamodb.conditions import Key, Attr

# Initialize DynamoDB resource
dynamodb = boto3.resource('dynamodb')
table_name = os.environ.get('TODO_TABLE_NAME')
table = dynamodb.Table(table_name) if table_name else None


class TodoDB:
    """DynamoDB operations for todo tasks"""

    def __init__(self):
        if not table:
            raise ValueError("TODO_TABLE_NAME environment variable not set")
        self.table = table

    def create_task(
        self,
        user_id: str,
        title: str,
        description: Optional[str] = None,
        status: str = "pending",
        priority: str = "medium",
        due_date: Optional[str] = None,
        tags: Optional[List[str]] = None
    ) -> Dict:
        """Create a new task"""
        task_id = str(uuid.uuid4())
        now = datetime.utcnow().isoformat() + 'Z'

        task = {
            'user_id': user_id,
            'task_id': task_id,
            'title': title,
            'status': status,
            'priority': priority,
            'tags': tags or [],
            'created_at': now,
            'updated_at': now
        }

        if description:
            task['description'] = description
        if due_date:
            task['due_date'] = due_date

        self.table.put_item(Item=task)
        return task

    def get_task(self, user_id: str, task_id: str) -> Optional[Dict]:
        """Get a specific task"""
        response = self.table.get_item(
            Key={
                'user_id': user_id,
                'task_id': task_id
            }
        )
        return response.get('Item')

    def list_tasks(
        self,
        user_id: str,
        status: Optional[str] = None,
        priority: Optional[str] = None,
        limit: int = 100
    ) -> List[Dict]:
        """List tasks with optional filters"""

        if status:
            # Query using status GSI
            response = self.table.query(
                IndexName='user_id-status-index',
                KeyConditionExpression=Key('user_id').eq(user_id) & Key('status').eq(status),
                Limit=limit
            )
        else:
            # Query using partition key only
            response = self.table.query(
                KeyConditionExpression=Key('user_id').eq(user_id),
                Limit=limit
            )

        tasks = response.get('Items', [])

        # Filter by priority if specified
        if priority:
            tasks = [task for task in tasks if task.get('priority') == priority]

        # Sort by updated_at (most recent first)
        tasks.sort(key=lambda x: x.get('updated_at', ''), reverse=True)

        return tasks

    def update_task(
        self,
        user_id: str,
        task_id: str,
        title: Optional[str] = None,
        description: Optional[str] = None,
        status: Optional[str] = None,
        priority: Optional[str] = None,
        due_date: Optional[str] = None,
        tags: Optional[List[str]] = None
    ) -> Optional[Dict]:
        """Update an existing task"""

        # Build update expression
        update_parts = []
        expression_values = {}
        expression_names = {}

        now = datetime.utcnow().isoformat() + 'Z'
        update_parts.append('#updated_at = :updated_at')
        expression_values[':updated_at'] = now
        expression_names['#updated_at'] = 'updated_at'

        if title is not None:
            update_parts.append('title = :title')
            expression_values[':title'] = title

        if description is not None:
            update_parts.append('description = :description')
            expression_values[':description'] = description

        if status is not None:
            update_parts.append('#status = :status')
            expression_values[':status'] = status
            expression_names['#status'] = 'status'

            # If marking as completed, set completed_at timestamp
            if status == 'completed':
                update_parts.append('completed_at = :completed_at')
                expression_values[':completed_at'] = now

        if priority is not None:
            update_parts.append('priority = :priority')
            expression_values[':priority'] = priority

        if due_date is not None:
            update_parts.append('due_date = :due_date')
            expression_values[':due_date'] = due_date

        if tags is not None:
            update_parts.append('tags = :tags')
            expression_values[':tags'] = tags

        if not update_parts:
            # Nothing to update
            return self.get_task(user_id, task_id)

        update_expression = 'SET ' + ', '.join(update_parts)

        try:
            response = self.table.update_item(
                Key={
                    'user_id': user_id,
                    'task_id': task_id
                },
                UpdateExpression=update_expression,
                ExpressionAttributeValues=expression_values,
                ExpressionAttributeNames=expression_names if expression_names else None,
                ReturnValues='ALL_NEW'
            )
            return response.get('Attributes')
        except self.table.meta.client.exceptions.ClientError:
            return None

    def delete_task(self, user_id: str, task_id: str) -> bool:
        """Delete a task"""
        try:
            self.table.delete_item(
                Key={
                    'user_id': user_id,
                    'task_id': task_id
                }
            )
            return True
        except self.table.meta.client.exceptions.ClientError:
            return False

    def complete_task(self, user_id: str, task_id: str) -> Optional[Dict]:
        """Mark a task as completed"""
        return self.update_task(
            user_id=user_id,
            task_id=task_id,
            status='completed'
        )

    def search_tasks(
        self,
        user_id: str,
        query: str,
        limit: int = 100
    ) -> List[Dict]:
        """Search tasks by title, description, or tags"""

        # Get all tasks for the user
        response = self.table.query(
            KeyConditionExpression=Key('user_id').eq(user_id),
            Limit=1000  # Max to search through
        )

        tasks = response.get('Items', [])
        query_lower = query.lower()

        # Filter tasks that match the query
        matching_tasks = []
        for task in tasks:
            # Search in title
            if query_lower in task.get('title', '').lower():
                matching_tasks.append(task)
                continue

            # Search in description
            if task.get('description') and query_lower in task.get('description', '').lower():
                matching_tasks.append(task)
                continue

            # Search in tags
            if any(query_lower in tag.lower() for tag in task.get('tags', [])):
                matching_tasks.append(task)
                continue

        # Sort by relevance (title matches first, then by updated_at)
        matching_tasks.sort(
            key=lambda x: (
                query_lower not in x.get('title', '').lower(),
                -(datetime.fromisoformat(x.get('updated_at', '').replace('Z', '')).timestamp() if x.get('updated_at') else 0)
            )
        )

        return matching_tasks[:limit]
