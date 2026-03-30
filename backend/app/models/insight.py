import uuid
from datetime import datetime
from sqlalchemy import String, DateTime, func, ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID, JSONB
from app.core.database import Base


class Insight(Base):
    __tablename__ = "insights"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    # Type of insight: spending_spike, savings_opportunity,
    # tax_reminder, anomaly, goal_progress, monthly_summary
    insight_type: Mapped[str] = mapped_column(String(64), nullable=False)

    # priority: high, medium, low
    priority: Mapped[str] = mapped_column(String(16), default="medium")

    title: Mapped[str] = mapped_column(String(256), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)

    # Optional action the user can take from this insight
    action_label: Mapped[str] = mapped_column(String(128), nullable=True)
    action_target: Mapped[str] = mapped_column(String(128), nullable=True)

    # Additional structured data specific to this insight type
    meta: Mapped[dict] = mapped_column(JSONB, default=dict)

    is_read: Mapped[bool] = mapped_column(default=False)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    user: Mapped["User"] = relationship(back_populates="insights")