from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from decimal import Decimal
from enum import Enum
from zoneinfo import ZoneInfo

from app.core.constants import (
    ADMIN_APPOINTMENT_TELEGRAM_ID_ONLY,
    ADMIN_APPOINTMENT_TELEGRAM_WITH_USERNAME,
    ADMIN_CLIENTS_APPOINTMENT_LINE,
    ADMIN_CLIENTS_DETAILS,
    ADMIN_CLIENTS_NO_APPOINTMENTS,
    ADMIN_CLIENTS_OFFLINE_TELEGRAM,
    ADMIN_CLIENTS_UNKNOWN_NAME,
    ADMIN_FINANCE_MONTH_NAMES,
    ADMIN_SCHEDULE_APPT_BUTTON,
    ADMIN_SCHEDULE_COUNT_FEW,
    ADMIN_SCHEDULE_COUNT_MANY,
    ADMIN_SCHEDULE_COUNT_ONE,
    ADMIN_SCHEDULE_DAY_BUTTON,
    ADMIN_SCHEDULE_DETAILS,
    ADMIN_SCHEDULE_UNKNOWN_CLIENT,
    MY_APPOINTMENTS_DETAILS,
    MY_APPOINTMENTS_ITEM_BUTTON,
    MY_APPOINTMENTS_OFFERS_AND_TIME_UPDATED,
    MY_APPOINTMENTS_OFFERS_UPDATED,
    MY_APPOINTMENTS_TIME_UPDATED,
)
from app.exceptions.appointment import AppointmentNotFoundError
from app.models.appointment import Appointment
from app.models.offer import Offer
from app.models.user import User
from app.repositories.appointment_repository import AppointmentRepository
from app.services.offers import OfferService
from app.services.offers.mappers import format_offer_line
from app.services.slots import SlotService
from app.utils.day_labels import format_day_label
from app.utils.ua_plural import format_ua_count


@dataclass(frozen=True, slots=True)
class ScheduleDaySummary:
    """One day row for the admin schedule list."""

    day: date
    appointments_count: int


@dataclass(frozen=True, slots=True)
class FinancePeriodSummary:
    """Earnings for a calendar year or month."""

    year: int
    month: int | None
    total: Decimal


class OffersChangeStatus(str, Enum):
    """Result of attempting to change appointment offers."""

    APPLIED = "applied"
    CONFLICT = "conflict"
    NOT_FOUND = "not_found"


class RescheduleStatus(str, Enum):
    """Result of attempting to reschedule an appointment."""

    OK = "ok"
    SLOT_TAKEN = "slot_taken"
    NOT_FOUND = "not_found"


@dataclass(frozen=True, slots=True)
class OffersChangeResult:
    """Outcome of offers change with optional conflict payload."""

    status: OffersChangeStatus
    message: str | None = None
    pending_offer_ids: tuple[int, ...] | None = None


@dataclass(frozen=True, slots=True)
class RescheduleResult:
    """Outcome of reschedule / offers+time update."""

    status: RescheduleStatus
    message: str | None = None


