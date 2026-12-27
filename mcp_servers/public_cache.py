import hashlib
import json
import sqlite3
import time
import inspect

from pathlib import Path
from functools import wraps
from contextlib import closing

DB = Path(__file__).resolve().parents[1] / "data" / "external_cache.db"


def cached_public_data(ttl=300, enabled=lambda: True):

    def decorator(function):

        signature = inspect.signature(function)

        @wraps(function)
        def wrapper(*args, **kwargs):

            if not enabled():
                return function(*args, **kwargs)

            bound = signature.bind(*args, **kwargs)
            bound.apply_defaults()

            key = hashlib.sha256(
                json.dumps(
                    [function.__name__, bound.arguments],
                    sort_keys=True
                ).encode()
            ).hexdigest()

            now = time.time()

            try:
                DB.parent.mkdir(parents=True, exist_ok=True)

                with closing(sqlite3.connect(DB, timeout=1)) as db:
                    with db:
                        db.execute("""
                            CREATE TABLE IF NOT EXISTS cache (
                                key TEXT PRIMARY KEY,
                                created REAL,
                                expires REAL,
                                payload TEXT
                            )
                        """)

                        db.execute(
                            "DELETE FROM cache WHERE expires <= ?",
                            (now,)
                        )

                        row = db.execute(
                            "SELECT created, payload FROM cache WHERE key = ?",
                            (key,)
                        ).fetchone()

                        if row:
                            result = json.loads(row[1])
                            result["cache_hit"] = True
                            result["cache_age_seconds"] = int(now - row[0])
                            return result

            except (sqlite3.Error, OSError, ValueError):
                pass

            result = function(*args, **kwargs)

            if isinstance(result, dict) and result.get("status") == "success":

                try:
                    payload = json.dumps(result)
                    now = time.time()

                    if len(payload.encode()) <= 65536:
                        with closing(sqlite3.connect(DB, timeout=1)) as db:
                            with db:
                                db.execute(
                                    "INSERT OR REPLACE INTO cache VALUES (?, ?, ?, ?)",
                                    (key, now, now + ttl, payload)
                                )

                                db.execute("""
                                    DELETE FROM cache WHERE key NOT IN (
                                        SELECT key FROM cache
                                        ORDER BY created DESC LIMIT 300
                                    )
                                """)

                except (sqlite3.Error, OSError, ValueError, TypeError):
                    pass

                result = dict(result)
                result["cache_hit"] = False

            return result

        return wrapper

    return decorator
