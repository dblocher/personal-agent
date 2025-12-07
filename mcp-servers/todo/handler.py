"""
Todo MCP Lambda Handler

Provides todo list management operations via direct Lambda invocation.
"""

import json
import logging
from typing import Any, Dict

from pydantic import ValidationError

from db import TodoDB
from models import (
    CreateTaskRequest,
    UpdateTaskRequest,
    ListTasksRequest,
    GetTaskRequest,
    DeleteTaskRequest,
    CompleteTaskRequest,
    SearchTasksRequest
)

logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Initialize DB
db = TodoDB()


def create_task(params: Dict[str, Any]) -> Dict[str, Any]:
    """Create a new task"""
    try:
        request = CreateTaskRequest(**params)
        task = db.create_task(
            user_id=request.user_id,
            title=request.title,
            description=request.description,
            status=request.status,
            priority=request.priority,
            due_date=request.due_date,
            tags=request.tags
        )
        return {
            'success': True,
            'task': task
        }
    except ValidationError as e:
        logger.error(f"Validation error: {e}")
        return {
            'success': False,
            'error': f"Validation error: {str(e)}"
        }
    except Exception as e:
        logger.error(f"Error creating task: {e}", exc_info=True)
        return {
            'success': False,
            'error': str(e)
        }


def list_tasks(params: Dict[str, Any]) -> Dict[str, Any]:
    """List tasks with optional filters"""
    try:
        request = ListTasksRequest(**params)
        tasks = db.list_tasks(
            user_id=request.user_id,
            status=request.status,
            priority=request.priority,
            limit=request.limit
        )
        return {
            'success': True,
            'tasks': tasks,
            'count': len(tasks)
        }
    except ValidationError as e:
        logger.error(f"Validation error: {e}")
        return {
            'success': False,
            'error': f"Validation error: {str(e)}"
        }
    except Exception as e:
        logger.error(f"Error listing tasks: {e}", exc_info=True)
        return {
            'success': False,
            'error': str(e)
        }


def get_task(params: Dict[str, Any]) -> Dict[str, Any]:
    """Get a specific task"""
    try:
        request = GetTaskRequest(**params)
        task = db.get_task(
            user_id=request.user_id,
            task_id=request.task_id
        )

        if task:
            return {
                'success': True,
                'task': task
            }
        else:
            return {
                'success': False,
                'error': 'Task not found'
            }
    except ValidationError as e:
        logger.error(f"Validation error: {e}")
        return {
            'success': False,
            'error': f"Validation error: {str(e)}"
        }
    except Exception as e:
        logger.error(f"Error getting task: {e}", exc_info=True)
        return {
            'success': False,
            'error': str(e)
        }


def update_task(params: Dict[str, Any]) -> Dict[str, Any]:
    """Update an existing task"""
    try:
        request = UpdateTaskRequest(**params)
        task = db.update_task(
            user_id=request.user_id,
            task_id=request.task_id,
            title=request.title,
            description=request.description,
            status=request.status,
            priority=request.priority,
            due_date=request.due_date,
            tags=request.tags
        )

        if task:
            return {
                'success': True,
                'task': task
            }
        else:
            return {
                'success': False,
                'error': 'Task not found'
            }
    except ValidationError as e:
        logger.error(f"Validation error: {e}")
        return {
            'success': False,
            'error': f"Validation error: {str(e)}"
        }
    except Exception as e:
        logger.error(f"Error updating task: {e}", exc_info=True)
        return {
            'success': False,
            'error': str(e)
        }


def delete_task(params: Dict[str, Any]) -> Dict[str, Any]:
    """Delete a task"""
    try:
        request = DeleteTaskRequest(**params)
        deleted = db.delete_task(
            user_id=request.user_id,
            task_id=request.task_id
        )

        return {
            'success': True,
            'deleted': deleted
        }
    except ValidationError as e:
        logger.error(f"Validation error: {e}")
        return {
            'success': False,
            'error': f"Validation error: {str(e)}"
        }
    except Exception as e:
        logger.error(f"Error deleting task: {e}", exc_info=True)
        return {
            'success': False,
            'error': str(e)
        }


def complete_task(params: Dict[str, Any]) -> Dict[str, Any]:
    """Mark a task as completed"""
    try:
        request = CompleteTaskRequest(**params)
        task = db.complete_task(
            user_id=request.user_id,
            task_id=request.task_id
        )

        if task:
            return {
                'success': True,
                'task': task
            }
        else:
            return {
                'success': False,
                'error': 'Task not found'
            }
    except ValidationError as e:
        logger.error(f"Validation error: {e}")
        return {
            'success': False,
            'error': f"Validation error: {str(e)}"
        }
    except Exception as e:
        logger.error(f"Error completing task: {e}", exc_info=True)
        return {
            'success': False,
            'error': str(e)
        }


def search_tasks(params: Dict[str, Any]) -> Dict[str, Any]:
    """Search tasks by keywords"""
    try:
        request = SearchTasksRequest(**params)
        tasks = db.search_tasks(
            user_id=request.user_id,
            query=request.query,
            limit=request.limit
        )

        return {
            'success': True,
            'tasks': tasks,
            'count': len(tasks)
        }
    except ValidationError as e:
        logger.error(f"Validation error: {e}")
        return {
            'success': False,
            'error': f"Validation error: {str(e)}"
        }
    except Exception as e:
        logger.error(f"Error searching tasks: {e}", exc_info=True)
        return {
            'success': False,
            'error': str(e)
        }


def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Lambda handler for todo operations

    Expects:
    {
        "action": "create_task" | "list_tasks" | "get_task" | "update_task" |
                  "delete_task" | "complete_task" | "search_tasks",
        "parameters": {...}
    }

    Returns:
    {
        "success": true/false,
        "task": {...} or "tasks": [...],
        "error": "..." (if success=false)
    }
    """
    logger.info(f"Received event: {json.dumps(event)}")

    action = event.get('action')
    parameters = event.get('parameters', {})

    if not action:
        return {
            'success': False,
            'error': 'Missing action field'
        }

    # Route to appropriate handler
    handlers = {
        'create_task': create_task,
        'list_tasks': list_tasks,
        'get_task': get_task,
        'update_task': update_task,
        'delete_task': delete_task,
        'complete_task': complete_task,
        'search_tasks': search_tasks
    }

    handler = handlers.get(action)
    if not handler:
        return {
            'success': False,
            'error': f'Unknown action: {action}'
        }

    result = handler(parameters)
    logger.info(f"Result: {json.dumps(result)}")
    return result
