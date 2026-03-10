from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Optional, List, Tuple

from ..providers.insightsentry_client import OptionContract


@dataclass
class DoubleCalendarCandidate:
    symbol: str
    next_earnings_date: date
    days_to_earnings: int
    underlying_code: str
    front_expiration: str
    back_expiration: str
    strike_low: float
    strike_high: float
    score: float
    notes: List[str]


def is_in_earnings_window(
    today: date,
    earnings_date: date,
    min_days: int = 7,
    max_days: int = 15,
) -> Tuple[bool, int]:
    """
    Verifică dacă earnings este în fereastra [min_days, max_days].
    Întoarce (ok, days_to_earnings).
    """
    days_to_earnings = (earnings_date - today).days
    ok = min_days <= days_to_earnings <= max_days
    return ok, days_to_earnings


def pick_front_and_back_expirations(
    earnings_date: date,
    expirations: List[date],
    min_back_days: int = 7,
    max_back_days: int = 28,
) -> Optional[Tuple[date, date]]:
    """
    Alege front/back expirations pe baza listei de expirări disponibile.

    - front_expiry: prima expirare strict după data earnings.
    - back_expiry: următoarea expirare după front, cu distanță între [min_back_days, max_back_days] zile.
    """
    expirations_sorted = sorted(expirations)

    front = None
    for exp in expirations_sorted:
        if exp > earnings_date:
            front = exp
            break
    if front is None:
        return None

    back = None
    for exp in expirations_sorted:
        if exp > front:
            delta_days = (exp - front).days
            if min_back_days <= delta_days <= max_back_days:
                back = exp
                break

    if back is None:
        return None

    return front, back


def _mid_price(opt: OptionContract) -> float:
    if opt.bid and opt.ask:
        return (opt.bid + opt.ask) / 2.0
    return 0.0


def _spread_pct(opt: OptionContract) -> Optional[float]:
    mid = _mid_price(opt)
    if mid <= 0:
        return None
    return (opt.ask - opt.bid) / mid


def select_strikes_for_double_calendar(
    options_front: List[OptionContract],
    target_deltas: Tuple[float, float] = (0.35, 0.55),
    max_spread_pct: float = 0.15,
    option_type: str = "CALL",
) -> Optional[Tuple[OptionContract, OptionContract]]:
    """
    Alege două opțiuni din chain-ul front_expiration care corespund aproximativ
    la 35–40 și 55–60 Delta (implicit CALL-uri), cu spread rezonabil.
    """
    filtered = [o for o in options_front if o.type.upper() == option_type.upper()]
    if not filtered:
        return None

    good: List[OptionContract] = []
    for o in filtered:
        sp = _spread_pct(o)
        if sp is None or sp > max_spread_pct:
            continue
        if o.delta is None:
            continue
        good.append(o)

    if len(good) < 2:
        return None

    def closest_to_delta(target: float) -> OptionContract:
        return min(good, key=lambda o: abs(abs(o.delta) - target))

    low_delta_target, high_delta_target = target_deltas
    opt_low = closest_to_delta(low_delta_target)
    opt_high = closest_to_delta(high_delta_target)

    if opt_low.code == opt_high.code:
        return None

    # Ordonăm după strike pentru claritate
    if opt_low.strike > opt_high.strike:
        opt_low, opt_high = opt_high, opt_low

    return opt_low, opt_high


def score_candidate_basic(
    days_to_earnings: int,
    front_back_days: int,
    spread_info: List[float],
) -> float:
    """
    Heuristic simplu de scorare:

    - scor de bază mai mare dacă earnings este aproape de centrul ferestrei (ex. 10 zile);
    - penalizare dacă diferența front-back este prea mică sau prea mare;
    - penalizare pentru spread-uri mari.
    """
    score = 0.0

    # earnings la centrul ferestrei [7, 15] => max 50p
    center = (7 + 15) / 2.0
    score += max(0.0, 50.0 - abs(days_to_earnings - center) * 5.0)

    # front-back: ideal ~21 zile => max 30p
    ideal_fb = 21
    score += max(0.0, 30.0 - abs(front_back_days - ideal_fb) * 2.0)

    # spread mediu: max 20p dacă spread ~0
    if spread_info:
        avg_spread = sum(spread_info) / len(spread_info)
        score += max(0.0, 20.0 - avg_spread * 100.0)

    return score

