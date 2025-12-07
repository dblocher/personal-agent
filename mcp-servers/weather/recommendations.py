"""
Weather-based clothing and activity recommendations
"""

from typing import Dict, List, Optional


def get_clothing_recommendations(temperature_celsius: float, conditions: str,
                                 wind_speed_ms: float, precipitation_mm: float = 0) -> Dict:
    """
    Generate clothing recommendations based on weather conditions

    Args:
        temperature_celsius: Temperature in Celsius
        conditions: Weather condition (Clear, Clouds, Rain, Snow, etc.)
        wind_speed_ms: Wind speed in m/s
        precipitation_mm: Precipitation in mm

    Returns:
        Dictionary with recommendations and notes
    """
    recommendations = []
    notes = []

    # Calculate wind chill adjusted temperature
    wind_chill = calculate_wind_chill(temperature_celsius, wind_speed_ms)
    effective_temp = min(temperature_celsius, wind_chill)

    # Base layers based on temperature
    if effective_temp < -10:
        recommendations.extend([
            "Heavy winter coat or parka",
            "Thermal base layers (top and bottom)",
            "Insulated winter boots",
            "Winter hat covering ears",
            "Insulated gloves or mittens",
            "Scarf or neck warmer"
        ])
        notes.append("Extreme cold - limit outdoor exposure")
    elif effective_temp < 0:
        recommendations.extend([
            "Winter coat or heavy jacket",
            "Warm layers (sweater or fleece)",
            "Winter boots",
            "Winter hat",
            "Gloves",
            "Scarf (optional)"
        ])
        notes.append("Freezing temperatures - dress warmly")
    elif effective_temp < 10:
        recommendations.extend([
            "Jacket or coat",
            "Long sleeves",
            "Long pants",
            "Closed-toe shoes",
            "Light gloves (optional)"
        ])
        notes.append("Cool weather - layers recommended")
    elif effective_temp < 15:
        recommendations.extend([
            "Light jacket or sweater",
            "Long sleeves or short sleeves with a layer",
            "Long pants or jeans"
        ])
        notes.append("Mild weather - bring a light layer")
    elif effective_temp < 20:
        recommendations.extend([
            "Light long sleeves or t-shirt",
            "Pants or shorts",
            "Comfortable shoes"
        ])
        notes.append("Pleasant weather")
    elif effective_temp < 25:
        recommendations.extend([
            "T-shirt or light top",
            "Shorts or light pants",
            "Sandals or light shoes"
        ])
        notes.append("Warm weather - dress light")
    elif effective_temp < 30:
        recommendations.extend([
            "Light, breathable clothing",
            "Shorts and t-shirt",
            "Sandals",
            "Sun hat",
            "Sunglasses"
        ])
        notes.append("Hot weather - stay hydrated and seek shade")
    else:
        recommendations.extend([
            "Minimal, very light clothing",
            "Loose-fitting breathable fabrics",
            "Sun hat required",
            "Sunglasses required",
            "Light-colored clothing (reflects heat)"
        ])
        notes.append("Extreme heat - limit outdoor activity, stay hydrated")

    # Weather-specific additions
    if conditions in ['Rain', 'Drizzle', 'Thunderstorm'] or precipitation_mm > 0:
        recommendations.insert(0, "Waterproof jacket or rain coat")
        recommendations.insert(1, "Umbrella")
        if precipitation_mm > 5:
            recommendations.insert(2, "Waterproof boots or shoes")
            notes.append("Significant rain expected")
        else:
            notes.append("Rain expected - bring rain gear")

    if conditions == 'Snow':
        recommendations.insert(0, "Waterproof winter boots")
        recommendations.insert(1, "Waterproof winter coat")
        notes.append("Snow expected - dress for wet conditions")

    if wind_speed_ms > 10:
        recommendations.append("Windbreaker or wind-resistant outer layer")
        notes.append(f"Windy conditions ({wind_speed_ms:.1f} m/s)")

    # Sun protection for clear/sunny weather
    if conditions in ['Clear'] and temperature_celsius > 15:
        if "Sunglasses" not in recommendations:
            recommendations.append("Sunglasses")
        recommendations.append("Sunscreen (SPF 30+)")
        if temperature_celsius > 25:
            notes.append("High UV - use sun protection")

    return {
        'temperature_celsius': temperature_celsius,
        'effective_temperature': effective_temp,
        'conditions': conditions,
        'recommendations': recommendations,
        'notes': ' | '.join(notes) if notes else None
    }


