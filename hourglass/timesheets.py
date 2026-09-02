import sqlite3
from datetime import date

from hourglass.companies import NotFound, company_timezone, get_company, get_worker
from hourglass.entries import entries_in_period, entry_minutes
from hourglass.timeutil import PayPeriod, to_iso, utcnow


class InvalidTransition(Exception):
    pass


def get_timesheet(conn: sqlite3.Connection, timesheet_id: int) -> sqlite3.Row:
    row = conn.execute("SELECT * FROM timesheets WHERE id = ?", (timesheet_id,)).fetchone()
    if row is None:
        raise NotFound(f"timesheet {timesheet_id} not found")
    return row


def get_or_create_timesheet(conn: sqlite3.Connection, worker_id: int, period: PayPeriod) -> sqlite3.Row:
    conn.execute(
        """
        INSERT OR IGNORE INTO timesheets (worker_id, period_start, period_end, status)
        VALUES (?, ?, ?, 'open')
        """,
        (worker_id, period.start.isoformat(), period.end.isoformat()),
    )
    conn.commit()
    return conn.execute(
        "SELECT * FROM timesheets WHERE worker_id = ? AND period_start = ?",
        (worker_id, period.start.isoformat()),
    ).fetchone()


def summarize(conn: sqlite3.Connection, timesheet: sqlite3.Row) -> dict:
    worker = get_worker(conn, timesheet["worker_id"])
    company = get_company(conn, worker["company_id"])
    period = PayPeriod.starting(date.fromisoformat(timesheet["period_start"]))
    entries = entries_in_period(conn, worker["id"], period, company_timezone(company))
    return {
        "id": timesheet["id"],
        "worker_id": worker["id"],
        "worker_name": worker["name"],
        "period_start": timesheet["period_start"],
        "period_end": timesheet["period_end"],
        "status": timesheet["status"],
        "approved_by": timesheet["approved_by"],
        "approved_at": timesheet["approved_at"],
        "entry_count": len(entries),
        "total_minutes": sum(entry_minutes(entry) for entry in entries),
    }


def list_timesheets(conn: sqlite3.Connection, company_id: int, period: PayPeriod) -> list[dict]:
    get_company(conn, company_id)
    rows = conn.execute(
        """
        SELECT t.* FROM timesheets t
        JOIN workers w ON w.id = t.worker_id
        WHERE w.company_id = ? AND t.period_start = ?
        ORDER BY w.name
        """,
        (company_id, period.start.isoformat()),
    ).fetchall()
    return [summarize(conn, row) for row in rows]


def submit_timesheet(conn: sqlite3.Connection, timesheet_id: int) -> sqlite3.Row:
    timesheet = get_timesheet(conn, timesheet_id)
    if timesheet["status"] != "open":
        raise InvalidTransition(f"cannot submit a timesheet that is {timesheet['status']}")
    conn.execute("UPDATE timesheets SET status = 'submitted' WHERE id = ?", (timesheet_id,))
    conn.commit()
    return get_timesheet(conn, timesheet_id)


def approve_timesheet(conn: sqlite3.Connection, timesheet_id: int, approved_by: str) -> sqlite3.Row:
    timesheet = get_timesheet(conn, timesheet_id)
    if timesheet["status"] != "submitted":
        raise InvalidTransition(f"cannot approve a timesheet that is {timesheet['status']}")
    conn.execute(
        "UPDATE timesheets SET status = 'approved', approved_by = ?, approved_at = ? WHERE id = ?",
        (approved_by, to_iso(utcnow()), timesheet_id),
    )
    conn.commit()
    return get_timesheet(conn, timesheet_id)
