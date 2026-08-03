import sqlite3
from datetime import datetime
from zoneinfo import ZoneInfo

from hourglass.companies import get_worker
from hourglass.timeutil import PayPeriod, from_iso, minutes_between, to_iso, utcnow

MAX_SHIFT_MINUTES = 16 * 60


class InvalidEntry(Exception):
    pass


def _validate(clock_in: datetime, clock_out: datetime) -> None:
    if clock_out <= clock_in:
        raise InvalidEntry("clock_out must be after clock_in")
    if minutes_between(clock_in, clock_out) > MAX_SHIFT_MINUTES:
        raise InvalidEntry("shift is longer than 16 hours")


def _insert(
    conn: sqlite3.Connection,
    worker_id: int,
    clock_in: datetime,
    clock_out: datetime,
    source: str,
    client_request_id: str | None,
) -> int:
    cursor = conn.execute(
        """
        INSERT INTO time_entries (worker_id, clock_in, clock_out, source, client_request_id, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (worker_id, to_iso(clock_in), to_iso(clock_out), source, client_request_id, to_iso(utcnow())),
    )
    return cursor.lastrowid


def create_entry(
    conn: sqlite3.Connection,
    worker_id: int,
    clock_in: datetime,
    clock_out: datetime,
    source: str,
    client_request_id: str,
) -> sqlite3.Row:
    """Record a completed shift.

    Safe to retry: a second call with the same client_request_id returns the
    entry created by the first.
    """
    existing = conn.execute(
        "SELECT * FROM time_entries WHERE client_request_id = ?", (client_request_id,)
    ).fetchone()
    if existing is not None:
        return existing

    get_worker(conn, worker_id)
    _validate(clock_in, clock_out)
    entry_id = _insert(conn, worker_id, clock_in, clock_out, source, client_request_id)
    conn.commit()
    return get_entry(conn, entry_id)


def create_kiosk_batch(conn: sqlite3.Connection, punches: list[dict]) -> list[int]:
    """Record shifts synced from a kiosk.

    Kiosks buffer punches while offline and upload them together when the
    connection comes back. The batch is all-or-nothing.
    """
    entry_ids = []
    try:
        for punch in punches:
            get_worker(conn, punch["worker_id"])
            _validate(punch["clock_in"], punch["clock_out"])
            entry_ids.append(
                _insert(conn, punch["worker_id"], punch["clock_in"], punch["clock_out"], "kiosk", None)
            )
    except Exception:
        conn.rollback()
        raise
    conn.commit()
    return entry_ids


def get_entry(conn: sqlite3.Connection, entry_id: int) -> sqlite3.Row:
    return conn.execute("SELECT * FROM time_entries WHERE id = ?", (entry_id,)).fetchone()


def entries_in_period(
    conn: sqlite3.Connection, worker_id: int, period: PayPeriod, tz: ZoneInfo
) -> list[sqlite3.Row]:
    """A worker's entries that started within the pay period."""
    start, end = period.utc_bounds(tz)
    return conn.execute(
        """
        SELECT * FROM time_entries
        WHERE worker_id = ? AND clock_in >= ? AND clock_in < ?
        ORDER BY clock_in
        """,
        (worker_id, to_iso(start), to_iso(end)),
    ).fetchall()


def entry_minutes(entry: sqlite3.Row) -> int:
    return minutes_between(from_iso(entry["clock_in"]), from_iso(entry["clock_out"]))