def check_activity_suitability(activity: str, temperature_celsius: float,
                               conditions: str, wind_speed_ms: float,
                               precipitation_mm: float = 0) -> Dict:
    """
    Check if weather is suitable for a specific activity

    Args:
        activity: Activity name (e.g., 'hiking', 'cycling', 'picnic')
        temperature_celsius: Temperature in Celsius
        conditions: Weather condition
        wind_speed_ms: Wind speed in m/s
        precipitation_mm: Precipitation in mm

    Returns:
        Dictionary with suitability assessment
    """
    activity_lower = activity.lower()
    suitable = True
    reasons = []
    alternatives = []

    # Define activity requirements
    outdoor_activities = {
        'hiking': {
            'temp_min': -5, 'temp_max': 35,
            'max_wind': 15, 'max_precip': 5,
            'bad_conditions': ['Thunderstorm', 'Snow']
        },
        'cycling': {
            'temp_min': 0, 'temp_max': 35,
            'max_wind': 12, 'max_precip': 2,
            'bad_conditions': ['Thunderstorm', 'Snow', 'Fog']
        },
        'running': {
            'temp_min': -10, 'temp_max': 32,
            'max_wind': 15, 'max_precip': 5,
            'bad_conditions': ['Thunderstorm']
        },
        'picnic': {
            'temp_min': 15, 'temp_max': 30,
            'max_wind': 10, 'max_precip': 0,
            'bad_conditions': ['Rain', 'Thunderstorm', 'Snow', 'Drizzle']
        },
        'golf': {
            'temp_min': 10, 'temp_max': 35,
            'max_wind': 12, 'max_precip': 1,
            'bad_conditions': ['Thunderstorm', 'Rain']
        },
        'tennis': {
            'temp_min': 10, 'temp_max': 35,
            'max_wind': 15, 'max_precip': 0,
            'bad_conditions': ['Rain', 'Thunderstorm', 'Snow']
        },
        'swimming': {
            'temp_min': 22, 'temp_max': 40,
            'max_wind': 20, 'max_precip': 10,
            'bad_conditions': ['Thunderstorm']
        },
        'walking': {
            'temp_min': -10, 'temp_max': 35,
            'max_wind': 18, 'max_precip': 8,
            'bad_conditions': ['Thunderstorm']
        },
        'photography': {
            'temp_min': -15, 'temp_max': 40,
            'max_wind': 20, 'max_precip': 5,
            'bad_conditions': []
        }
    }

    # Check if we have specific rules for this activity
    if activity_lower in outdoor_activities:
        rules = outdoor_activities[activity_lower]

        # Temperature check
        if temperature_celsius < rules['temp_min']:
            suitable = False
            reasons.append(f"Too cold for {activity} ({temperature_celsius:.1f}°C < {rules['temp_min']}°C)")
        elif temperature_celsius > rules['temp_max']:
            suitable = False
            reasons.append(f"Too hot for {activity} ({temperature_celsius:.1f}°C > {rules['temp_max']}°C)")

        # Wind check
        if wind_speed_ms > rules['max_wind']:
            suitable = False
            reasons.append(f"Too windy for {activity} ({wind_speed_ms:.1f} m/s > {rules['max_wind']} m/s)")

        # Precipitation check
        if precipitation_mm > rules['max_precip']:
            suitable = False
            reasons.append(f"Too much precipitation for {activity} ({precipitation_mm:.1f} mm)")

        # Conditions check
        if conditions in rules['bad_conditions']:
            suitable = False
            reasons.append(f"{conditions} conditions unsuitable for {activity}")
    else:
        # Generic outdoor activity assessment
        if conditions in ['Thunderstorm']:
            suitable = False
            reasons.append("Thunderstorm - unsafe for outdoor activities")
        elif temperature_celsius < -15 or temperature_celsius > 40:
            suitable = False
            reasons.append(f"Extreme temperature ({temperature_celsius:.1f}°C)")
        elif wind_speed_ms > 20:
            suitable = False
            reasons.append(f"Very strong winds ({wind_speed_ms:.1f} m/s)")
        elif precipitation_mm > 10:
            suitable = False
            reasons.append(f"Heavy precipitation ({precipitation_mm:.1f} mm)")

    # Suggest alternatives if not suitable
    if not suitable:
        if conditions in ['Rain', 'Drizzle', 'Thunderstorm']:
            alternatives = ['Indoor gym workout', 'Swimming at indoor pool', 'Indoor climbing', 'Museum visit']
        elif temperature_celsius < 0:
            alternatives = ['Indoor activities', 'Ice skating', 'Gym workout', 'Indoor sports']
        elif temperature_celsius > 32:
            alternatives = ['Early morning or evening outdoor activity', 'Indoor activities', 'Swimming', 'Water sports']
        elif wind_speed_ms > 15:
            alternatives = ['Indoor activities', 'Gym workout', 'Sheltered walking areas']

    return {
        'activity': activity,
        'suitable': suitable,
        'reason': ' | '.join(reasons) if reasons else f"Good conditions for {activity}",
        'alternatives': alternatives if alternatives else None,
        'weather_summary': f"{temperature_celsius:.1f}°C, {conditions}, Wind: {wind_speed_ms:.1f} m/s"
    }


def calculate_wind_chill(temperature_celsius: float, wind_speed_ms: float) -> float:
    """
    Calculate wind chill temperature using the North American formula

    Args:
        temperature_celsius: Air temperature in Celsius
        wind_speed_ms: Wind speed in m/s

    Returns:
        Wind chill temperature in Celsius
    """
    # Only applies for temperatures at or below 10°C and wind speeds above 1.34 m/s
    if temperature_celsius > 10 or wind_speed_ms < 1.34:
        return temperature_celsius

    # Convert wind speed from m/s to km/h
    wind_speed_kmh = wind_speed_ms * 3.6

    # Wind chill formula (metric)
    wind_chill = (
        13.12 +
        0.6215 * temperature_celsius -
        11.37 * (wind_speed_kmh ** 0.16) +
        0.3965 * temperature_celsius * (wind_speed_kmh ** 0.16)
    )

    return wind_chill
