from datetime import date

import pytest

from hourglass import entries, exports, timesheets
from hourglass.timeutil import PayPeriod
from tests.conftest import local

PERIOD = PayPeriod.starting(date(2026, 11, 2))


def approve(conn, worker):
    timesheet = timesheets.get_or_create_timesheet(conn, worker, PERIOD)
    timesheets.submit_timesheet(conn, timesheet["id"])
    timesheets.approve_timesheet(conn, timesheet["id"], "dana@testdiner.example")


def lines(conn, run):
    return [(line["work_date"], line["minutes"]) for line in exports.export_lines(conn, run["id"])]


def test_export_one_line_per_work_date(conn, company, worker):
    entries.create_entry(conn, worker, local(2026, 11, 2, 9), local(2026, 11, 2, 17), "mobile", "a")
    entries.create_entry(conn, worker, local(2026, 11, 3, 9), local(2026, 11, 3, 13), "mobile", "b")
    approve(conn, worker)

    run = exports.run_export(conn, company, PERIOD)

    assert run["status"] == "succeeded"
    assert run["total_minutes"] == 720
    assert lines(conn, run) == [("2026-11-02", 480), ("2026-11-03", 240)]


def test_export_combines_split_shifts_on_one_date(conn, company, worker):
    entries.create_entry(conn, worker, local(2026, 11, 2, 7), local(2026, 11, 2, 11), "mobile", "a")
    entries.create_entry(conn, worker, local(2026, 11, 2, 16), local(2026, 11, 2, 20), "mobile", "b")
    approve(conn, worker)

    run = exports.run_export(conn, company, PERIOD)

    assert lines(conn, run) == [("2026-11-02", 480)]


def test_export_splits_overnight_shift_across_dates(conn, company, worker):
    entries.create_entry(conn, worker, local(2026, 11, 3, 22), local(2026, 11, 4, 6), "mobile", "a")
    approve(conn, worker)

    run = exports.run_export(conn, company, PERIOD)

    assert lines(conn, run) == [("2026-11-03", 120), ("2026-11-04", 360)]


def test_export_lines_stay_inside_pay_period(conn, company, worker):
    entries.create_entry(conn, worker, local(2026, 11, 8, 22), local(2026, 11, 9, 6), "mobile", "a")
    approve(conn, worker)

    run = exports.run_export(conn, company, PERIOD)

    assert lines(conn, run) == [("2026-11-08", 120)]


def test_export_skips_unapproved_timesheets(conn, company, worker):
    entries.create_entry(conn, worker, local(2026, 11, 2, 9), local(2026, 11, 2, 17), "mobile", "a")
    timesheets.get_or_create_timesheet(conn, worker, PERIOD)

    run = exports.run_export(conn, company, PERIOD)

    assert run["line_count"] == 0


def test_cannot_export_same_period_twice(conn, company, worker):
    exports.run_export(conn, company, PERIOD)
    with pytest.raises(exports.AlreadyExported):
        exports.run_export(conn, company, PERIOD)
