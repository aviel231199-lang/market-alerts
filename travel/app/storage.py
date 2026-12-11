import hashlib
import hmac
import json
import os
import secrets
import sqlite3
import statistics
import threading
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
CREATE TABLE IF NOT EXISTS users (
  id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT UNIQUE COLLATE NOCASE, pw_hash TEXT, salt TEXT,
  telegram_chat_id TEXT, created TEXT);
CREATE TABLE IF NOT EXISTS sessions (token TEXT PRIMARY KEY, user_id INTEGER, created TEXT);
"""


PG_SCHEMA = """
CREATE TABLE IF NOT EXISTS alerts (
  id SERIAL PRIMARY KEY, name TEXT, query TEXT, target_price DOUBLE PRECISION, drop_pct DOUBLE PRECISION,
  chat_id TEXT, active INTEGER DEFAULT 1, last_alert_price DOUBLE PRECISION, last_checked TEXT);
ALTER TABLE alerts ADD COLUMN IF NOT EXISTS user_id INTEGER;
CREATE TABLE IF NOT EXISTS price_history (
  route TEXT, depart TEXT, nights INTEGER, price DOUBLE PRECISION, seen_at TEXT);
CREATE INDEX IF NOT EXISTS ix_hist_route ON price_history(route);
CREATE TABLE IF NOT EXISTS prefs (k TEXT PRIMARY KEY, v TEXT);
CREATE TABLE IF NOT EXISTS users (
  id SERIAL PRIMARY KEY, username TEXT, pw_hash TEXT, salt TEXT, telegram_chat_id TEXT, created TEXT);
CREATE UNIQUE INDEX IF NOT EXISTS ux_users_name ON users (lower(username));
CREATE TABLE IF NOT EXISTS sessions (token TEXT PRIMARY KEY, user_id INTEGER, created TEXT)
"""

try:
    import psycopg
    from psycopg.rows import dict_row
    _INTEGRITY = (sqlite3.IntegrityError, psycopg.IntegrityError)
except ImportError:  # pragma: no cover - only needed when DATABASE_URL is set
    psycopg = None
    _INTEGRITY = (sqlite3.IntegrityError,)


class _PG:
    """Tiny adapter so the Store's sqlite-style calls ("?" params, commit()) work on PostgreSQL."""

    def __init__(self, url: str):
        self.url = url
        self.lock = threading.Lock()
        self._connect()

    def _connect(self):
        self.conn = psycopg.connect(self.url, autocommit=True, row_factory=dict_row)

    def execute(self, sql: str, args=()):
        sql = sql.replace("?", "%s")
        with self.lock:
            try:
                return self.conn.execute(sql, args)
            except psycopg.OperationalError:
                self._connect()  # connection dropped (DB restart / idle timeout): retry once
                return self.conn.execute(sql, args)

    def commit(self):
        pass


def _hash(password: str, salt: str) -> str:
    return hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=2**14, r=8, p=1).hex()


