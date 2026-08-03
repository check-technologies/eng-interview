from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from hourglass import db
from hourglass.timeutil import to_iso, utcnow

NEW_YORK = ZoneInfo("America/New_York")


@pytest.fixture
def conn(tmp_path):
    connection = db.connect(tmp_path / "test.db")
    db.init_schema(connection)
    yield connection
    connection.close()


@pytest.fixture
def company(conn):
    cursor = conn.execute(
        "INSERT INTO companies (name, timezone, created_at) VALUES (?, ?, ?)",
        ("Test Diner", "America/New_York", to_iso(utcnow())),
    )
    conn.commit()
    return cursor.lastrowid


@pytest.fixture
def worker(conn, company):
    cursor = conn.execute("INSERT INTO workers (company_id, name) VALUES (?, ?)", (company, "Sam Ortiz"))
    conn.commit()
    return cursor.lastrowid


def local(year, month, day, hour, minute=0):
    return datetime(year, month, day, hour, minute, tzinfo=NEW_YORK)
