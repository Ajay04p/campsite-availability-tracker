"""
CRUD against the campsite_watches table, and the periodic re-check logic
that drives email alerts. Uses the Supabase service role key, so this
module must only ever be called from server-side code.
"""

from datetime import date, datetime, timezone

from supabase import Client, create_client

from app import recreation_availability
from app.config import SUPABASE_SERVICE_ROLE_KEY, SUPABASE_URL
from app.email_alerts import send_availability_email

TABLE = "campsite_watches"

_client: Client | None = None


def get_client() -> Client:
    global _client
    if _client is None:
        _client = create_client(SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY)
    return _client


def create_watch(
    facility_id: str,
    facility_name: str,
    start_date: date,
    end_date: date,
    email: str,
    campsite_id: str | None = None,
) -> dict:
    row = {
        "facility_id": facility_id,
        "facility_name": facility_name,
        "campsite_id": campsite_id,
        "start_date": start_date.isoformat(),
        "end_date": end_date.isoformat(),
        "email": email,
        "status": "active",
    }
    response = get_client().table(TABLE).insert(row).execute()
    return response.data[0]


def list_watches(email: str | None = None) -> list[dict]:
    query = get_client().table(TABLE).select("*").order("created_at", desc=True)
    if email:
        query = query.eq("email", email)
    return query.execute().data


def cancel_watch(watch_id: str) -> None:
    get_client().table(TABLE).update({"status": "cancelled"}).eq("id", watch_id).execute()


def _mark_notified(watch_id: str) -> None:
    get_client().table(TABLE).update(
        {"status": "notified", "notified_at": datetime.now(timezone.utc).isoformat()}
    ).eq("id", watch_id).execute()


def check_active_watches() -> int:
    """
    Re-check every active watch against live availability. Sends an email
    and flips status to 'notified' the moment a watched date range opens up.
    Returns the number of notifications sent (useful for logging/tests).
    """
    active = get_client().table(TABLE).select("*").eq("status", "active").execute().data
    notified_count = 0

    for watch in active:
        start = date.fromisoformat(watch["start_date"])
        end = date.fromisoformat(watch["end_date"])
        available_sites = recreation_availability.get_available_sites(
            watch["facility_id"], start, end
        )
        if watch.get("campsite_id"):
            available_sites = [
                s for s in available_sites if s["campsite_id"] == watch["campsite_id"]
            ]
        if not available_sites:
            continue

        send_availability_email(
            to=watch["email"],
            facility_name=watch["facility_name"],
            start_date=start,
            end_date=end,
            booking_url=available_sites[0]["booking_url"],
        )
        _mark_notified(watch["id"])
        notified_count += 1

    return notified_count