class Store:
    def __init__(self, path: str | None = None, url: str | None = None):
        url = url if url is not None else (None if path else settings.database_url)
        self.pg = bool(url)
        if self.pg:
            if url.startswith("postgres://"):
                url = "postgresql://" + url[len("postgres://"):]
            self.db = _PG(url)
            for stmt in PG_SCHEMA.split(";"):
                if stmt.strip():
                    self.db.execute(stmt)
            return
        path = path or settings.db_path
        if os.path.dirname(path):
            os.makedirs(os.path.dirname(path), exist_ok=True)
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(SCHEMA)
        cols = {r["name"] for r in self.db.execute("PRAGMA table_info(alerts)")}
        if "user_id" not in cols:
            self.db.execute("ALTER TABLE alerts ADD COLUMN user_id INTEGER")
            self.db.commit()

    def _insert(self, sql: str, args) -> int:
        if self.pg:
            return self.db.execute(sql + " RETURNING id", args).fetchone()["id"]
        cur = self.db.execute(sql, args)
        self.db.commit()
        return cur.lastrowid

    # ---- users
    def create_user(self, username: str, password: str) -> dict | None:
        salt = secrets.token_hex(16)
        if self.db.execute("SELECT 1 FROM users WHERE lower(username)=lower(?)", (username,)).fetchone():
            return None
        try:
            uid = self._insert("INSERT INTO users(username, pw_hash, salt, created) VALUES (?,?,?,?)",
                               (username, _hash(password, salt), salt, datetime.now(UTC).isoformat()))
        except _INTEGRITY:
            return None
        return self.user(uid)

    def check_login(self, username: str, password: str) -> dict | None:
        r = self.db.execute("SELECT * FROM users WHERE lower(username)=lower(?)", (username,)).fetchone()
        if r and hmac.compare_digest(r["pw_hash"], _hash(password, r["salt"])):
            return self.user(r["id"])
        return None

    def user(self, user_id: int) -> dict | None:
        r = self.db.execute("SELECT id, username, telegram_chat_id FROM users WHERE id=?", (user_id,)).fetchone()
        return dict(r) if r else None

    def user_by_chat(self, chat_id: str) -> dict | None:
        r = self.db.execute("SELECT id FROM users WHERE telegram_chat_id=?", (chat_id,)).fetchone()
        return self.user(r["id"]) if r else None

    def set_user_chat(self, user_id: int, chat_id: str | None) -> None:
        self.db.execute("UPDATE users SET telegram_chat_id=? WHERE id=?", (chat_id, user_id))
        self.db.commit()

    def new_session(self, user_id: int) -> str:
        token = secrets.token_urlsafe(32)
        self.db.execute("INSERT INTO sessions(token, user_id, created) VALUES (?,?,?)", (token, user_id, datetime.now(UTC).isoformat()))
        self.db.commit()
        return token

    def session_user(self, token: str | None) -> dict | None:
        if not token:
            return None
        r = self.db.execute("SELECT user_id FROM sessions WHERE token=?", (token,)).fetchone()
        return self.user(r["user_id"]) if r else None

    def end_session(self, token: str) -> None:
        self.db.execute("DELETE FROM sessions WHERE token=?", (token,))
        self.db.commit()

    # ---- alerts
    def add_alert(self, a: AlertRule, user_id: int | None = None) -> AlertRule:
        new_id = self._insert(
            "INSERT INTO alerts(name, query, target_price, drop_pct, chat_id, active, user_id) VALUES (?,?,?,?,?,?,?)",
            (a.name, a.query.model_dump_json(), a.target_price, a.drop_pct, a.chat_id, int(a.active), user_id))
        return a.model_copy(update={"id": new_id})

    def alerts(self, active_only: bool = False, user_id: int | None = None) -> list[AlertRule]:
        where, args = [], []
        if active_only:
            where.append("active=1")
        if user_id is not None:
            where.append("user_id=?")
            args.append(user_id)
        rows = self.db.execute("SELECT * FROM alerts" + (" WHERE " + " AND ".join(where) if where else ""), args).fetchall()
        return [AlertRule(id=r["id"], name=r["name"], query=SearchQuery.model_validate_json(r["query"]),
                          target_price=r["target_price"], drop_pct=r["drop_pct"], chat_id=r["chat_id"],
                          active=bool(r["active"]), user_id=r["user_id"]) for r in rows]

    def delete_alert(self, alert_id: int, user_id: int | None = None) -> None:
        if user_id is None:
            self.db.execute("DELETE FROM alerts WHERE id=?", (alert_id,))
        else:
            self.db.execute("DELETE FROM alerts WHERE id=? AND user_id=?", (alert_id, user_id))
        self.db.commit()

    def last_alert_price(self, alert_id: int) -> float | None:
        r = self.db.execute("SELECT last_alert_price FROM alerts WHERE id=?", (alert_id,)).fetchone()
        return r["last_alert_price"] if r else None

    def mark_alerted(self, alert_id: int, price: float | None) -> None:
        self.db.execute("UPDATE alerts SET last_alert_price=?, last_checked=? WHERE id=?",
                        (price, datetime.now(UTC).isoformat(), alert_id))
        self.db.commit()

    # ---- price history
    def record_price(self, route: str, depart: str, nights: int | None, price: float) -> None:
        self.db.execute("INSERT INTO price_history(route, depart, nights, price, seen_at) VALUES (?,?,?,?,?)",
                        (route, depart, nights or 0, price, datetime.now(UTC).isoformat()))
        self.db.commit()

    def median_price(self, route: str, min_samples: int = 5) -> float | None:
        rows = [r["price"] for r in self.db.execute(
            "SELECT price FROM price_history WHERE route=? ORDER BY seen_at DESC LIMIT 500", (route,))]
        return statistics.median(rows) if len(rows) >= min_samples else None

    def history(self, route: str) -> list[dict]:
        return [dict(r) for r in self.db.execute(
            "SELECT depart, nights, price, seen_at FROM price_history WHERE route=? ORDER BY seen_at DESC LIMIT 200", (route,))]

    # ---- preferences
    # Keys are "u<id>:<name>" for a signed-in user and plain "<name>" for guests.
    def prefs(self, user_id: int | None = None) -> dict:
        prefix = f"u{user_id}:" if user_id else ""
        out = {}
        for r in self.db.execute("SELECT k, v FROM prefs"):
            k = r["k"]
            if prefix and k.startswith(prefix):
                out[k[len(prefix):]] = json.loads(r["v"])
            elif not prefix and ":" not in k:
                out[k] = json.loads(r["v"])
        return out

    # ---- site-wide values (keys with "sys:" never mix with guest preferences)
    def kv_get(self, k: str, default=None):
        r = self.db.execute("SELECT v FROM prefs WHERE k=?", (f"sys:{k}",)).fetchone()
        return json.loads(r["v"]) if r else default

    def kv_set(self, k: str, v) -> None:
        self.set_pref(f"sys:{k}", v)

    def set_pref(self, k: str, v, user_id: int | None = None) -> None:
        key = f"u{user_id}:{k}" if user_id else k
        self.db.execute("INSERT INTO prefs(k, v) VALUES (?,?) ON CONFLICT(k) DO UPDATE SET v=excluded.v", (key, json.dumps(v)))
        self.db.commit()
