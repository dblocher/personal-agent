"""
Data models for Calendar MCP Server

Pydantic models for input validation and data structures.
"""

from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field, field_validator
from enum import Enum


class RecurrenceType(str, Enum):
    """Event recurrence types"""
    NONE = "none"
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"


class CalendarEvent(BaseModel):
    """Calendar event data model"""
    user_id: str = Field(..., description="User ID (owner of the event)")
    event_id: str = Field(..., description="Unique event identifier (UUID)")
    title: str = Field(..., min_length=1, max_length=200, description="Event title")
    description: Optional[str] = Field(None, max_length=2000, description="Event description")
    start_time: str = Field(..., description="Event start time (ISO8601)")
    end_time: str = Field(..., description="Event end time (ISO8601)")
    location: Optional[str] = Field(None, max_length=500, description="Event location")
    reminder_minutes: Optional[int] = Field(None, ge=0, le=10080, description="Reminder minutes before event (max 1 week)")
    recurrence: RecurrenceType = Field(RecurrenceType.NONE, description="Recurrence type")
    created_at: str = Field(..., description="Creation timestamp (ISO8601)")
    updated_at: str = Field(..., description="Last update timestamp (ISO8601)")

    @field_validator('start_time', 'end_time', 'created_at', 'updated_at')
    @classmethod
    def validate_iso8601(cls, v: str) -> str:
        """Validate ISO8601 timestamp format"""
        try:
            datetime.fromisoformat(v.replace('Z', '+00:00'))
            return v
        except ValueError:
            raise ValueError(f"Invalid ISO8601 timestamp: {v}")

    @field_validator('end_time')
    @classmethod
    def validate_end_after_start(cls, v: str, info) -> str:
        """Validate that end_time is after start_time"""
        if 'start_time' in info.data:
            start = datetime.fromisoformat(info.data['start_time'].replace('Z', '+00:00'))
            end = datetime.fromisoformat(v.replace('Z', '+00:00'))
            if end <= start:
                raise ValueError("end_time must be after start_time")
        return v


class CreateEventRequest(BaseModel):
    """Request to create a new calendar event"""
    user_id: str = Field(default="default_user", description="User ID")
    title: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = Field(None, max_length=2000)
    start_time: str = Field(..., description="ISO8601 timestamp")
    end_time: str = Field(..., description="ISO8601 timestamp")
    location: Optional[str] = Field(None, max_length=500)
    reminder_minutes: Optional[int] = Field(None, ge=0, le=10080)
    recurrence: RecurrenceType = Field(RecurrenceType.NONE)


class UpdateEventRequest(BaseModel):
    """Request to update an existing event"""
    user_id: str = Field(default="default_user", description="User ID")
    event_id: str = Field(..., description="Event ID to update")
    title: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = Field(None, max_length=2000)
    start_time: Optional[str] = Field(None, description="ISO8601 timestamp")
    end_time: Optional[str] = Field(None, description="ISO8601 timestamp")
    location: Optional[str] = Field(None, max_length=500)
    reminder_minutes: Optional[int] = Field(None, ge=0, le=10080)
    recurrence: Optional[RecurrenceType] = None


class ListEventsRequest(BaseModel):
    """Request to list calendar events"""
    user_id: str = Field(default="default_user", description="User ID")
    start_date: Optional[str] = Field(None, description="Filter events after this date (ISO8601)")
    end_date: Optional[str] = Field(None, description="Filter events before this date (ISO8601)")
    limit: int = Field(100, ge=1, le=1000, description="Maximum number of events to return")


class GetEventRequest(BaseModel):
    """Request to get a specific event"""
    user_id: str = Field(default="default_user", description="User ID")
    event_id: str = Field(..., description="Event ID")


class DeleteEventRequest(BaseModel):
    """Request to delete an event"""
    user_id: str = Field(default="default_user", description="User ID")
    event_id: str = Field(..., description="Event ID")


class SearchEventsRequest(BaseModel):
    """Request to search events"""
    user_id: str = Field(default="default_user", description="User ID")
    query: str = Field(..., min_length=1, max_length=200, description="Search query")
    limit: int = Field(100, ge=1, le=1000, description="Maximum results")
