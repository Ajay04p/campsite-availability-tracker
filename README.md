# Campsite Tracker

Search national park campsite availability by place and date, and watch a
fully-booked campground for cancellations — get emailed the moment a site
opens up.

## Data sources (all free)
- [RIDB](https://ridb.recreation.gov/docs) — official US gov API for campground metadata/search.
- Recreation.gov's public month-availability endpoint (same one their website uses).
- [Nominatim](https://nominatim.org/) (OpenStreetMap) — free geocoding fallback for place names that aren't park names.

## Setup

1. **RIDB API key** (required — RIDB rejects unauthenticated requests):
   register free at https://ridb.recreation.gov/landing/api-key

2. **Supabase**: apply the migration in `supabase_migration/` to your project
   (either paste it into the Supabase SQL editor, or if this repo is linked
   via the Supabase CLI: `supabase db push`). Then grab your project's
   `SUPABASE_URL` and `SUPABASE_SERVICE_ROLE_KEY` from Project Settings -> API.

3. **Resend**: create a free account at https://resend.com, verify a sender
   (their onboarding domain works for testing), get an API key from
   https://resend.com/api-keys.

4. Copy `.env.example` to `.env` and fill in all four values.

## Run locally

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/uvicorn app.main:app --reload
```

Visit http://127.0.0.1:8000

## Deploy to Fly.io

```bash
fly auth login
fly launch --no-deploy   # confirms/adjusts fly.toml, creates the app
fly secrets set RIDB_API_KEY=... SUPABASE_URL=... SUPABASE_SERVICE_ROLE_KEY=... RESEND_API_KEY=... RESEND_FROM_EMAIL=...
fly deploy
```

`fly.toml` is already configured with `min_machines_running = 1` so the
background watch-checker keeps running continuously instead of sleeping.
