"""
API client for Open-Meteo Geocoding, Weather Forecast, and Air Quality endpoints.
"""

from typing import Any, Optional
import requests

GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
AIR_QUALITY_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"

DEFAULT_TIMEOUT = 10


def get_coordinates(city_name: str) -> Optional[dict[str, Any]]:
    """
    Resolve a city name into geographic coordinates and metadata via Open-Meteo Geocoding API.

    Args:
        city_name: Name of the city to search for (e.g., "New Delhi" or "London, UK").

    Returns:
        A dictionary containing latitude, longitude, name, country, and timezone,
        or None if no matching location is found or an error occurs.
    """
    if not city_name or not city_name.strip():
        return None

    params = {
        "name": city_name.strip(),
        "count": 1,
        "language": "en",
        "format": "json",
    }

    try:
        response = requests.get(GEOCODING_URL, params=params, timeout=DEFAULT_TIMEOUT)
        response.raise_for_status()
        payload = response.json()
    except (requests.RequestException, ValueError):
        return None

    results = payload.get("results")
    if not results:
        return None

    top_match = results[0]
    latitude = top_match.get("latitude")
    longitude = top_match.get("longitude")

    if latitude is None or longitude is None:
        return None

    return {
        "latitude": float(latitude),
        "longitude": float(longitude),
        "name": top_match.get("name", city_name.strip()),
        "country": top_match.get("country", "Unknown"),
        "timezone": top_match.get("timezone", "auto"),
    }


def get_weather_data(lat: float, lon: float, timezone: str = "auto") -> Optional[dict[str, Any]]:
    """
    Fetch current weather conditions and a 7-day daily forecast from Open-Meteo.

    Args:
        lat: Latitude in WGS84 decimal degrees.
        lon: Longitude in WGS84 decimal degrees.
        timezone: IANA timezone string (e.g., "Asia/Kolkata") or "auto".

    Returns:
        Parsed JSON dictionary containing 'current', 'current_units', 'daily',
        and 'daily_units' sections, or None if the request fails.
    """
    current_vars = [
        "temperature_2m",
        "apparent_temperature",
        "relative_humidity_2m",
        "wind_speed_10m",
        "weather_code",
    ]
    daily_vars = [
        "weather_code",
        "temperature_2m_max",
        "temperature_2m_min",
        "precipitation_probability_max",
        "sunrise",
        "sunset",
    ]

    params = {
        "latitude": lat,
        "longitude": lon,
        "current": ",".join(current_vars),
        "daily": ",".join(daily_vars),
        "timezone": timezone or "auto",
        "forecast_days": 7,
    }

    try:
        response = requests.get(FORECAST_URL, params=params, timeout=DEFAULT_TIMEOUT)
        response.raise_for_status()
        payload = response.json()
    except (requests.RequestException, ValueError):
        return None

    if "current" not in payload or "daily" not in payload:
        return None

    return payload


def get_air_quality(lat: float, lon: float) -> Optional[dict[str, Any]]:
    """
    Fetch current air quality metrics (US AQI, PM2.5, PM10) from Open-Meteo Air Quality API.

    Args:
        lat: Latitude in WGS84 decimal degrees.
        lon: Longitude in WGS84 decimal degrees.

    Returns:
        Parsed JSON dictionary containing 'current' and 'current_units' air quality data,
        or None if the request fails.
    """
    current_vars = [
        "us_aqi",
        "pm2_5",
        "pm10",
    ]

    params = {
        "latitude": lat,
        "longitude": lon,
        "current": ",".join(current_vars),
        "timezone": "auto",
    }

    try:
        response = requests.get(AIR_QUALITY_URL, params=params, timeout=DEFAULT_TIMEOUT)
        response.raise_for_status()
        payload = response.json()
    except (requests.RequestException, ValueError):
        return None

    if "current" not in payload:
        return None

    return payload