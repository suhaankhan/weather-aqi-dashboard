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
    Resolve a location name into up to 5 matching geographic locations via Open-Meteo Geocoding API.
    Supports 'City, Country', 'City Country' (no comma), and single-word queries.
    """
    if not city_name or not city_name.strip():
        return []

    cleaned_query = city_name.strip()

    def _query_open_meteo(search_term: str, count: int = 20) -> list[dict[str, Any]]:
        params = {
            "name": search_term,
            "count": count,
            "language": "en",
            "format": "json",
        }
        try:
            response = requests.get(GEOCODING_URL, params=params, timeout=DEFAULT_TIMEOUT)
            response.raise_for_status()
            payload = response.json()
            return payload.get("results") or []
        except (requests.RequestException, ValueError):
            return []

    results = _query_open_meteo(cleaned_query, count=20)

    # 1. Handle space-separated "place country" queries without a comma (e.g., "kerala india")
    if not results and "," not in cleaned_query and " " in cleaned_query:
        parts = cleaned_query.rsplit(" ", 1)
        comma_variant = f"{parts[0]}, {parts[1]}"
        results = _query_open_meteo(comma_variant, count=20)

    # 2. Fallback for single-word queries where top hits are tiny foreign hamlets
    if "," not in cleaned_query and " " not in cleaned_query:
        max_pop = max((item.get("population") or 0 for item in results), default=0)
        if max_pop < 5000:
            india_results = _query_open_meteo(f"{cleaned_query}, India", count=10)
            seen_ids = {item.get("id") for item in results}
            for item in india_results:
                if item.get("id") not in seen_ids:
                    results.append(item)

    results.sort(key=lambda item: item.get("population") or 0, reverse=True)

    matches: list[dict[str, Any]] = []
    for item in results[:5]:
        latitude = item.get("latitude")
        longitude = item.get("longitude")
        if latitude is None or longitude is None:
            continue

        matches.append(
            {
                "latitude": float(latitude),
                "longitude": float(longitude),
                "name": item.get("name", cleaned_query),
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
        "is_day",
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