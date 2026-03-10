## Provideri de date folosiți și limitările lor

Acest fișier documentează **ce provider folosește proiectul**, pentru ce anume, ce endpoint-uri sunt critice și ce limitări are fiecare (în special în raport cu cerințele din PDF).

### 1. EarningsAPI (`earningsapi.com`)

**Rol în proiect**:  
Sursă principală pentru:

- **Earnings viitoare** (calendar upcoming).
- **Earnings trecute** (istoric) pentru un simbol.

**Ce folosim tipic:**

- Endpoint de tip „calendar” pentru o anumită dată / interval de date (pentru a obține lista de simboluri cu earnings în ziua respectivă).
- Endpoint de tip „earnings history” pe simbol:
  - ne interesează în special:
    - `symbol`;
    - `reportDate` (data earnings);
    - `time` (before/after market, opțional);
    - EPS estimate/actual (mai puțin important pentru strategia Double Calendar).

**De ce e potrivit:**

- Este concentrat pe earnings, nu pe altceva.
- Are plan **free** pentru volume moderate de cereri.
- Format JSON simplu, ușor de prelucrat din Python.

**Limitări relevante:**

- Nu oferă prețuri istorice sau date de opțiuni – doar earnings.
- Rate limit (număr maxim de cereri pe minut/zi) – trebuie respectat, dar pentru un univers de ~50 de simboluri nu ar trebui să fie o problemă.

### 2. InsightSentry (`insightsentry.com` sau prin RapidAPI)

**Rol în proiect:**

- **Price history (OHLCV)** pentru acțiuni (baruri daily, dar și alte intervale dacă avem nevoie).
- **Options API completă**:
  - listă de opțiuni pentru un underlying;
  - metadata de chain (expirări, strikes);
  - option chains filtrate pe expirare sau strike cu:
    - `bid_price`, `ask_price`;
    - `implied_volatility`, `bid_iv`, `ask_iv`;
    - greci: `delta`, `gamma`, `theta`, `vega`, `rho`.

**Endpoint-uri cheie:**

- Simboluri:
  - `/v3/symbols/search?query=...` – căutare de simboluri (în general nu avem nevoie dacă știm tickerele).
  - `/v3/symbols/{symbol}/series` – OHLCV (price history) pentru acțiuni sau opțiuni ne-expirate.
- Metadata opțiuni:
  - `/v3/symbols/{symbol}/info` – include `option_info` cu:
    - seria de opțiuni, expirări disponibile, lista de strikes.
- Chain opțiuni:
  - `/v3/options/expiration?code=UNDERLYING&expiration=YYYY-MM-DD`
    - cheie pentru a obține chain-ul complet la o anumită expirare;
    - suportă sortare după `strike_price`, `implied_volatility` etc.
  - `/v3/options/strike?code=UNDERLYING&strike=K`
    - pentru a compara opțiuni cu același strike pe expirări diferite (mai puțin folosit în prima versiune).
- Quotes:
  - `/v3/symbols/quotes?codes=OPRA:...,...` – quotes și volum pentru mai multe opțiuni deodată.

**Limitări relevante:**

- **Historical options series** (`/series` pentru cod OPRA) este disponibilă **doar pentru opțiuni active (ne-expirate)**:
  - nu putem lua istoric pentru opțiuni expirate (de ex. opțiunile exacte folosite la earnings-ul de acum 1–2 ani).
  - această limitare explică de ce NU putem reconstrui complet pattern-ul de IV istoric înainte de earnings trecute.
- Pentru proiectul nostru, asta înseamnă:
  - putem lucra excelent cu **IV și greci pentru earnings-ul curent**;
  - pentru earnings trecute, ne vom baza pe selecția manuală a listei de excepție de către tine, nu pe calcul programatic al IV istoric.

### 3. Provideri NE-folosiți direct în prima versiune

#### 3.1. Tastytrade

**Ce ar putea oferi:**

- Option chains și greci pentru contul tău de broker.

**De ce nu îl folosim acum pentru scanner:**

- InsightSentry deja livrează datele de opțiuni (chain + greci + IV) fără a fi legat de un broker anume.
- Tastytrade devine interesant ulterior dacă vrem să:
  - validăm prețurile direct în platformă;
  - sau să trimitem ordine automat/semi-automat.

#### 3.2. Tradier

**Ce ar putea oferi:**

- Market data pentru acțiuni și opțiuni, cu integrări de greci/IV.

**Limitări practice:**

- Pentru acces complet la market data este, în practică, nevoie de cont de broker **finanțat**.
- Pentru scopurile noastre de scanner, InsightSentry + EarningsAPI sunt mai simple și independente de broker.

#### 3.3. Interactive Brokers (IBKR)

**Ce ar putea oferi:**

- Prețuri istorice pentru acțiuni.
- Market data pentru opțiuni live.

**Limitări critice:**

- Nu oferă în mod convenabil **historical data pentru opțiuni expirate** (EOD + IV) prin API, ceea ce ne blochează exact pe problema de „IV istoric înainte de earnings vechi”.
- Necesită pornirea TWS/Gateway de fiecare dată, ceea ce complică fluxul pentru un simplu scanner.

### 4. Concluzii și compromisuri

- **EarningsAPI** + **InsightSentry** sunt suficiente pentru:
  - a respecta fidel regulile PDF-ului în ceea ce privește:
    - fereastra 7–15 zile înainte de earnings;
    - selecția expirărilor front/back;
    - structurarea Double Calendar-ului (strikes, Delta, IV actuală, lichiditate).
- Ce NU putem face perfect (și documentăm clar):
  - nu măsurăm exact „IV stabilă sau în creștere înainte de earnings” pentru ultimele 2–3 sezoane;
  - în locul acestui pas, tu îți selectezi manual lista de 50 de simboluri „cuminți” din punctul de vedere al istoricului.

Fiind conștienți de aceste limitări, proiectul rămâne totuși **foarte util practic** pentru descoperirea candidaților de Double Calendar în earnings-ul curent, cu o logică de selecție transparentă și extensibilă.

