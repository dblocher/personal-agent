"""
Weather MCP Server Lambda Handler

Provides weather information via OpenWeather API with caching.
"""

import json
import logging
import os
from typing import Dict, Any

from models import (
    CurrentWeatherRequest,
    ForecastRequest,
    HourlyForecastRequest,
    ClothingAdviceRequest,
    ActivityCheckRequest
)
from openweather_client import OpenWeatherClient
from recommendations import get_clothing_recommendations, check_activity_suitability

logger = logging.getLogger()
logger.setLevel(os.environ.get('LOG_LEVEL', 'INFO'))

# Initialize OpenWeather client (reused across invocations)
weather_client = None


def get_weather_client():
    """Get or create OpenWeather client instance"""
    global weather_client
    if weather_client is None:
        weather_client = OpenWeatherClient()
    return weather_client


def current_weather(parameters: Dict[str, Any]) -> Dict[str, Any]:
    """Get current weather for a location"""
    try:
        request = CurrentWeatherRequest(**parameters)
        client = get_weather_client()

        weather_data = client.get_current_weather(
            location=request.location,
            latitude=request.latitude,
            longitude=request.longitude
        )

        return {
            'success': True,
            'weather': weather_data
        }
    except ValueError as e:
        return {'success': False, 'error': str(e)}
    except Exception as e:
        logger.error(f"Error getting current weather: {e}", exc_info=True)
        return {'success': False, 'error': f'Failed to get current weather: {str(e)}'}


def forecast_weather(parameters: Dict[str, Any]) -> Dict[str, Any]:
    """Get weather forecast for a location"""
    try:
        request = ForecastRequest(**parameters)
        client = get_weather_client()

        forecast_data = client.get_forecast(
            location=request.location,
            latitude=request.latitude,
            longitude=request.longitude,
            days=request.days
        )

        return {
            'success': True,
            'forecast': forecast_data
        }
    except ValueError as e:
        return {'success': False, 'error': str(e)}
    except Exception as e:
        logger.error(f"Error getting forecast: {e}", exc_info=True)
        return {'success': False, 'error': f'Failed to get forecast: {str(e)}'}


def hourly_forecast(parameters: Dict[str, Any]) -> Dict[str, Any]:
    """Get hourly weather forecast for a location"""
    try:
        request = HourlyForecastRequest(**parameters)
        client = get_weather_client()

        hourly_data = client.get_hourly_forecast(
            location=request.location,
            latitude=request.latitude,
            longitude=request.longitude,
            hours=request.hours
        )

        return {
            'success': True,
            'hourly': hourly_data
        }
    except ValueError as e:
        return {'success': False, 'error': str(e)}
    except Exception as e:
        logger.error(f"Error getting hourly forecast: {e}", exc_info=True)
        return {'success': False, 'error': f'Failed to get hourly forecast: {str(e)}'}


def clothing_advice(parameters: Dict[str, Any]) -> Dict[str, Any]:
    """Get clothing recommendations based on weather"""
    try:
        request = ClothingAdviceRequest(**parameters)
        client = get_weather_client()

        # Get current or forecast weather
        if request.datetime:
            # Future forecast - use hourly forecast
            hourly_data = client.get_hourly_forecast(
                location=request.location,
                latitude=request.latitude,
                longitude=request.longitude,
                hours=48
            )
            # Find the closest forecast to requested datetime
            # For simplicity, use the first forecast (can be enhanced)
            forecast = hourly_data['hourly_forecasts'][0]
            weather_data = {
                'temperature_celsius': forecast['temperature_celsius'],
                'conditions': forecast['conditions'],
                'wind_speed_ms': forecast['wind_speed_ms'],
                'precipitation_mm': forecast.get('precipitation_mm', 0)
            }
        else:
            # Current weather
            current = client.get_current_weather(
                location=request.location,
                latitude=request.latitude,
                longitude=request.longitude
            )
            weather_data = {
                'temperature_celsius': current['temperature_celsius'],
                'conditions': current['conditions'],
                'wind_speed_ms': current['wind_speed_ms'],
                'precipitation_mm': 0  # Current weather doesn't include precip forecast
            }

        # Get recommendations
        recommendations = get_clothing_recommendations(
            temperature_celsius=weather_data['temperature_celsius'],
            conditions=weather_data['conditions'],
            wind_speed_ms=weather_data['wind_speed_ms'],
            precipitation_mm=weather_data.get('precipitation_mm', 0)
        )

        return {
            'success': True,
            'advice': recommendations
        }
    except ValueError as e:
        return {'success': False, 'error': str(e)}
    except Exception as e:
        logger.error(f"Error getting clothing advice: {e}", exc_info=True)
        return {'success': False, 'error': f'Failed to get clothing advice: {str(e)}'}


