"""Ortam ayarlari ve Composio istemcisi.

API anahtari ASLA koda yazilmaz; her zaman .env dosyasindan / ortam
degiskenlerinden okunur.
"""
from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv

# Proje kokundeki .env dosyasini yukle (varsa).
load_dotenv()


@dataclass(frozen=True)
class Settings:
    composio_api_key: str
    user_id: str
    instagram_account_id: str | None

    @classmethod
    def load(cls) -> "Settings":
        api_key = os.getenv("COMPOSIO_API_KEY", "").strip()
        if not api_key:
            raise RuntimeError(
                "COMPOSIO_API_KEY bulunamadi.\n"
                "-> .env.example dosyasini .env olarak kopyalayip anahtarini gir:\n"
                "   cp .env.example .env"
            )
        return cls(
            composio_api_key=api_key,
            user_id=os.getenv("COMPOSIO_USER_ID", "default").strip() or "default",
            instagram_account_id=(os.getenv("INSTAGRAM_ACCOUNT_ID", "").strip() or None),
        )


def get_composio_client(settings: Settings | None = None):
    """Kimligi dogrulanmis bir Composio istemcisi dondurur."""
    settings = settings or Settings.load()
    # Import burada yapiliyor ki, paket kurulu degilse anlasilir hata verelim.
    try:
        from composio import Composio
    except ImportError as exc:  # pragma: no cover
        raise RuntimeError(
            "'composio' paketi kurulu degil. Once bagimliliklari kur:\n"
            "   pip install -r requirements.txt"
        ) from exc

    return Composio(api_key=settings.composio_api_key)
