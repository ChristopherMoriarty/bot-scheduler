from dataclasses import dataclass
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from app.core.settings import ScheduleSettings
from app.models.appointment import Appointment
from app.models.offer import Offer
from app.repositories.appointment_repository import AppointmentRepository
from app.services.offers import OfferService


@dataclass(frozen=True, slots=True)
class TimeInterval:
    """Half-open time interval [start, end)."""

    start: datetime
    end: datetime

    def overlaps(self, other: "TimeInterval") -> bool:
        """Return True when intervals intersect."""
        return self.start < other.end and other.start < self.end


@dataclass(frozen=True, slots=True)
class DayAvailability:
    """Available slot starts for a concrete local date."""

    day: date
    slot_starts: tuple[datetime, ...]


class SlotService:
    """Calculate free booking slots from schedule and existing appointments."""

    def __init__(
        self,
        *,
        appointment_repository: AppointmentRepository,
        offer_service: OfferService,
        schedule: ScheduleSettings,
        timezone: str,
    ) -> None:
        self._appointment_repository = appointment_repository
        self._offer_service = offer_service
        self._schedule = schedule
        self._timezone = ZoneInfo(timezone)

    async def calculate_visit_duration_minutes(self, offer_ids: list[int]) -> int:
        """Sum selected offers duration and configured buffer."""
        if not offer_ids:
            return self._schedule.buffer_minutes

        total = 0
        for offer_id in offer_ids:
            offer = await self._offer_service.get_offer(offer_id)
            total += offer.duration_minutes
        return total + self._schedule.buffer_minutes

    async def list_available_days(
        self,
        *,
        offer_ids: list[int],
        now: datetime | None = None,
        page: int = 0,
        page_size: int = 7,
        exclude_appointment_id: int | None = None,
    ) -> tuple[list[DayAvailability], bool]:
        """Return a page of upcoming days that still have at least one free slot."""
        current = self._ensure_timezone(now or datetime.now(tz=self._timezone))
        duration = await self.calculate_visit_duration_minutes(offer_ids)
        busy = await self._load_busy_intervals(
            current=current,
            exclude_appointment_id=exclude_appointment_id,
        )

        days: list[DayAvailability] = []
        for offset in range(self._schedule.horizon_days):
            day = (current + timedelta(days=offset)).date()
            if day.weekday() not in self._schedule.workdays:
                continue
            slots = self._build_day_slots(
                day=day,
                duration_minutes=duration,
                busy_intervals=busy,
                now=current,
            )
            if slots:
                days.append(DayAvailability(day=day, slot_starts=tuple(slots)))

        start = page * page_size
        if start >= len(days):
            return [], False
        end = start + page_size
        return days[start:end], end < len(days)

    async def list_slots_for_day(
        self,
        *,
        day: date,
        offer_ids: list[int],
        now: datetime | None = None,
        exclude_appointment_id: int | None = None,
    ) -> list[datetime]:
        """Return free slot starts for a selected day."""
        current = self._ensure_timezone(now or datetime.now(tz=self._timezone))
        if day.weekday() not in self._schedule.workdays:
            return []

        duration = await self.calculate_visit_duration_minutes(offer_ids)
        busy = await self._load_busy_intervals(
            current=current,
            exclude_appointment_id=exclude_appointment_id,
        )
        return self._build_day_slots(
            day=day,
            duration_minutes=duration,
            busy_intervals=busy,
            now=current,
        )

    async def list_admin_free_days(
        self,
        *,
        page: int = 0,
        page_size: int = 7,
        horizon_days: int,
        now: datetime | None = None,
    ) -> tuple[list[DayAvailability], bool]:
        """Return a page of workdays with free slot starts for admin overview."""
        current = self._ensure_timezone(now or datetime.now(tz=self._timezone))
        duration = max(self._schedule.slot_step_minutes, 1)
        busy = await self._load_busy_intervals(
            current=current,
            horizon_days=horizon_days,
        )

        days: list[DayAvailability] = []
        for offset in range(horizon_days):
            day = (current + timedelta(days=offset)).date()
            if day.weekday() not in self._schedule.workdays:
                continue
            slots = self._build_day_slots(
                day=day,
                duration_minutes=duration,
                busy_intervals=busy,
                now=current,
            )
            days.append(DayAvailability(day=day, slot_starts=tuple(slots)))

        start = page * page_size
        if start >= len(days):
            return [], False
        end = start + page_size
        return days[start:end], end < len(days)

    async def list_admin_free_slots_for_day(
        self,
        *,
        day: date,
        horizon_days: int,
        now: datetime | None = None,
    ) -> list[datetime]:
        """Return free slot starts for admin overview of one day."""
        current = self._ensure_timezone(now or datetime.now(tz=self._timezone))
        if day.weekday() not in self._schedule.workdays:
            return []

        duration = max(self._schedule.slot_step_minutes, 1)
        busy = await self._load_busy_intervals(
            current=current,
            horizon_days=horizon_days,
        )
        return self._build_day_slots(
            day=day,
            duration_minutes=duration,
            busy_intervals=busy,
            now=current,
        )

    async def is_slot_available(
        self,
        *,
        slot_at: datetime,
        offer_ids: list[int],
        exclude_appointment_id: int | None = None,
        now: datetime | None = None,
    ) -> bool:
        """Return True when the slot still fits for the given offers."""
        slot = self._ensure_timezone(slot_at)
        available = await self.list_slots_for_day(
            day=slot.date(),
            offer_ids=offer_ids,
            now=now,
            exclude_appointment_id=exclude_appointment_id,
        )
        return slot in available

    async def _load_busy_intervals(
        self,
        *,
        current: datetime,
        exclude_appointment_id: int | None = None,
        horizon_days: int | None = None,
    ) -> list[TimeInterval]:
        days = horizon_days if horizon_days is not None else self._schedule.horizon_days
        window_start = datetime.combine(
            current.date(),
            self._schedule.day_start,
            tzinfo=self._timezone,
        ) - timedelta(hours=12)
        window_end = datetime.combine(
            current.date() + timedelta(days=days + 1),
            self._schedule.day_start,
            tzinfo=self._timezone,
        )
        appointments = await self._appointment_repository.list_between(
            starts_at=window_start,
            ends_at=window_end,
        )
        return [
            self._appointment_to_interval(item)
            for item in appointments
            if exclude_appointment_id is None or item.id != exclude_appointment_id
        ]

    def _appointment_to_interval(self, appointment: Appointment) -> TimeInterval:
        start = self._ensure_timezone(appointment.scheduled_at)
        offers_duration = sum(offer.duration_minutes for offer in appointment.offers)
        end = start + timedelta(
            minutes=offers_duration + self._schedule.buffer_minutes,
        )
        return TimeInterval(start=start, end=end)

    def _build_day_slots(
        self,
        *,
        day: date,
        duration_minutes: int,
        busy_intervals: list[TimeInterval],
        now: datetime,
    ) -> list[datetime]:
        day_start = datetime.combine(day, self._schedule.day_start, tzinfo=self._timezone)
        day_end = datetime.combine(day, self._schedule.day_end, tzinfo=self._timezone)
        earliest = now + timedelta(minutes=self._schedule.lead_time_minutes)
        step = timedelta(minutes=self._schedule.slot_step_minutes)
        visit = timedelta(minutes=duration_minutes)

        slots: list[datetime] = []
        cursor = day_start
        while cursor + visit <= day_end:
            if cursor >= earliest:
                candidate = TimeInterval(start=cursor, end=cursor + visit)
                if not any(candidate.overlaps(busy) for busy in busy_intervals):
                    slots.append(cursor)
            cursor += step
        return slots

    def _ensure_timezone(self, value: datetime) -> datetime:
        if value.tzinfo is None:
            return value.replace(tzinfo=self._timezone)
        return value.astimezone(self._timezone)


def appointment_duration_minutes(offers: list[Offer], buffer_minutes: int) -> int:
    """Helper for tests and future booking creation."""
    return sum(offer.duration_minutes for offer in offers) + buffer_minutes
