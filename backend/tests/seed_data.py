"""
Seed data generator for finSight testing.
Creates 5 realistic Serbian user personas with 6 months
of transactions each, then calls the /v1/analyze endpoint
to test the full pipeline.

Run with:
    cd ~/Desktop/My Projects/finSight/backend
    python -m tests.seed_data
"""

import asyncio
import json
import random
import uuid
from datetime import date, timedelta
from typing import List, Dict, Any
import httpx

# ── Personas ───────────────────────────────────────────────────────────
# Each persona represents a realistic Serbian bank customer

PERSONAS = [
    {
        "name": "Marko",
        "user_token": "usr_marko_freelancer_001",
        "bank_id": "addiko_serbia",
        "archetype": "Mladi freelancer, Beograd",
        "monthly_income": 98000,
        "income_description": "UPLATA HONORARA",
        "income_irregular": True,
        "spending_profile": {
            "WOLT BEOGRAD": (1500, 3500, 8),
            "GLOVO DELIVERY": (800, 2000, 4),
            "MAXI SUPERMARKET": (2000, 5000, 6),
            "LIDL SRBIJA": (1500, 3500, 4),
            "NIS PETROL": (3000, 6000, 3),
            "FIT PASS BEOGRAD": (3500, 3500, 1),
            "NETFLIX.COM": (790, 790, 1),
            "SPOTIFY": (399, 399, 1),
            "AMAZON AWS": (1200, 2500, 1),
            "STEAM GAMES": (500, 3000, 2),
            "KAFIC BEOGRAD": (300, 800, 8),
            "H&M SRBIJA": (2000, 6000, 1),
            "TEHNOMANIJA": (0, 8000, 0.3),
            "EPS ELEKTROPRIVREDA": (4500, 5500, 1),
            "INFOSTAN": (3200, 3200, 1),
            "TELEKOM SRBIJA": (1200, 1200, 1),
        }
    },
    {
        "name": "Ana",
        "user_token": "usr_ana_employed_002",
        "bank_id": "addiko_serbia",
        "archetype": "Zaposlena, udata, 2 dece, Novi Sad",
        "monthly_income": 75000,
        "income_description": "UPLATA PLATE",
        "income_irregular": False,
        "spending_profile": {
            "UNIVEREXPORT NS": (3000, 6000, 8),
            "RODA SUPERMARKET": (2000, 4000, 4),
            "APOTEKA BEOGRAD": (500, 2000, 3),
            "DR MAX APOTEKA": (800, 1500, 2),
            "SCHOOL FEE NS": (5000, 5000, 1),
            "DECIJE ODELO NS": (1000, 4000, 1),
            "BENU APOTEKA": (600, 1200, 2),
            "EPS ELEKTROPRIVREDA": (5000, 7000, 1),
            "INFOSTAN": (4200, 4200, 1),
            "TELEKOM SRBIJA": (1500, 1500, 1),
            "TAXI PREVOZ": (400, 800, 6),
            "BIOSKOP ARENA": (800, 1600, 1),
            "PEKARA ZLATNA": (100, 300, 20),
        }
    },
    {
        "name": "Stefan",
        "user_token": "usr_stefan_student_003",
        "bank_id": "addiko_serbia",
        "archetype": "Student, part-time posao, Beograd",
        "monthly_income": 28000,
        "income_description": "STUDENTSKI HONORAR",
        "income_irregular": True,
        "spending_profile": {
            "MCDONALDS BEOGRAD": (300, 800, 10),
            "KFC BEOGRAD": (400, 900, 6),
            "WOLT BEOGRAD": (600, 1500, 6),
            "MAXI SUPERMARKET": (800, 2000, 4),
            "BUS PLUS BEOGRAD": (1000, 1000, 1),
            "STEAM GAMES": (500, 2000, 3),
            "NETFLIX.COM": (790, 790, 1),
            "KLADIONICA MERIDIAN": (500, 2000, 4),
            "KAFIC BEOGRAD": (200, 600, 12),
            "KONZUM MARKET": (300, 800, 6),
        }
    },
    {
        "name": "Jelena",
        "user_token": "usr_jelena_business_004",
        "bank_id": "addiko_serbia",
        "archetype": "Vlasnica firme, visoki prihodi, Beograd",
        "monthly_income": 280000,
        "income_description": "PRIHOD OD FIRME",
        "income_irregular": True,
        "spending_profile": {
            "RESTORAN ? BEOGRAD": (3000, 12000, 8),
            "MAXI SUPERMARKET": (5000, 10000, 4),
            "ZARA SRBIJA": (5000, 15000, 2),
            "MANGO STORE": (3000, 8000, 1),
            "NIS PETROL": (8000, 12000, 4),
            "PARKING BEOGRAD": (500, 1500, 12),
            "AVIONIKA PUTOVANJE": (30000, 80000, 0.3),
            "HOTEL MOSKVA": (15000, 40000, 0.2),
            "WORLD CLASS GYM": (6000, 6000, 1),
            "EPS ELEKTROPRIVREDA": (8000, 12000, 1),
            "TELEKOM SRBIJA": (3000, 3000, 1),
            "KOZMETIKA BEAUTY": (2000, 8000, 2),
            "AMAZON.DE": (3000, 15000, 1),
        }
    },
    {
        "name": "Nikola",
        "user_token": "usr_nikola_retired_005",
        "bank_id": "addiko_serbia",
        "archetype": "Penzioner, fiksni prihodi, Nis",
        "monthly_income": 45000,
        "income_description": "UPLATA PENZIJE",
        "income_irregular": False,
        "spending_profile": {
            "APOTEKA NIS": (1500, 4000, 4),
            "DR MAX APOTEKA": (800, 2000, 2),
            "MAXI SUPERMARKET": (3000, 6000, 8),
            "PIJACA NIS": (500, 1500, 8),
            "EPS ELEKTROPRIVREDA": (3500, 5000, 1),
            "INFOSTAN": (2800, 2800, 1),
            "TELEKOM SRBIJA": (900, 900, 1),
            "TAXI NIS": (300, 600, 4),
            "PEKARA ZLATNA": (80, 200, 20),
            "NOVINE I CASOPISI": (150, 300, 4),
        }
    }
]


