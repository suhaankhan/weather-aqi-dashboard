"""
Streamlit frontend for the Weather & Air Quality Dashboard powered by Open-Meteo.
"""

from datetime import datetime
from typing import Any, Optional

import pandas as pd
import streamlit as st

from api import get_air_quality, get_coordinates, get_weather_data
from utils import categorize_aqi, decode_weather_code, format_sun_time

st.set_page_config(
    page_title="Weather & Air Quality Dashboard",
    page_icon="🌤️",
    layout="wide",
)


@st.cache_data(ttl=600, show_spinner=False)
def cached_get_coordinates(city_name: str) -> Optional[dict[str, Any]]:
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


def build_forecast_df(daily: dict[str, Any]) -> pd.DataFrame:
    """Transform Open-Meteo daily arrays into a display-ready DataFrame."""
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

        t_max = max_temps[idx] if idx < len(max_temps) else None
        t_min = min_temps[idx] if idx < len(min_temps) else None
        rain = rain_probs[idx] if idx < len(rain_probs) else None

        rows.append(
            {
                "Day / Date": day_label,
                "Condition": f"{emoji} {desc}",
                "Max Temp (°C)": round(float(t_max), 1) if t_max is not None else None,
                "Min Temp (°C)": round(float(t_min), 1) if t_min is not None else None,
                "Rain Chance (%)": int(rain) if rain is not None else 0,
            }
        )

    return pd.DataFrame(rows)


def main() -> None:
    st.title("🌤️ Weather & Air Quality Dashboard")

    if "selected_city" not in st.session_state:
        st.session_state.selected_city = "New Delhi"

    with st.form(key="city_search_form", clear_on_submit=False):
        col_input, col_btn = st.columns([4, 1])
        with col_input:
            city_input = st.text_input(
                "Search City",
                value=st.session_state.selected_city,
                placeholder="Enter city name (e.g., New Delhi, Mumbai, London, Tokyo)...",
                label_visibility="collapsed",
            )
        with col_btn:
            submitted = st.form_submit_button("Search", use_container_width=True, type="primary")

    if submitted:
        if city_input.strip():
            st.session_state.selected_city = city_input.strip()
        else:
            st.error("Please enter a valid city name.")
            st.stop()

    target_city = st.session_state.selected_city

    with st.spinner(f"Fetching weather and air quality for {target_city}..."):
        location = cached_get_coordinates(target_city)
        if not location:
            st.error(f"Could not find location '{target_city}'. Check the spelling and try again.")
            st.stop()

        lat = location["latitude"]
        lon = location["longitude"]
        timezone = location["timezone"]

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

    # --- Section 1: Current Weather ---
    condition_desc, condition_emoji = decode_weather_code(current_weather.get("weather_code"))
    st.subheader(f"📍 {location['name']}, {location['country']}")
    st.markdown(f"**Current Condition:** {condition_emoji} {condition_desc} &nbsp;|&nbsp; *Timezone: `{timezone}`*")

    temp = current_weather.get("temperature_2m")
    feels_like = current_weather.get("apparent_temperature")
    humidity = current_weather.get("relative_humidity_2m")
    wind_speed = current_weather.get("wind_speed_10m")

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Temperature", f"{temp} °C" if temp is not None else "N/A")
    m2.metric("Feels Like", f"{feels_like} °C" if feels_like is not None else "N/A")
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

        a1, a2, a3 = st.columns(3)
        a1.metric("US AQI", f"{int(us_aqi)}" if us_aqi is not None else "N/A")
        a2.metric("PM2.5", f"{pm2_5} µg/m³" if pm2_5 is not None else "N/A")
        a3.metric("PM10", f"{pm10} µg/m³" if pm10 is not None else "N/A")

    st.divider()

    # --- Section 3: 7-Day Forecast ---
    st.subheader("📅 7-Day Forecast")
    forecast_df = build_forecast_df(daily_weather)

    if forecast_df.empty:
        st.warning("No 7-day forecast records available.")
    else:
        st.dataframe(
            forecast_df,
            hide_index=True,
            use_container_width=True,
        )

        st.markdown("#### 🌡️ 7-Day Temperature Trend (°C)")
        chart_df = forecast_df.set_index("Day / Date")[["Max Temp (°C)", "Min Temp (°C)"]]
        st.line_chart(chart_df, use_container_width=True)


if __name__ == "__main__":
    main()