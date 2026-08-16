"""
Free geocoding via Nominatim (OpenStreetMap).
https://nominatim.org/release-docs/latest/api/Search/
Usage policy requires a descriptive User-Agent and caps at ~1 request/sec.
"""

import httpx

NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
USER_AGENT = "campsite-tracker/0.1 (personal project)"


def geocode_place(place: str) -> tuple[float, float] | None:
    """Return (latitude, longitude) for a free-text place name, or None if not found."""
    params = {"q": place, "format": "json", "limit": 1}
    with httpx.Client(timeout=10, headers={"User-Agent": USER_AGENT}) as client:
        response = client.get(NOMINATIM_URL, params=params)
        response.raise_for_status()
        results = response.json()
    if not results:
        return None
    return float(results[0]["lat"]), float(results[0]["lon"])
