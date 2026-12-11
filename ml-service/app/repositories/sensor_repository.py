from datetime import datetime, timedelta
import math
from pymongo import DESCENDING

from app.core.mongodb import db
from app.core.cities import STATION_COORDINATES
from app.utils.mongo import serialize


class SensorRepository:
    def __init__(self):
        self.collection = db["sensor_readings"]

    def _clean(self, value):
        if isinstance(value, float):
            if math.isnan(value) or math.isinf(value):
                return None
        return value

    def _station_filter(self, station: str):
        return {
            "$or": [
                {"station": station},
                {"location_name": station},
            ]
        }

    def _parse_dt(self, doc: dict):
        ts = doc.get("timestamp") or doc.get("datetimeLocal") or doc.get("datetimeUtc")
        if isinstance(ts, str):
            try:
                return datetime.fromisoformat(ts.replace("Z", ""))
            except Exception:
                return datetime.min
        if isinstance(ts, datetime):
            return ts
        return datetime.min

    def _sorted_unique_recent(self, docs: list, limit: int):
        if not docs:
            return []
        docs.sort(key=self._parse_dt, reverse=True)
        newest_dt = self._parse_dt(docs[0])

        # Deduplicate by timestamp hour/minute and drop ancient multi-year gaps
        # when live recent readings exist.
        seen_ts = set()
        filtered = []
        for d in docs:
            dt = self._parse_dt(d)
            if newest_dt != datetime.min and (newest_dt - dt) > timedelta(days=14):
                continue
            key = dt.replace(second=0, microsecond=0).isoformat()
            if key in seen_ts:
                continue
            seen_ts.add(key)
            filtered.append(d)
            if len(filtered) >= limit:
                break

        return filtered if filtered else docs[:limit]

    # ==========================
    # Unified Station / City Queries
    # ==========================

    def get_latest_reading(self, station: str):
        docs = list(
            self.collection.find(self._station_filter(station))
            .sort("timestamp", DESCENDING)
            .limit(10)
        )
        if not docs:
            return None
        docs.sort(key=self._parse_dt, reverse=True)
        return docs[0]

    def get_recent_readings(self, station: str, limit: int = 48):
        docs = list(
            self.collection.find(self._station_filter(station))
            .sort("timestamp", DESCENDING)
            .limit(max(limit * 2, 72))
        )
        return self._sorted_unique_recent(docs, limit)

    def get_all_stations(self):
        names = set()
        for f in ("location_name", "station"):
            for val in self.collection.distinct(f):
                if val:
                    names.add(val)
        return sorted(names)

    def get_latest_live(self, station: str):
        return self.get_latest_reading(station)

    def get_recent_live(self, station: str, limit: int = 48):
        return self.get_recent_readings(station, limit=limit)

    def get_live_stations(self):
        names = set(STATION_COORDINATES.keys())
        for val in self.collection.distinct("station"):
            if val:
                names.add(val)
        return sorted(names)

    # =====================
    # Dashboard Methods
    # =====================

    def latest(self, station: str):
        raw = self.get_latest_reading(station)
        if not raw:
            return None

        doc = serialize(raw)
        ts = doc.get("timestamp") or doc.get("datetimeLocal")

        return {
            "station": doc.get("station") or doc.get("location_name") or station,
            "timestamp": ts,
            "aqi": self._clean(doc.get("AQI")),
            "category": doc.get("category") or doc.get("AQI_category"),
            "dominant_pollutant": doc.get("dominant_pollutant"),
            "pm25": self._clean(doc.get("pm25")),
            "pm10": self._clean(doc.get("pm10")),
            "co": self._clean(doc.get("co")),
            "no2": self._clean(doc.get("no2")),
            "so2": self._clean(doc.get("so2")),
            "o3": self._clean(doc.get("o3")),
            "weather": doc.get("weather"),
        }

    def history(self, station: str, limit: int = 100):
        docs = self.get_recent_readings(station, limit=limit)
        docs.reverse()
        return serialize(docs)

    def exists_latest(self, station: str, timestamp):
        return self.collection.find_one(
            {
                "station": station,
                "timestamp": timestamp,
            }
        )

    def insert(self, document: dict):
        self.collection.insert_one(document)

    def upsert_reading(self, document: dict):
        station = document.get("station") or document.get("location_name")
        ts = document.get("timestamp") or document.get("datetimeLocal")
        self.collection.update_one(
            {"station": station, "timestamp": ts},
            {"$set": document},
            upsert=True,
        )


sensor_repository = SensorRepository()
