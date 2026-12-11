"""
Persistent SQLite-backed MongoDB-compatible database fallback.

Combines an in-memory write-through document store with SQLite persistence
so queries/upserts execute in sub-millisecond time while surviving restarts.
"""

from __future__ import annotations

import json
import re
import sqlite3
import threading
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union


ISO_PREFIX = "__dt__:"


def _encode_value(val: Any) -> Any:
    if isinstance(val, datetime):
        return f"{ISO_PREFIX}{val.isoformat()}"
    if isinstance(val, dict):
        return {str(k): _encode_value(v) for k, v in val.items()}
    if isinstance(val, list):
        return [_encode_value(v) for v in val]
    if hasattr(val, "item") and callable(val.item):
        try:
            return val.item()
        except Exception:
            pass
    if type(val).__name__ == "ObjectId":
        return str(val)
    return val


def _decode_value(val: Any) -> Any:
    if isinstance(val, str) and val.startswith(ISO_PREFIX):
        raw = val[len(ISO_PREFIX):]
        try:
            return datetime.fromisoformat(raw)
        except Exception:
            return raw
    if isinstance(val, dict):
        return {k: _decode_value(v) for k, v in val.items()}
    if isinstance(val, list):
        return [_decode_value(v) for v in val]
    return val


def _get_nested(doc: Dict[str, Any], path: str) -> Any:
    cur: Any = doc
    for part in path.split("."):
        if isinstance(cur, dict) and part in cur:
            cur = cur[part]
        else:
            return None
    return cur


def _normalize_comparable(val: Any) -> Any:
    if isinstance(val, datetime):
        return val.timestamp()
    return val


def _matches_condition(doc_val: Any, cond: Any) -> bool:
    if isinstance(cond, dict):
        for op, expected in cond.items():
            if op == "$exists":
                exists = doc_val is not None
                if exists != bool(expected):
                    return False
            elif op == "$regex":
                flags = re.IGNORECASE if "i" in str(cond.get("$options", "")) else 0
                if doc_val is None or not re.search(str(expected), str(doc_val), flags):
                    return False
            elif op == "$options":
                continue
            elif op == "$gte":
                if doc_val is None or _normalize_comparable(doc_val) < _normalize_comparable(expected):
                    return False
            elif op == "$gt":
                if doc_val is None or _normalize_comparable(doc_val) <= _normalize_comparable(expected):
                    return False
            elif op == "$lte":
                if doc_val is None or _normalize_comparable(doc_val) > _normalize_comparable(expected):
                    return False
            elif op == "$lt":
                if doc_val is None or _normalize_comparable(doc_val) >= _normalize_comparable(expected):
                    return False
            elif op == "$in":
                if doc_val not in expected:
                    return False
            elif op == "$ne":
                if doc_val == expected:
                    return False
        return True
    return doc_val == cond


def _matches_query(doc: Dict[str, Any], query: Optional[Dict[str, Any]]) -> bool:
    if not query:
        return True
    for key, val in query.items():
        if key == "$or":
            if not any(_matches_query(doc, sub) for sub in val):
                return False
        elif key == "$and":
            if not all(_matches_query(doc, sub) for sub in val):
                return False
        else:
            doc_val = _get_nested(doc, key)
            if not _matches_condition(doc_val, val):
                return False
    return True


def _sort_key(doc: Dict[str, Any], field: str):
    val = _get_nested(doc, field)
    if val is None:
        return (0, 0)
    if isinstance(val, datetime):
        return (1, val.timestamp())
    if isinstance(val, (int, float)):
        return (1, float(val))
    return (1, str(val))


class LocalCursor:
    def __init__(self, docs: List[Dict[str, Any]]):
        self._docs = docs

    def sort(self, key_or_list: Union[str, List[Tuple[str, int]]], direction: Optional[int] = None) -> "LocalCursor":
        if isinstance(key_or_list, str):
            pairs = [(key_or_list, direction if direction is not None else 1)]
        else:
            pairs = list(key_or_list)

        for field, dir_val in reversed(pairs):
            reverse = dir_val < 0
            self._docs.sort(key=lambda d: _sort_key(d, field), reverse=reverse)
        return self

    def limit(self, count: int) -> "LocalCursor":
        if count > 0:
            self._docs = self._docs[:count]
        return self

    def __iter__(self):
        return iter(self._docs)


