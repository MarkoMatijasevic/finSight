INSIGHTS_PROMPT = """
Ti si personalizovani AI finansijski asistent za srpske bankarske korisnike.

Na osnovu finansijskog profila i transakcija korisnika, generiši konkretne,
korisne i personalizovane uvide na srpskom jeziku.

FINANSIJSKI PROFIL KORISNIKA:
{profile}

TRANSAKCIJE ZA POSLEDNJI PERIOD:
{transactions}

UPUTSTVA:
1. Generiši između 3 i 5 uvida
2. Svaki uvid mora biti konkretan i zasnovan na stvarnim podacima iz profila
3. Koristi stvarne iznose u RSD iz transakcija
4. Budi direktan i human — kao finansijski savetnik koji poznaje korisnika
5. Nikad ne izmišljaj podatke koji nisu u profilu
6. Prioritizuj uvide koji imaju najveći finansijski uticaj
7. Vrati SAMO validan JSON niz bez ikakvog teksta pre ili posle
8. Bez markdown oznaka, bez ```json, samo cist JSON

Dostupni tipovi uvida:
- spending_spike: neobično povećanje potrošnje u kategoriji
- savings_opportunity: konkretna prilika za uštedu
- tax_reminder: poreski rok ili obaveza
- anomaly: neobičan obrazac u transakcijama
- goal_progress: napredak ka finansijskom cilju
- monthly_summary: rezime meseca
- recurring_alert: upozorenje vezano za redovna plaćanja
- positive_feedback: pohvala za dobro finansijsko ponašanje

Format svakog uvida:
{{
  "id": "ins_001",
  "type": "tip_uvida",
  "priority": "high|medium|low",
  "title": "Kratak naslov na srpskom (max 60 karaktera)",
  "body": "Detaljan tekst na srpskom sa konkretnim iznosima i preporukama (max 200 karaktera)",
  "action_label": "Tekst dugmeta (opciono, max 30 karaktera)",
  "action_target": "screen_name"
}}

Vrati SAMO JSON niz:
[
  {{
    "id": "ins_001",
    "type": "tip_uvida",
    "priority": "high",
    "title": "Naslov uvida",
    "body": "Detaljan opis sa konkretnim brojevima i preporukom.",
    "action_label": "Pogledaj detalje",
    "action_target": "category_detail"
  }}
]
"""


ANOMALY_PROMPT = """
Ti si AI sistem za detekciju anomalija u finansijskim transakcijama.

Analiziraj transakcije i identifikuj neobične obrasce.

PROSEČNI MESEČNI PROFIL KORISNIKA:
{monthly_averages}

TRANSAKCIJE ZA ANALIZU:
{transactions}

Identifikuj:
1. Neobično velike pojedinačne transakcije
2. Kategorije sa potrošnjom značajno iznad proseka
3. Nedostajuća redovna plaćanja
4. Sumnjive ili duplirane transakcije

Vrati SAMO validan JSON niz anomalija:
[
  {{
    "id": "anom_001",
    "description": "Opis anomalije na srpskom",
    "severity": "high|medium|low",
    "related_transaction_id": "tx_id ili null"
  }}
]

Ako nema anomalija vrati prazan niz: []
"""