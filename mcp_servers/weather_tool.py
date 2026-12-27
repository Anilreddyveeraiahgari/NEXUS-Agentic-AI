import os
import sqlite3

from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

import httpx


QUOTA_DB = (
    Path(__file__).resolve().parents[1]
    / "data"
    / "external_quota.db"
)


def reserve_weather():
    QUOTA_DB.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    day = datetime.now(timezone.utc).date().isoformat()

    with closing(sqlite3.connect(QUOTA_DB, timeout=5)) as db:
        with db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS weather_usage (
                    day TEXT PRIMARY KEY,
                    calls INTEGER NOT NULL
                )
            """)

            cursor = db.execute("""
                INSERT INTO weather_usage(day, calls)
                VALUES (?, 1)
                ON CONFLICT(day)
                DO UPDATE SET calls = calls + 1
                WHERE calls < 25
            """, (day,))

            return cursor.rowcount == 1


def get_weather(
    city: str,
    country_code: str = "",
    unit: str = "celsius",
) -> dict:
    """
    Retrieve current weather and a three-day forecast.

    Use a public city name, optionally qualified by state
    or country, such as Dallas, Texas.
    Country code is optional, for example US or IN.
    Unit must be celsius or fahrenheit.
    Attribute results to Open-Meteo.
    Do not use this tool as an emergency weather alert service.
    """

    if os.getenv(
        "NEXUS_WEATHER_ENABLED", "false"
    ).lower() != "true":
        return {
            "status": "unavailable",
            "reason": "Weather integration is disabled.",
        }

    city = city.strip()
    country_code = country_code.strip().upper()

    if len(city) < 2 or len(city) > 100:
        return {"status": "invalid_location"}

    if country_code and (
        len(country_code) != 2
        or not country_code.isalpha()
    ):
        return {"status": "invalid_country_code"}

    if unit not in ("celsius", "fahrenheit"):
        return {"status": "invalid_temperature_unit"}

    try:
        if not reserve_weather():
            return {
                "status": "unavailable",
                "reason": "Daily weather lookup limit reached.",
            }

    except (sqlite3.Error, OSError):
        return {
            "status": "unavailable",
            "reason": "Weather quota service unavailable.",
        }

    params = {
        "name": city,
        "count": 5,
        "language": "en",
        "format": "json",
    }

    if country_code:
        params["countryCode"] = country_code

    try:
        geo_response = httpx.get(
            "https://geocoding-api.open-meteo.com/v1/search",
            params=params,
            timeout=10,
        )

        geo_response.raise_for_status()

        places = geo_response.json().get("results", [])

        if not places:
            return {"status": "location_not_found"}

        if len(places) > 1 and "," not in city:
            regions = {
                (p.get("admin1"), p.get("country"))
                for p in places
            }

            if len(regions) > 1:
                return {
                    "status": "clarification_required",
                    "locations": [
                        {
                            "city": p.get("name"),
                            "region": p.get("admin1"),
                            "country": p.get("country"),
                        }
                        for p in places
                    ],
                }

        location = places[0]

        weather_response = httpx.get(
            "https://api.open-meteo.com/v1/forecast",
            params={
                "latitude": location["latitude"],
                "longitude": location["longitude"],
                "current": (
                    "temperature_2m,relative_humidity_2m,"
                    "apparent_temperature,wind_speed_10m"
                ),
                "daily": (
                    "temperature_2m_max,"
                    "temperature_2m_min,"
                    "precipitation_probability_max"
                ),
                "forecast_days": 3,
                "temperature_unit": unit,
                "wind_speed_unit": (
                    "mph" if unit == "fahrenheit" else "kmh"
                ),
                "timezone": "auto",
            },
            timeout=15,
        )

        weather_response.raise_for_status()
        weather = weather_response.json()

        return {
            "status": "success",
            "location": {
                "city": location.get("name"),
                "region": location.get("admin1"),
                "country": location.get("country"),
            },
            "timezone": weather.get("timezone"),
            "current": weather.get("current"),
            "current_units": weather.get("current_units"),
            "forecast": weather.get("daily"),
            "forecast_units": weather.get("daily_units"),
            "source": "Open-Meteo",
            "source_url": "https://open-meteo.com/",
            "geocoding_source": "GeoNames via Open-Meteo",
        }

    except (
        httpx.HTTPError,
        ValueError,
        KeyError,
        TypeError,
    ):
        return {
            "status": "unavailable",
            "reason": "Weather service request failed.",
        }

# NEXUS WEATHER CACHE

import os

try:
    from .public_cache import cached_public_data
except ImportError:
    from public_cache import cached_public_data

get_weather = cached_public_data(
    ttl=300,
    enabled=lambda: os.getenv(
        "NEXUS_WEATHER_ENABLED", ""
    ).lower() in {"true", "1", "yes", "on"}
)(get_weather)
