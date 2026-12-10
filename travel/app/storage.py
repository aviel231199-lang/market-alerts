import json
import os
import sqlite3
import statistics
from datetime import UTC, datetime

from .config import settings
from .models import AlertRule, SearchQuery

SCHEMA = """
CREATE TABLE IF NOT EXISTS alerts (
  id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, query TEXT, target_price REAL, drop_pct REAL,
  chat_id TEXT, active INTEGER DEFAULT 1, last_alert_price REAL, last_checked TEXT);
CREATE TABLE IF NOT EXISTS price_history (
  route TEXT, depart TEXT, nights INTEGER, price REAL, seen_at TEXT);
CREATE INDEX IF NOT EXISTS ix_hist_route ON price_history(route);
CREATE TABLE IF NOT EXISTS prefs (k TEXT PRIMARY KEY, v TEXT);
"""


class Store:
    def __init__(self, path: str | None = None):
        path = path or settings.db_path
        if os.path.dirname(path):
            os.makedirs(os.path.dirname(path), exist_ok=True)
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(SCHEMA)

    # ---- alerts
    def add_alert(self, a: AlertRule) -> AlertRule:
        cur = self.db.execute(
            "INSERT INTO alerts(name, query, target_price, drop_pct, chat_id, active) VALUES (?,?,?,?,?,?)",
            (a.name, a.query.model_dump_json(), a.target_price, a.drop_pct, a.chat_id, int(a.active)))
        self.db.commit()
        return a.model_copy(update={"id": cur.lastrowid})

    def alerts(self, active_only: bool = False) -> list[AlertRule]:
        rows = self.db.execute("SELECT * FROM alerts" + (" WHERE active=1" if active_only else "")).fetchall()
        return [AlertRule(id=r["id"], name=r["name"], query=SearchQuery.model_validate_json(r["query"]),
                          target_price=r["target_price"], drop_pct=r["drop_pct"], chat_id=r["chat_id"],
                          active=bool(r["active"])) for r in rows]

    def delete_alert(self, alert_id: int) -> None:
        self.db.execute("DELETE FROM alerts WHERE id=?", (alert_id,))
        self.db.commit()

    def last_alert_price(self, alert_id: int) -> float | None:
        r = self.db.execute("SELECT last_alert_price FROM alerts WHERE id=?", (alert_id,)).fetchone()
        return r[0] if r else None

    def mark_alerted(self, alert_id: int, price: float | None) -> None:
        self.db.execute("UPDATE alerts SET last_alert_price=?, last_checked=? WHERE id=?",
                        (price, datetime.now(UTC).isoformat(), alert_id))
        self.db.commit()

    # ---- price history
    def record_price(self, route: str, depart: str, nights: int | None, price: float) -> None:
        self.db.execute("INSERT INTO price_history VALUES (?,?,?,?,?)",
                        (route, depart, nights or 0, price, datetime.now(UTC).isoformat()))
        self.db.commit()

    def median_price(self, route: str, min_samples: int = 5) -> float | None:
        rows = [r[0] for r in self.db.execute(
            "SELECT price FROM price_history WHERE route=? ORDER BY seen_at DESC LIMIT 500", (route,))]
        return statistics.median(rows) if len(rows) >= min_samples else None

    def history(self, route: str) -> list[dict]:
        return [dict(r) for r in self.db.execute(
            "SELECT depart, nights, price, seen_at FROM price_history WHERE route=? ORDER BY seen_at DESC LIMIT 200", (route,))]

    # ---- preferences
    def prefs(self) -> dict:
        return {r["k"]: json.loads(r["v"]) for r in self.db.execute("SELECT k, v FROM prefs")}

    def set_pref(self, k: str, v) -> None:
        self.db.execute("INSERT OR REPLACE INTO prefs VALUES (?,?)", (k, json.dumps(v)))
        self.db.commit()
