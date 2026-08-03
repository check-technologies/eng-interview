import sqlite3
from zoneinfo import ZoneInfo


class NotFound(Exception):
    pass


def get_company(conn: sqlite3.Connection, company_id: int) -> sqlite3.Row:
    row = conn.execute("SELECT * FROM companies WHERE id = ?", (company_id,)).fetchone()
    if row is None:
        raise NotFound(f"company {company_id} not found")
    return row


def get_worker(conn: sqlite3.Connection, worker_id: int) -> sqlite3.Row:
    row = conn.execute("SELECT * FROM workers WHERE id = ?", (worker_id,)).fetchone()
    if row is None:
        raise NotFound(f"worker {worker_id} not found")
    return row


def company_timezone(company: sqlite3.Row) -> ZoneInfo:
    return ZoneInfo(company["timezone"])
