"""
Streamlit frontend for the Weather & Air Quality Dashboard powered by Open-Meteo.
"""

from datetime import datetime
from typing import Any, Optional

import pandas as pd
import streamlit as st

from api import get_air_quality, get_coordinates, get_weather_data
from utils import (
    categorize_aqi,
    convert_temperature,
    decode_weather_code,
    format_sun_time,
    get_weather_theme_css,
)

st.set_page_config(
    page_title="Weather & Air Quality Dashboard",
    page_icon="🌤️",
    layout="wide",
)


@st.cache_data(ttl=600, show_spinner=False)
def cached_get_coordinates(city_name: str) -> list[dict[str, Any]]:
    return get_coordinates(city_name)


@st.cache_data(ttl=600, show_spinner=False)
def cached_get_weather(lat: float, lon: float, timezone: str) -> Optional[dict[str, Any]]:
    return get_weather_data(lat, lon, timezone)


@st.cache_data(ttl=600, show_spinner=False)
def cached_get_air_quality(lat: float, lon: float) -> Optional[dict[str, Any]]:
    return get_air_quality(lat, lon)


def get_badge_text_color(hex_bg: str) -> str:
    """Return dark text for bright badge backgrounds and white text for dark ones."""
    bright_backgrounds = {"#00E400", "#FFFF00", "#FF7E00"}
    return "#111111" if hex_bg.upper() in bright_backgrounds else "#FFFFFF"


def build_forecast_df(daily: dict[str, Any], temp_unit: str = "°C") -> pd.DataFrame:
    """Transform Open-Meteo daily arrays into a display-ready DataFrame in the chosen unit."""
    dates = daily.get("time", [])
    codes = daily.get("weather_code", [])
    max_temps = daily.get("temperature_2m_max", [])
    min_temps = daily.get("temperature_2m_min", [])
    rain_probs = daily.get("precipitation_probability_max", [])

    rows = []
    for idx, date_str in enumerate(dates):
        try:
            dt = datetime.strptime(date_str, "%Y-%m-%d")
            day_label = dt.strftime("%a, %d %b")
        except ValueError:
            day_label = date_str

        code = codes[idx] if idx < len(codes) else None
        desc, emoji = decode_weather_code(code)

        t_max = convert_temperature(max_temps[idx] if idx < len(max_temps) else None, temp_unit)
        t_min = convert_temperature(min_temps[idx] if idx < len(min_temps) else None, temp_unit)
        rain = rain_probs[idx] if idx < len(rain_probs) else None

        rows.append(
            {
                "Day / Date": day_label,
                "Condition": f"{emoji} {desc}",
                f"Max Temp ({temp_unit})": t_max,
                f"Min Temp ({temp_unit})": t_min,
                "Rain Chance (%)": int(rain) if rain is not None else 0,
            }
        )

    return pd.DataFrame(rows)


def format_location_label(loc: dict[str, Any]) -> str:
    """Format a geocoding result cleanly for disambiguation dropdowns."""
    parts = [loc.get("name", "")]
    if loc.get("admin1"):
        parts.append(loc["admin1"])
    if loc.get("country"):
        parts.append(loc["country"])
    return ", ".join(p for p in parts if p)


