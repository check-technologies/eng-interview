# Changelog

## 0.4.2 (2026-11-05)

- Export lines now stay inside the pay period being exported. Mercy Home Care's
  bookkeeper flagged lines dated the Monday after the period ended, which their payroll
  provider's import screen shows as a warning.

## 0.4.1 (2026-09-16)

- HTTP API, including a batch sync endpoint for kiosks that buffer punches offline.

## 0.4.0 (2026-09-02)

- Timesheet list by company and pay period, for the manager dashboard.

## 0.3.0 (2026-08-19)

- Weekly payroll export. Shifts that cross midnight are split across work dates.

## 0.2.0 (2026-08-03)

- Companies, workers, time entries and weekly timesheets.
