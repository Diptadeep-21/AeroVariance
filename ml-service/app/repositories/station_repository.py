from pymongo import DESCENDING

from app.core.cities import STATION_COORDINATES
from app.core.mongodb import db
from app.repositories.sensor_repository import sensor_repository
from app.utils.mongo import serialize


class StationRepository:
    def __init__(self):
        self.collection = db["stations"]

    def get_all(self):
        names = [
            s for s in sensor_repository.get_live_stations()
            if s is not None
        ]
        result = []
        for name in sorted(names):
            meta = STATION_COORDINATES.get(name, {})
            result.append(
                {
                    "station": name,
                    "city": meta.get("city", name),
                    "latitude": meta.get("latitude"),
                    "longitude": meta.get("longitude"),
                    "active": True,
                }
            )
        return result

    def latest(self, station):
        doc = self.collection.find_one(
            {"station": station},
            sort=[("timestamp", DESCENDING)],
        )
        return serialize(doc)

    def history(self, station, limit=100):
        docs = list(
            self.collection.find({"station": station})
            .sort("timestamp", DESCENDING)
            .limit(limit)
        )
        return serialize(docs)

    def exists(self, station: str):
        return (
            self.collection.find_one(
                {"station": {"$regex": f"^{station}$", "$options": "i"}}
            )
            is not None
        )

    def find_by_name(self, station: str):
        doc = self.collection.find_one(
            {"station": {"$regex": f"^{station}$", "$options": "i"}}
        )
        if doc:
            return serialize(doc)

        aliases = {
            "New Delhi": "Delhi",
            "Bengaluru": "Bangalore",
            "Bombay": "Mumbai",
        }
        alias = aliases.get(station)
        if alias:
            doc = self.collection.find_one(
                {"station": {"$regex": f"^{alias}$", "$options": "i"}}
            )
        if doc:
            return serialize(doc)
        return None

    def find_by_city(self, city: str):
        return list(
            self.collection.find(
                {"city": {"$regex": f"^{city}$", "$options": "i"}}
            )
        )


station_repository = StationRepository()
