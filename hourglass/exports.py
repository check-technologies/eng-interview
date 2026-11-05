import sqlite3
from collections import defaultdict
from datetime import date, datetime

from hourglass.companies import NotFound, company_timezone, get_company
from hourglass.entries import entries_in_period
from hourglass.timeutil import PayPeriod, from_iso, split_by_local_day, to_iso, utcnow


class AlreadyExported(Exception):
    pass


def run_export(
    conn: sqlite3.Connection,
    company_id: int,
    period: PayPeriod,
    now: datetime | None = None,
) -> sqlite3.Row:
    """Export approved hours for one company and pay period.

    Produces one line per worker per work date. Payroll pays from these lines,
    so a shift that crosses midnight contributes to both dates it touches.
    Timesheets that are not approved are left out and can be picked up by
    payroll as an off-cycle adjustment.
    """
    company = get_company(conn, company_id)
    tz = company_timezone(company)
    started_at = now or utcnow()

    already = conn.execute(
        "SELECT id FROM export_runs WHERE company_id = ? AND period_start = ?",
        (company_id, period.start.isoformat()),
    ).fetchone()
    if already is not None:
        raise AlreadyExported(f"company {company_id} already exported for {period.start.isoformat()}")

    approved = conn.execute(
        """
        SELECT t.worker_id FROM timesheets t
        JOIN workers w ON w.id = t.worker_id
        WHERE w.company_id = ? AND t.period_start = ? AND t.status = 'approved'
        """,
        (company_id, period.start.isoformat()),
    ).fetchall()

    minutes_by_line: dict[tuple[int, date], int] = defaultdict(int)
    for row in approved:
        for entry in entries_in_period(conn, row["worker_id"], period, tz):
            segments = split_by_local_day(from_iso(entry["clock_in"]), from_iso(entry["clock_out"]), tz)
            for work_date, minutes in segments:
                if not (period.start <= work_date <= period.end):
                    continue
                minutes_by_line[(row["worker_id"], work_date)] += minutes

    cursor = conn.execute(
        """
        INSERT INTO export_runs (company_id, period_start, period_end, status, started_at)
        VALUES (?, ?, ?, 'succeeded', ?)
        """,
        (company_id, period.start.isoformat(), period.end.isoformat(), to_iso(started_at)),
    )
    run_id = cursor.lastrowid
    conn.executemany(
        "INSERT INTO export_lines (export_run_id, worker_id, work_date, minutes) VALUES (?, ?, ?, ?)",
        [
            (run_id, worker_id, work_date.isoformat(), minutes)
            for (worker_id, work_date), minutes in sorted(minutes_by_line.items())
        ],
    )
    conn.execute(
        "UPDATE export_runs SET finished_at = ?, line_count = ?, total_minutes = ? WHERE id = ?",
        (to_iso(now or utcnow()), len(minutes_by_line), sum(minutes_by_line.values()), run_id),
    )
    conn.commit()
    return get_export(conn, run_id)


def get_export(conn: sqlite3.Connection, run_id: int) -> sqlite3.Row:
    row = conn.execute("SELECT * FROM export_runs WHERE id = ?", (run_id,)).fetchone()
    if row is None:
        raise NotFound(f"export {run_id} not found")
    return row


def export_lines(conn: sqlite3.Connection, run_id: int) -> list[sqlite3.Row]:
    return conn.execute(
        "SELECT * FROM export_lines WHERE export_run_id = ? ORDER BY worker_id, work_date",
        (run_id,),
    ).fetchall()
