import uuid
from datetime import date, datetime
from sqlalchemy import (
    String, DateTime, Date, Numeric,
    Boolean, ForeignKey, func
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID
from app.core.database import Base


class Transaction(Base):
    __tablename__ = "transactions"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    # FK (Foreign Key — a reference to a record in another table)
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    # Original transaction ID as received from the bank
    bank_transaction_id: Mapped[str] = mapped_column(
        String(128),
        nullable=False
    )

    transaction_date: Mapped[date] = mapped_column(Date, nullable=False)
    value_date: Mapped[date] = mapped_column(Date, nullable=True)

    # Raw description as sent by the bank e.g. "WOLT BEOGRAD ISPLATA"
    description_raw: Mapped[str] = mapped_column(
        String(512),
        nullable=False
    )

    # Numeric(19,4) stores monetary values with 4 decimal places
    amount: Mapped[float] = mapped_column(Numeric(19, 4), nullable=False)

    # direction: "credit" = money in, "debit" = money out
    direction: Mapped[str] = mapped_column(String(20), nullable=False)

    currency: Mapped[str] = mapped_column(String(3), default="RSD")
    balance_after: Mapped[float] = mapped_column(
        Numeric(19, 4),
        nullable=True
    )
    channel: Mapped[str] = mapped_column(String(64), nullable=True)
    counterparty: Mapped[str] = mapped_column(String(256), nullable=True)

    # AI-assigned fields (populated after categorization)
    category: Mapped[str] = mapped_column(String(64), nullable=True)
    subcategory: Mapped[str] = mapped_column(String(64), nullable=True)
    merchant_normalized: Mapped[str] = mapped_column(
        String(128),
        nullable=True
    )
    # confidence: how certain the AI is about the category, 0.0 to 1.0
    confidence: Mapped[float] = mapped_column(Numeric(4, 3), nullable=True)
    is_categorized: Mapped[bool] = mapped_column(Boolean, default=False)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    user: Mapped["User"] = relationship(back_populates="transactions")