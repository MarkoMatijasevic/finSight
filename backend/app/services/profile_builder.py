import logging
from typing import List, Dict, Any, Optional
from datetime import date, datetime
from collections import defaultdict

logger = logging.getLogger(__name__)


class ProfileBuilder:
    """
    Builds and updates the Financial DNA profile for each user.
    This profile is what gets injected into the AI prompt to
    generate personalized insights.

    The richer this profile is, the better the insights will be.
    This is the core competitive advantage of the product.
    """

    def build_profile(
        self,
        transactions: List[Dict[str, Any]],
        existing_profile: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """
        Build a complete Financial DNA profile from transactions.

        Args:
            transactions: list of categorized transactions
            existing_profile: previous profile to update, or None
                            if this is a new user

        Returns:
            complete profile dict ready to store in PostgreSQL JSONB
        """
        if not transactions:
            return existing_profile or {}

        # Separate income and expense transactions
        income_txs = [
            t for t in transactions
            if t.get("direction") == "credit"
        ]
        expense_txs = [
            t for t in transactions
            if t.get("direction") == "debit"
        ]

        # Calculate core financial metrics
        total_income = sum(float(t.get("amount", 0)) for t in income_txs)
        total_expenses = sum(float(t.get("amount", 0)) for t in expense_txs)
        net_savings = total_income - total_expenses
        savings_rate = (net_savings / total_income * 100) if total_income > 0 else 0

        # Build spending by category
        spending_by_category = self._calculate_spending_by_category(expense_txs)

        # Calculate monthly averages
        monthly_averages = self._calculate_monthly_averages(transactions)

        # Detect recurring payments
        recurring_payments = self._detect_recurring_payments(expense_txs)

        # Detect behavioral tags
        behavioral_tags = self._detect_behavioral_tags(
            transactions,
            spending_by_category,
            savings_rate
        )

        # Detect life context
        life_context = self._detect_life_context(
            transactions,
            spending_by_category
        )

        # Detect payday
        payday_day = self._detect_payday(income_txs)

        # Calculate impulse score (0.0 = disciplined, 1.0 = impulsive)
        impulse_score = self._calculate_impulse_score(
            expense_txs,
            spending_by_category
        )

        # Calculate health score (0 to 100)
        health_score = self._calculate_health_score(
            savings_rate,
            impulse_score,
            recurring_payments,
            spending_by_category,
            total_income
        )

        # Detect anomalies compared to averages
        anomalies = self._detect_anomalies(
            transactions,
            monthly_averages,
            existing_profile
        )

        profile = {
            "spending_by_category": spending_by_category,
            "monthly_averages": monthly_averages,
            "recurring_payments": recurring_payments,
            "behavioral_tags": behavioral_tags,
            "life_context": life_context,
            "average_monthly_income": round(total_income / max(len(monthly_averages), 1), 2),
            "average_monthly_expenses": round(total_expenses / max(len(monthly_averages), 1), 2),
            "average_monthly_savings": round(net_savings / max(len(monthly_averages), 1), 2),
            "payday_day": payday_day,
            "impulse_score": round(impulse_score, 2),
            "health_score": health_score,
            "last_anomalies": anomalies,
            "last_analyzed_at": datetime.utcnow().isoformat(),
            "summary": {
                "total_income": round(total_income, 2),
                "total_expenses": round(total_expenses, 2),
                "net_savings": round(net_savings, 2),
                "savings_rate_percent": round(savings_rate, 1),
                "health_score": health_score,
                "health_label": self._health_label(health_score)
            }
        }

        logger.info(
            f"Profile built — health: {health_score}, "
            f"impulse: {impulse_score:.2f}, "
            f"savings rate: {savings_rate:.1f}%"
        )

        return profile

    def _calculate_spending_by_category(
        self,
        expense_txs: List[Dict]
    ) -> Dict[str, float]:
        """
        Sum spending per category across all expense transactions.
        """
        totals = defaultdict(float)
        for tx in expense_txs:
            category = tx.get("category", "ostalo")
            amount = float(tx.get("amount", 0))
            totals[category] += amount

        return {k: round(v, 2) for k, v in totals.items()}

    def _calculate_monthly_averages(
        self,
        transactions: List[Dict]
    ) -> Dict[str, Dict]:
        """
        Group transactions by month and calculate averages.
        Returns a dict keyed by "YYYY-MM" with income/expense totals.
        """
        monthly = defaultdict(lambda: {"income": 0.0, "expenses": 0.0})

        for tx in transactions:
            tx_date = tx.get("date") or tx.get("transaction_date")
            if not tx_date:
                continue

            # Handle both string dates and date objects
            if isinstance(tx_date, str):
                month_key = tx_date[:7]  # "YYYY-MM"
            elif isinstance(tx_date, date):
                month_key = tx_date.strftime("%Y-%m")
            else:
                continue

            amount = float(tx.get("amount", 0))
            if tx.get("direction") == "credit":
                monthly[month_key]["income"] += amount
            else:
                monthly[month_key]["expenses"] += amount

        return {
            k: {
                "income": round(v["income"], 2),
                "expenses": round(v["expenses"], 2),
                "savings": round(v["income"] - v["expenses"], 2)
            }
            for k, v in sorted(monthly.items())
        }

    def _detect_recurring_payments(
        self,
        expense_txs: List[Dict]
    ) -> List[Dict]:
        """
        Detect recurring (repeating monthly) payments like
        rent, subscriptions, gym memberships etc.

        A payment is considered recurring if the same merchant
        appears in multiple different months.
        """
        # Group by normalized merchant name
        merchant_months = defaultdict(set)
        merchant_amounts = defaultdict(list)

        for tx in expense_txs:
            merchant = tx.get("merchant_normalized", "")
            if not merchant or merchant == "Nepoznato":
                continue

            tx_date = tx.get("date") or tx.get("transaction_date")
            if isinstance(tx_date, str):
                month = tx_date[:7]
            elif isinstance(tx_date, date):
                month = tx_date.strftime("%Y-%m")
            else:
                continue

            merchant_months[merchant].add(month)
            merchant_amounts[merchant].append(float(tx.get("amount", 0)))

        recurring = []
        for merchant, months in merchant_months.items():
            # Consider recurring if appears in 2+ different months
            if len(months) >= 2:
                amounts = merchant_amounts[merchant]
                avg_amount = sum(amounts) / len(amounts)
                recurring.append({
                    "merchant": merchant,
                    "avg_amount": round(avg_amount, 2),
                    "months_count": len(months),
                    "category": ""
                })

        # Sort by average amount descending
        return sorted(recurring, key=lambda x: x["avg_amount"], reverse=True)

    def _detect_behavioral_tags(
        self,
        transactions: List[Dict],
        spending_by_category: Dict,
        savings_rate: float
    ) -> List[str]:
        """
        Detect behavioral patterns and assign tags.
        These tags are used by the insight engine to personalize messages.
        """
        tags = []
        total_expenses = sum(spending_by_category.values())

        if total_expenses == 0:
            return tags

        # Food delivery spending pattern
        food_delivery = spending_by_category.get("hrana", 0)
        if food_delivery / total_expenses > 0.25:
            tags.append("high_food_delivery_spender")

        # Weekend spender detection
        weekend_txs = [
            t for t in transactions
            if t.get("direction") == "debit"
            and self._is_weekend(t.get("date") or t.get("transaction_date"))
        ]
        if len(weekend_txs) > len(transactions) * 0.4:
            tags.append("weekend_spender")

        # Savings behavior
        if savings_rate > 20:
            tags.append("consistent_saver")
        elif savings_rate < 5:
            tags.append("low_saver")
        elif savings_rate < 0:
            tags.append("overspender")

        # Entertainment spender
        entertainment = spending_by_category.get("zabava", 0)
        if entertainment / total_expenses > 0.15:
            tags.append("entertainment_focused")

        # Health conscious
        health = spending_by_category.get("zdravlje", 0)
        if health / total_expenses > 0.08:
            tags.append("health_conscious")

        # Frequent shopper
        shopping = spending_by_category.get("kupovina", 0)
        if shopping / total_expenses > 0.20:
            tags.append("frequent_shopper")

        return tags

    def _detect_life_context(
        self,
        transactions: List[Dict],
        spending_by_category: Dict
    ) -> List[str]:
        """
        Infer life context from spending patterns.
        Used to make insights more relevant to the user's situation.
        """
        context = []

        # Detect freelancer — irregular income pattern
        income_txs = [t for t in transactions if t.get("direction") == "credit"]
        if len(income_txs) > 3:
            context.append("multiple_income_sources")
        elif len(income_txs) == 1:
            context.append("single_income_source")

        # Detect renter vs owner
        stanovanje = spending_by_category.get("stanovanje", 0)
        if stanovanje > 0:
            context.append("has_housing_payment")

        # Detect if user has children (pharmacy + school spending)
        obrazovanje = spending_by_category.get("obrazovanje", 0)
        zdravlje = spending_by_category.get("zdravlje", 0)
        if obrazovanje > 0 and zdravlje > 0:
            context.append("possible_family_expenses")

        # Detect car owner
        transport = spending_by_category.get("transport", 0)
        if transport > 5000:
            context.append("car_owner")

        return context

    def _detect_payday(
        self,
        income_txs: List[Dict]
    ) -> Optional[int]:
        """
        Detect which day of month the user typically receives salary.
        Returns the day number (1-31) or None if cannot determine.
        """
        if not income_txs:
            return None

        days = []
        for tx in income_txs:
            tx_date = tx.get("date") or tx.get("transaction_date")
            if isinstance(tx_date, str):
                try:
                    day = int(tx_date[8:10])
                    days.append(day)
                except (ValueError, IndexError):
                    continue
            elif isinstance(tx_date, date):
                days.append(tx_date.day)

        if not days:
            return None

        # Return most common payday
        return max(set(days), key=days.count)

    def _calculate_impulse_score(
        self,
        expense_txs: List[Dict],
        spending_by_category: Dict
    ) -> float:
        """
        Calculate impulse spending score from 0.0 to 1.0.
        Higher score means more impulsive spending behavior.

        Factors:
        - High food delivery ratio
        - High entertainment ratio
        - Many small transactions
        - Weekend spending concentration
        """
        if not expense_txs:
            return 0.0

        total = sum(spending_by_category.values())
        if total == 0:
            return 0.0

        score = 0.0

        # Food delivery ratio (impulse indicator)
        food_ratio = spending_by_category.get("hrana", 0) / total
        score += food_ratio * 0.3

        # Entertainment ratio
        entertainment_ratio = spending_by_category.get("zabava", 0) / total
        score += entertainment_ratio * 0.25

        # Shopping ratio
        shopping_ratio = spending_by_category.get("kupovina", 0) / total
        score += shopping_ratio * 0.25

        # Many small transactions (scatter spending)
        amounts = [float(t.get("amount", 0)) for t in expense_txs]
        avg_amount = sum(amounts) / len(amounts) if amounts else 0
        if avg_amount < 1000:
            score += 0.2

        return min(score, 1.0)

    def _calculate_health_score(
        self,
        savings_rate: float,
        impulse_score: float,
        recurring_payments: List,
        spending_by_category: Dict,
        total_income: float
    ) -> int:
        """
        Calculate overall financial health score from 0 to 100.

        Factors and their weights:
        - Savings rate (40 points)
        - Impulse control (30 points)
        - Essential spending ratio (30 points)
        """
        score = 0

        # Savings rate component (max 40 points)
        if savings_rate >= 20:
            score += 40
        elif savings_rate >= 10:
            score += 30
        elif savings_rate >= 5:
            score += 20
        elif savings_rate >= 0:
            score += 10
        else:
            score += 0

        # Impulse control component (max 30 points)
        impulse_points = int((1 - impulse_score) * 30)
        score += impulse_points

        # Essential vs non-essential spending (max 30 points)
        essential_categories = ["namirnice", "komunalije", "stanovanje", "zdravlje"]
        essential_spending = sum(
            spending_by_category.get(cat, 0)
            for cat in essential_categories
        )
        total_expenses = sum(spending_by_category.values())

        if total_expenses > 0:
            essential_ratio = essential_spending / total_expenses
            if essential_ratio >= 0.5:
                score += 30
            elif essential_ratio >= 0.35:
                score += 20
            elif essential_ratio >= 0.2:
                score += 10

        return min(max(score, 0), 100)

    def _detect_anomalies(
        self,
        transactions: List[Dict],
        monthly_averages: Dict,
        existing_profile: Optional[Dict]
    ) -> List[Dict]:
        """
        Detect unusual patterns compared to the user's own history.
        Anomalies are surfaced as insights to the user.
        """
        anomalies = []

        if not existing_profile or not monthly_averages:
            return anomalies

        prev_averages = existing_profile.get("monthly_averages", {})
        if not prev_averages:
            return anomalies

        # Get most recent month
        if not monthly_averages:
            return anomalies

        latest_month = sorted(monthly_averages.keys())[-1]
        latest_data = monthly_averages[latest_month]

        # Calculate previous average expenses
        prev_expense_values = [
            v["expenses"] for v in prev_averages.values()
            if v.get("expenses", 0) > 0
        ]

        if prev_expense_values:
            avg_prev_expenses = sum(prev_expense_values) / len(prev_expense_values)
            current_expenses = latest_data.get("expenses", 0)

            # Spike of more than 30% above average
            if current_expenses > avg_prev_expenses * 1.3:
                pct = ((current_expenses - avg_prev_expenses) / avg_prev_expenses) * 100
                anomalies.append({
                    "id": "anom_spending_spike",
                    "description": f"Potrošnja u {latest_month} je {pct:.0f}% iznad proseka",
                    "severity": "high" if pct > 50 else "medium"
                })

        return anomalies

    def _is_weekend(self, tx_date) -> bool:
        """Check if a transaction date falls on a weekend."""
        if isinstance(tx_date, str):
            try:
                d = date.fromisoformat(tx_date)
                return d.weekday() >= 5
            except ValueError:
                return False
        elif isinstance(tx_date, date):
            return tx_date.weekday() >= 5
        return False

    def _health_label(self, score: int) -> str:
        """Convert numeric health score to human readable label."""
        if score >= 80:
            return "Odlično stanje"
        elif score >= 60:
            return "Dobro stanje"
        elif score >= 40:
            return "Solidno stanje"
        elif score >= 20:
            return "Potrebno poboljšanje"
        else:
            return "Kritično stanje"


# Single shared instance
profile_builder = ProfileBuilder()