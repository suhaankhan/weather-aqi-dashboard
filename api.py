"""
API client for Open-Meteo Geocoding, Weather Forecast, and Air Quality endpoints.
"""

from typing import Any, Optional
import requests

GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
AIR_QUALITY_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"

DEFAULT_TIMEOUT = 10


def get_coordinates(city_name: str) -> list[dict[str, Any]]:
    """
    Resolve a city name into up to 5 matching geographic locations via Open-Meteo Geocoding API.

    Args:
        city_name: Name of the city to search for (e.g., "Hyderabad" or "Springfield").

    Returns:
        A list of location dictionaries containing latitude, longitude, name, admin1,
        country, and timezone. Returns an empty list if no matches are found or an error occurs.
    """
    if not city_name or not city_name.strip():
        return []

    params = {
        "name": city_name.strip(),
        "count": 5,
        "language": "en",
        "format": "json",
    }

    try:
        response = requests.get(GEOCODING_URL, params=params, timeout=DEFAULT_TIMEOUT)
        response.raise_for_status()
        payload = response.json()
    except (requests.RequestException, ValueError):
        return []

    results = payload.get("results") or []
    matches: list[dict[str, Any]] = []

    for item in results:
        latitude = item.get("latitude")
        longitude = item.get("longitude")
        if latitude is None or longitude is None:
            continue

        matches.append(
            {
                "latitude": float(latitude),
                "longitude": float(longitude),
                "name": item.get("name", city_name.strip()),
                "admin1": item.get("admin1", ""),
                "country": item.get("country", "Unknown"),
                "timezone": item.get("timezone", "auto"),
            }
        )

    return matches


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