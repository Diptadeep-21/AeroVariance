from concurrent.futures import ThreadPoolExecutor, as_completed

from app.core.cities import STATION_COORDINATES
from app.core.logger import logger
from app.services.sync_service import sync_service


class CitySyncService:
    def sync_all(self, force: bool = False):
        results = []

        def _sync_one(station: str, coord: dict):
            return sync_service.sync_station(
                station=station,
                latitude=coord["latitude"],
                longitude=coord["longitude"],
                force=force,
                run_pipeline=False,
            )

        with ThreadPoolExecutor(max_workers=6) as pool:
            futures = {
                pool.submit(_sync_one, station, coord): station
                for station, coord in STATION_COORDINATES.items()
            }
            for fut in as_completed(futures):
                station = futures[fut]
                try:
                    res = fut.result()
                    reading = res.get("reading") or {}
                    results.append(
                        {
                            "station": station,
                            "status": res.get("status", "success"),
                            "aqi": reading.get("AQI"),
                        }
                    )
                except Exception as e:
                    logger.warning(f"Sync failed for {station}: {e}")
                    results.append(
                        {
                            "station": station,
                            "status": "failed",
                            "error": str(e),
                        }
                    )

        return results


city_sync_service = CitySyncService()
