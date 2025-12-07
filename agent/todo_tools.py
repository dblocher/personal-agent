"""
Todo tools for Strands agent

Provides tool definitions and wrappers for todo operations via Lambda invocation.
"""

import json
import os
from typing import Dict, Any, Optional, List, Annotated
import boto3
from strands import tool

# Initialize Lambda client (reused across invocations)
lambda_client = boto3.client('lambda')
TODO_FUNCTION_NAME = os.environ.get('TODO_FUNCTION_NAME')


def invoke_todo_lambda(action: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
    """
    Invoke the todo Lambda function

    Args:
        action: The todo action to perform
        parameters: Action parameters

    Returns:
        Result from the todo Lambda
    """
    if not TODO_FUNCTION_NAME:
        raise ValueError("TODO_FUNCTION_NAME environment variable not set")

    payload = {
        'action': action,
        'parameters': parameters
    }

    response = lambda_client.invoke(
        FunctionName=TODO_FUNCTION_NAME,
        InvocationType='RequestResponse',
        Payload=json.dumps(payload)
    )

    result = json.loads(response['Payload'].read())
    return result


# Tool definitions for Strands
# These match the tool format expected by the Strands Agents SDK

@tool
def create_task(
    title: Annotated[str, "Task title"],
    description: Annotated[Optional[str], "Optional task description"] = None,
    priority: Annotated[str, "Priority: 'low', 'medium', 'high', or 'urgent'"] = "medium",
    due_date: Annotated[Optional[str], "Optional due date in ISO8601 format"] = None,
    tags: Annotated[Optional[List[str]], "Optional list of tags"] = None,
    user_id: Annotated[str, "User ID"] = "default_user"
) -> str:
    """Create a new todo task."""
    parameters = {
        'user_id': user_id,
        'title': title,
        'priority': priority,
        'status': 'pending',
        'tags': tags or []
    }

    if description:
        parameters['description'] = description
    if due_date:
        parameters['due_date'] = due_date

    result = invoke_todo_lambda('create_task', parameters)

    if result.get('success'):
        return json.dumps(result['task'], indent=2)
    else:
        return f"Error creating task: {result.get('error', 'Unknown error')}"


@tool
def list_tasks(
    status: Annotated[Optional[str], "Optional status filter: 'pending', 'in_progress', or 'completed'"] = None,
    priority: Annotated[Optional[str], "Optional priority filter: 'low', 'medium', 'high', or 'urgent'"] = None,
    limit: Annotated[int, "Maximum number of tasks to return (1-1000)"] = 100,
    user_id: Annotated[str, "User ID"] = "default_user"
) -> str:
    """List todo tasks, optionally filtered by status and priority."""
    parameters = {
        'user_id': user_id,
        'limit': limit
    }

    if status:
        parameters['status'] = status
    if priority:
        parameters['priority'] = priority

    result = invoke_todo_lambda('list_tasks', parameters)

    if result.get('success'):
        tasks = result.get('tasks', [])
        count = result.get('count', 0)
        return json.dumps({
            'count': count,
            'tasks': tasks
        }, indent=2)
    else:
        return f"Error listing tasks: {result.get('error', 'Unknown error')}"


@tool
def get_task(
    task_id: Annotated[str, "The task ID to retrieve"],
    user_id: Annotated[str, "User ID"] = "default_user"
) -> str:
    """Get details of a specific todo task."""
    parameters = {
        'user_id': user_id,
        'task_id': task_id
    }

    result = invoke_todo_lambda('get_task', parameters)

    if result.get('success'):
        return json.dumps(result['task'], indent=2)
    else:
        return f"Error getting task: {result.get('error', 'Unknown error')}"


@tool
def update_task(
    task_id: Annotated[str, "The task ID to update"],
    title: Annotated[Optional[str], "Optional new title"] = None,
    description: Annotated[Optional[str], "Optional new description"] = None,
    status: Annotated[Optional[str], "Optional new status: 'pending', 'in_progress', or 'completed'"] = None,
    priority: Annotated[Optional[str], "Optional new priority: 'low', 'medium', 'high', or 'urgent'"] = None,
    due_date: Annotated[Optional[str], "Optional new due date in ISO8601 format"] = None,
    tags: Annotated[Optional[List[str]], "Optional new list of tags"] = None,
    user_id: Annotated[str, "User ID"] = "default_user"
) -> str:
    """Update an existing todo task."""
    parameters = {
        'user_id': user_id,
        'task_id': task_id
    }

    if title is not None:
        parameters['title'] = title
    if description is not None:
        parameters['description'] = description
    if status is not None:
        parameters['status'] = status
    if priority is not None:
        parameters['priority'] = priority
    if due_date is not None:
        parameters['due_date'] = due_date
    if tags is not None:
        parameters['tags'] = tags

    result = invoke_todo_lambda('update_task', parameters)

    if result.get('success'):
        return json.dumps(result['task'], indent=2)
    else:
        return f"Error updating task: {result.get('error', 'Unknown error')}"


@tool
def delete_task(
    task_id: Annotated[str, "The task ID to delete"],
    user_id: Annotated[str, "User ID"] = "default_user"
) -> str:
    """Delete a todo task."""
    parameters = {
        'user_id': user_id,
        'task_id': task_id
    }

    result = invoke_todo_lambda('delete_task', parameters)

    if result.get('success'):
        deleted = result.get('deleted', False)
        if deleted:
            return f"Successfully deleted task {task_id}"
        else:
            return f"Task {task_id} not found"
    else:
        return f"Error deleting task: {result.get('error', 'Unknown error')}"


@tool
def complete_task(
    task_id: Annotated[str, "The task ID to mark as completed"],
    user_id: Annotated[str, "User ID"] = "default_user"
) -> str:
    """Mark a todo task as completed."""
    parameters = {
        'user_id': user_id,
        'task_id': task_id
    }

    result = invoke_todo_lambda('complete_task', parameters)

    if result.get('success'):
        return json.dumps(result['task'], indent=2)
    else:
        return f"Error completing task: {result.get('error', 'Unknown error')}"


@tool
def search_tasks(
    query: Annotated[str, "Search query string"],
    limit: Annotated[int, "Maximum number of results (1-1000)"] = 100,
    user_id: Annotated[str, "User ID"] = "default_user"
) -> str:
    """Search todo tasks by title, description, or tags."""
    parameters = {
        'user_id': user_id,
        'query': query,
        'limit': limit
    }

    result = invoke_todo_lambda('search_tasks', parameters)

    if result.get('success'):
        tasks = result.get('tasks', [])
        count = result.get('count', 0)
        return json.dumps({
            'count': count,
            'tasks': tasks
        }, indent=2)
    else:
        return f"Error searching tasks: {result.get('error', 'Unknown error')}"


# Export all tools as a list for Strands
TODO_TOOLS = [
    create_task,
    list_tasks,
    get_task,
    update_task,
    delete_task,
    complete_task,
    search_tasks
]
