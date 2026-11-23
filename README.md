# Hourglass

Hourglass is a timesheet service for hourly teams. Workers record shifts, managers approve
weekly timesheets, and approved hours are exported to the customer's payroll provider.

This repository is used in Check engineering interviews. Hourglass is a fictional product
and all of the data is generated.

## Before your interview

1. Clone the repo and run the setup below. Make sure the tests pass.
2. Set up whatever AI tooling you normally work with so it's ready to use in this repo.

That's all. You don't need to study the code in advance.

## Setup

Requires Python 3.11+ and [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run pytest
uv run uvicorn hourglass.api:app --reload
```

The API serves interactive docs at http://localhost:8000/docs.

## How it works

- **Companies** are Hourglass customers. Each has a timezone.
- **Workers** belong to a company.
- **Time entries** are completed shifts with a clock-in and clock-out, stored in UTC. They
  arrive from the mobile app, the web app, or a shared kiosk. Clients send an
  `Idempotency-Key` header on writes, so retries are safe.
- **Timesheets** group a worker's entries into a weekly pay period, Monday through Sunday
  in the company's timezone. A worker submits a timesheet and a manager approves it.
- **Exports** turn approved timesheets into one line per worker per work date. The
  customer's payroll provider pays from those lines. Exports run on a schedule after each
  pay period closes.

## Layout

```
hourglass/
  api.py         HTTP routes
  entries.py     recording shifts
  timesheets.py  weekly timesheets and approval
  exports.py     payroll export
  timeutil.py    pay periods and timezone helpers
  schema.sql     database schema
data/
  hourglass.db   data snapshot (SQLite)
tests/
```

## Data snapshot

`data/hourglass.db` is a snapshot of the production database taken on Monday,
November 23, 2026. Open it with any SQLite client:

```bash
sqlite3 data/hourglass.db ".tables"
```

The API reads and writes this file. To get back to the original snapshot:

```bash
git checkout data/hourglass.db
```
