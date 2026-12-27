from datetime import UTC, datetime

from database import Base
from sqlalchemy import DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column


class DemandOrder(Base):
    """Manpower agency foreign employer demand order (SQLAlchemy 2.0 style)."""

    __tablename__ = "demand_orders"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    tenant_id: Mapped[str] = mapped_column(String(64), index=True, default="agency_dhaka_01")
    employer_name: Mapped[str] = mapped_column(String(120))
    country: Mapped[str] = mapped_column(String(50), index=True)
    trade: Mapped[str] = mapped_column(String(50), index=True)
    quantity: Mapped[int] = mapped_column(Integer)
    salary_bdt: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(30), default="open")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
    )
