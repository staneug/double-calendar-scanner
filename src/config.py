from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv
import os


@dataclass
class AppConfig:
    earnings_api_key: str
    insightsentry_api_key: str
    project_root: Path


def load_config(env_path: Optional[Path] = None) -> AppConfig:
    """
    Încarcă variabilele de mediu și construiește obiectul de configurare.

    - Caută fișierul `.env` în rădăcina proiectului, dacă nu se specifică altfel.
    - Aruncă eroare clară dacă lipsesc chei critice.
    """
    if env_path is None:
        # presupunem că acest fișier e în `src/`, iar .env este în rădăcina proiectului
        project_root = Path(__file__).resolve().parents[1]
        env_path = project_root / ".env"
    else:
        project_root = env_path.parent

    if env_path.exists():
        load_dotenv(dotenv_path=env_path)

    earnings_api_key = os.getenv("EARNINGS_API_KEY")
    insightsentry_api_key = os.getenv("INSIGHTSENTRY_API_KEY")

    missing = []
    if not earnings_api_key:
        missing.append("EARNINGS_API_KEY")
    if not insightsentry_api_key:
        missing.append("INSIGHTSENTRY_API_KEY")

    if missing:
        missing_str = ", ".join(missing)
        raise RuntimeError(
            f"Lipsesc variabilele de mediu: {missing_str}. "
            "Te rog creează un fișier .env pe baza config.example.env."
        )

    return AppConfig(
        earnings_api_key=earnings_api_key,
        insightsentry_api_key=insightsentry_api_key,
        project_root=project_root,
    )

