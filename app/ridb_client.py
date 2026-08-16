"""
Client for the RIDB (Recreation Information Database) API.

https://ridb.recreation.gov/docs
Endpoints/params verified against camply's implementation
(camply/config/api_config.py, camply/providers/recreation_dot_gov/recdotgov_provider.py).
"""

import httpx

from app.config import RIDB_API_KEY

RIDB_BASE_URL = "https://ridb.recreation.gov/api/v1"
CAMPGROUND_FACILITY_TYPE = "Campground"


def _headers() -> dict:
    return {"apikey": RIDB_API_KEY, "accept": "application/json"}


def _facility_summary(facility: dict) -> dict:
    return {
        "facility_id": facility.get("FacilityID"),
        "facility_name": facility.get("FacilityName"),
        "latitude": facility.get("FacilityLatitude"),
        "longitude": facility.get("FacilityLongitude"),
        "reservable": facility.get("Reservable", False),
        "facility_type": facility.get("FacilityTypeDescription"),
    }


def _search(params: dict) -> list[dict]:
    with httpx.Client(timeout=30) as client:
        response = client.get(
            f"{RIDB_BASE_URL}/facilities", headers=_headers(), params=params
        )
        response.raise_for_status()
        data = response.json()
    facilities = data.get("RECDATA", [])
    campgrounds = [
        f for f in facilities if f.get("FacilityTypeDescription") == CAMPGROUND_FACILITY_TYPE
    ]
    return [_facility_summary(f) for f in campgrounds]


def search_facilities_by_query(query: str, limit: int = 50) -> list[dict]:
    """Search campgrounds by free-text name (e.g. a park name like 'Yosemite')."""
    params = {"query": query, "activity": "CAMPING", "full": "true", "limit": limit}
    return _search(params)


def search_facilities_by_location(
    latitude: float, longitude: float, radius_miles: float = 50, limit: int = 50
) -> list[dict]:
    """Search campgrounds within a radius (miles) of a lat/long point."""
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "radius": radius_miles,
        "activity": "CAMPING",
        "full": "true",
        "limit": limit,
    }
    return _search(params)


def find_campgrounds(place: str) -> list[dict]:
    """
    Resolve a place/park name to a list of campgrounds.
    Tries a direct text search first (works for park names like 'Yosemite');
    callers should fall back to geocoding + search_facilities_by_location
    when this returns nothing (e.g. the place is a town/region, not a park name).
    """
    return search_facilities_by_query(place)
