from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from fastapi import APIRouter

from app.core.cities import CITIES
from app.repositories.sensor_repository import sensor_repository
from app.services.sync_service import sync_service

router = APIRouter(
    prefix="/cities",
    tags=["Cities"],
)

CITY_METADATA = {
    "Delhi": {"activeInterventions": 18, "complianceRate": "74%"},
    "Kolkata": {"activeInterventions": 14, "complianceRate": "82%"},
    "Mumbai": {"activeInterventions": 15, "complianceRate": "88%"},
    "Bengaluru": {"activeInterventions": 10, "complianceRate": "92%"},
    "Chennai": {"activeInterventions": 8, "complianceRate": "95%"},
    "Hyderabad": {"activeInterventions": 11, "complianceRate": "89%"},
}

POLLUTANT_SOURCE_LABELS = {
    "pm25": "Combustion, Biomass & Secondary Aerosols",
    "pm10": "Construction & Road Dust",
    "no2": "Vehicular & Diesel Fleet Exhaust",
    "so2": "Industrial Boilers & Power Plants",
    "o3": "Photochemical VOCs & Sunlight",
    "co": "Traffic Congestion & Incomplete Burning",
}


def _fetch_city(city: str, coord: dict) -> dict:
    try:
        sync_service.sync_station(
            station=city,
            latitude=coord["latitude"],
            longitude=coord["longitude"],
            force=False,
            run_pipeline=False,
        )
    except Exception:
        pass

    recent = sensor_repository.get_recent_readings(city, limit=6)
    latest = recent[0] if recent else {}

    aqi = round(float(latest.get("AQI") or 0), 1)
    pm25 = round(float(latest.get("pm25") or 0), 1)
    pm10 = round(float(latest.get("pm10") or 0), 1)
    no2 = round(float(latest.get("no2") or 0), 1)
    cat = latest.get("category") or latest.get("AQI_category") or "Moderate"
    dom = latest.get("dominant_pollutant") or "pm25"

    # Compute short-term 3h trend percentage
    trend_str = "0.0%"
    if len(recent) >= 4 and recent[3].get("AQI"):
        prev = float(recent[3]["AQI"])
        if prev > 0:
            pct = ((aqi - prev) / prev) * 100.0
            trend_str = f"{pct:+.1f}%"

    meta = CITY_METADATA.get(city, {"activeInterventions": 10, "complianceRate": "85%"})
    return {
        "city": city,
        "aqi": int(round(aqi)),
        "category": cat,
        "pm25": pm25,
        "pm10": pm10,
        "no2": no2,
        "trend": trend_str,
        "dominantSource": POLLUTANT_SOURCE_LABELS.get(dom, "Mixed Urban Emissions"),
        "activeInterventions": meta["activeInterventions"],
        "complianceRate": meta["complianceRate"],
        "weather": latest.get("weather"),
    }


@router.get("/compare")
def compare_cities():
    with ThreadPoolExecutor(max_workers=6) as pool:
        cities = list(
            pool.map(lambda item: _fetch_city(item[0], item[1]), CITIES.items())
        )
    cities.sort(key=lambda c: c["aqi"], reverse=True)
    return {
        "updatedAt": datetime.utcnow().isoformat(),
        "totalCitiesTracked": len(cities),
        "cities": cities,
    }
