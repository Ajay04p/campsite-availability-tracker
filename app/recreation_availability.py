"""
Client for recreation.gov's campground month-availability endpoint.

This isn't officially documented as a public API, but it's the same endpoint
recreation.gov's own website calls, requires no API key, and is what tools
like camply rely on. Endpoint/params/status-string constants verified against
camply's implementation (camply/config/api_config.py, recdotgov_camps.py).
"""

import time
from datetime import date, datetime, timedelta

import httpx

AVAILABILITY_URL = "https://www.recreation.gov/api/camps/availability/campground"
BOOKING_URL = "https://www.recreation.gov/camping/campsites"

# Anything not "Available" means the site can't be booked for that day.
UNAVAILABLE_STATUSES = {
    "Reserved",
    "Not Available",
    "Not Reservable",
    "Not Reservable Management",
    "Not Available Cutoff",
    "Lottery",
    "Open",
    "NYR",
    "Closed",
}
AVAILABLE_STATUS = "Available"

_HEADERS = {
    "Accept-Encoding": "gzip, deflate, br",
    "Accept-Language": "en-US,en;q=0.9",
    "Cache-Control": "max-age=0",
    "Connection": "keep-alive",
    "Upgrade-Insecure-Requests": "1",
    "Referer": "https://www.recreation.gov/",
    "User-Agent": (
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    ),
}

# facility_id -> {"fetched_at": float, "data": dict}, keyed further by (facility_id, year, month)
_CACHE: dict[tuple[str, int, int], tuple[float, dict]] = {}
_CACHE_TTL_SECONDS = 300


def _month_start(year: int, month: int) -> str:
    return f"{year:04d}-{month:02d}-01T00:00:00.000Z"


def get_month_availability(facility_id: str, year: int, month: int) -> dict:
    """Fetch raw per-site, per-day availability for one calendar month."""
    cache_key = (facility_id, year, month)
    cached = _CACHE.get(cache_key)
    if cached and (time.time() - cached[0]) < _CACHE_TTL_SECONDS:
        return cached[1]

    with httpx.Client(timeout=30) as client:
        response = client.get(
            f"{AVAILABILITY_URL}/{facility_id}/month",
            headers=_HEADERS,
            params={"start_date": _month_start(year, month)},
        )
        response.raise_for_status()
        data = response.json()

    _CACHE[cache_key] = (time.time(), data)
    return data


def _months_between(start: date, end: date) -> list[tuple[int, int]]:
    months = []
    cursor = date(start.year, start.month, 1)
    while cursor <= end:
        months.append((cursor.year, cursor.month))
        if cursor.month == 12:
            cursor = date(cursor.year + 1, 1, 1)
        else:
            cursor = date(cursor.year, cursor.month + 1, 1)
    return months


def get_available_sites(facility_id: str, start_date: date, end_date: date) -> list[dict]:
    """
    Return campsites available for every day in [start_date, end_date).
    Each result: {"campsite_id": str, "site_name": str, "booking_url": str}
    """
    required_days = {
        start_date + timedelta(days=i)
        for i in range((end_date - start_date).days)
    }
    if not required_days:
        required_days = {start_date}

    per_site_available_days: dict[str, set[date]] = {}
    site_names: dict[str, str] = {}

    for year, month in _months_between(start_date, end_date):
        month_data = get_month_availability(facility_id, year, month)
        campsites = month_data.get("campsites", {})
        for campsite_id, site_data in campsites.items():
            site_names[campsite_id] = site_data.get("site", campsite_id)
            availabilities = site_data.get("availabilities", {})
            for day_str, status in availabilities.items():
                if status != AVAILABLE_STATUS:
                    continue
                day = datetime.fromisoformat(day_str.replace("Z", "+00:00")).date()
                per_site_available_days.setdefault(campsite_id, set()).add(day)

    results = []
    for campsite_id, available_days in per_site_available_days.items():
        if required_days.issubset(available_days):
            results.append(
                {
                    "campsite_id": campsite_id,
                    "site_name": site_names.get(campsite_id, campsite_id),
                    "booking_url": f"{BOOKING_URL}/{campsite_id}",
                }
            )
    return results
