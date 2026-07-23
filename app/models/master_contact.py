from sqlalchemy import Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class MasterContact(Base):
    """Singleton master contact details (phone, address, socials)."""

    __tablename__ = "master_contacts"
    __table_args__ = (UniqueConstraint("singleton_key", name="uq_master_contacts_singleton"),)

    # Always 1 — enforces a single row for the workspace/admin.
    singleton_key: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=1,
        server_default="1",
    )
    name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    phone: Mapped[str | None] = mapped_column(String(32), nullable=True)
    address: Mapped[str | None] = mapped_column(String(512), nullable=True)
    instagram: Mapped[str | None] = mapped_column(String(255), nullable=True)
    viber: Mapped[str | None] = mapped_column(String(64), nullable=True)
