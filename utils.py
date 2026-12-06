"""
Pure helper functions and formatting utilities for weather codes, US AQI categories,
and localized timestamps.
"""

from datetime import datetime
from typing import Optional

WMO_CODE_MAP: dict[int, tuple[str, str]] = {
    0: ("Clear sky", "☀️"),
    1: ("Mainly clear", "🌤️"),
    2: ("Partly cloudy", "⛅"),
    3: ("Overcast", "☁️"),
    45: ("Fog", "🌫️"),
    48: ("Depositing rime fog", "🌫️"),
    51: ("Light drizzle", "🌦️"),
    53: ("Moderate drizzle", "🌦️"),
    55: ("Dense drizzle", "🌧️"),
    56: ("Light freezing drizzle", "🌧️❄️"),
    57: ("Dense freezing drizzle", "🌧️❄️"),
    61: ("Slight rain", "🌧️"),
    63: ("Moderate rain", "🌧️"),
    65: ("Heavy rain", "⛈️"),
    66: ("Light freezing rain", "🌧️❄️"),
    67: ("Heavy freezing rain", "🌧️❄️"),
    71: ("Slight snow fall", "🌨️"),
    73: ("Moderate snow fall", "❄️"),
    75: ("Heavy snow fall", "❄️"),
    77: ("Snow grains", "🌨️"),
    80: ("Slight rain showers", "🌦️"),
    81: ("Moderate rain showers", "🌧️"),
    82: ("Violent rain showers", "⛈️"),
    85: ("Slight snow showers", "🌨️"),
    86: ("Heavy snow showers", "❄️"),
    95: ("Thunderstorm", "⛈️"),
    96: ("Thunderstorm with slight hail", "⛈️"),
    99: ("Thunderstorm with heavy hail", "⛈️"),
}


def decode_weather_code(code: Optional[int]) -> tuple[str, str]:
    """
    Convert a WMO weather interpretation code (0–99) into a human-readable
    description and a matching weather emoji.

    Args:
        code: Numeric WMO weather code returned by Open-Meteo.

    Returns:
        A tuple of (description, emoji), e.g., ("Partly cloudy", "⛅").
    """
    if code is None:
        return ("Unknown", "🌡️")

    try:
        numeric_code = int(code)
    except (TypeError, ValueError):
        return ("Unknown", "🌡️")

    if numeric_code in WMO_CODE_MAP:
        return WMO_CODE_MAP[numeric_code]

    # Fallback range matching for any unmapped intermediate WMO codes (0–99)
    if 0 <= numeric_code <= 19:
        return ("Fair / Haze", "🌤️")
    if 20 <= numeric_code <= 29:
        return ("Recent precipitation", "🌦️")
    if 30 <= numeric_code <= 39:
        return ("Duststorm or blowing snow", "💨")
    if 40 <= numeric_code <= 49:
        return ("Fog or ice fog", "🌫️")
    if 50 <= numeric_code <= 59:
        return ("Drizzle", "🌦️")
    if 60 <= numeric_code <= 69:
        return ("Rain", "🌧️")
    if 70 <= numeric_code <= 79:
        return ("Snow", "❄️")
    if 80 <= numeric_code <= 89:
        return ("Rain or snow showers", "🌦️")
    if 90 <= numeric_code <= 99:
        return ("Thunderstorm", "⛈️")

    return ("Unknown", "🌡️")


def categorize_aqi(aqi: Optional[int | float]) -> tuple[str, str]:
    """
    Classify a numeric US EPA AQI score into its standard health category
    and corresponding badge hex color.

    Args:
        aqi: Numeric US AQI value (0 to 500+).

    Returns:
        A tuple of (category_label, hex_color).
    """
    if aqi is None:
        return ("Unavailable", "#6C757D")

    try:
        value = float(aqi)
    except (TypeError, ValueError):
        return ("Unavailable", "#6C757D")

    if value < 0:
        return ("Unavailable", "#6C757D")
    if value <= 50:
        return ("Good", "#00E400")
    if value <= 100:
        return ("Moderate", "#FFFF00")
    if value <= 150:
        return ("Unhealthy for Sensitive Groups", "#FF7E00")
    if value <= 200:
        return ("Unhealthy", "#FF0000")
    if value <= 300:
        return ("Very Unhealthy", "#8F3F97")
    return ("Hazardous", "#7E0023")


def format_sun_time(iso_string: Optional[str]) -> str:
    """
    Convert an ISO-8601 timestamp string (e.g., '2026-12-07T06:58') into
    a clean 12-hour clock string (e.g., '06:58 AM').

    Args:
        iso_string: ISO-formatted datetime string in the target location's local timezone.

    Returns:
        Formatted time string ('HH:MM AM/PM'), or 'N/A' if parsing fails.
    """
    if not iso_string or not isinstance(iso_string, str):
        return "N/A"

    cleaned = iso_string.strip()
    try:
        parsed = datetime.fromisoformat(cleaned)
        return parsed.strftime("%I:%M %p")
    except ValueError:
        pass

    for fmt in ("%Y-%m-%dT%H:%M", "%Y-%m-%d %H:%M", "%Y-%m-%dT%H:%M:%S"):
        try:
            parsed = datetime.strptime(cleaned, fmt)
            return parsed.strftime("%I:%M %p")
        except ValueError:
            continue

    return "N/A"


def convert_temperature(temp_c: Optional[float | int], unit: str = "°C") -> Optional[float]:
    """
    Convert a Celsius temperature value to the requested display unit ('°C' or '°F').

    Args:
        temp_c: Temperature in degrees Celsius.
        unit: Target unit string ("°C" or "°F").

    Returns:
        Converted temperature rounded to 1 decimal place, or None if input is None.
    """
    if temp_c is None:
        return None

    try:
        numeric_temp = float(temp_c)
    except (TypeError, ValueError):
        return None

    if unit == "°F":
        return round((numeric_temp * 9.0 / 5.0) + 32.0, 1)

    return round(numeric_temp, 1)