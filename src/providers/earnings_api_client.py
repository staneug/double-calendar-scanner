from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import List, Optional

import requests


@dataclass
class EarningsEvent:
    symbol: str
    report_date: date
    time: Optional[str] = None  # before/after market, dacă este disponibil


class EarningsApiClient:
    """
    Client simplu pentru EarningsAPI (https://www.earningsapi.com/).

    Notă: implementarea concretă a endpoint-urilor (URL, parametri) poate fi ajustată
    după ce testezi efectiv API-ul cu cheia ta. Aici definim doar structura de bază.
    """

    def __init__(self, api_key: str, session: Optional[requests.Session] = None) -> None:
        self.api_key = api_key
        # Conform documentației oficiale:
        # https://www.earningsapi.com/docs/earnings
        self.base_url = "https://api.earningsapi.com/v1"
        self.session = session or requests.Session()

    def _get(self, path: str, params: Optional[dict] = None) -> list[dict]:
        url = f"{self.base_url}{path}"
        params = params or {}
        params.setdefault("apikey", self.api_key)
        resp = self.session.get(url, params=params, timeout=10)
        resp.raise_for_status()
        return resp.json()

    def get_next_earnings_for_symbol(self, symbol: str) -> Optional[EarningsEvent]:
        """
        Returnează următorul earnings (viitor sau curent) pentru un simbol, dacă există, altfel None.

        Folosește endpoint-ul:
        GET /v1/earnings?symbol=SYMBOL
        care întoarce o listă de evenimente (viitoare + istorice).
        """
        events = self._get("/earnings", params={"symbol": symbol})
        if not events:
            return None

        today = date.today()
        upcoming: list[EarningsEvent] = []
        for ev in events:
            report_date_str = ev.get("date")
            if not report_date_str:
                continue
            y, m, d = map(int, report_date_str.split("-"))
            evt_date = date(y, m, d)
            if evt_date >= today:
                upcoming.append(
                    EarningsEvent(
                        symbol=symbol,
                        report_date=evt_date,
                        time=ev.get("time"),
                    )
                )

        if not upcoming:
            return None

        # cel mai apropiat earnings viitor
        upcoming.sort(key=lambda e: e.report_date)
        return upcoming[0]

    def get_past_earnings_for_symbol(
        self,
        symbol: str,
        limit: int = 3,
    ) -> List[EarningsEvent]:
        """
        Returnează ultimele `limit` earnings trecute pentru un simbol.

        Folosește același endpoint /v1/earnings și filtrează doar datele < astăzi.
        """
        events_raw = self._get("/earnings", params={"symbol": symbol})
        today = date.today()
        past: List[EarningsEvent] = []
        for ev in events_raw:
            report_date_str = ev.get("date")
            if not report_date_str:
                continue
            y, m, d = map(int, report_date_str.split("-"))
            evt_date = date(y, m, d)
            if evt_date < today:
                past.append(
                    EarningsEvent(
                        symbol=symbol,
                        report_date=evt_date,
                        time=ev.get("time"),
                    )
                )

        # sortăm descrescător după dată și luăm primele `limit`
        past.sort(key=lambda e: e.report_date, reverse=True)
        return past[:limit]


