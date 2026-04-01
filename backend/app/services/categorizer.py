import json
import logging
from typing import List, Dict, Any
import google.generativeai as genai
from app.core.config import settings
from app.prompts.categorize import CATEGORIZE_BATCH_PROMPT, SINGLE_CATEGORIZE_PROMPT

# Logger (a tool that records what the application is doing,
# useful for debugging and monitoring)
logger = logging.getLogger(__name__)

# Configure Gemini (Google's AI model)
genai.configure(api_key=settings.GOOGLE_AI_API_KEY)


class TransactionCategorizer:
    """
    Service responsible for categorizing raw bank transactions
    using Gemini AI (Artificial Intelligence) model.

    Takes raw descriptions like "WOLT BEOGRAD ISPLATA" and returns
    structured category data like:
    {
        "category": "hrana",
        "subcategory": "dostava_hrane",
        "merchant_normalized": "Wolt",
        "confidence": 0.99
    }
    """

    def __init__(self):
        # Using Gemini Flash for categorization because it is
        # fast and cheap — we process many transactions at once
        self.model = genai.GenerativeModel("gemini-1.5-flash")

    async def categorize_batch(
        self,
        transactions: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Categorize a batch (group) of transactions in a single
        API call to Gemini. This is more efficient than calling
        the API once per transaction.

        Args:
            transactions: list of transaction dicts with at minimum
                         id, description, direction, amount, currency

        Returns:
            list of categorization results, one per transaction
        """
        if not transactions:
            return []

        # Build a simplified list to send to the AI
        # We only send what is needed, not the full transaction object
        tx_for_prompt = []
        for tx in transactions:
            tx_for_prompt.append({
                "id": tx.get("id"),
                "description": tx.get("description", ""),
                "direction": tx.get("direction", "debit"),
                "amount": tx.get("amount", 0),
                "currency": tx.get("currency", "RSD"),
                "counterparty": tx.get("counterparty", "")
            })

        # Format the prompt with actual transaction data
        prompt = CATEGORIZE_BATCH_PROMPT.format(
            transactions=json.dumps(tx_for_prompt, ensure_ascii=False, indent=2)
        )

        try:
            logger.info(f"Categorizing batch of {len(transactions)} transactions")

            response = self.model.generate_content(prompt)
            raw_text = response.text.strip()

            # Clean the response — sometimes AI wraps in markdown code blocks
            # even when told not to
            if raw_text.startswith("```"):
                raw_text = raw_text.split("```")[1]
                if raw_text.startswith("json"):
                    raw_text = raw_text[4:]
            raw_text = raw_text.strip()

            # Parse (convert text to Python objects) the JSON response
            results = json.loads(raw_text)

            logger.info(f"Successfully categorized {len(results)} transactions")
            return results

        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse Gemini response as JSON: {e}")
            logger.error(f"Raw response was: {raw_text}")
            # Return fallback categories for all transactions
            return self._fallback_categories(transactions)

        except Exception as e:
            logger.error(f"Gemini API error during batch categorization: {e}")
            return self._fallback_categories(transactions)

    async def categorize_single(
        self,
        transaction_id: str,
        description: str,
        direction: str,
        amount: float,
        currency: str = "RSD"
    ) -> Dict[str, Any]:
        """
        Categorize a single transaction.
        Used when we need to re-categorize one specific transaction.
        """
        prompt = SINGLE_CATEGORIZE_PROMPT.format(
            description=description,
            direction=direction,
            amount=amount,
            currency=currency
        )

        try:
            response = self.model.generate_content(prompt)
            raw_text = response.text.strip()

            # Clean markdown if present
            if raw_text.startswith("```"):
                raw_text = raw_text.split("```")[1]
                if raw_text.startswith("json"):
                    raw_text = raw_text[4:]
            raw_text = raw_text.strip()

            result = json.loads(raw_text)
            result["id"] = transaction_id
            return result

        except Exception as e:
            logger.error(f"Error categorizing single transaction {transaction_id}: {e}")
            return self._fallback_single(transaction_id, direction)

    def _fallback_categories(
        self,
        transactions: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Fallback (backup) categorization when AI fails.
        Returns basic categories based on direction only.
        """
        results = []
        for tx in transactions:
            results.append(
                self._fallback_single(
                    tx.get("id", "unknown"),
                    tx.get("direction", "debit")
                )
            )
        return results

    def _fallback_single(
        self,
        transaction_id: str,
        direction: str
    ) -> Dict[str, Any]:
        """
        Single transaction fallback categorization.
        """
        if direction == "credit":
            return {
                "id": transaction_id,
                "category": "prihod",
                "subcategory": "ostalo",
                "merchant_normalized": "Nepoznato",
                "confidence": 0.5
            }
        return {
            "id": transaction_id,
            "category": "ostalo",
            "subcategory": "nepoznato",
            "merchant_normalized": "Nepoznato",
            "confidence": 0.5
        }

    def merge_categories_into_transactions(
        self,
        transactions: List[Dict[str, Any]],
        categories: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Merge (combine) the AI categorization results back
        into the original transaction objects.

        Args:
            transactions: original transaction list from bank
            categories: categorization results from Gemini

        Returns:
            transactions with category fields added
        """
        # Build a lookup dict (dictionary — a key-value data structure)
        # keyed by transaction id for fast access
        cat_lookup = {c["id"]: c for c in categories}

        enriched = []
        for tx in transactions:
            tx_id = tx.get("id")
            cat = cat_lookup.get(tx_id, {})

            enriched.append({
                **tx,
                "category": cat.get("category", "ostalo"),
                "subcategory": cat.get("subcategory", "nepoznato"),
                "merchant_normalized": cat.get("merchant_normalized", "Nepoznato"),
                "confidence": cat.get("confidence", 0.5),
                "is_categorized": True
            })

        return enriched


# Single instance of the categorizer used across the application
# This pattern is called a Singleton (one shared instance)
categorizer = TransactionCategorizer()