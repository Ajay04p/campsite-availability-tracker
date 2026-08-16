import logging
from contextlib import asynccontextmanager
from datetime import date

import httpx
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, EmailStr

from app import geocode, recreation_availability, ridb_client, scheduler, watches

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("campsite-tracker")

templates = Jinja2Templates(directory="app/templates")


@asynccontextmanager
async def lifespan(app: FastAPI):
    scheduler.start()
    yield
    scheduler.shutdown()


app = FastAPI(title="Campsite Tracker", lifespan=lifespan)
app.mount("/static", StaticFiles(directory="app/static"), name="static")


class WatchCreateRequest(BaseModel):
    facility_id: str
    facility_name: str
    start_date: date
    end_date: date
    email: EmailStr
    campsite_id: str | None = None


@app.get("/", response_class=HTMLResponse)
def search_page(request: Request):
    return templates.TemplateResponse(request, "search.html", {})


@app.get("/watches", response_class=HTMLResponse)
def watches_page(request: Request):
    return templates.TemplateResponse(request, "watches.html", {})


@app.get("/api/search")
def api_search(
    place: str = Query(..., min_length=1),
    start_date: date = Query(...),
    end_date: date = Query(...),
):
    if end_date <= start_date:
        raise HTTPException(400, "end_date must be after start_date")

    try:
        facilities = ridb_client.find_campgrounds(place)
        if not facilities:
            coords = geocode.geocode_place(place)
            if coords is None:
                return JSONResponse({"place": place, "campgrounds": []})
            latitude, longitude = coords
            facilities = ridb_client.search_facilities_by_location(latitude, longitude)
    except httpx.HTTPStatusError as e:
        if e.response.status_code == 401:
            raise HTTPException(
                502, "RIDB rejected the request — check RIDB_API_KEY in .env"
            ) from e
        logger.exception("RIDB lookup failed")
        raise HTTPException(502, "Campground lookup service is unavailable") from e

    results = []
    for facility in facilities:
        facility_id = facility["facility_id"]
        if not facility_id:
            continue
        try:
            available_sites = recreation_availability.get_available_sites(
                facility_id, start_date, end_date
            )
        except Exception:
            logger.exception("Availability lookup failed for facility %s", facility_id)
            continue
        results.append(
            {
                **facility,
                "available_site_count": len(available_sites),
                "available_sites": available_sites[:20],
            }
        )

    results.sort(key=lambda r: r["available_site_count"], reverse=True)
    return JSONResponse({"place": place, "campgrounds": results})


@app.post("/api/watches")
def api_create_watch(body: WatchCreateRequest):
    try:
        watch = watches.create_watch(
            facility_id=body.facility_id,
            facility_name=body.facility_name,
            start_date=body.start_date,
            end_date=body.end_date,
            email=body.email,
            campsite_id=body.campsite_id,
        )
    except Exception as e:
        logger.exception("Failed to create watch")
        raise HTTPException(502, "Could not save watch — database unavailable") from e
    return JSONResponse(watch)


@app.get("/api/watches")
def api_list_watches(email: str | None = None):
    try:
        return JSONResponse(watches.list_watches(email))
    except Exception as e:
        logger.exception("Failed to list watches")
        raise HTTPException(502, "Could not load watches — database unavailable") from e


@app.delete("/api/watches/{watch_id}")
def api_cancel_watch(watch_id: str):
    try:
        watches.cancel_watch(watch_id)
    except Exception as e:
        logger.exception("Failed to cancel watch")
        raise HTTPException(502, "Could not cancel watch — database unavailable") from e
    return JSONResponse({"status": "cancelled"})
