import pytest

from hourglass import entries
from tests.conftest import local


def test_create_entry(conn, worker):
    entry = entries.create_entry(conn, worker, local(2026, 11, 2, 9), local(2026, 11, 2, 17), "mobile", "req-1")
    assert entry["worker_id"] == worker
    assert entries.entry_minutes(entry) == 480


def test_create_entry_is_idempotent(conn, worker):
    first = entries.create_entry(conn, worker, local(2026, 11, 2, 9), local(2026, 11, 2, 17), "mobile", "req-1")
    second = entries.create_entry(conn, worker, local(2026, 11, 2, 9), local(2026, 11, 2, 17), "mobile", "req-1")
    assert first["id"] == second["id"]
    assert conn.execute("SELECT COUNT(*) FROM time_entries").fetchone()[0] == 1


def test_rejects_clock_out_before_clock_in(conn, worker):
    with pytest.raises(entries.InvalidEntry):
        entries.create_entry(conn, worker, local(2026, 11, 2, 17), local(2026, 11, 2, 9), "mobile", "req-1")


def test_rejects_shift_over_sixteen_hours(conn, worker):
    with pytest.raises(entries.InvalidEntry):
        entries.create_entry(conn, worker, local(2026, 11, 2, 0), local(2026, 11, 2, 17), "web", "req-1")


def test_kiosk_batch_creates_entries(conn, worker):
    punches = [
        {"worker_id": worker, "clock_in": local(2026, 11, 2, 9), "clock_out": local(2026, 11, 2, 17)},
        {"worker_id": worker, "clock_in": local(2026, 11, 3, 9), "clock_out": local(2026, 11, 3, 17)},
    ]
    assert len(entries.create_kiosk_batch(conn, punches)) == 2


def test_kiosk_batch_is_all_or_nothing(conn, worker):
    punches = [
        {"worker_id": worker, "clock_in": local(2026, 11, 2, 9), "clock_out": local(2026, 11, 2, 17)},
        {"worker_id": worker, "clock_in": local(2026, 11, 3, 17), "clock_out": local(2026, 11, 3, 9)},
    ]
    with pytest.raises(entries.InvalidEntry):
        entries.create_kiosk_batch(conn, punches)
    assert conn.execute("SELECT COUNT(*) FROM time_entries").fetchone()[0] == 0