class AppointmentService:
    """Business logic for appointments."""

    def __init__(
        self,
        *,
        repository: AppointmentRepository,
        offer_service: OfferService,
        slot_service: SlotService,
        buffer_minutes: int,
        timezone: str,
    ) -> None:
        self._repository = repository
        self._offer_service = offer_service
        self._slot_service = slot_service
        self._buffer_minutes = buffer_minutes
        self._timezone = ZoneInfo(timezone)

    async def create_appointment(
        self,
        *,
        user_id: int,
        scheduled_at: datetime,
        offers: list[Offer],
    ) -> Appointment:
        """Create a booking for the given user and offers."""
        return await self._repository.create(
            user_id=user_id,
            scheduled_at=scheduled_at,
            offers=offers,
        )

    async def list_upcoming_for_user(
        self,
        *,
        user_id: int,
        from_at: datetime | None = None,
    ) -> list[Appointment]:
        """Return future appointments for a user."""
        current = from_at or datetime.now(tz=self._timezone)
        current = self._ensure_timezone(current)
        return await self._repository.list_upcoming_for_user(
            user_id=user_id,
            from_at=current,
        )

    async def list_for_user(self, *, user_id: int) -> list[Appointment]:
        """Return all appointments for a user ordered by time."""
        return await self._repository.list_for_user(user_id=user_id)

    async def list_due_for_reminder(
        self,
        *,
        now: datetime | None = None,
        hours_before: int = 24,
    ) -> list[Appointment]:
        """Return appointments due for a client reminder within ``hours_before``."""
        current = self._ensure_timezone(now or datetime.now(tz=self._timezone))
        before = current + timedelta(hours=hours_before)
        return await self._repository.list_due_for_reminder(
            now=current,
            before=before,
        )

    async def mark_reminder_sent(
        self,
        appointment: Appointment,
        *,
        sent_at: datetime | None = None,
    ) -> Appointment:
        """Persist that a reminder was delivered for the appointment."""
        current = self._ensure_timezone(sent_at or datetime.now(tz=self._timezone))
        return await self._repository.mark_reminder_sent(
            appointment,
            sent_at=current,
        )

    def format_appointments_count(self, count: int) -> str:
        """Ukrainian plural label for appointment counts."""
        return format_ua_count(
            count,
            one=ADMIN_SCHEDULE_COUNT_ONE,
            few=ADMIN_SCHEDULE_COUNT_FEW,
            many=ADMIN_SCHEDULE_COUNT_MANY,
        )

    def format_admin_client_details(
        self,
        user: User,
        appointments: list[Appointment],
        *,
        now: datetime | None = None,
    ) -> str:
        """Format full client card for admin clients browse."""
        current = self._ensure_timezone(now or datetime.now(tz=self._timezone))
        upcoming: list[Appointment] = []
        past: list[Appointment] = []
        for appointment in appointments:
            if self._ensure_timezone(appointment.scheduled_at) >= current:
                upcoming.append(appointment)
            else:
                past.append(appointment)
        past.reverse()

        if user.telegram_id < 0:
            telegram = ADMIN_CLIENTS_OFFLINE_TELEGRAM
        elif user.username:
            telegram = ADMIN_APPOINTMENT_TELEGRAM_WITH_USERNAME.format(
                telegram_id=user.telegram_id,
                username=user.username,
            )
        else:
            telegram = ADMIN_APPOINTMENT_TELEGRAM_ID_ONLY.format(
                telegram_id=user.telegram_id,
            )

        return ADMIN_CLIENTS_DETAILS.format(
            name=user.name or ADMIN_CLIENTS_UNKNOWN_NAME,
            phone=user.phone or "—",
            notes=user.notes or "—",
            telegram=telegram,
            count_label=self.format_appointments_count(len(appointments)),
            upcoming=self._format_client_appointment_lines(upcoming),
            past=self._format_client_appointment_lines(past),
        )

    def _format_client_appointment_lines(
        self,
        appointments: list[Appointment],
    ) -> str:
        if not appointments:
            return ADMIN_CLIENTS_NO_APPOINTMENTS
        lines = []
        for appointment in appointments:
            local = self._to_local(appointment.scheduled_at)
            offers = ", ".join(offer.name for offer in appointment.offers) or "—"
            lines.append(
                ADMIN_CLIENTS_APPOINTMENT_LINE.format(
                    slot=local.strftime("%d.%m.%Y %H:%M"),
                    offers=offers,
                    price=self.format_money(self.appointment_total(appointment)),
                ),
            )
        return "\n".join(lines)

    async def count_for_day(self, *, day: date | None = None) -> int:
        """Count appointments scheduled on the given local day."""
        local_day = day or datetime.now(tz=self._timezone).date()
        starts_at = datetime.combine(local_day, time.min, tzinfo=self._timezone)
        ends_at = starts_at + timedelta(days=1)
        return await self._repository.count_between(
            starts_at=starts_at,
            ends_at=ends_at,
        )

    async def list_schedule_days(
        self,
        *,
        page: int = 0,
        page_size: int = 7,
        horizon_days: int,
        from_day: date | None = None,
        workdays: list[int] | None = None,
        only_with_appointments: bool = False,
    ) -> tuple[list[ScheduleDaySummary], bool]:
        """Return a page of workdays with appointment counts (skips days off)."""
        today = from_day or datetime.now(tz=self._timezone).date()
        allowed_weekdays = set(workdays if workdays is not None else range(7))

        workday_dates = [
            today + timedelta(days=offset)
            for offset in range(horizon_days)
            if (today + timedelta(days=offset)).weekday() in allowed_weekdays
        ]

        window_start = datetime.combine(today, time.min, tzinfo=self._timezone)
        window_end = window_start + timedelta(days=horizon_days)
        appointments = await self._repository.list_between(
            starts_at=window_start,
            ends_at=window_end,
        )
        counts: dict[date, int] = {}
        for appointment in appointments:
            local_day = self._to_local(appointment.scheduled_at).date()
            counts[local_day] = counts.get(local_day, 0) + 1

        if only_with_appointments:
            workday_dates = [day for day in workday_dates if counts.get(day, 0) > 0]

        start = page * page_size
        if start >= len(workday_dates):
            return [], False
        end = start + page_size
        page_dates = workday_dates[start:end]

        days = [
            ScheduleDaySummary(
                day=day,
                appointments_count=counts.get(day, 0),
            )
            for day in page_dates
        ]
        return days, end < len(workday_dates)

    async def delete_appointment(self, *, appointment_id: int) -> None:
        """Delete an appointment by id or raise if missing."""
        appointment = await self.get_by_id(appointment_id=appointment_id)
        await self._repository.delete(appointment)

    def appointment_total(self, appointment: Appointment) -> Decimal:
        """Sum offer prices for one appointment."""
        return sum(
            (offer.price for offer in appointment.offers),
            start=Decimal(0),
        )

    async def get_finance_overview(
        self,
        *,
        now: datetime | None = None,
    ) -> tuple[Decimal, list[FinancePeriodSummary]]:
        """
        Return total past earnings and per-year totals.

        Only appointments with ``scheduled_at`` strictly before ``now`` count.
        Years without past appointments are omitted.
        """
        current = self._ensure_timezone(now or datetime.now(tz=self._timezone))
        appointments = await self._repository.list_before(before=current)
        year_totals: dict[int, Decimal] = {}
        grand_total = Decimal(0)
        for appointment in appointments:
            amount = self.appointment_total(appointment)
            grand_total += amount
            year = self._to_local(appointment.scheduled_at).year
            year_totals[year] = year_totals.get(year, Decimal(0)) + amount

        years = [
            FinancePeriodSummary(year=year, month=None, total=year_totals[year])
            for year in sorted(year_totals, reverse=True)
        ]
        return grand_total, years

    async def list_finance_months(
        self,
        *,
        year: int,
        now: datetime | None = None,
    ) -> tuple[Decimal, list[FinancePeriodSummary]]:
        """Return year total and month totals for months that have past appointments."""
        current = self._ensure_timezone(now or datetime.now(tz=self._timezone))
        appointments = await self._repository.list_before(before=current)
        month_totals: dict[int, Decimal] = {}
        year_total = Decimal(0)
        for appointment in appointments:
            local = self._to_local(appointment.scheduled_at)
            if local.year != year:
                continue
            amount = self.appointment_total(appointment)
            year_total += amount
            month_totals[local.month] = month_totals.get(local.month, Decimal(0)) + amount

        months = [
            FinancePeriodSummary(year=year, month=month, total=month_totals[month]) for month in sorted(month_totals)
        ]
        return year_total, months

    async def get_finance_month_total(
        self,
        *,
        year: int,
        month: int,
        now: datetime | None = None,
    ) -> Decimal:
        """Return earnings for one calendar month from past appointments."""
        current = self._ensure_timezone(now or datetime.now(tz=self._timezone))
        appointments = await self._repository.list_before(before=current)
        total = Decimal(0)
        for appointment in appointments:
            local = self._to_local(appointment.scheduled_at)
            if local.year == year and local.month == month:
                total += self.appointment_total(appointment)
        return total

    def format_money(self, amount: Decimal) -> str:
        """Format money amount without trailing zeros where possible."""
        normalized = amount.quantize(Decimal("0.01"))
        text = format(normalized, "f")
        if text.endswith(".00"):
            return text[:-3]
        return text.rstrip("0").rstrip(".") if "." in text else text

    def format_finance_month_name(self, month: int) -> str:
        """Return Ukrainian month name for 1..12."""
        return ADMIN_FINANCE_MONTH_NAMES[month - 1]

    async def list_for_day(self, *, day: date) -> list[Appointment]:
        """Return all appointments for a local calendar day."""
        starts_at = datetime.combine(day, time.min, tzinfo=self._timezone)
        ends_at = starts_at + timedelta(days=1)
        return await self._repository.list_between(
            starts_at=starts_at,
            ends_at=ends_at,
            load_user=True,
        )

    async def get_by_id(self, *, appointment_id: int) -> Appointment:
        """Return an appointment by id or raise."""
        appointment = await self._repository.get_by_id(appointment_id)
        if appointment is None:
            raise AppointmentNotFoundError(
                f"Appointment id={appointment_id} not found",
            )
        return appointment

    def format_schedule_day_label(self, day: date, *, today: date | None = None) -> str:
        """Compact day label for admin schedule buttons."""
        current = today or datetime.now(tz=self._timezone).date()
        return format_day_label(day, today=current)

    def format_schedule_day_button(
        self,
        summary: ScheduleDaySummary,
        *,
        today: date | None = None,
    ) -> str:
        """Button text for a schedule day row."""
        return ADMIN_SCHEDULE_DAY_BUTTON.format(
            day_label=self.format_schedule_day_label(summary.day, today=today),
            count_label=self.format_appointments_count(summary.appointments_count),
        )

    def format_schedule_appointment_button(self, appointment: Appointment) -> str:
        """Button text for an appointment inside a day."""
        local = self._to_local(appointment.scheduled_at)
        client = (
            appointment.user.name
            if appointment.user is not None and appointment.user.name
            else ADMIN_SCHEDULE_UNKNOWN_CLIENT
        )
        return ADMIN_SCHEDULE_APPT_BUTTON.format(
            time=local.strftime("%H:%M"),
            client=client,
            duration=self.appointment_duration_minutes(appointment),
        )

    def format_admin_details(self, appointment: Appointment) -> str:
        """Format appointment details for admin schedule view."""
        local = self._to_local(appointment.scheduled_at)
        user = appointment.user
        if user is not None and user.username:
            telegram = f"id={user.telegram_id} @{user.username}"
        elif user is not None:
            telegram = f"id={user.telegram_id}"
        else:
            telegram = "—"
        offers_text = "\n".join(format_offer_line(offer) for offer in appointment.offers)
        return ADMIN_SCHEDULE_DETAILS.format(
            appointment_id=appointment.id,
            name=(user.name if user is not None and user.name else "—"),
            phone=(user.phone if user is not None and user.phone else "—"),
            notes=(user.notes if user is not None and user.notes else "—"),
            telegram=telegram,
            slot=local.strftime("%d.%m.%Y %H:%M"),
            duration=self.appointment_duration_minutes(appointment),
            offers=offers_text or "—",
        )

    async def get_for_user(
        self,
        *,
        appointment_id: int,
        user_id: int,
    ) -> Appointment:
        """Return an appointment owned by the user or raise."""
        appointment = await self._repository.get_for_user(
            appointment_id=appointment_id,
            user_id=user_id,
        )
        if appointment is None:
            raise AppointmentNotFoundError(
                f"Appointment id={appointment_id} not found for user_id={user_id}",
            )
        return appointment

    def split_offer_ids(self, appointment: Appointment) -> tuple[list[int], list[int]]:
        """Split appointment offers into main and extra id lists."""
        main_ids = [offer.id for offer in appointment.offers if not offer.is_extra]
        extra_ids = [offer.id for offer in appointment.offers if offer.is_extra]
        return main_ids, extra_ids

    def all_offer_ids(self, appointment: Appointment) -> list[int]:
        """Return all offer ids linked to the appointment."""
        return [offer.id for offer in appointment.offers]

    async def load_offers(self, offer_ids: list[int]) -> list[Offer]:
        """Load offers by ids preserving order."""
        return [await self._offer_service.get_offer(offer_id) for offer_id in offer_ids]

    async def reschedule(
        self,
        *,
        appointment_id: int,
        user_id: int,
        scheduled_at: datetime,
    ) -> Appointment:
        """Update appointment start time without availability checks."""
        appointment = await self.get_for_user(
            appointment_id=appointment_id,
            user_id=user_id,
        )
        return await self._repository.update_scheduled_at(
            appointment,
            scheduled_at=scheduled_at,
        )

    async def update_offers(
        self,
        *,
        appointment_id: int,
        user_id: int,
        offers: list[Offer],
        scheduled_at: datetime | None = None,
    ) -> Appointment:
        """Replace offers and optionally reschedule in one step."""
        appointment = await self.get_for_user(
            appointment_id=appointment_id,
            user_id=user_id,
        )
        appointment = await self._repository.replace_offers(
            appointment,
            offers=offers,
        )
        if scheduled_at is not None:
            appointment = await self._repository.update_scheduled_at(
                appointment,
                scheduled_at=scheduled_at,
            )
        return appointment

    async def reschedule_with_slot_check(
        self,
        *,
        appointment_id: int,
        user_id: int,
        scheduled_at: datetime,
        offer_ids: list[int],
        pending_offer_ids: list[int] | None = None,
    ) -> RescheduleResult:
        """Reschedule (and optionally replace offers) if the slot is free."""
        try:
            await self.get_for_user(appointment_id=appointment_id, user_id=user_id)
        except AppointmentNotFoundError:
            return RescheduleResult(status=RescheduleStatus.NOT_FOUND)

        available = await self._slot_service.list_slots_for_day(
            day=self._ensure_timezone(scheduled_at).date(),
            offer_ids=offer_ids,
            exclude_appointment_id=appointment_id,
        )
        slot = self._ensure_timezone(scheduled_at)
        if slot not in available:
            return RescheduleResult(status=RescheduleStatus.SLOT_TAKEN)

        if pending_offer_ids is not None:
            offers = await self.load_offers(pending_offer_ids)
            await self.update_offers(
                appointment_id=appointment_id,
                user_id=user_id,
                offers=offers,
                scheduled_at=slot,
            )
            message = MY_APPOINTMENTS_OFFERS_AND_TIME_UPDATED.format(
                slot=self._to_local(slot).strftime("%d.%m.%Y %H:%M"),
            )
        else:
            await self.reschedule(
                appointment_id=appointment_id,
                user_id=user_id,
                scheduled_at=slot,
            )
            message = MY_APPOINTMENTS_TIME_UPDATED.format(
                slot=self._to_local(slot).strftime("%d.%m.%Y %H:%M"),
            )
        return RescheduleResult(status=RescheduleStatus.OK, message=message)

    async def try_apply_offers_change(
        self,
        *,
        appointment_id: int,
        user_id: int,
        main_offer_ids: list[int],
        extra_offer_ids: list[int],
    ) -> OffersChangeResult:
        """Apply offer changes or report that a new slot is required."""
        try:
            appointment = await self.get_for_user(
                appointment_id=appointment_id,
                user_id=user_id,
            )
        except AppointmentNotFoundError:
            return OffersChangeResult(status=OffersChangeStatus.NOT_FOUND)

        offer_ids = [*main_offer_ids, *extra_offer_ids]
        offers = await self.load_offers(offer_ids)
        fits = await self._slot_service.is_slot_available(
            slot_at=appointment.scheduled_at,
            offer_ids=offer_ids,
            exclude_appointment_id=appointment_id,
        )
        if fits:
            await self.update_offers(
                appointment_id=appointment_id,
                user_id=user_id,
                offers=offers,
            )
            return OffersChangeResult(
                status=OffersChangeStatus.APPLIED,
                message=MY_APPOINTMENTS_OFFERS_UPDATED,
            )

        return OffersChangeResult(
            status=OffersChangeStatus.CONFLICT,
            pending_offer_ids=tuple(offer_ids),
        )

    def appointment_duration_minutes(self, appointment: Appointment) -> int:
        """Calculate visit duration including buffer."""
        return sum(offer.duration_minutes for offer in appointment.offers) + self._buffer_minutes

    def format_item_button(self, appointment: Appointment) -> str:
        """Format compact button label for appointment list."""
        local = self._to_local(appointment.scheduled_at)
        return MY_APPOINTMENTS_ITEM_BUTTON.format(
            slot=local.strftime("%d.%m %H:%M"),
            duration=self.appointment_duration_minutes(appointment),
        )

    def format_details(self, appointment: Appointment) -> str:
        """Format appointment details message."""
        local = self._to_local(appointment.scheduled_at)
        offers_text = "\n".join(format_offer_line(offer) for offer in appointment.offers)
        return MY_APPOINTMENTS_DETAILS.format(
            slot=local.strftime("%d.%m.%Y %H:%M"),
            duration=self.appointment_duration_minutes(appointment),
            offers=offers_text or "—",
        )

    def _to_local(self, value: datetime) -> datetime:
        return self._ensure_timezone(value)

    def _ensure_timezone(self, value: datetime) -> datetime:
        if value.tzinfo is None:
            return value.replace(tzinfo=self._timezone)
        return value.astimezone(self._timezone)
