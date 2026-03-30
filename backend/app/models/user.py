import uuid
from datetime import datetime
from sqlalchemy import String, DateTime, Boolean, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID
from app.core.database import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    # user_token is the pseudonymized (anonymized) identifier
    # shared with banks — banks never send real names, only this token
    user_token: Mapped[str] = mapped_column(
        String(64),
        unique=True,
        nullable=False,
        index=True
    )

    # bank_id identifies which bank this user belongs to
    bank_id: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        index=True
    )

    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now()
    )

    # Relationships (links to related records in other tables)
    transactions: Mapped[list["Transaction"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan"
    )
    profile: Mapped["FinancialProfile"] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
        uselist=False
    )
    insights: Mapped[list["Insight"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan"
    )