def generate_transactions_for_persona(
    persona: Dict[str, Any],
    months: int = 6
) -> List[Dict[str, Any]]:
    """
    Generate realistic transactions for a persona
    over the specified number of months.
    """
    transactions = []
    today = date.today()

    # Start date is `months` months ago
    start_date = date(
        today.year if today.month > months else today.year - 1,
        (today.month - months) % 12 or 12,
        1
    )

    tx_counter = 1

    for month_offset in range(months):
        # Calculate current month
        month_num = (start_date.month + month_offset - 1) % 12 + 1
        year_num = start_date.year + (start_date.month + month_offset - 1) // 12

        # Salary/income on payday (1st or 5th for irregular)
        payday = random.randint(1, 5) if persona["income_irregular"] else 1
        income_date = date(year_num, month_num, min(payday, 28))

        # Add some variance to income amount
        income_variance = random.uniform(0.85, 1.15)
        income_amount = persona["monthly_income"] * income_variance

        transactions.append({
            "id": f"tx_{tx_counter:04d}",
            "date": income_date.isoformat(),
            "value_date": income_date.isoformat(),
            "description": persona["income_description"],
            "amount": round(income_amount, 2),
            "direction": "credit",
            "currency": "RSD",
            "balance_after": round(income_amount, 2),
            "channel": "internal_transfer",
            "counterparty": "EMPLOYER_REF"
        })
        tx_counter += 1

        # Generate expense transactions
        running_balance = income_amount

        for merchant, (min_amt, max_amt, freq) in persona["spending_profile"].items():
            # freq is average times per month
            # Use Poisson distribution approximation
            actual_count = max(0, int(random.gauss(freq, freq * 0.3)))

            for _ in range(actual_count):
                if min_amt == max_amt:
                    amount = min_amt
                else:
                    amount = round(random.uniform(min_amt, max_amt), 2)

                if amount <= 0:
                    continue

                # Random day in the month
                day = random.randint(1, 28)
                tx_date = date(year_num, month_num, day)

                running_balance -= amount

                transactions.append({
                    "id": f"tx_{tx_counter:04d}",
                    "date": tx_date.isoformat(),
                    "value_date": tx_date.isoformat(),
                    "description": merchant,
                    "amount": amount,
                    "direction": "debit",
                    "currency": "RSD",
                    "balance_after": round(running_balance, 2),
                    "channel": "card_payment",
                    "counterparty": merchant
                })
                tx_counter += 1

    # Sort by date
    transactions.sort(key=lambda x: x["date"])
    return transactions


