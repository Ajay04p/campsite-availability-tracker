"""
Sends availability alert emails via the Resend API.
https://resend.com/docs/api-reference/emails/send-email
"""

from datetime import date

import httpx

from app.config import RESEND_API_KEY, RESEND_FROM_EMAIL

RESEND_URL = "https://api.resend.com/emails"


def send_availability_email(
    to: str, facility_name: str, start_date: date, end_date: date, booking_url: str
) -> None:
    subject = f"Campsite opened up: {facility_name}"
    html = f"""
    <p>A site at <strong>{facility_name}</strong> just became available for your
    watched dates: <strong>{start_date.isoformat()} to {end_date.isoformat()}</strong>.</p>
    <p><a href="{booking_url}">Book it now on Recreation.gov</a> — cancellations get
    snapped up fast.</p>
    """
    payload = {
        "from": RESEND_FROM_EMAIL,
        "to": [to],
        "subject": subject,
        "html": html,
    }
    headers = {"Authorization": f"Bearer {RESEND_API_KEY}"}
    with httpx.Client(timeout=15) as client:
        response = client.post(RESEND_URL, headers=headers, json=payload)
        response.raise_for_status()
