# weather-aqi-dashboard

A small Streamlit web app for checking live weather, US EPA air quality, and a 7-day forecast using the Open-Meteo APIs.

## Files

- `app.py` — Streamlit UI, session state, and caching
- `api.py` — Open-Meteo geocoding, weather, and air quality requests
- `utils.py` — WMO weather code mapping, AQI categories, unit conversion, and dynamic CSS backgrounds

## Setup

```bash
git clone [https://github.com/suhaankhan/weather-aqi-dashboard.git](https://github.com/suhaankhan/weather-aqi-dashboard.git)
cd weather-aqi-dashboard
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

## Notes
- Uses Open-Meteo's free endpoints (no API key required).
- Supports `City, Country` and space-separated queries (e.g., `Kerala India`) with population-ranked disambiguation when multiple places share a name.