def activity_check(parameters: Dict[str, Any]) -> Dict[str, Any]:
    """Check if weather is suitable for an activity"""
    try:
        request = ActivityCheckRequest(**parameters)
        client = get_weather_client()

        # Get current or forecast weather
        if request.datetime:
            # Future forecast - use hourly forecast
            hourly_data = client.get_hourly_forecast(
                location=request.location,
                latitude=request.latitude,
                longitude=request.longitude,
                hours=48
            )
            # Find the closest forecast to requested datetime
            forecast = hourly_data['hourly_forecasts'][0]
            weather_data = {
                'temperature_celsius': forecast['temperature_celsius'],
                'conditions': forecast['conditions'],
                'wind_speed_ms': forecast['wind_speed_ms'],
                'precipitation_mm': forecast.get('precipitation_mm', 0)
            }
        else:
            # Current weather
            current = client.get_current_weather(
                location=request.location,
                latitude=request.latitude,
                longitude=request.longitude
            )
            weather_data = {
                'temperature_celsius': current['temperature_celsius'],
                'conditions': current['conditions'],
                'wind_speed_ms': current['wind_speed_ms'],
                'precipitation_mm': 0
            }

        # Check activity suitability
        suitability = check_activity_suitability(
            activity=request.activity,
            temperature_celsius=weather_data['temperature_celsius'],
            conditions=weather_data['conditions'],
            wind_speed_ms=weather_data['wind_speed_ms'],
            precipitation_mm=weather_data.get('precipitation_mm', 0)
        )

        return {
            'success': True,
            'check': suitability
        }
    except ValueError as e:
        return {'success': False, 'error': str(e)}
    except Exception as e:
        logger.error(f"Error checking activity: {e}", exc_info=True)
        return {'success': False, 'error': f'Failed to check activity: {str(e)}'}


def lambda_handler(event: Dict[str, Any], context: Any) -> Dict[str, Any]:
    """
    Lambda handler for weather operations

    Expected event format:
    {
        "action": "current_weather" | "forecast_weather" | "hourly_forecast" | "clothing_advice" | "activity_check",
        "parameters": {
            // Action-specific parameters
        }
    }
    """
    logger.info(f"Received event: {json.dumps(event)}")

    action = event.get('action')
    parameters = event.get('parameters', {})

    # Route to appropriate handler
    handlers = {
        'current_weather': current_weather,
        'forecast_weather': forecast_weather,
        'hourly_forecast': hourly_forecast,
        'clothing_advice': clothing_advice,
        'activity_check': activity_check
    }

    handler = handlers.get(action)
    if not handler:
        return {
            'success': False,
            'error': f'Unknown action: {action}. Valid actions: {list(handlers.keys())}'
        }

    try:
        result = handler(parameters)
        logger.info(f"Action {action} completed successfully")
        return result
    except Exception as e:
        logger.error(f"Error handling action {action}: {e}", exc_info=True)
        return {
            'success': False,
            'error': f'Internal error: {str(e)}'
        }
