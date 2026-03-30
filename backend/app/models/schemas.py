from pydantic import BaseModel
from typing import Optional, List
from datetime import date, datetime
from enum import Enum


class DirectionEnum(str, Enum):
    credit = "credit"
    debit = "debit"


class AnalysisTypeEnum(str, Enum):
    full = "full"
    insights_only = "insights_only"
    tax_only = "tax_only"


# ── Incoming from bank ─────────────────────────────────────────

class AccountContext(BaseModel):
    currency: str = "RSD"
    account_type: str = "checking"
    average_monthly_income: Optional[float] = None


class TransactionIn(BaseModel):
    id: str
    date: date
    value_date: Optional[date] = None
    description: str
    amount: float
    direction: DirectionEnum
    currency: str = "RSD"
    balance_after: Optional[float] = None
    channel: Optional[str] = None
    counterparty: Optional[str] = None


class AnalyzeRequest(BaseModel):
    bank_id: str
    user_token: str
    request_id: str
    analysis_type: AnalysisTypeEnum = AnalysisTypeEnum.full
    period: dict
    account: AccountContext
    transactions: List[TransactionIn]


# ── Outgoing to bank ───────────────────────────────────────────

class SummaryOut(BaseModel):
    total_income: float
    total_expenses: float
    net_savings: float
    savings_rate_percent: float
    health_score: int
    health_label: str


class CategorizedTransactionOut(BaseModel):
    id: str
    category: str
    subcategory: str
    merchant_normalized: str
    confidence: float


class SpendingByCategoryOut(BaseModel):
    category: str
    amount: float
    budget_percent: Optional[int] = None


class InsightOut(BaseModel):
    id: str
    type: str
    priority: str
    title: str
    body: str
    action_label: Optional[str] = None
    action_target: Optional[str] = None


class AnomalyOut(BaseModel):
    id: str
    description: str
    severity: str


class AnalyzeResponse(BaseModel):
    request_id: str
    user_token: str
    status: str
    processed_at: datetime
    summary: SummaryOut
    categorized_transactions: List[CategorizedTransactionOut]
    spending_by_category: List[SpendingByCategoryOut]
    insights: List[InsightOut]
    anomalies: List[AnomalyOut]