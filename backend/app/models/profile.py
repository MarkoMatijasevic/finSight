import uuid
from datetime import datetime
from sqlalchemy import String, DateTime, func, ForeignKey, Integer, Float
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID, JSONB
from app.core.database import Base


class FinancialProfile(Base):
    """
    The Financial DNA of each user.
    Built and updated every time new transactions are analyzed.
    This is injected into the AI prompt to personalize insights.
    JSONB (JSON Binary) is a PostgreSQL column type that stores
    JSON efficiently and allows querying inside the structure.
    """
    __tablename__ = "financial_profiles"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True
    )

    # Spending habits stored as flexible JSON
    # Example: {"food_delivery": 8200, "supermarket": 12400}
    spending_by_category: Mapped[dict] = mapped_column(
        JSONB,
        default=dict
    )

    # Monthly averages per category over the last 6 months
    monthly_averages: Mapped[dict] = mapped_column(JSONB, default=dict)

    # Detected recurring payments (rent, subscriptions, gym etc.)
    recurring_payments: Mapped[list] = mapped_column(JSONB, default=list)

    # Behavioral tags detected by AI
    # Example: ["impulse_spender", "weekend_foodie", "irregular_saver"]
    behavioral_tags: Mapped[list] = mapped_column(JSONB, default=list)

    # Life context inferred from transactions
    # Example: ["freelancer", "renter", "no_children_detected"]
    life_context: Mapped[list] = mapped_column(JSONB, default=list)

    average_monthly_income: Mapped[float] = mapped_column(
        Float,
        default=0.0
    )
    average_monthly_expenses: Mapped[float] = mapped_column(
        Float,
        default=0.0
    )
    average_monthly_savings: Mapped[float] = mapped_column(
        Float,
        default=0.0
    )

    # payday_day: which day of month salary typically arrives
    payday_day: Mapped[int] = mapped_column(Integer, nullable=True)

    # impulse_score: 0.0 = very disciplined, 1.0 = very impulsive
    impulse_score: Mapped[float] = mapped_column(Float, default=0.0)

    # health_score: overall financial health 0 to 100
    health_score: Mapped[int] = mapped_column(Integer, default=0)

    # Anomalies detected in the last analysis cycle
    last_anomalies: Mapped[list] = mapped_column(JSONB, default=list)

    last_analyzed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now()
    )

    user: Mapped["User"] = relationship(back_populates="profile")