async def test_persona(persona: Dict[str, Any]) -> None:
    """
    Generate transactions for a persona and call the API.
    """
    print(f"\n{'='*60}")
    print(f"Testing persona: {persona['name']} — {persona['archetype']}")
    print(f"{'='*60}")

    transactions = generate_transactions_for_persona(persona, months=6)
    print(f"Generated {len(transactions)} transactions")

    # Build the request payload (data sent to API)
    payload = {
        "bank_id": persona["bank_id"],
        "user_token": persona["user_token"],
        "request_id": f"req_{uuid.uuid4().hex[:12]}",
        "analysis_type": "full",
        "period": {
            "from": transactions[0]["date"],
            "to": transactions[-1]["date"]
        },
        "account": {
            "currency": "RSD",
            "account_type": "checking",
            "average_monthly_income": persona["monthly_income"]
        },
        "transactions": transactions
    }

    print(f"Sending {len(transactions)} transactions to API...")

    try:
        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(
                "http://localhost:8000/v1/analyze",
                json=payload
            )

            if response.status_code == 200:
                data = response.json()
                summary = data.get("summary", {})

                print(f"\n✅ SUCCESS")
                print(f"   Health score:    {summary.get('health_score')}/100")
                print(f"   Health label:    {summary.get('health_label')}")
                print(f"   Total income:    {summary.get('total_income'):,.0f} RSD")
                print(f"   Total expenses:  {summary.get('total_expenses'):,.0f} RSD")
                print(f"   Net savings:     {summary.get('net_savings'):,.0f} RSD")
                print(f"   Savings rate:    {summary.get('savings_rate_percent')}%")
                print(f"   Insights count:  {len(data.get('insights', []))}")
                print(f"   Anomalies count: {len(data.get('anomalies', []))}")

                print(f"\n   📊 Insights generated:")
                for ins in data.get("insights", []):
                    priority_icon = "🔴" if ins["priority"] == "high" else "🟡" if ins["priority"] == "medium" else "🟢"
                    print(f"   {priority_icon} [{ins['type']}] {ins['title']}")

                if data.get("anomalies"):
                    print(f"\n   ⚠️  Anomalies detected:")
                    for anom in data.get("anomalies", []):
                        print(f"   • {anom['description']}")

            else:
                print(f"\n❌ FAILED — Status: {response.status_code}")
                print(f"   Error: {response.text[:300]}")

    except httpx.ConnectError:
        print(f"\n❌ Cannot connect to server.")
        print(f"   Make sure the server is running:")
        print(f"   uvicorn app.main:app --reload --port 8000")

    except Exception as e:
        print(f"\n❌ Error: {e}")


async def run_all_personas():
    """Run tests for all 5 personas."""
    print("\n🏦 finSight AI — Seed Data Test")
    print("Testing all 5 Serbian user personas\n")

    for persona in PERSONAS:
        await test_persona(persona)
        # Small delay between requests
        await asyncio.sleep(2)

    print(f"\n{'='*60}")
    print("✅ All personas tested")
    print(f"{'='*60}\n")


async def run_single_persona(name: str):
    """Run test for a single persona by name."""
    persona = next((p for p in PERSONAS if p["name"] == name), None)
    if not persona:
        print(f"Persona '{name}' not found. Available: {[p['name'] for p in PERSONAS]}")
        return
    await test_persona(persona)


if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1:
        # Run single persona: python -m tests.seed_data Marko
        asyncio.run(run_single_persona(sys.argv[1]))
    else:
        # Run all personas
        asyncio.run(run_all_personas())