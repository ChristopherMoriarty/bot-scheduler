from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Column, DateTime, ForeignKey, Integer, Table
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.offer import Offer
    from app.models.user import User


appointment_offers = Table(
    "appointment_offers",
    Base.metadata,
    Column(
        "appointment_id",
        Integer,
        ForeignKey("appointments.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column(
        "offer_id",
        Integer,
        ForeignKey("offers.id", ondelete="CASCADE"),
        primary_key=True,
    ),
)


class Appointment(Base):
    """User booking that can include multiple offers."""

    __tablename__ = "appointments"

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    scheduled_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )
    reminder_sent_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    user: Mapped[User] = relationship(back_populates="appointments")
    offers: Mapped[list[Offer]] = relationship(
        secondary=appointment_offers,
        back_populates="appointments",
    )
