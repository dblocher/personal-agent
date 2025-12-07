"""
OpenWeather API client for fetching weather data
"""

import os
import json
import logging
from typing import Dict, List, Optional, Tuple
from datetime import datetime
import boto3
import requests

logger = logging.getLogger()
logger.setLevel(os.environ.get('LOG_LEVEL', 'INFO'))

# Initialize AWS clients
secrets_client = boto3.client('secretsmanager')
dynamodb = boto3.resource('dynamodb')

# Cache table
cache_table_name = os.environ.get('WEATHER_CACHE_TABLE_NAME')
cache_table = dynamodb.Table(cache_table_name) if cache_table_name else None

# OpenWeather API configuration
OPENWEATHER_BASE_URL = "https://api.openweathermap.org/data/2.5"
CACHE_TTL_SECONDS = 300  # 5 minutes


class OpenWeatherClient:
    """Client for OpenWeather API with caching"""

    def __init__(self):
        self.api_key = self._get_api_key()
        if not cache_table:
            raise ValueError("WEATHER_CACHE_TABLE_NAME environment variable not set")
        self.cache_table = cache_table

    def _get_api_key(self) -> str:
        """Retrieve OpenWeather API key from Secrets Manager"""
        secret_name = os.environ.get('OPENWEATHER_SECRET_NAME')
        if not secret_name:
            raise ValueError("OPENWEATHER_SECRET_NAME environment variable not set")

        try:
            response = secrets_client.get_secret_value(SecretId=secret_name)
            secret_string = response['SecretString']

            # Try to parse as JSON first (for format: {"api_key": "xxx"})
            try:
                secret_data = json.loads(secret_string)
                api_key = secret_data.get('api_key') or secret_data.get('OPENWEATHER_API_KEY')
                if not api_key:
                    raise ValueError("API key not found in JSON secret")
                return api_key
            except json.JSONDecodeError:
                # If not JSON, treat as plain string API key
                api_key = secret_string.strip()
                if not api_key:
                    raise ValueError("API key is empty")
                return api_key
        except Exception as e:
            logger.error(f"Error retrieving OpenWeather API key: {e}")
            raise

    def _get_coordinates(self, location: Optional[str] = None,
                        latitude: Optional[float] = None,
                        longitude: Optional[float] = None) -> Tuple[float, float, str]:
        """
        Get coordinates from location string or lat/lon
        Returns: (lat, lon, location_name)
        """
        if latitude is not None and longitude is not None:
            # Use provided coordinates, fetch location name
            location_name = self._reverse_geocode(latitude, longitude)
            return latitude, longitude, location_name

        if location:
            # Geocode location string to coordinates
            lat, lon = self._geocode_location(location)
            return lat, lon, location

        raise ValueError("Either location or (latitude, longitude) must be provided")

    def _geocode_location(self, location: str) -> Tuple[float, float]:
        """Convert location name to coordinates using OpenWeather Geocoding API"""
        url = f"http://api.openweathermap.org/geo/1.0/direct"
        params = {
            'q': location,
            'limit': 1,
            'appid': self.api_key
        }

        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()

        if not data:
            raise ValueError(f"Location not found: {location}")

        return data[0]['lat'], data[0]['lon']

    def _reverse_geocode(self, latitude: float, longitude: float) -> str:
        """Convert coordinates to location name using OpenWeather Geocoding API"""
        url = f"http://api.openweathermap.org/geo/1.0/reverse"
        params = {
            'lat': latitude,
            'lon': longitude,
            'limit': 1,
            'appid': self.api_key
        }

        try:
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()

            if data:
                return data[0].get('name', f"{latitude},{longitude}")
        except Exception as e:
            logger.warning(f"Reverse geocoding failed: {e}")

        return f"{latitude},{longitude}"

    def _get_cached_data(self, cache_key: str) -> Optional[Dict]:
        """Retrieve cached weather data"""
        try:
            response = self.cache_table.get_item(Key={'location_key': cache_key})
            item = response.get('Item')

            if item:
                cached_at = datetime.fromisoformat(item['cached_at'].replace('Z', ''))
                now = datetime.utcnow()
                age_seconds = (now - cached_at).total_seconds()

                if age_seconds < CACHE_TTL_SECONDS:
                    logger.info(f"Cache hit for {cache_key} (age: {age_seconds}s)")
                    return item['weather_data']
                else:
                    logger.info(f"Cache expired for {cache_key} (age: {age_seconds}s)")
        except Exception as e:
            logger.warning(f"Cache retrieval error: {e}")

        return None

    def _set_cached_data(self, cache_key: str, data: Dict):
        """Store weather data in cache"""
        try:
            now = datetime.utcnow()
            ttl = int(now.timestamp()) + CACHE_TTL_SECONDS

            self.cache_table.put_item(
                Item={
                    'location_key': cache_key,
                    'weather_data': data,
                    'cached_at': now.isoformat() + 'Z',
                    'ttl': ttl
                }
            )
            logger.info(f"Cached weather data for {cache_key}")
        except Exception as e:
            logger.warning(f"Cache storage error: {e}")

    def get_current_weather(self, location: Optional[str] = None,
                           latitude: Optional[float] = None,
                           longitude: Optional[float] = None) -> Dict:
        """Get current weather for location"""
        lat, lon, location_name = self._get_coordinates(location, latitude, longitude)
        cache_key = f"current_{lat:.4f}_{lon:.4f}"

        # Check cache
        cached_data = self._get_cached_data(cache_key)
        if cached_data:
            return cached_data

        # Fetch from API
        url = f"{OPENWEATHER_BASE_URL}/weather"
        params = {
            'lat': lat,
            'lon': lon,
            'appid': self.api_key,
            'units': 'metric'
        }

        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()

        # Transform to our format
        weather_data = {
            'location': location_name,
            'latitude': lat,
            'longitude': lon,
            'temperature_celsius': data['main']['temp'],
            'feels_like_celsius': data['main']['feels_like'],
            'conditions': data['weather'][0]['main'],
            'description': data['weather'][0]['description'],
            'humidity': data['main']['humidity'],
            'wind_speed_ms': data['wind']['speed'],
            'wind_direction': data['wind'].get('deg'),
            'clouds': data['clouds']['all'],
            'visibility': data.get('visibility'),
            'pressure': data['main']['pressure'],
            'timestamp': datetime.utcnow().isoformat() + 'Z'
        }

        # Cache the result
        self._set_cached_data(cache_key, weather_data)

        return weather_data

    def get_forecast(self, location: Optional[str] = None,
                    latitude: Optional[float] = None,
                    longitude: Optional[float] = None,
                    days: int = 5) -> Dict:
        """Get daily forecast for location"""
        lat, lon, location_name = self._get_coordinates(location, latitude, longitude)
        cache_key = f"forecast_{lat:.4f}_{lon:.4f}_{days}"

        # Check cache
        cached_data = self._get_cached_data(cache_key)
        if cached_data:
            return cached_data

        # Fetch from API (using forecast endpoint)
        url = f"{OPENWEATHER_BASE_URL}/forecast"
        params = {
            'lat': lat,
            'lon': lon,
            'appid': self.api_key,
            'units': 'metric',
            'cnt': days * 8  # 3-hour intervals, 8 per day
        }

        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()

        # Aggregate by day
        daily_forecasts = []
        current_date = None
        day_data = []

        for item in data['list']:
            item_date = datetime.fromtimestamp(item['dt']).date()

            if current_date != item_date:
                if day_data:
                    # Process previous day
                    daily_forecasts.append(self._aggregate_day_forecast(current_date, day_data))
                current_date = item_date
                day_data = [item]
            else:
                day_data.append(item)

        # Process last day
        if day_data:
            daily_forecasts.append(self._aggregate_day_forecast(current_date, day_data))

        forecast_data = {
            'location': location_name,
            'latitude': lat,
            'longitude': lon,
            'forecasts': daily_forecasts[:days]
        }

        # Cache the result
        self._set_cached_data(cache_key, forecast_data)

        return forecast_data

    def _aggregate_day_forecast(self, date, hourly_data: List[Dict]) -> Dict:
        """Aggregate hourly data into daily forecast"""
        temps = [item['main']['temp'] for item in hourly_data]
        conditions = [item['weather'][0]['main'] for item in hourly_data]
        descriptions = [item['weather'][0]['description'] for item in hourly_data]

        # Most common condition
        most_common_condition = max(set(conditions), key=conditions.count)
        most_common_description = max(set(descriptions), key=descriptions.count)

        return {
            'date': date.isoformat(),
            'temp_min_celsius': min(temps),
            'temp_max_celsius': max(temps),
            'conditions': most_common_condition,
            'description': most_common_description,
            'humidity': int(sum(item['main']['humidity'] for item in hourly_data) / len(hourly_data)),
            'wind_speed_ms': sum(item['wind']['speed'] for item in hourly_data) / len(hourly_data),
            'precipitation_probability': hourly_data[0].get('pop', 0) * 100 if 'pop' in hourly_data[0] else None,
            'precipitation_mm': sum(item.get('rain', {}).get('3h', 0) for item in hourly_data)
        }

    def get_hourly_forecast(self, location: Optional[str] = None,
                           latitude: Optional[float] = None,
                           longitude: Optional[float] = None,
                           hours: int = 48) -> Dict:
        """Get hourly forecast for location"""
        lat, lon, location_name = self._get_coordinates(location, latitude, longitude)
        cache_key = f"hourly_{lat:.4f}_{lon:.4f}_{hours}"

        # Check cache
        cached_data = self._get_cached_data(cache_key)
        if cached_data:
            return cached_data

        # Fetch from API
        url = f"{OPENWEATHER_BASE_URL}/forecast"
        params = {
            'lat': lat,
            'lon': lon,
            'appid': self.api_key,
            'units': 'metric',
            'cnt': min(hours // 3, 40)  # 3-hour intervals, max 40 from free tier
        }

        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()

        hourly_forecasts = []
        for item in data['list']:
            hourly_forecasts.append({
                'datetime': datetime.fromtimestamp(item['dt']).isoformat() + 'Z',
                'temperature_celsius': item['main']['temp'],
                'feels_like_celsius': item['main']['feels_like'],
                'conditions': item['weather'][0]['main'],
                'description': item['weather'][0]['description'],
                'humidity': item['main']['humidity'],
                'wind_speed_ms': item['wind']['speed'],
                'precipitation_probability': item.get('pop', 0) * 100 if 'pop' in item else None,
                'precipitation_mm': item.get('rain', {}).get('3h', 0) + item.get('snow', {}).get('3h', 0)
            })

        hourly_data = {
            'location': location_name,
            'latitude': lat,
            'longitude': lon,
            'hourly_forecasts': hourly_forecasts
        }

        # Cache the result
        self._set_cached_data(cache_key, hourly_data)

        return hourly_data
