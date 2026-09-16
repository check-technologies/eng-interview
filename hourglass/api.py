from datetime import date, datetime

from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel

from hourglass import db, entries, exports, timesheets
from hourglass.companies import NotFound
from hourglass.timeutil import PayPeriod

app = FastAPI(title="Hourglass")


def get_conn():
    conn = db.connect()
    try:
        yield conn
    finally:
        conn.close()


class EntryIn(BaseModel):
    worker_id: int
    clock_in: datetime
    clock_out: datetime
    source: str = "mobile"


class KioskPunch(BaseModel):
    worker_id: int
    clock_in: datetime
    clock_out: datetime


class KioskBatchIn(BaseModel):
    device_id: str
    punches: list[KioskPunch]


class ApproveIn(BaseModel):
    approved_by: str


class ExportIn(BaseModel):
    company_id: int
    period_start: date


def _period(period_start: date) -> PayPeriod:
    try:
        return PayPeriod.starting(period_start)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error))


@app.post("/time-entries", status_code=201)
def create_time_entry(body: EntryIn, idempotency_key: str = Header(), conn=Depends(get_conn)):
    try:
        entry = entries.create_entry(
            conn, body.worker_id, body.clock_in, body.clock_out, body.source, idempotency_key
        )
    except NotFound as error:
        raise HTTPException(status_code=404, detail=str(error))
    except entries.InvalidEntry as error:
        raise HTTPException(status_code=422, detail=str(error))
    return dict(entry)


@app.post("/kiosk/sync", status_code=201)
def sync_kiosk(body: KioskBatchIn, conn=Depends(get_conn)):
    try:
        entry_ids = entries.create_kiosk_batch(conn, [punch.model_dump() for punch in body.punches])
    except NotFound as error:
        raise HTTPException(status_code=404, detail=str(error))
    except entries.InvalidEntry as error:
        raise HTTPException(status_code=422, detail=str(error))
    return {"device_id": body.device_id, "entry_ids": entry_ids}


@app.get("/timesheets")
def list_timesheets(company_id: int, period_start: date, conn=Depends(get_conn)):
    try:
        return timesheets.list_timesheets(conn, company_id, _period(period_start))
    except NotFound as error:
        raise HTTPException(status_code=404, detail=str(error))


@app.get("/timesheets/{timesheet_id}")
def get_timesheet(timesheet_id: int, conn=Depends(get_conn)):
    try:
        return timesheets.summarize(conn, timesheets.get_timesheet(conn, timesheet_id))
    except NotFound as error:
        raise HTTPException(status_code=404, detail=str(error))


@app.post("/timesheets/{timesheet_id}/submit")
def submit_timesheet(timesheet_id: int, conn=Depends(get_conn)):
    try:
        return dict(timesheets.submit_timesheet(conn, timesheet_id))
    except NotFound as error:
        raise HTTPException(status_code=404, detail=str(error))
    except timesheets.InvalidTransition as error:
        raise HTTPException(status_code=409, detail=str(error))


@app.post("/timesheets/{timesheet_id}/approve")
def approve_timesheet(timesheet_id: int, body: ApproveIn, conn=Depends(get_conn)):
    try:
        return dict(timesheets.approve_timesheet(conn, timesheet_id, body.approved_by))
    except NotFound as error:
        raise HTTPException(status_code=404, detail=str(error))
    except timesheets.InvalidTransition as error:
        raise HTTPException(status_code=409, detail=str(error))


@app.post("/exports", status_code=201)
def create_export(body: ExportIn, conn=Depends(get_conn)):
    try:
        run = exports.run_export(conn, body.company_id, _period(body.period_start))
    except NotFound as error:
        raise HTTPException(status_code=404, detail=str(error))
    except exports.AlreadyExported as error:
        raise HTTPException(status_code=409, detail=str(error))
    return dict(run)


@app.get("/exports/{run_id}")
def get_export(run_id: int, conn=Depends(get_conn)):
    try:
        run = exports.get_export(conn, run_id)
    except NotFound as error:
        raise HTTPException(status_code=404, detail=str(error))
    return {**dict(run), "lines": [dict(line) for line in exports.export_lines(conn, run_id)]}
