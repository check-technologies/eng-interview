from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo


@dataclass(frozen=True)
class PayPeriod:
    """A weekly pay period: Monday through Sunday, in company-local dates."""

    start: date
    end: date

    @classmethod
    def starting(cls, start: date) -> "PayPeriod":
        if start.weekday() != 0:
            raise ValueError(f"pay periods start on a Monday, got {start.isoformat()}")
        return cls(start=start, end=start + timedelta(days=6))

    @classmethod
    def containing(cls, day: date) -> "PayPeriod":
        return cls.starting(day - timedelta(days=day.weekday()))

    def utc_bounds(self, tz: ZoneInfo) -> tuple[datetime, datetime]:
        """The half-open UTC interval covering this period in the given timezone."""
        return local_midnight(self.start, tz), local_midnight(self.end + timedelta(days=1), tz)


def utcnow() -> datetime:
    return datetime.now(UTC)


def to_iso(moment: datetime) -> str:
    return moment.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def from_iso(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(UTC)


def local_midnight(day: date, tz: ZoneInfo) -> datetime:
    return datetime.combine(day, time.min, tzinfo=tz).astimezone(UTC)


def minutes_between(start: datetime, end: datetime) -> int:
    return int((end - start).total_seconds() // 60)


def split_by_local_day(start: datetime, end: datetime, tz: ZoneInfo) -> list[tuple[date, int]]:
    """Split a UTC interval into (local date, minutes) segments at local midnight."""
    segments = []
    cursor = start
    while cursor < end:
        local_day = cursor.astimezone(tz).date()
        segment_end = min(end, local_midnight(local_day + timedelta(days=1), tz))
        segments.append((local_day, minutes_between(cursor, segment_end)))
        cursor = segment_end
    return segments