def main() -> None:
    st.title("🌤️ Weather & Air Quality Dashboard")

    # Sidebar temperature unit toggle (does not invalidate @st.cache_data)
    with st.sidebar:
        st.header("⚙️ Display Settings")
        temp_unit = st.radio(
            "Temperature Unit",
            options=["°C", "°F"],
            horizontal=True,
            index=0,
        )

    if "selected_city" not in st.session_state:
        st.session_state.selected_city = "New Delhi"

    if "city_query" not in st.session_state:
        st.session_state.city_query = "New Delhi"

    col_input, col_btn = st.columns([4, 1])
    with col_input:
        st.text_input(
            "Search City",
            key="city_query",
            placeholder="Enter city or state (e.g., New Delhi, Kochi, Kerala, India)...",
            label_visibility="collapsed",
        )
    with col_btn:
        st.button("Search", use_container_width=True, type="primary")

    target_city = st.session_state.city_query.strip()
    if not target_city:
        st.error("Please enter a valid city name.")
        st.stop()

    with st.spinner(f"Searching locations for '{target_city}'..."):
        locations = cached_get_coordinates(target_city)
        if not locations:
            st.error(f"Could not find location '{target_city}'. Check the spelling and try again.")
            st.stop()

    # Show disambiguation selectbox only when multiple matches are returned
    if len(locations) > 1:
        location_labels = [format_location_label(loc) for loc in locations]
        selected_idx = st.selectbox(
            f"Multiple matches found for '{target_city}'. Select the exact location:",
            options=range(len(locations)),
            format_func=lambda i: f"{location_labels[i]} ({locations[i]['latitude']:.2f}, {locations[i]['longitude']:.2f})",
            key=f"disambiguate_{target_city.lower()}",
        )
        location = locations[selected_idx]
    else:
        location = locations[0]

    lat = location["latitude"]
    lon = location["longitude"]
    timezone = location["timezone"]

    with st.spinner(f"Fetching weather and air quality for {location['name']}..."):
        weather_data = cached_get_weather(lat, lon, timezone)
        if not weather_data:
            st.error("Failed to retrieve weather forecast from Open-Meteo. Please try again later.")
            st.stop()

        aqi_data = cached_get_air_quality(lat, lon)
        if not aqi_data:
            st.error("Failed to retrieve air quality data from Open-Meteo. Please try again later.")
            st.stop()

    current_weather = weather_data.get("current", {})
    daily_weather = weather_data.get("daily", {})
    current_aqi = aqi_data.get("current", {})

    # Apply live animated weather background based on local weather code & day/night
    st.markdown(
        get_weather_theme_css(
            weather_code=current_weather.get("weather_code"),
            is_day=current_weather.get("is_day", 1),
        ),
        unsafe_allow_html=True,
    )

    # --- Section 1: Current Weather ---
    condition_desc, condition_emoji = decode_weather_code(current_weather.get("weather_code"))
    header_label = format_location_label(location)
    st.subheader(f"📍 {header_label}")
    st.markdown(f"**Current Condition:** {condition_emoji} {condition_desc} &nbsp;|&nbsp; *Timezone: `{timezone}`*")

    temp = convert_temperature(current_weather.get("temperature_2m"), temp_unit)
    feels_like = convert_temperature(current_weather.get("apparent_temperature"), temp_unit)
    humidity = current_weather.get("relative_humidity_2m")
    wind_speed = current_weather.get("wind_speed_10m")

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Temperature", f"{temp} {temp_unit}" if temp is not None else "N/A")
    m2.metric("Feels Like", f"{feels_like} {temp_unit}" if feels_like is not None else "N/A")
    m3.metric("Humidity", f"{humidity}%" if humidity is not None else "N/A")
    m4.metric("Wind Speed", f"{wind_speed} km/h" if wind_speed is not None else "N/A")

    st.divider()

    # --- Section 2: Sun & Air Quality ---
    col_sun, col_aqi = st.columns(2)

    with col_sun:
        st.subheader("🌅 Sun Schedule (Today)")
        sunrise_list = daily_weather.get("sunrise", [])
        sunset_list = daily_weather.get("sunset", [])

        sunrise_str = format_sun_time(sunrise_list[0]) if sunrise_list else "N/A"
        sunset_str = format_sun_time(sunset_list[0]) if sunset_list else "N/A"

        s1, s2 = st.columns(2)
        s1.metric("Sunrise", sunrise_str)
        s2.metric("Sunset", sunset_str)

    with col_aqi:
        st.subheader("🍃 Air Quality Index")
        us_aqi = current_aqi.get("us_aqi")
        pm2_5 = current_aqi.get("pm2_5")
        pm10 = current_aqi.get("pm10")

        aqi_label, badge_bg = categorize_aqi(us_aqi)
        badge_fg = get_badge_text_color(badge_bg)

        st.markdown(
            f"""
            <div style="margin-bottom: 12px;">
                <span style="
                    background-color: {badge_bg};
                    color: {badge_fg};
                    padding: 6px 14px;
                    border-radius: 16px;
                    font-weight: 700;
                    font-size: 0.95rem;
                    display: inline-block;
                ">
                    {aqi_label}
                </span>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # Safe numeric formatting to prevent TypeError/ValueError when remote regions return None
        try:
            aqi_display = f"{int(round(float(us_aqi)))}" if us_aqi is not None else "N/A"
        except (TypeError, ValueError):
            aqi_display = "N/A"

        try:
            pm2_5_display = f"{float(pm2_5):.1f} µg/m³" if pm2_5 is not None else "N/A"
        except (TypeError, ValueError):
            pm2_5_display = "N/A"

        try:
            pm10_display = f"{float(pm10):.1f} µg/m³" if pm10 is not None else "N/A"
        except (TypeError, ValueError):
            pm10_display = "N/A"

        a1, a2, a3 = st.columns(3)
        a1.metric("US AQI", aqi_display)
        a2.metric("PM2.5", pm2_5_display)
        a3.metric("PM10", pm10_display)

    st.divider()

    # --- Section 3: 7-Day Forecast ---
    st.subheader("📅 7-Day Forecast")
    forecast_df = build_forecast_df(daily_weather, temp_unit=temp_unit)

    if forecast_df.empty:
        st.warning("No 7-day forecast records available.")
    else:
        st.dataframe(
            forecast_df,
            hide_index=True,
            use_container_width=True,
        )

        st.markdown(f"#### 🌡️ 7-Day Temperature Trend ({temp_unit})")
        chart_df = forecast_df.set_index("Day / Date")[[f"Max Temp ({temp_unit})", f"Min Temp ({temp_unit})"]]
        st.line_chart(chart_df, use_container_width=True)


if __name__ == "__main__":
    main()