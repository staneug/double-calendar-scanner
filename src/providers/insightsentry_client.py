from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import List, Optional

import requests


@dataclass
class OhlcvBar:
    time: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float


@dataclass
class OptionContract:
    code: str
    type: str  # "CALL" sau "PUT"
    strike: float
    expiration: int  # YYYYMMDD
    bid: float
    ask: float
    delta: Optional[float]
    gamma: Optional[float]
    theta: Optional[float]
    vega: Optional[float]
    implied_volatility: Optional[float]


class InsightSentryClient:
    """
    Client simplu pentru InsightSentry.

    Notă: pentru simplitate folosim doar REST; dacă vei avea nevoie de WebSocket / streaming,
    se poate adăuga ulterior.
    """

    def __init__(self, api_key: str, session: Optional[requests.Session] = None) -> None:
        self.api_key = api_key
        self.base_url = "https://api.insightsentry.com/v3"
        self.session = session or requests.Session()

    def _get(self, path: str, params: Optional[dict] = None) -> dict:
        url = f"{self.base_url}{path}"
        headers = {
            "x-api-key": self.api_key,
        }
        resp = self.session.get(url, params=params, headers=headers, timeout=10)
        resp.raise_for_status()
        return resp.json()

    def get_ohlcv_daily(self, symbol_code: str, dp: int = 2000) -> List[OhlcvBar]:
        """
        Returnează seriile OHLCV daily pentru un simbol (ex. 'NASDAQ:AAPL').
        Parametrul `dp` controlează numărul maxim de puncte.
        """
        data = self._get(
            f"/symbols/{symbol_code}/series",
            params={"bar_type": "day", "bar_interval": 1, "dp": dp},
        )
        bars_raw = data.get("series") or []
        bars: List[OhlcvBar] = []
        for bar in bars_raw:
            ts = datetime.utcfromtimestamp(bar["time"])
            bars.append(
                OhlcvBar(
                    time=ts,
                    open=bar["open"],
                    high=bar["high"],
                    low=bar["low"],
                    close=bar["close"],
                    volume=bar["volume"],
                )
            )
        return bars

    def get_symbol_info(self, symbol_code: str) -> dict:
        """
        Obține metadata pentru simbol, inclusiv `option_info` (expirări, strikes).
        """
        return self._get(f"/symbols/{symbol_code}/info")

    def get_options_by_expiration(
        self,
        underlying_code: str,
        expiration: str,
    ) -> List[OptionContract]:
        """
        Obține chain-ul de opțiuni pentru o anumită dată de expirare.

        `underlying_code` – ex. 'NASDAQ:AAPL'
        `expiration` – data expirării în format 'YYYY-MM-DD'
        """
        data = self._get(
            "/options/expiration",
            params={
                "code": underlying_code,
                "expiration": expiration,
                "sortBy": "strike_price",
                "sort": "asc",
            },
        )
        options_raw = data.get("data") or []
        contracts: List[OptionContract] = []
        for opt in options_raw:
            contracts.append(
                OptionContract(
                    code=opt["code"],
                    type=opt["type"],
                    strike=opt["strike_price"],
                    expiration=opt["expiration"],
                    bid=opt.get("bid_price") or opt.get("bid", 0.0),
                    ask=opt.get("ask_price") or opt.get("ask", 0.0),
                    delta=opt.get("delta"),
                    gamma=opt.get("gamma"),
                    theta=opt.get("theta"),
                    vega=opt.get("vega"),
                    implied_volatility=opt.get("implied_volatility"),
                )
            )
        return contracts

