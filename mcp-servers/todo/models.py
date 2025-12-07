"""
Pydantic models for Todo MCP server
"""

from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field


class TodoTask(BaseModel):
    """Todo task model"""
    user_id: str
    task_id: str
    title: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = Field(None, max_length=2000)
    status: str = Field(..., pattern="^(pending|in_progress|completed)$")
    priority: str = Field(..., pattern="^(low|medium|high|urgent)$")
    due_date: Optional[str] = None  # ISO8601 format
    tags: List[str] = Field(default_factory=list)
    created_at: str
    updated_at: str
    completed_at: Optional[str] = None


class CreateTaskRequest(BaseModel):
    """Request to create a new task"""
    user_id: str
    title: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = Field(None, max_length=2000)
    status: str = Field(default="pending", pattern="^(pending|in_progress|completed)$")
    priority: str = Field(default="medium", pattern="^(low|medium|high|urgent)$")
    due_date: Optional[str] = None
    tags: List[str] = Field(default_factory=list)


class UpdateTaskRequest(BaseModel):
    """Request to update an existing task"""
    user_id: str
    task_id: str
    title: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = Field(None, max_length=2000)
    status: Optional[str] = Field(None, pattern="^(pending|in_progress|completed)$")
    priority: Optional[str] = Field(None, pattern="^(low|medium|high|urgent)$")
    due_date: Optional[str] = None
    tags: Optional[List[str]] = None


class ListTasksRequest(BaseModel):
    """Request to list tasks"""
    user_id: str
    status: Optional[str] = Field(None, pattern="^(pending|in_progress|completed)$")
    priority: Optional[str] = Field(None, pattern="^(low|medium|high|urgent)$")
    limit: int = Field(default=100, ge=1, le=1000)


class GetTaskRequest(BaseModel):
    """Request to get a specific task"""
    user_id: str
    task_id: str


class DeleteTaskRequest(BaseModel):
    """Request to delete a task"""
    user_id: str
    task_id: str


class CompleteTaskRequest(BaseModel):
    """Request to mark a task as completed"""
    user_id: str
    task_id: str


class SearchTasksRequest(BaseModel):
    """Request to search tasks"""
    user_id: str
    query: str = Field(..., min_length=1)
    limit: int = Field(default=100, ge=1, le=1000)
