from __future__ import annotations

from dataclasses import dataclass
from typing import List


@dataclass(frozen=True)
class Symbol:
    """
    Reprezintă un simbol din universul nostru (de regulă acțiune US cu weeklies).
    """

    ticker: str


def get_universe() -> List[Symbol]:
    """
    Întoarce lista hardcoded de simboluri candidate pentru earnings strategies.

    În prima fază lăsăm o listă scurtă de exemplu; tu o vei extinde la ~50 de simboluri,
    ținând cont de criteriile istorice din PDF (preț relativ stabil și IV stabilă/în creștere
    în ultimele 2–3 earnings înainte de raport).
    """
    tickers = [
        "AAPL",
        "MSFT",
        "NVDA",
        "DIS",
        "ABNB",
    ]
    return [Symbol(ticker=t) for t in tickers]

