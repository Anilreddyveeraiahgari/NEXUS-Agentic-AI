import os
import re
import json
import sqlite3

from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import (
    Request,
    build_opener,
    HTTPRedirectHandler,
)

if __package__:
    from .web_search_tool import web_search
else:
    from web_search_tool import web_search


QUOTA_DB = (
    Path(__file__).resolve().parents[1]
    / "data"
    / "external_quota.db"
)


class NoRedirect(HTTPRedirectHandler):

    def redirect_request(self, *args, **kwargs):
        return None


def reserve_flight():
    QUOTA_DB.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    day = datetime.now(timezone.utc).date().isoformat()

    with closing(sqlite3.connect(QUOTA_DB, timeout=5)) as db:

        db.execute("""
            CREATE TABLE IF NOT EXISTS flight_usage (
                day TEXT PRIMARY KEY,
                calls INTEGER NOT NULL
            )
        """)

        db.execute("BEGIN IMMEDIATE")

        daily = db.execute(
            """
            SELECT COALESCE(SUM(calls), 0)
            FROM flight_usage
            WHERE day = ?
            """,
            (day,),
        ).fetchone()[0]

        monthly = db.execute(
            """
            SELECT COALESCE(SUM(calls), 0)
            FROM flight_usage
            WHERE day LIKE ?
            """,
            (day[:7] + "%",),
        ).fetchone()[0]

        if daily >= 3 or monthly >= 60:
            db.rollback()
            return False

        db.execute("""
            INSERT INTO flight_usage(day, calls)
            VALUES (?, 1)
            ON CONFLICT(day)
            DO UPDATE SET calls = calls + 1
        """, (day,))

        db.commit()
        return True


def get_flight_info(
    flight_number: str = "",
    departure_iata: str = "",
    arrival_iata: str = "",
) -> dict:
    """
    Retrieve current flight information using AviationStack.
    Provide a flight number, such as AA100,
    or both departure and arrival airport IATA codes.
    This does not provide fares, booking availability
    or future-date ticket searches.
    """

    key = os.getenv("AVIATIONSTACK_API_KEY", "").strip()

    if not key:
        return {
            "status": "unavailable",
            "reason": "Flight API key is not configured.",
        }

    flight_number = flight_number.upper().replace(" ", "")
    departure_iata = departure_iata.strip().upper()
    arrival_iata = arrival_iata.strip().upper()

    if flight_number and not re.fullmatch(
        r"[A-Z0-9]{2}\d{1,4}[A-Z]?",
        flight_number,
    ):
        return {"status": "invalid_flight_number"}

    for code in (departure_iata, arrival_iata):
        if code and not re.fullmatch(r"[A-Z]{3}", code):
            return {"status": "invalid_airport_code"}

    if not flight_number and not (
        departure_iata and arrival_iata
    ):
        return {"status": "clarification_required"}

    params = {
        "access_key": key,
        "limit": 5,
    }

    if flight_number:
        params["flight_iata"] = flight_number

    if departure_iata:
        params["dep_iata"] = departure_iata

    if arrival_iata:
        params["arr_iata"] = arrival_iata

    try:
        if not reserve_flight():
            return {
                "status": "unavailable",
                "reason": "Flight lookup quota reached.",
            }

        url = (
            "https://api.aviationstack.com/v1/flights?"
            + urlencode(params)
        )

        request = Request(
            url,
            headers={"Accept": "application/json"},
        )

        opener = build_opener(NoRedirect())

        with opener.open(request, timeout=15) as response:
            raw = response.read(1048577)

        if len(raw) > 1048576:
            return {"status": "response_too_large"}

        data = json.loads(raw)

        if "error" in data:
            return {
                "status": "unavailable",
                "reason": "Flight provider rejected the request.",
            }

        flights = []

        for item in data.get("data", [])[:5]:
            departure = item.get("departure") or {}
            arrival = item.get("arrival") or {}
            airline = item.get("airline") or {}
            flight = item.get("flight") or {}

            flights.append({
                "flight_number": flight.get("iata"),
                "airline": airline.get("name"),
                "date": item.get("flight_date"),
                "status": item.get("flight_status"),
                "departure_airport": departure.get("airport"),
                "departure_scheduled": departure.get("scheduled"),
                "arrival_airport": arrival.get("airport"),
                "arrival_scheduled": arrival.get("scheduled"),
                "departure_delay_minutes": departure.get("delay"),
            })

        return {
            "status": "success" if flights else "no_results",
            "provider": "AviationStack",
            "source_url": "https://aviationstack.com/",
            "flights": flights,
        }

    except (
        OSError,
        ValueError,
        TypeError,
        sqlite3.Error,
    ):
        return {
            "status": "unavailable",
            "reason": "Flight information temporarily unavailable.",
        }


def search_hotels(
    destination: str,
    preferences: str = "",
) -> dict:
    """
    Discover hotel recommendations through public web search.
    Provide a city and optional hotel preferences.
    Results do not confirm room availability or booking prices.
    """

    destination = destination.strip()
    preferences = preferences.strip()

    if not destination or len(destination) > 100:
        return {"status": "invalid_destination"}

    if len(preferences) > 150:
        return {"status": "invalid_preferences"}

    query = (
        f"Hotels in {destination}. "
        f"Preferences: {preferences}. "
        "Hotel websites, locations and amenities."
    )

    result = web_search(query)

    result["hotel_notice"] = (
        "Web-based hotel discovery only. "
        "Verify prices and availability before booking."
    )

    return result


def plan_trip(
    destination: str,
    days: int = 3,
    country_code: str = "",
    preferences: str = "",
    flight_number: str = "",
    departure_iata: str = "",
    arrival_iata: str = "",
) -> dict:
    """
    Prepare a travel planning brief using weather,
    hotel discovery and optional flight information.

    Include the country or region in the destination
    when known. No bookings are performed.
    """

    if __package__:
        from .weather_tool import get_weather
    else:
        from weather_tool import get_weather

    if not destination.strip() or not 1 <= days <= 14:
        return {
            "status": "invalid_request",
            "reason": "Provide a destination and 1–14 travel days.",
        }

    weather = get_weather(
        city=destination,
        country_code=country_code,
    )

    hotels = search_hotels(
        destination=destination,
        preferences=preferences,
    )

    flights = {"status": "not_requested"}

    if flight_number or (
        departure_iata and arrival_iata
    ):
        flights = get_flight_info(
            flight_number=flight_number,
            departure_iata=departure_iata,
            arrival_iata=arrival_iata,
        )

    requested = [weather, hotels]

    if flights["status"] != "not_requested":
        requested.append(flights)

    successful = sum(
        item.get("status") == "success"
        for item in requested
    )

    status = (
        "success" if successful == len(requested)
        else "partial" if successful
        else "unavailable"
    )

    return {
        "status": status,
        "destination": destination,
        "days": days,
        "weather": weather,
        "hotels": hotels,
        "flights": flights,
        "notice": (
            "Weather is a current three-day forecast, "
            "not guaranteed weather for future travel dates. "
            "Hotel prices and room availability are unverified. "
            "No flight or hotel bookings are performed."
        ),
    }
