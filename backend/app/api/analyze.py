import logging
import uuid
from datetime import datetime
from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.models.schemas import AnalyzeRequest, AnalyzeResponse
from app.models.user import User
from app.models.transaction import Transaction
from app.models.profile import FinancialProfile
from app.models.insight import Insight
from app.services.categorizer import categorizer
from app.services.profile_builder import profile_builder
from app.services.insight_engine import insight_engine

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/v1", tags=["analyze"])


@router.post("/analyze", response_model=AnalyzeResponse)
async def analyze(
    request: AnalyzeRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Main endpoint that banks call.

    Flow (sequence of operations):
    1. Receive transactions from bank
    2. Get or create user profile
    3. Categorize all transactions using Gemini Flash
    4. Save categorized transactions to database
    5. Build/update Financial DNA profile
    6. Generate personalized insights using Gemini Pro
    7. Save insights to database
    8. Return structured response to bank
    """
    logger.info(
        f"Analyze request from bank={request.bank_id} "
        f"user={request.user_token[:8]}... "
        f"transactions={len(request.transactions)}"
    )

    try:
        # ── Step 1: Get or create user ─────────────────────────────
        user = await _get_or_create_user(
            db,
            request.user_token,
            request.bank_id
        )

        # ── Step 2: Convert incoming transactions to dicts ─────────
        raw_transactions = [
            tx.model_dump() for tx in request.transactions
        ]

        # Add account context to each transaction
        for tx in raw_transactions:
            tx["currency"] = tx.get("currency") or request.account.currency
            # Convert date objects to strings for processing
            if hasattr(tx.get("date"), "isoformat"):
                tx["date"] = tx["date"].isoformat()
            if hasattr(tx.get("value_date"), "isoformat"):
                tx["value_date"] = tx["value_date"].isoformat()
            # Convert direction enum to string
            if hasattr(tx.get("direction"), "value"):
                tx["direction"] = tx["direction"].value

        # ── Step 3: Categorize transactions ────────────────────────
        logger.info("Step 3: Categorizing transactions...")
        categories = await categorizer.categorize_batch(raw_transactions)
        enriched_transactions = categorizer.merge_categories_into_transactions(
            raw_transactions,
            categories
        )

        # ── Step 4: Save transactions to database ──────────────────
        logger.info("Step 4: Saving transactions to database...")
        await _save_transactions(db, user.id, enriched_transactions)

        # ── Step 5: Build Financial DNA profile ────────────────────
        logger.info("Step 5: Building Financial DNA profile...")

        # Load existing profile directly from DB
        profile_result = await db.execute(
            select(FinancialProfile).where(
                FinancialProfile.user_id == user.id
            )
        )
        existing_profile = profile_result.scalar_one_or_none()

        existing_profile_data = None
        if existing_profile:
            existing_profile_data = {
                "monthly_averages": existing_profile.monthly_averages,
                "spending_by_category": existing_profile.spending_by_category,
                "behavioral_tags": existing_profile.behavioral_tags,
            }

        # Add income context from request if provided
        for tx in enriched_transactions:
            if (
                request.account.average_monthly_income
                and tx.get("direction") == "credit"
                and tx.get("category") == "ostalo"
            ):
                tx["category"] = "prihod"
                tx["subcategory"] = "plata"

        new_profile_data = profile_builder.build_profile(
            enriched_transactions,
            existing_profile_data
        )

        # Override income if bank provided it
        if request.account.average_monthly_income:
            new_profile_data["average_monthly_income"] = (
                request.account.average_monthly_income
            )

        # Save profile to database
        await _save_profile(db, user.id, new_profile_data, existing_profile)

        # ── Step 6: Generate AI insights ───────────────────────────
        logger.info("Step 6: Generating AI insights...")
        insights_raw = await insight_engine.generate_insights(
            profile=new_profile_data,
            transactions=enriched_transactions,
            user_token=request.user_token
        )

        # Detect anomalies
        anomalies_raw = await insight_engine.detect_anomalies(
            transactions=enriched_transactions,
            monthly_averages=new_profile_data.get("monthly_averages", {})
        )

        # ── Step 7: Save insights to database ──────────────────────
        logger.info("Step 7: Saving insights to database...")
        await _save_insights(db, user.id, insights_raw)

        # ── Step 8: Build and return response ──────────────────────
        logger.info("Step 8: Building response...")

        summary_data = new_profile_data.get("summary", {})

        # Build spending by category list for response
        spending_list = [
            {
                "category": cat,
                "amount": amount,
                "budget_percent": None
            }
            for cat, amount in new_profile_data.get(
                "spending_by_category", {}
            ).items()
        ]

        # Build categorized transactions for response
        categorized_list = [
            {
                "id": tx.get("id", ""),
                "category": tx.get("category", "ostalo"),
                "subcategory": tx.get("subcategory", "nepoznato"),
                "merchant_normalized": tx.get("merchant_normalized", ""),
                "confidence": float(tx.get("confidence", 0.5))
            }
            for tx in enriched_transactions
        ]

        # Format insights for response
        insights_out = [
            {
                "id": ins.get("id", f"ins_{i}"),
                "type": ins.get("type", "monthly_summary"),
                "priority": ins.get("priority", "medium"),
                "title": ins.get("title", ""),
                "body": ins.get("body", ""),
                "action_label": ins.get("action_label"),
                "action_target": ins.get("action_target")
            }
            for i, ins in enumerate(insights_raw)
        ]

        # Format anomalies for response
        anomalies_out = [
            {
                "id": anom.get("id", f"anom_{i}"),
                "description": anom.get("description", ""),
                "severity": anom.get("severity", "low")
            }
            for i, anom in enumerate(anomalies_raw)
        ]

        response = AnalyzeResponse(
            request_id=request.request_id,
            user_token=request.user_token,
            status="success",
            processed_at=datetime.utcnow(),
            summary={
                "total_income": summary_data.get("total_income", 0),
                "total_expenses": summary_data.get("total_expenses", 0),
                "net_savings": summary_data.get("net_savings", 0),
                "savings_rate_percent": summary_data.get(
                    "savings_rate_percent", 0
                ),
                "health_score": summary_data.get("health_score", 0),
                "health_label": summary_data.get(
                    "health_label", "Nema podataka"
                )
            },
            categorized_transactions=categorized_list,
            spending_by_category=spending_list,
            insights=insights_out,
            anomalies=anomalies_out
        )

        logger.info(
            f"Analysis complete for user {request.user_token[:8]} — "
            f"insights: {len(insights_out)}, "
            f"anomalies: {len(anomalies_out)}"
        )

        return response

    except Exception as e:
        logger.error(
            f"Error processing analyze request: {e}",
            exc_info=True
        )
        raise HTTPException(
            status_code=500,
            detail=f"Analysis failed: {str(e)}"
        )


# ── Helper functions ───────────────────────────────────────────────────

async def _get_or_create_user(
    db: AsyncSession,
    user_token: str,
    bank_id: str
) -> User:
    """
    Get existing user by token or create a new one.
    """
    result = await db.execute(
        select(User).where(User.user_token == user_token)
    )
    user = result.scalar_one_or_none()

    if not user:
        user = User(
            id=uuid.uuid4(),
            user_token=user_token,
            bank_id=bank_id,
            is_active=True
        )
        db.add(user)
        await db.flush()
        logger.info(f"Created new user for token {user_token[:8]}...")

    return user


async def _save_transactions(
    db: AsyncSession,
    user_id: uuid.UUID,
    transactions: List[dict]
) -> None:
    """
    Save enriched transactions to database.
    Skips transactions that already exist (idempotent operation).
    Idempotent means running the same operation multiple times
    produces the same result without duplicates.
    """
    for tx in transactions:
        bank_tx_id = str(tx.get("id", ""))

        # Check if transaction already exists
        existing = await db.execute(
            select(Transaction).where(
                Transaction.bank_transaction_id == bank_tx_id,
                Transaction.user_id == user_id
            )
        )
        if existing.scalar_one_or_none():
            continue

        # Parse date
        tx_date = tx.get("date")
        if isinstance(tx_date, str):
            from datetime import date as date_type
            try:
                tx_date = date_type.fromisoformat(tx_date)
            except ValueError:
                tx_date = None

        # Clean direction value — remove enum prefix if present
        direction = str(tx.get("direction", "debit"))
        direction = direction.replace("DirectionEnum.", "")

        new_tx = Transaction(
            id=uuid.uuid4(),
            user_id=user_id,
            bank_transaction_id=bank_tx_id,
            transaction_date=tx_date,
            description_raw=str(tx.get("description", "")),
            amount=float(tx.get("amount", 0)),
            direction=direction,
            currency=str(tx.get("currency", "RSD")),
            balance_after=float(tx.get("balance_after", 0))
            if tx.get("balance_after") else None,
            channel=tx.get("channel"),
            counterparty=tx.get("counterparty"),
            category=tx.get("category"),
            subcategory=tx.get("subcategory"),
            merchant_normalized=tx.get("merchant_normalized"),
            confidence=float(tx.get("confidence", 0.5)),
            is_categorized=True
        )
        db.add(new_tx)

    await db.flush()


async def _save_profile(
    db: AsyncSession,
    user_id: uuid.UUID,
    profile_data: dict,
    existing_profile: FinancialProfile = None
) -> None:
    """
    Save or update the Financial DNA profile for a user.
    """
    if existing_profile:
        existing_profile.spending_by_category = profile_data.get(
            "spending_by_category", {}
        )
        existing_profile.monthly_averages = profile_data.get(
            "monthly_averages", {}
        )
        existing_profile.recurring_payments = profile_data.get(
            "recurring_payments", []
        )
        existing_profile.behavioral_tags = profile_data.get(
            "behavioral_tags", []
        )
        existing_profile.life_context = profile_data.get(
            "life_context", []
        )
        existing_profile.average_monthly_income = profile_data.get(
            "average_monthly_income", 0
        )
        existing_profile.average_monthly_expenses = profile_data.get(
            "average_monthly_expenses", 0
        )
        existing_profile.average_monthly_savings = profile_data.get(
            "average_monthly_savings", 0
        )
        existing_profile.payday_day = profile_data.get("payday_day")
        existing_profile.impulse_score = profile_data.get("impulse_score", 0)
        existing_profile.health_score = profile_data.get("health_score", 0)
        existing_profile.last_anomalies = profile_data.get(
            "last_anomalies", []
        )
        existing_profile.last_analyzed_at = datetime.utcnow()
    else:
        new_profile = FinancialProfile(
            id=uuid.uuid4(),
            user_id=user_id,
            spending_by_category=profile_data.get(
                "spending_by_category", {}
            ),
            monthly_averages=profile_data.get("monthly_averages", {}),
            recurring_payments=profile_data.get("recurring_payments", []),
            behavioral_tags=profile_data.get("behavioral_tags", []),
            life_context=profile_data.get("life_context", []),
            average_monthly_income=profile_data.get(
                "average_monthly_income", 0
            ),
            average_monthly_expenses=profile_data.get(
                "average_monthly_expenses", 0
            ),
            average_monthly_savings=profile_data.get(
                "average_monthly_savings", 0
            ),
            payday_day=profile_data.get("payday_day"),
            impulse_score=profile_data.get("impulse_score", 0),
            health_score=profile_data.get("health_score", 0),
            last_anomalies=profile_data.get("last_anomalies", []),
            last_analyzed_at=datetime.utcnow()
        )
        db.add(new_profile)

    await db.flush()


async def _save_insights(
    db: AsyncSession,
    user_id: uuid.UUID,
    insights: List[dict]
) -> None:
    """
    Save generated insights to database.
    """
    for ins in insights:
        new_insight = Insight(
            id=uuid.uuid4(),
            user_id=user_id,
            insight_type=ins.get("type", "monthly_summary"),
            priority=ins.get("priority", "medium"),
            title=ins.get("title", ""),
            body=ins.get("body", ""),
            action_label=ins.get("action_label"),
            action_target=ins.get("action_target"),
            meta={}
        )
        db.add(new_insight)

    await db.flush()