from __future__ import annotations

from datetime import date, datetime
from typing import List

from .config import load_config
from .universe import get_universe
from .providers.earnings_api_client import EarningsApiClient
from .providers.insightsentry_client import InsightSentryClient
from .scanner.double_calendar_rules import (
    DoubleCalendarCandidate,
    is_in_earnings_window,
    pick_front_and_back_expirations,
    select_strikes_for_double_calendar,
    score_candidate_basic,
)


def run_scan() -> List[DoubleCalendarCandidate]:
    cfg = load_config()

    earnings_client = EarningsApiClient(api_key=cfg.earnings_api_key)
    insights_client = InsightSentryClient(api_key=cfg.insightsentry_api_key)

    today = date.today()
    universe = get_universe()

    candidates: List[DoubleCalendarCandidate] = []

    for sym in universe:
        # 1) earnings
        evt = earnings_client.get_next_earnings_for_symbol(sym.ticker)
        if not evt:
            continue

        ok_window, days_to = is_in_earnings_window(today, evt.report_date)
        if not ok_window:
            continue

        # 2) expirări de opțiuni
        # presupunem cod de tip 'NASDAQ:SYMBOL' pentru InsightSentry; poate fi ajustat
        underlying_code = f"NASDAQ:{sym.ticker}"
        info = insights_client.get_symbol_info(underlying_code)
        option_info = info.get("option_info") or []

        # extragem toate datele de expirare disponibile în format date
        expirations = []
        for series_group in option_info:
            for series in series_group.get("series", []):
                exp_int = series.get("expiration_date")
                if not exp_int:
                    continue
                # format YYYYMMDD
                exp_str = str(exp_int)
                y = int(exp_str[0:4])
                m = int(exp_str[4:6])
                d = int(exp_str[6:8])
                expirations.append(date(y, m, d))

        if not expirations:
            continue

        fb = pick_front_and_back_expirations(evt.report_date, expirations)
        if not fb:
            continue

        front_exp, back_exp = fb
        front_exp_str = front_exp.strftime("%Y-%m-%d")
        back_exp_str = back_exp.strftime("%Y-%m-%d")

        # 3) chain pentru front expiration
        options_front = insights_client.get_options_by_expiration(
            underlying_code=underlying_code,
            expiration=front_exp_str,
        )
        if not options_front:
            continue

        strikes = select_strikes_for_double_calendar(options_front)
        if not strikes:
            continue

        opt_low, opt_high = strikes

        # 4) scor
        front_back_days = (back_exp - front_exp).days
        spread_low = (opt_low.ask - opt_low.bid) / ((opt_low.ask + opt_low.bid) / 2.0)
        spread_high = (opt_high.ask - opt_high.bid) / ((opt_high.ask + opt_high.bid) / 2.0)
        score = score_candidate_basic(
            days_to_earnings=days_to,
            front_back_days=front_back_days,
            spread_info=[spread_low, spread_high],
        )

        candidate = DoubleCalendarCandidate(
            symbol=sym.ticker,
            next_earnings_date=evt.report_date,
            days_to_earnings=days_to,
            underlying_code=underlying_code,
            front_expiration=front_exp_str,
            back_expiration=back_exp_str,
            strike_low=opt_low.strike,
            strike_high=opt_high.strike,
            score=score,
            notes=[],
        )
        candidates.append(candidate)

    # sortare descrescătoare după scor
    candidates.sort(key=lambda c: c.score, reverse=True)
    return candidates


def main() -> None:
    print(f"[{datetime.now().isoformat(timespec='seconds')}] Pornesc scanarea Double Calendar...")
    try:
        candidates = run_scan()
    except Exception as exc:
        print(f"Eroare la rularea scanner-ului: {exc}")
        return

    if not candidates:
        # Fara diacritice pentru compatibilitate cu consola Windows
        print("Nu au fost gasiti candidati care sa respecte criteriile definite.")
        return

    print("\nCandidați Double Calendar (ordonați după scor descrescător):\n")
    print(
        f"{'SYM':<8} {'EARN':<12} {'DAYS':<4} {'FRONT':<12} {'BACK':<12} "
        f"{'K_LOW':>8} {'K_HIGH':>8} {'SCORE':>6}"
    )
    for c in candidates:
        print(
            f"{c.symbol:<8} {c.next_earnings_date.isoformat():<12} {c.days_to_earnings:<4d} "
            f"{c.front_expiration:<12} {c.back_expiration:<12} "
            f"{c.strike_low:>8.2f} {c.strike_high:>8.2f} {c.score:>6.1f}"
        )


if __name__ == "__main__":
    main()

