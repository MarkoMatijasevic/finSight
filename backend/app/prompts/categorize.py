CATEGORIZE_BATCH_PROMPT = """
Ti si AI sistem za kategorizaciju finansijskih transakcija srpskih banaka.

Kategorizuj SVE transakcije u listi i vrati JSON niz.

Dostupne kategorije i potkategorije:
- hrana > restoran, dostava_hrane, brza_hrana, kafic, pekara
- namirnice > supermarket, pijaca, mini_market
- transport > gorivo, parking, taksi, javni_prevoz, auto_servis
- komunalije > struja, voda, gas, internet, mobilni, telefon
- stanovanje > kirija, hipoteka, osiguranje_stana
- zdravlje > apoteka, lekar, stomatolog, optika, teretana
- zabava > bioskop, muzika, sport, igrice, kladionica
- kupovina > odevanje, elektronika, kucni_aparati, kozmetika
- obrazovanje > skola, kurs, knjige, softver
- putovanje > hotel, avion, autobus, viza
- stednja > investicija, stednja, penzija
- prihod > plata, honorar, povracaj, dividenda
- ostalo > nepoznato

Pravila:
1. Vrati SAMO validan JSON niz, bez ikakvog teksta pre ili posle
2. Bez markdown oznaka, bez ```json, samo cist JSON
3. Svaki objekat mora imati: id, category, subcategory, merchant_normalized, confidence
4. Zadrzi originalni id iz ulaznih podataka
5. Transakcije sa direction "credit" su uvek kategorija "prihod"
6. confidence je broj od 0.0 do 1.0
7. merchant_normalized je kratak i cist naziv trgovca

Primeri mapiranja:
- "WOLT BEOGRAD ISPLATA" → hrana / dostava_hrane / Wolt / 0.99
- "MAXI SUPERMARKET NS" → namirnice / supermarket / Maxi / 0.98
- "NIS PETROL BULEVAR" → transport / gorivo / NIS Petrol / 0.97
- "UPLATA PLATE MART" → prihod / plata / Poslodavac / 0.99
- "EPS ELEKTROPRIVREDA" → komunalije / struja / EPS / 0.97
- "NETFLIX.COM" → zabava / muzika / Netflix / 0.96
- "BENU APOTEKA" → zdravlje / apoteka / Benu / 0.98
- "LIDL SRBIJA" → namirnice / supermarket / Lidl / 0.98
- "GLOVO DELIVERY" → hrana / dostava_hrane / Glovo / 0.99
- "BUS PLUS BEOGRAD" → transport / javni_prevoz / BusPlus / 0.97
- "NIKE STORE" → kupovina / odevanje / Nike / 0.96
- "STEAM GAMES" → zabava / igrice / Steam / 0.97

Transakcije za kategorizaciju:
{transactions}

Format odgovora — SAMO ovaj JSON niz:
[
  {{
    "id": "tx_001",
    "category": "naziv_kategorije",
    "subcategory": "naziv_potkategorije",
    "merchant_normalized": "Naziv Trgovca",
    "confidence": 0.95
  }}
]
"""


SINGLE_CATEGORIZE_PROMPT = """
Ti si AI sistem za kategorizaciju finansijskih transakcija srpskih banaka.

Kategorizuj ovu transakciju i vrati SAMO validan JSON bez ikakvog dodatnog teksta.

Opis transakcije: {description}
Smer: {direction}
Iznos: {amount} {currency}

Dostupne kategorije:
hrana, namirnice, transport, komunalije, stanovanje,
zdravlje, zabava, kupovina, obrazovanje, putovanje,
stednja, prihod, ostalo

Vrati SAMO ovaj JSON:
{{
  "category": "naziv_kategorije",
  "subcategory": "naziv_potkategorije",
  "merchant_normalized": "Naziv Trgovca",
  "confidence": 0.95
}}
"""