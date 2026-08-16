import os

from dotenv import load_dotenv

load_dotenv()

RIDB_API_KEY = os.environ.get("RIDB_API_KEY", "")
if not RIDB_API_KEY:
    raise RuntimeError(
        "RIDB_API_KEY is required (RIDB rejects unauthenticated requests). "
        "Get a free key at https://ridb.recreation.gov/landing/api-key and set it in .env"
    )

SUPABASE_URL = os.environ.get("SUPABASE_URL", "")
SUPABASE_SERVICE_ROLE_KEY = os.environ.get("SUPABASE_SERVICE_ROLE_KEY", "")

RESEND_API_KEY = os.environ.get("RESEND_API_KEY", "")
RESEND_FROM_EMAIL = os.environ.get("RESEND_FROM_EMAIL", "alerts@example.com")

WATCH_CHECK_INTERVAL_MINUTES = int(os.environ.get("WATCH_CHECK_INTERVAL_MINUTES", "15"))