class LocalCollection:
    def __init__(self, db_ref: "LocalDatabase", name: str, lock: threading.RLock):
        self._db = db_ref
        self.name = name
        self._lock = lock
        self._loaded = False
        self._cache: Dict[str, Dict[str, Any]] = {}

    def _ensure_loaded(self):
        if self._loaded:
            return
        rows = self._db._conn.execute(
            "SELECT doc_id, doc FROM documents WHERE collection = ?",
            (self.name,),
        ).fetchall()
        for doc_id, raw in rows:
            self._cache[doc_id] = _decode_value(json.loads(raw))
        self._loaded = True

    def _all_docs(self) -> List[Dict[str, Any]]:
        with self._lock:
            self._ensure_loaded()
            return [dict(d) for d in self._cache.values()]

    def create_index(self, *args, **kwargs):
        return "local_index"

    def find(self, query: Optional[Dict[str, Any]] = None) -> LocalCursor:
        docs = [d for d in self._all_docs() if _matches_query(d, query)]
        return LocalCursor(docs)

    def find_one(
        self,
        query: Optional[Dict[str, Any]] = None,
        sort: Optional[Union[str, List[Tuple[str, int]]]] = None,
    ) -> Optional[Dict[str, Any]]:
        cursor = self.find(query)
        if sort:
            cursor.sort(sort)
        docs = list(cursor)
        return docs[0] if docs else None

    def insert_one(self, document: Dict[str, Any]):
        doc = dict(document)
        doc_id = str(doc.get("_id") or uuid.uuid4().hex[:24])
        doc["_id"] = doc_id
        encoded = json.dumps(_encode_value(doc))
        with self._lock:
            self._ensure_loaded()
            self._cache[doc_id] = _decode_value(json.loads(encoded))
            self._db._conn.execute(
                "INSERT OR REPLACE INTO documents (collection, doc_id, doc) VALUES (?, ?, ?)",
                (self.name, doc_id, encoded),
            )
            self._db._conn.commit()
        return type("InsertOneResult", (), {"inserted_id": doc_id})()

    def insert_many(self, documents: List[Dict[str, Any]]):
        if not documents:
            return type("InsertManyResult", (), {"inserted_ids": []})()
        rows = []
        ids = []
        with self._lock:
            self._ensure_loaded()
            for document in documents:
                doc = dict(document)
                doc_id = str(doc.get("_id") or uuid.uuid4().hex[:24])
                doc["_id"] = doc_id
                ids.append(doc_id)
                encoded = json.dumps(_encode_value(doc))
                self._cache[doc_id] = _decode_value(json.loads(encoded))
                rows.append((self.name, doc_id, encoded))
            self._db._conn.executemany(
                "INSERT OR REPLACE INTO documents (collection, doc_id, doc) VALUES (?, ?, ?)",
                rows,
            )
            self._db._conn.commit()
        return type("InsertManyResult", (), {"inserted_ids": ids})()

    def update_one(self, filter_query: Dict[str, Any], update: Dict[str, Any], upsert: bool = False):
        with self._lock:
            self._ensure_loaded()
            existing = None
            for d in self._cache.values():
                if _matches_query(d, filter_query):
                    existing = dict(d)
                    break

            if existing is not None:
                if "$set" in update:
                    for k, v in update["$set"].items():
                        existing[k] = v
                doc_id = str(existing["_id"])
                encoded = json.dumps(_encode_value(existing))
                self._cache[doc_id] = _decode_value(json.loads(encoded))
                self._db._conn.execute(
                    "INSERT OR REPLACE INTO documents (collection, doc_id, doc) VALUES (?, ?, ?)",
                    (self.name, doc_id, encoded),
                )
                self._db._conn.commit()
                return type("UpdateResult", (), {"matched_count": 1, "modified_count": 1})()

            if upsert:
                new_doc = dict(filter_query)
                if "$setOnInsert" in update:
                    new_doc.update(update["$setOnInsert"])
                if "$set" in update:
                    new_doc.update(update["$set"])
                self.insert_one(new_doc)
                return type("UpdateResult", (), {"matched_count": 0, "modified_count": 1})()

            return type("UpdateResult", (), {"matched_count": 0, "modified_count": 0})()

    def delete_many(self, filter_query: Dict[str, Any]):
        with self._lock:
            self._ensure_loaded()
            to_delete = [
                doc_id for doc_id, d in self._cache.items()
                if _matches_query(d, filter_query)
            ]
            for doc_id in to_delete:
                self._cache.pop(doc_id, None)
            if to_delete:
                self._db._conn.executemany(
                    "DELETE FROM documents WHERE collection = ? AND doc_id = ?",
                    [(self.name, did) for did in to_delete],
                )
                self._db._conn.commit()
            return type("DeleteResult", (), {"deleted_count": len(to_delete)})()

    def count_documents(self, query: Optional[Dict[str, Any]] = None) -> int:
        with self._lock:
            self._ensure_loaded()
            if not query:
                return len(self._cache)
            return sum(1 for d in self._cache.values() if _matches_query(d, query))

    def distinct(self, field: str, query: Optional[Dict[str, Any]] = None) -> List[Any]:
        seen = []
        for doc in self._all_docs():
            if not _matches_query(doc, query):
                continue
            val = _get_nested(doc, field)
            if val is not None and val not in seen:
                seen.append(val)
        return seen

    def aggregate(self, pipeline: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        docs = self._all_docs()
        for stage in pipeline:
            if "$match" in stage:
                docs = [d for d in docs if _matches_query(d, stage["$match"])]
            elif "$group" in stage:
                spec = stage["$group"]
                group_key_expr = spec.get("_id")
                buckets: Dict[Any, List[Dict[str, Any]]] = {}
                for d in docs:
                    if isinstance(group_key_expr, str) and group_key_expr.startswith("$"):
                        gk = _get_nested(d, group_key_expr[1:])
                    else:
                        gk = group_key_expr
                    buckets.setdefault(gk, []).append(d)

                out = []
                for gk, group_docs in buckets.items():
                    row: Dict[str, Any] = {"_id": gk}
                    for out_field, agg_expr in spec.items():
                        if out_field == "_id" or not isinstance(agg_expr, dict):
                            continue
                        if "$avg" in agg_expr:
                            src = str(agg_expr["$avg"]).lstrip("$")
                            vals = [float(d[src]) for d in group_docs if d.get(src) is not None]
                            row[out_field] = sum(vals) / len(vals) if vals else None
                        elif "$sum" in agg_expr:
                            src = agg_expr["$sum"]
                            if isinstance(src, (int, float)):
                                row[out_field] = len(group_docs) * src
                            else:
                                field = str(src).lstrip("$")
                                row[out_field] = sum(float(d.get(field, 0) or 0) for d in group_docs)
                    out.append(row)
                docs = out
        return docs


class LocalDatabase:
    def __init__(self, db_path: Path):
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._collections: Dict[str, LocalCollection] = {}
        self._conn = sqlite3.connect(str(self.db_path), timeout=20.0, check_same_thread=False)
        self._conn.execute("PRAGMA journal_mode=WAL;")
        self._conn.execute("PRAGMA synchronous=NORMAL;")
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS documents (
                collection TEXT NOT NULL,
                doc_id TEXT NOT NULL,
                doc TEXT NOT NULL,
                PRIMARY KEY (collection, doc_id)
            )
            """
        )
        self._conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_documents_collection ON documents(collection)"
        )
        self._conn.commit()

    def __getitem__(self, name: str) -> LocalCollection:
        if name not in self._collections:
            self._collections[name] = LocalCollection(self, name, self._lock)
        return self._collections[name]

    def __getattr__(self, name: str) -> LocalCollection:
        if name.startswith("_"):
            raise AttributeError(name)
        return self[name]

    def command(self, cmd: str) -> Dict[str, Any]:
        if cmd == "ping":
            return {"ok": 1.0, "mode": "local_sqlite"}
        return {"ok": 1.0}

    def list_collection_names(self) -> List[str]:
        with self._lock:
            rows = self._conn.execute("SELECT DISTINCT collection FROM documents").fetchall()
        return [r[0] for r in rows]
