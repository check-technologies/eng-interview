from datetime import date

import pytest

from hourglass import entries, timesheets
from hourglass.timeutil import PayPeriod
from tests.conftest import local

PERIOD = PayPeriod.starting(date(2026, 11, 2))


def test_pay_period_must_start_on_monday():
    with pytest.raises(ValueError):
        PayPeriod.starting(date(2026, 11, 3))


def test_pay_period_containing():
    assert PayPeriod.containing(date(2026, 11, 5)) == PERIOD


def test_summary_totals_entries_in_period(conn, worker):
    entries.create_entry(conn, worker, local(2026, 11, 2, 9), local(2026, 11, 2, 17), "mobile", "a")
    entries.create_entry(conn, worker, local(2026, 11, 3, 9), local(2026, 11, 3, 13), "mobile", "b")
    entries.create_entry(conn, worker, local(2026, 11, 9, 9), local(2026, 11, 9, 17), "mobile", "c")
    timesheet = timesheets.get_or_create_timesheet(conn, worker, PERIOD)

    summary = timesheets.summarize(conn, timesheet)

    assert summary["entry_count"] == 2
    assert summary["total_minutes"] == 720


def test_submit_then_approve(conn, worker):
    timesheet = timesheets.get_or_create_timesheet(conn, worker, PERIOD)
    timesheets.submit_timesheet(conn, timesheet["id"])
    approved = timesheets.approve_timesheet(conn, timesheet["id"], "dana@testdiner.example")
    assert approved["status"] == "approved"
    assert approved["approved_by"] == "dana@testdiner.example"


def test_cannot_approve_open_timesheet(conn, worker):
    timesheet = timesheets.get_or_create_timesheet(conn, worker, PERIOD)
    with pytest.raises(timesheets.InvalidTransition):
        timesheets.approve_timesheet(conn, timesheet["id"], "dana@testdiner.example")


def test_list_timesheets_for_company(conn, company, worker):
    timesheets.get_or_create_timesheet(conn, worker, PERIOD)
    listed = timesheets.list_timesheets(conn, company, PERIOD)
    assert [row["worker_name"] for row in listed] == ["Sam Ortiz"]
