import json
import logging
import uuid
from typing import List, Dict, Any, Optional
import google.generativeai as genai
from app.core.config import settings
from app.prompts.insights import INSIGHTS_PROMPT, ANOMALY_PROMPT

logger = logging.getLogger(__name__)

genai.configure(api_key=settings.GOOGLE_AI_API_KEY)


class InsightEngine:
    """
    The core AI insight generation engine.
    This is where the Financial DNA profile gets injected into
    Gemini Pro to generate personalized financial insights.

    This is the highest-value component of the entire product.
    The quality of insights depends on:
    1. How rich the Financial DNA profile is
    2. How well the prompts are crafted
    3. Which Gemini model is used
    """

    def __init__(self):
        # Using Gemini Pro for insights because they require
        # deeper reasoning than simple categorization
        self.model = genai.GenerativeModel("gemini-1.5-pro")

        # Using Flash for anomaly detection — faster and cheaper
        self.flash_model = genai.GenerativeModel("gemini-1.5-flash")

    async def generate_insights(
        self,
        profile: Dict[str, Any],
        transactions: List[Dict[str, Any]],
        user_token: str
    ) -> List[Dict[str, Any]]:
        """
        Generate personalized financial insights for a user.

        Args:
            profile: the user's Financial DNA profile dict
            transactions: recent categorized transactions
            user_token: pseudonymized user identifier for logging

        Returns:
            list of insight dicts ready to return to the bank
        """
        if not profile or not transactions:
            return self._default_insights()

        # Prepare a condensed version of transactions for the prompt
        # We limit to last 50 transactions to stay within token limits
        # Token limit = maximum amount of text the AI can process at once
        recent_txs = sorted(
            transactions,
            key=lambda x: x.get("date", ""),
            reverse=True
        )[:50]

        tx_summary = self._summarize_transactions_for_prompt(recent_txs)
        profile_summary = self._summarize_profile_for_prompt(profile)

        prompt = INSIGHTS_PROMPT.format(
            profile=json.dumps(profile_summary, ensure_ascii=False, indent=2),
            transactions=json.dumps(tx_summary, ensure_ascii=False, indent=2)
        )

        try:
            logger.info(f"Generating insights for user {user_token[:8]}...")

            response = self.model.generate_content(prompt)
            raw_text = response.text.strip()

            # Clean markdown if present
            if raw_text.startswith("```"):
                raw_text = raw_text.split("```")[1]
                if raw_text.startswith("json"):
                    raw_text = raw_text[4:]
            raw_text = raw_text.strip()

            insights = json.loads(raw_text)

            # Ensure each insight has a unique id
            for i, insight in enumerate(insights):
                if not insight.get("id"):
                    insight["id"] = f"ins_{str(uuid.uuid4())[:8]}"

            logger.info(
                f"Generated {len(insights)} insights for user {user_token[:8]}"
            )
            return insights

        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse insights JSON: {e}")
            return self._default_insights()

        except Exception as e:
            logger.error(f"Gemini API error during insight generation: {e}")
            return self._default_insights()

    async def detect_anomalies(
        self,
        transactions: List[Dict[str, Any]],
        monthly_averages: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """
        Detect anomalies in recent transactions compared
        to the user's historical patterns.
        """
        if not transactions or not monthly_averages:
            return []

        # Only analyze last 30 transactions for anomaly detection
        recent_txs = sorted(
            transactions,
            key=lambda x: x.get("date", ""),
            reverse=True
        )[:30]

        prompt = ANOMALY_PROMPT.format(
            monthly_averages=json.dumps(
                monthly_averages,
                ensure_ascii=False,
                indent=2
            ),
            transactions=json.dumps(
                self._summarize_transactions_for_prompt(recent_txs),
                ensure_ascii=False,
                indent=2
            )
        )

        try:
            response = self.flash_model.generate_content(prompt)
            raw_text = response.text.strip()

            if raw_text.startswith("```"):
                raw_text = raw_text.split("```")[1]
                if raw_text.startswith("json"):
                    raw_text = raw_text[4:]
            raw_text = raw_text.strip()

            anomalies = json.loads(raw_text)
            return anomalies if isinstance(anomalies, list) else []

        except Exception as e:
            logger.error(f"Error detecting anomalies: {e}")
            return []

    def _summarize_transactions_for_prompt(
        self,
        transactions: List[Dict]
    ) -> List[Dict]:
        """
        Create a condensed version of transactions for the prompt.
        We only include fields relevant for insight generation.
        Removes sensitive fields and keeps it compact to save tokens.
        """
        summary = []
        for tx in transactions:
            summary.append({
                "id": tx.get("id", ""),
                "date": str(tx.get("date", tx.get("transaction_date", ""))),
                "description": tx.get("description", tx.get("description_raw", "")),
                "amount": float(tx.get("amount", 0)),
                "direction": tx.get("direction", "debit"),
                "category": tx.get("category", "ostalo"),
                "subcategory": tx.get("subcategory", ""),
                "merchant": tx.get("merchant_normalized", ""),
                "currency": tx.get("currency", "RSD")
            })
        return summary

    def _summarize_profile_for_prompt(
        self,
        profile: Dict
    ) -> Dict:
        """
        Create a condensed profile summary for the prompt.
        Includes the most important behavioral and financial data.
        """
        return {
            "mesecni_prihodi": profile.get("average_monthly_income", 0),
            "mesecni_rashodi": profile.get("average_monthly_expenses", 0),
            "mesecna_stednja": profile.get("average_monthly_savings", 0),
            "stopa_stednje_procent": round(
                profile.get("average_monthly_savings", 0) /
                max(profile.get("average_monthly_income", 1), 1) * 100,
                1
            ),
            "zdravstveni_skor": profile.get("health_score", 0),
            "potrosnja_po_kategorijama": profile.get("spending_by_category", {}),
            "mesecni_proseci": profile.get("monthly_averages", {}),
            "ponasanje_tagovi": profile.get("behavioral_tags", []),
            "zivotni_kontekst": profile.get("life_context", []),
            "dan_plate": profile.get("payday_day"),
            "skor_impulzivnosti": profile.get("impulse_score", 0),
            "redovna_placanja": profile.get("recurring_payments", []),
            "anomalije": profile.get("last_anomalies", [])
        }

    def _default_insights(self) -> List[Dict]:
        """
        Default insights returned when AI generation fails
        or when there is not enough data yet.
        """
        return [
            {
                "id": "ins_default_001",
                "type": "monthly_summary",
                "priority": "medium",
                "title": "Dobrodošli u finansijski asistent",
                "body": "Vaše transakcije su učitane. Nastavite da koristite "
                        "aplikaciju kako bi uvidi postajali precizniji.",
                "action_label": None,
                "action_target": None
            }
        ]

    # Single shared instance


insight_engine = InsightEngine()