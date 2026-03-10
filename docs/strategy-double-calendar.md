## Strategia Double Calendar – traducere în criterii tehnice

Acest document rezumă regulile din PDF-ul „Earnings Options Strategies” (Pedro Branco), doar pentru partea de **Double Calendar**, și explică cum le mapăm în cod.

### 1. Rezumat conceptual (din PDF)

Ideea de bază:

- Intrăm într-un **Double Calendar** înainte de earnings și ieșim **înainte de anunț**.
- Structura este Vega pozitivă și, în general, Theta pozitivă:
  - cumpărăm opțiuni mai îndepărtate în timp (back month) cu Vega mai mare;
  - vindem opțiuni mai apropiate de expirare (front month) cu Theta mai mare.
- Profităm de:
  - pierderea mai rapidă de valoare a short-urilor față de long-uri (Theta);
  - creșterea (sau măcar menținerea) IV pe măsură ce ne apropiem de earnings.

Condițiile din PDF:

- Intrare: ~**7–15 zile** înainte de earnings.
- Short options: expirare imediat **după earnings** (front month, de obicei săptămâna următoare).
- Long options: **următoarea expirare**, la **2–4 săptămâni** după front month.
- Double Calendar = **2 calendare** la strikes diferite:
  - unul în jur de **35–40 Delta**;
  - altul în jur de **55–60 Delta** (în exemplu sunt folositi Calls, dar conceptul poate fi adaptat).
- Exit:
  - în ultimele 30 de minute ale sesiunii înainte de earnings;
  - sau la **+25–30% profit**, sau la **-15% loss**, sau dacă prețul iese clar din „tent”.

### 2. Criterii de selecție a candidaților (ce vrem să automatizăm)

Din PDF, „How to find good candidates for Double Calendar?”:

- Verificăm ultimele 2–3 earnings ale unui simbol.
- E un candidat bun dacă:
  - **prețul nu se mișcă prea mult** în ultimele 2 săptămâni înainte de earnings;
  - **IV este stabilă sau în creștere** înainte de earnings.

În proiectul nostru:

- **Istoricul de IV înainte de earnings trecute nu este disponibil gratuit într-o formă practică.**
- În plus, și istoricul complet al opțiunilor expirate este greu accesibil prin API-uri gratuite.

Prin urmare:

- *Selecția „istorică” o faci manual* când alegi lista de ~50 de simboluri pentru `universe.py`:
  - pe baza grafice-lor din platformele tale (Tasty, TradingView etc.);
  - te uiți să vezi că:
    - în ultimele 2–3 earnings, în cele 2 săptămâni înainte de raport, prețul nu a avut mișcări extreme;
    - IV nu a prăbușit înainte de earnings (ideal a fost stabilă sau în creștere).
- Scanner-ul se va concentra pe:
  - earnings-ul **curent**;
  - structura de opțiuni disponibilă **acum**;
  - scoruri pe baza lichidității și configurabilității Double Calendar-ului.

### 3. Reguli tehnice folosite în cod

1. **Filtru pe earnings window**
   - Definiție:
     - `today = data curentă`
     - `days_to_earnings = (earnings_date - today).days`
   - Criteriu:
     - 7 ≤ `days_to_earnings` ≤ 15 → simbolul este „în fereastră”.

2. **Selecția expirărilor front/back (InsightSentry)**
   - Pentru un simbol:
     - luăm `option_info` din `/v3/symbols/{symbol}/info`:
       - extragem toate `expiration_date` relevante (weekly + monthly).
   - `front_expiry`:
     - prima dată de expirare **strict după** `earnings_date`;
   - `back_expiry`:
     - cea mai apropiată expirare după `front_expiry`, dar diferența de timp:
       - minim ~7 zile;
       - maxim ~28 zile (4 săptămâni).

3. **Selecția strikes pentru Double Calendar**
   - Pentru `front_expiry`, obținem chain-ul:
     - `/v3/options/expiration?code=UNDERLYING&expiration=YYYY-MM-DD`
   - Din chain:
     - filtrăm de exemplu doar CALL-uri (sau doar PUT-uri, în funcție de cum definim strategia; default vom porni cu CALL-uri, dar facem codul flexibil).
     - sortăm după `strike_price`.
   - Determinăm strikes țintă:
     - găsim strike-ul unde `|delta - 0.35|` este minim → acesta este strike-ul pentru Calendarul mai „îndepărtat”;
     - găsim strike-ul unde `|delta - 0.55|` este minim → acesta este strike-ul mai „aproape de bani”.
   - Verificăm lichiditatea:
     - `bid_price` > 0;
     - `ask_price` rezonabil;
     - spread relativ (`(ask - bid)/mid`) sub un prag (ex. 10–15%, configurabil).

4. **Structura Double Calendar**

Cu strike-urile selectate:

- Long legs:
  - cumpărăm opțiunile la `back_expiry`, la aceleași strikes.
- Short legs:
  - vindem opțiunile la `front_expiry`, la aceleași strikes.

Codul nostru nu trimite ordine, dar:

- pregătește toate aceste detalii:
  - simbol, front_expiry, back_expiry, strikes, tip (CALL/PUT), IV, delta, prețuri;
  - astfel încât tu să poți verifica rapid și, eventual, să construiești ordinul în platformă.

5. **Scorarea candidaților**

Vom defini o funcție de scor (configurabilă, într-un fișier separat), de tip:

- plus puncte dacă:
  - earnings este la 7–10 zile (scor mai mare decât 11–15);
  - spread-urile de opțiuni sunt mici;
  - front/back expiries sunt clar definite (nu la distanță prea mare);
  - IV front > IV back (o mică „term structure” pozitivă).
- minus puncte dacă:
  - expirările sunt prea îndepărtate / prea apropiate;
  - opțiunile sunt foarte ilichide.

Rezultatul final: o listă de simboluri cu scoruri și justificări, de exemplu:

- `AAPL` – scor 87/100:
  - earnings in 9 zile;
  - front expiry 2 zile după earnings, back expiry +3 săptămâni;
  - strikes la ~0.37 și ~0.58 Delta, spread-uri mici.

### 4. Ce rămâne intenționat manual

- **Construirea listei de ~50 simboluri** în `universe.py`:
  - tu alegi simbolurile pe baza analizei vizuale a ultimelor 2–3 earnings (preț și IV).
  - astfel, scanner-ul nu trebuie să reconstruiască istoric complexe.
- **Decizia finală „tranzacționez sau nu”**:
  - scanner-ul dă candidați + date;
  - tu decizi pe baza:
    - contextului de piață;
    - altor filtre personale (sector, corelații, expunere curentă etc.).

Acest document servește ca „contract” între PDF și cod: orice modificare a logicii din cod ar trebui să fie reflectată aici, ca să știi mereu ce face efectiv scanner-ul.

