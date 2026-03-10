## Arhitectura proiectului – Double Calendar Earnings Scanner

Acest fișier descrie **cum este organizat proiectul**, ce rol are fiecare componentă și cum circulă datele între ele.

### 1. Vedere de ansamblu

Obiectiv: pentru o listă fixă de simboluri (acțiuni lichide cu weeklies), să identificăm candidați buni pentru strategia **Double Calendar înainte de earnings**, pe baza:

- următorului earnings (în fereastra 7–15 zile);
- comportamentului de preț înainte de earnings-urile trecute (doar pentru analize pe care le vrei ulterior, nu automatizate complet);
- structurii actuale de opțiuni (front/back month, IV, greci, lichiditate).

Principalele piese:

- `src/universe.py` – definește lista hardcoded de simboluri și utilitare pentru a lucra cu universul.
- `src/config.py` – încarcă variabile de mediu din `.env` (cheile API etc.) și oferă o structură de config.
- `src/providers/earnings_api_client.py` – interfață simplă peste EarningsAPI (earnings viitoare + istorice).
- `src/providers/insightsentry_client.py` – interfață peste InsightSentry pentru:
  - price history (OHLCV) pentru un simbol;
  - options metadata (expirări, strikes);
  - option chains cu greci și implied volatility pentru expirări/strikes date.
- `src/scanner/double_calendar_rules.py` – implementează regulile inspirate din PDF (fereastra 7–15 zile, selecția expirărilor front/back, strikes 35–40 și 55–60 Delta, scoruri etc.).
- `src/main.py` – CLI simplu care:
  - încarcă universul;
  - ia datele de la provideri;
  - aplică regulile de selecție;
  - afișează o listă de candidați cu scoruri și explicații.

### 2. Flux de date (high level)

1. **Config & univers**
   - `main.py` apelează `config.load_config()` pentru a citi `.env` și a construi obiectul de configurare.
   - `universe.get_universe()` întoarce lista de simboluri (hardcoded) pentru scanare.

2. **Earnings (EarningsAPI)**
   - Pentru fiecare simbol:
     - `earnings_api_client.get_next_earnings(symbol)` → obținem data următorului earnings.
     - (opțional) `get_past_earnings(symbol, limit=N)` → datele ultimelor N earnings pentru analize/rapoarte.

3. **Filtru inițial pe fereastra 7–15 zile**
   - `double_calendar_rules.filter_by_earnings_window(...)` primește:
     - `today`, `next_earnings_date`;
   - returnează dacă simbolul este interesant (earnings în 7–15 zile).

4. **Price history (InsightSentry)**
   - Pentru simbolurile care trec filtrul:
     - `insightsentry_client.get_ohlcv(symbol, start_date, end_date)` → OHLCV daily.
   - În prima versiune ne concentrăm pe:
     - price history pentru fereastra curentă (ex. ultimele 30–60 de zile) pentru rapoarte;
     - eventual, în viitor, și pentru earnings trecute dacă vrei statistici suplimentare.

5. **Options & IV actuale (InsightSentry)**
   - Pentru simbolurile rămase:
     - `insightsentry_client.get_symbol_info(symbol)` → expirări și strikes disponibile (`option_info`).
     - alegem:
       - front expiry = prima expirare după data earnings;
       - back expiry = următorul monthly/weekly la +2..4 săptămâni.
     - `insightsentry_client.get_options_by_expiration(symbol, expiration)` pentru:
       - front expiry (IV, greci, bid/ask);
       - back expiry (pentru referință de lichiditate/IV).
   - `double_calendar_rules.select_double_calendar_strikes(...)` folosește chain-ul pentru a găsi:
     - strikes în jur de 35–40 și 55–60 Delta;
     - asigură lichiditate minimă (spread, volum).

6. **Scorare & output**
   - `double_calendar_rules.score_candidate(...)` combină:
     - fereastra de earnings (cât de aproape este de 7–15 zile);
     - lichiditatea și claritatea structurii Double Calendar (front/back + strikes);
     - alte criterii pe care vrei să le adăugăm.
   - `main.py`:
     - agregă rezultatele într-o listă;
     - sortează descrescător după scor;
     - afișează un tabel (în terminal) și/sau scrie într-un fișier CSV/JSON.

### 3. Ce NU face (și de ce)

- Nu reconstruiește **IV istoric pentru opțiuni expirate** în ferestrele pre-earnings pentru ultimele 2–3 cicluri, deoarece:
  - nici InsightSentry, nici broker APIs gratuite nu expun comod astfel de date;
  - soluțiile profesionale (OptionMetrics, ORATS complet etc.) sunt plătite și scumpe.
- Nu face execuție automată de tranzacții (nu trimite ordine la broker).

În schimb:

- lista hardcoded de 50 de simboluri este gândită de tine, având deja în spate o selecție vizuală a istoricului de preț/IV;
- codul se concentrează pe **earnings-ul curent** și pe **structura Double Calendar actuală**.

### 4. Sincronizare între calculatoare (Git + GitHub)

Pentru a continua proiectul atât pe acest PC, cât și pe laptopul de acasă:

1. **Pe PC-ul curent**:
   - Inițializezi Git în folderul proiectului:
     - `git init`
   - Creezi un repo gol pe GitHub (fără README, fără fișiere).
   - Legi localul de remote:
     - `git remote add origin https://github.com/<user>/double-calendar-scanner.git`
     - `git branch -M main`
   - Salvezi și urci:
     - `git add .`
     - `git commit -m "prima versiune scanner double calendar"`
     - `git push -u origin main`

2. **Pe laptopul de acasă**:
   - `git clone https://github.com/<user>/double-calendar-scanner.git`
   - `cd double-calendar-scanner`
   - creezi un `.env` local cu cheile pentru EarningsAPI și InsightSentry;
   - rulezi:
     - `python -m venv .venv`
     - `.\.venv\Scripts\activate`
     - `pip install -r requirements.txt`
     - `python -m src.main`

### 5. Extensii posibile

- Integrare cu broker (Tastytrade, IBKR, Tradier) doar pentru:
  - validarea rapidă a prețurilor;
  - generarea și eventual trimiterea ordinelor (dacă vei dori asta).
- Persistență mai avansată:
  - logarea zilnică a IV și a altor metrics într-o bază de date (SQLite, Postgres).
- Interfață grafică sau web (de exemplu un mic dashboard) pe deasupra acestui backend.

