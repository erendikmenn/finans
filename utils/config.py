"""
Merkezi Yapilandirma Modulu
===========================
.env dosyasindan API anahtarlarini ve ayarlari yukler.

Kullanim:
    from utils.config import config
    
    tiingo_key = config.TIINGO_API_KEY
    openrouter_key = config.OPENROUTER_API_KEY
"""

import os
from pathlib import Path
from dataclasses import dataclass
from typing import Optional

from dotenv import load_dotenv

# .env dosyasini yukle (proje kokunde)
_env_path = Path(__file__).parent.parent / ".env"
load_dotenv(_env_path)


@dataclass
class Config:
    """
    Uygulama yapilandirmasi.
    
    Tum API anahtarlari ve ayarlar bu sinif uzerinden erisiliyor.
    Degerler .env dosyasindan veya ortam degiskenlerinden okunur.
    """
    
    # API Anahtarlari
    TIINGO_API_KEY: str = os.getenv("TIINGO_API_KEY", "")
    ALPHAVANTAGE_API_KEY: str = os.getenv("ALPHAVANTAGE_API_KEY", "")
    OPENROUTER_API_KEY: str = os.getenv("OPENROUTER_API_KEY", "")
    FIRECRAWL_API_KEY: str = os.getenv("FIRECRAWL_API_KEY", "")
    
    # OpenRouter Ayarlari
    OPENROUTER_BASE_URL: str = os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")
    OPENROUTER_MODEL: str = os.getenv("OPENROUTER_MODEL", "deepseek/deepseek-chat")
    
    # Veritabani
    DATABASE_PATH: str = os.getenv("DATABASE_PATH", "data/finance.db")
    
    # Uygulama
    DEBUG: bool = os.getenv("DEBUG", "false").lower() == "true"
    DEFAULT_CURRENCY: str = os.getenv("DEFAULT_CURRENCY", "TRY")
    
    def has_tiingo(self) -> bool:
        """Tiingo API anahtari var mi?"""
        return bool(self.TIINGO_API_KEY)
    
    def has_alphavantage(self) -> bool:
        """AlphaVantage API anahtari var mi?"""
        return bool(self.ALPHAVANTAGE_API_KEY)
    
    def has_openrouter(self) -> bool:
        """OpenRouter API anahtari var mi?"""
        return bool(self.OPENROUTER_API_KEY)
    
    def has_firecrawl(self) -> bool:
        """Firecrawl API anahtari var mi?"""
        return bool(self.FIRECRAWL_API_KEY)
    
    def get_api_status(self) -> dict:
        """Tum API'larin durumunu dondurur."""
        return {
            "tiingo": self.has_tiingo(),
            "alphavantage": self.has_alphavantage(),
            "openrouter": self.has_openrouter(),
            "firecrawl": self.has_firecrawl(),
        }
    
    def __repr__(self) -> str:
        status = self.get_api_status()
        active = sum(1 for v in status.values() if v)
        return f"<Config({active}/4 API aktif)>"


# Global config instance
config = Config()


def reload_config() -> Config:
    """Config'i yeniden yukler (.env degisirse)."""
    global config
    load_dotenv(_env_path, override=True)
    config = Config()
    return config


def get_config() -> Config:
    """Global config instance'i dondurur."""
    return config
