CREATE TABLE IF NOT EXISTS companies (
    id          INTEGER PRIMARY KEY,
    name        TEXT NOT NULL,
    timezone    TEXT NOT NULL,
    created_at  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS workers (
    id          INTEGER PRIMARY KEY,
    company_id  INTEGER NOT NULL REFERENCES companies (id),
    name        TEXT NOT NULL,
    active      INTEGER NOT NULL DEFAULT 1
);

CREATE INDEX IF NOT EXISTS idx_workers_company ON workers (company_id);

-- A completed shift. Timestamps are UTC, ISO-8601.
CREATE TABLE IF NOT EXISTS time_entries (
    id                 INTEGER PRIMARY KEY,
    worker_id          INTEGER NOT NULL REFERENCES workers (id),
    clock_in           TEXT NOT NULL,
    clock_out          TEXT NOT NULL,
    source             TEXT NOT NULL CHECK (source IN ('mobile', 'web', 'kiosk')),
    client_request_id  TEXT,
    created_at         TEXT NOT NULL
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_entries_request
    ON time_entries (client_request_id)
    WHERE client_request_id IS NOT NULL;

CREATE INDEX IF NOT EXISTS idx_entries_worker_clock_in
    ON time_entries (worker_id, clock_in);

-- One per worker per weekly pay period (Monday through Sunday, company-local dates).
CREATE TABLE IF NOT EXISTS timesheets (
    id            INTEGER PRIMARY KEY,
    worker_id     INTEGER NOT NULL REFERENCES workers (id),
    period_start  TEXT NOT NULL,
    period_end    TEXT NOT NULL,
    status        TEXT NOT NULL CHECK (status IN ('open', 'submitted', 'approved')),
    approved_by   TEXT,
    approved_at   TEXT,
    UNIQUE (worker_id, period_start)
);

CREATE INDEX IF NOT EXISTS idx_timesheets_period ON timesheets (period_start);

-- A payroll export for one company and pay period.
CREATE TABLE IF NOT EXISTS export_runs (
    id             INTEGER PRIMARY KEY,
    company_id     INTEGER NOT NULL REFERENCES companies (id),
    period_start   TEXT NOT NULL,
    period_end     TEXT NOT NULL,
    status         TEXT NOT NULL CHECK (status IN ('succeeded', 'failed')),
    started_at     TEXT NOT NULL,
    finished_at    TEXT,
    line_count     INTEGER NOT NULL DEFAULT 0,
    total_minutes  INTEGER NOT NULL DEFAULT 0,
    UNIQUE (company_id, period_start)
);

-- Minutes worked by one worker on one company-local date. This is what payroll pays from.
CREATE TABLE IF NOT EXISTS export_lines (
    id             INTEGER PRIMARY KEY,
    export_run_id  INTEGER NOT NULL REFERENCES export_runs (id),
    worker_id      INTEGER NOT NULL REFERENCES workers (id),
    work_date      TEXT NOT NULL,
    minutes        INTEGER NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_export_lines_run ON export_lines (export_run_id);
