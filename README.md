## Double Calendar Earnings Scanner

Acest proiect îți construiește un **scanner pentru candidați de strategie Double Calendar înainte de earnings**, bazat pe regulile din PDF-ul `Earnings Options Strategies` (Pedro Branco) – cât de fidel este posibil cu date gratuite.

### Ce face proiectul

- **Pornește de la o listă hardcoded de ~50 simboluri** (acțiuni lichide cu weeklies).
- Pentru fiecare simbol:
  - ia **următorul earnings** și ultimele câteva earnings din istoric;
  - verifică dacă următorul earnings este în fereastra **7–15 zile**;
  - descarcă **price history** pentru perioadele relevante;
  - verifică criteriile inspirate din PDF (stabilitate relativă a prețului înainte de earnings, lichiditate, structură de opțiuni front/back pentru Double Calendar);
  - calculează un **scor** și afișează o listă de candidați ordonați.

### Provideri de date folosiți

- **EarningsAPI (`earningsapi.com`)**
  - Pentru **calendar de earnings** (upcoming + istoric).
  - Livrare JSON simplă cu datele de raportare.
- **InsightSentry (`insightsentry.com` sau prin RapidAPI)**
  - Pentru **price history** (OHLCV) pe simbol.
  - Pentru **Options API**: chain de opțiuni, expirări, strikes, greci și implied volatility.

> Notă importantă: datele de **IV istoric pentru opțiuni expirate** NU sunt disponibile gratuit într-o formă comodă.  
> Din acest motiv, **pattern-ul „IV stabilă sau în creștere înainte de earnings” pentru earnings trecute NU este evaluat exact în cod**, ci este implicit în selecția manuală a listei de 50 de simboluri.  
> În schimb, codul e foarte fidel pentru **structura actuală a IV și a opțiunilor** înainte de earnings-ul curent.

### Cum e structurat proiectul

- `src/`
  - `main.py` – punctul de intrare (CLI) pentru rularea scanner-ului.
  - `universe.py` – lista hardcoded de simboluri + helperi.
  - `config.py` – încărcarea setărilor și a variabilelor de mediu (chei API etc.).
  - `providers/`
    - `earnings_api_client.py` – wrapper pentru EarningsAPI.
    - `insightsentry_client.py` – wrapper pentru InsightSentry (price + options).
  - `scanner/`
    - `double_calendar_rules.py` – implementarea regulilor de selecție și scorare.
- `docs/`
  - `architecture.md` – descrierea arhitecturii și a fluxului de date.
  - `providers.md` – ce endpoint-uri folosim de la fiecare provider și ce limitări există.
  - `strategy-double-calendar.md` – traducerea regulilor din PDF în criterii tehnice concrete.
- `config.example.env` – exemplu de configurare pentru variabilele de mediu (fără chei reale).
- `requirements.txt` – dependențe Python.

### Cerințe preliminare

- **Python 3.10+** instalat.
- **Git** instalat (pentru sincronizare între calculatoare).
- Conturi gratuite:
  - `earningsapi.com` – pentru `EARNINGS_API_KEY`.
  - `insightsentry.com` sau RapidAPI InsightSentry – pentru `INSIGHTSENTRY_API_KEY`.

### Configurare rapidă (local)

1. Creează un mediu virtual (recomandat):

```bash
python -m venv .venv
.\.venv\Scripts\activate  # pe Windows PowerShell
```

2. Instalează dependențele:

```bash
pip install -r requirements.txt
```

3. Creează un fișier `.env` în rădăcina proiectului (lângă acest README), după modelul din `config.example.env`, și pune acolo cheile tale:

```text
EARNINGS_API_KEY=cheia_ta_de_la_earningsapi
INSIGHTSENTRY_API_KEY=cheia_ta_de_la_insightsentry
```

4. Rulează scanner-ul (interfața exactă va fi definită în `main.py`):

```bash
python -m src.main
```

### Sincronizare între calculatoare (Git + GitHub)

- Pe calculatorul „principal”:
  - inițializezi `git` în folderul proiectului;
  - conectezi la un repo gol de pe GitHub;
  - faci `git add .`, `git commit`, `git push`.
- Pe alt calculator:
  - `git clone` al aceluiași repo într-un folder nou;
  - creezi acolo un nou `.env` cu cheile tale;
  - rulezi aceleași comenzi Python.

Pașii concreți pentru Git (în limba română, „ca la proști”) sunt documentați și în `docs/architecture.md`.

