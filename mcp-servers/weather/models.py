"""
Pydantic models for Weather operations
"""

from typing import Optional, List
from pydantic import BaseModel, Field


class WeatherData(BaseModel):
    """Current weather data model"""
    location: str
    latitude: float
    longitude: float
    temperature_celsius: float
    feels_like_celsius: float
    conditions: str
    description: str
    humidity: int
    wind_speed_ms: float
    wind_direction: Optional[int] = None
    clouds: int
    visibility: Optional[int] = None
    pressure: int
    timestamp: str


class ForecastDay(BaseModel):
    """Single day forecast model"""
    date: str
    temp_min_celsius: float
    temp_max_celsius: float
    conditions: str
    description: str
    humidity: int
    wind_speed_ms: float
    precipitation_probability: Optional[float] = None
    precipitation_mm: Optional[float] = None


class HourlyForecast(BaseModel):
    """Hourly forecast model"""
    datetime: str
    temperature_celsius: float
    feels_like_celsius: float
    conditions: str
    description: str
    humidity: int
    wind_speed_ms: float
    precipitation_probability: Optional[float] = None
    precipitation_mm: Optional[float] = None


class ClothingRecommendation(BaseModel):
    """Clothing recommendation model"""
    temperature_celsius: float
    conditions: str
    recommendations: List[str]
    notes: Optional[str] = None


class ActivityCheck(BaseModel):
    """Activity suitability check model"""
    activity: str
    suitable: bool
    reason: str
    alternatives: Optional[List[str]] = None


# Request models

class CurrentWeatherRequest(BaseModel):
    """Request for current weather"""
    location: Optional[str] = Field(None, description="City name or coordinates (lat,lon)")
    latitude: Optional[float] = Field(None, ge=-90, le=90)
    longitude: Optional[float] = Field(None, ge=-180, le=180)
    user_id: str = Field(default="default_user")


class ForecastRequest(BaseModel):
    """Request for weather forecast"""
    location: Optional[str] = Field(None, description="City name or coordinates (lat,lon)")
    latitude: Optional[float] = Field(None, ge=-90, le=90)
    longitude: Optional[float] = Field(None, ge=-180, le=180)
    days: int = Field(default=5, ge=1, le=5, description="Number of days (1-5)")
    user_id: str = Field(default="default_user")


class HourlyForecastRequest(BaseModel):
    """Request for hourly forecast"""
    location: Optional[str] = Field(None, description="City name or coordinates (lat,lon)")
    latitude: Optional[float] = Field(None, ge=-90, le=90)
    longitude: Optional[float] = Field(None, ge=-180, le=180)
    hours: int = Field(default=48, ge=1, le=48, description="Number of hours (1-48)")
    user_id: str = Field(default="default_user")


class ClothingAdviceRequest(BaseModel):
    """Request for clothing advice"""
    location: Optional[str] = Field(None, description="City name or coordinates (lat,lon)")
    latitude: Optional[float] = Field(None, ge=-90, le=90)
    longitude: Optional[float] = Field(None, ge=-180, le=180)
    datetime: Optional[str] = Field(None, description="Optional ISO8601 datetime for future forecast")
    user_id: str = Field(default="default_user")


class ActivityCheckRequest(BaseModel):
    """Request for activity suitability check"""
    activity: str = Field(..., description="Activity to check (e.g., 'hiking', 'cycling', 'picnic')")
    location: Optional[str] = Field(None, description="City name or coordinates (lat,lon)")
    latitude: Optional[float] = Field(None, ge=-90, le=90)
    longitude: Optional[float] = Field(None, ge=-180, le=180)
    datetime: Optional[str] = Field(None, description="Optional ISO8601 datetime for future forecast")
    user_id: str = Field(default="default_user")
