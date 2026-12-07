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


def get_weather_theme_css(weather_code: Optional[int], is_day: Optional[int] = 1) -> str:
    """
    Generate dynamic CSS with animated sky elements (sun, clouds, rain, snow, stars)
    based on WMO weather code and local day/night status.
    """
    code = int(weather_code) if weather_code is not None else 0
    daytime = bool(is_day) if is_day is not None else True

    # Classify weather group
    is_rain = code in {51, 53, 55, 56, 57, 61, 63, 65, 66, 67, 80, 81, 82, 95, 96, 99}
    is_snow = code in {71, 73, 75, 77, 85, 86}
    is_cloudy = code in {2, 3, 45, 48}
    is_partly_cloudy = code == 1

    # Select sky gradient & text theme
    if not daytime:
        bg_gradient = "linear-gradient(135deg, #090d16 0%, #141e30 50%, #243b55 100%)"
        text_color = "#F8FAFC"
        card_bg = "rgba(15, 23, 42, 0.65)"
    elif is_rain:
        bg_gradient = "linear-gradient(135deg, #2c3e50 0%, #4ca1af 100%)"
        text_color = "#F8FAFC"
        card_bg = "rgba(15, 23, 42, 0.55)"
    elif is_snow:
        bg_gradient = "linear-gradient(135deg, #83a4d4 0%, #b6fbff 100%)"
        text_color = "#0F172A"
        card_bg = "rgba(255, 255, 255, 0.68)"
    elif is_cloudy:
        bg_gradient = "linear-gradient(135deg, #606c88 0%, #8e9eab 50%, #bdc3c7 100%)"
        text_color = "#F8FAFC"
        card_bg = "rgba(15, 23, 42, 0.45)"
    else:
        bg_gradient = "linear-gradient(135deg, #1e90ff 0%, #56ccf2 55%, #a8edea 100%)"
        text_color = "#0F172A"
        card_bg = "rgba(255, 255, 255, 0.68)"

    # Build animated background HTML layer (NO leading spaces so Markdown doesn't treat it as a code block)
    sky_parts: list[str] = []

    # Glowing Sun (Clear or Partly Cloudy Day)
    if daytime and not is_rain and not is_cloudy and not is_snow:
        sky_parts.append('<div class="live-sun"></div>')

    # Twinkling Stars & Moon Glow (Night)
    if not daytime:
        sky_parts.append('<div class="live-moon"></div>')
        sky_parts.extend(f'<div class="star s{i}"></div>' for i in range(1, 7))

    # Drifting Clouds (Partly cloudy, overcast, rain, or snow)
    if is_partly_cloudy or is_cloudy or is_rain or is_snow:
        sky_parts.extend(f'<div class="live-cloud c{i}"></div>' for i in range(1, 4))

    # Falling Raindrops
    if is_rain:
        sky_parts.extend(
            f'<div class="raindrop" style="left: {i * 7 + 3}%; animation-delay: {(i % 5) * 0.25}s;"></div>'
            for i in range(14)
        )

    # Falling Snowflakes
    if is_snow:
        sky_parts.extend(
            f'<div class="snowflake" style="left: {i * 8 + 4}%; animation-delay: {(i % 4) * 0.6}s;">❄</div>'
            for i in range(12)
        )

    sky_elements = "".join(sky_parts)

    css_block = f"""<style>
.stApp {{
    background: {bg_gradient} !important;
    color: {text_color} !important;
    transition: background 1s ease;
}}
header[data-testid="stHeader"] {{
    background: transparent !important;
}}
.stApp > div:first-child {{
    position: relative;
    z-index: 1;
}}
div[data-testid="stMetric"] {{
    background: {card_bg};
    backdrop-filter: blur(10px);
    -webkit-backdrop-filter: blur(10px);
    padding: 14px 18px;
    border-radius: 14px;
    border: 1px solid rgba(255, 255, 255, 0.22);
    box-shadow: 0 4px 20px rgba(0, 0, 0, 0.08);
}}
div[data-testid="stMetric"] label,
div[data-testid="stMetric"] div[data-testid="stMetricValue"],
.stMarkdown, h1, h2, h3, h4 {{
    color: {text_color} !important;
}}
.weather-sky-layer {{
    position: fixed;
    top: 0;
    left: 0;
    width: 100vw;
    height: 100vh;
    overflow: hidden;
    pointer-events: none;
    z-index: 0;
}}
.live-sun {{
    position: absolute;
    top: 6%;
    right: 8%;
    width: 110px;
    height: 110px;
    border-radius: 50%;
    background: radial-gradient(circle, #fff7ad 15%, #ffd200 55%, rgba(255, 179, 0, 0) 75%);
    box-shadow: 0 0 65px 25px rgba(255, 223, 0, 0.55);
    animation: sunPulse 5s ease-in-out infinite alternate;
}}
@keyframes sunPulse {{
    0% {{ transform: scale(1); opacity: 0.9; }}
    100% {{ transform: scale(1.12); opacity: 1; }}
}}
.live-moon {{
    position: absolute;
    top: 7%;
    right: 9%;
    width: 75px;
    height: 75px;
    border-radius: 50%;
    background: radial-gradient(circle at 30% 30%, #ffffff, #cbd5e1);
    box-shadow: 0 0 40px 12px rgba(226, 232, 240, 0.35);
}}
.star {{
    position: absolute;
    width: 3px;
    height: 3px;
    background: #ffffff;
    border-radius: 50%;
    animation: twinkle 3s infinite ease-in-out alternate;
}}
.s1 {{ top: 12%; left: 15%; animation-delay: 0.2s; }}
.s2 {{ top: 20%; left: 42%; animation-delay: 1.1s; }}
.s3 {{ top: 8%; left: 68%; animation-delay: 0.7s; }}
.s4 {{ top: 28%; left: 25%; animation-delay: 1.8s; }}
.s5 {{ top: 16%; left: 82%; animation-delay: 0.5s; }}
.s6 {{ top: 32%; left: 60%; animation-delay: 1.4s; }}
@keyframes twinkle {{
    0% {{ opacity: 0.2; transform: scale(0.8); }}
    100% {{ opacity: 1; transform: scale(1.4); }}
}}
.live-cloud {{
    position: absolute;
    background: rgba(255, 255, 255, 0.38);
    border-radius: 100px;
    filter: blur(4px);
}}
.live-cloud::before, .live-cloud::after {{
    content: "";
    position: absolute;
    background: inherit;
    border-radius: 50%;
}}
.c1 {{
    top: 12%;
    left: -220px;
    width: 210px;
    height: 62px;
    animation: driftCloud 38s linear infinite;
}}
.c1::before {{ width: 95px; height: 95px; top: -45px; left: 32px; }}
.c1::after {{ width: 70px; height: 70px; top: -30px; left: 105px; }}
.c2 {{
    top: 26%;
    left: -280px;
    width: 260px;
    height: 72px;
    opacity: 0.75;
    animation: driftCloud 52s linear infinite 9s;
}}
.c2::before {{ width: 115px; height: 115px; top: -55px; left: 45px; }}
.c2::after {{ width: 85px; height: 85px; top: -35px; left: 135px; }}
.c3 {{
    top: 42%;
    left: -180px;
    width: 170px;
    height: 52px;
    opacity: 0.6;
    animation: driftCloud 44s linear infinite 20s;
}}
.c3::before {{ width: 80px; height: 80px; top: -38px; left: 25px; }}
@keyframes driftCloud {{
    0% {{ transform: translateX(0); }}
    100% {{ transform: translateX(calc(100vw + 350px)); }}
}}
.raindrop {{
    position: absolute;
    top: -30px;
    width: 2px;
    height: 22px;
    background: linear-gradient(to bottom, rgba(255,255,255,0), rgba(255,255,255,0.65));
    animation: rainFall 1.1s linear infinite;
}}
@keyframes rainFall {{
    0% {{ transform: translateY(-30px) rotate(12deg); opacity: 0; }}
    20% {{ opacity: 1; }}
    100% {{ transform: translateY(105vh) rotate(12deg); opacity: 0.3; }}
}}
.snowflake {{
    position: absolute;
    top: -30px;
    color: #ffffff;
    font-size: 1.2rem;
    opacity: 0.85;
    animation: snowFall 6s linear infinite;
}}
@keyframes snowFall {{
    0% {{ transform: translateY(-30px) translateX(0); }}
    50% {{ transform: translateY(50vh) translateX(20px); }}
    100% {{ transform: translateY(105vh) translateX(-15px); }}
}}
</style>
<div class="weather-sky-layer">{sky_elements}</div>"""

    return css_block