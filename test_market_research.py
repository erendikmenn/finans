#!/usr/bin/env python3
"""
Market Research Test Scripti
============================
Firecrawl ve Kurumsal Zeka modulunu test eder.
API anahtarlari .env dosyasindan okunur.
"""

import os
import sys
from pathlib import Path

# Proje kok dizinini Python path'e ekle
sys.path.insert(0, str(Path(__file__).parent))

# .env dosyasindan API anahtarlarini yukle
from dotenv import load_dotenv
load_dotenv()

from services.market_research import (
    MarketResearchService, 
    SUPPORTED_INSTITUTIONS,
)
from services.ai_analyst import AIAnalyst, NewsProvider

# API Anahtarlari (.env'den)
FIRECRAWL_API_KEY = os.getenv("FIRECRAWL_API_KEY", "")
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")


def test_supported_institutions():
    """Desteklenen kurumlari listeler."""
    print("\n" + "="*60)
    print("TEST 1: Desteklenen Kurumlar")
    print("="*60)
    
    print(f"\n   Toplam {len(SUPPORTED_INSTITUTIONS)} kurum destekleniyor:\n")
    
    for code, inst in SUPPORTED_INSTITUTIONS.items():
        print(f"   - {inst.name} ({code})")
        print(f"     Tur: {inst.type.value}")
    
    return True


def test_firecrawl_connection():
    """Firecrawl API baglantisini test eder."""
    print("\n" + "="*60)
    print("TEST 2: Firecrawl API Baglantisi")
    print("="*60)
    
    if not FIRECRAWL_API_KEY:
        print("\n   [!] FIRECRAWL_API_KEY .env dosyasinda tanimli degil")
        return False
    
    service = MarketResearchService(api_key=FIRECRAWL_API_KEY)
    
    print("\n   example.com test ediliyor...")
    
    if service.test_connection():
        print("   [OK] Firecrawl API baglantisi BASARILI!")
        return True
    else:
        print("   [X] Firecrawl API baglantisi BASARISIZ!")
        return False


def test_market_conflict_analysis():
    """Kurumsal rapor vs haber analizi test eder."""
    print("\n" + "="*60)
    print("TEST 3: Kurumsal Zeka Analizi (Kisa)")
    print("="*60)
    
    if not OPENROUTER_API_KEY:
        print("\n   [!] OPENROUTER_API_KEY .env dosyasinda tanimli degil")
        return False
    
    # Ornek kurumsal rapor
    test_institutional_report = """
    ## BlackRock 2024 Gorunumu
    
    Teknoloji sektorunde temkinli bir yaklasim oneriyoruz. 
    Yapay zeka rallisi asiri degerlenmi olabilir.
    """
    
    # Ornek haberler
    test_news = """
    1. **NVIDIA Rekor Kirdi: AI Cilginligi Suruyor**
       - Kaynak: CNBC | Tarih: 13 Ocak 2024
    """
    
    print("\n   AI celiki analizi yapiliyor...")
    
    ai_analyst = AIAnalyst(api_key=OPENROUTER_API_KEY)
    
    try:
        analysis = ai_analyst.analyze_market_conflict(
            institutional_report=test_institutional_report,
            current_news=test_news,
            institution_name="BlackRock"
        )
        
        print(f"\n   Analiz Sonucu ({len(analysis)} karakter):")
        preview = analysis[:500].replace("\n", "\n   ")
        print(f"   {preview}...")
        
        if len(analysis) > 200:
            print("\n   [OK] Kurumsal Zeka analizi BASARILI!")
            return True
        else:
            print("\n   [!] Analiz cok kisa")
            return False
            
    except Exception as e:
        print(f"\n   [X] Analiz hatasi: {e}")
        return False


def main():
    """Tum testleri calistirir."""
    print("\n" + "="*60)
    print("       KURUMSAL ZEKA MODULU TEST ARACI")
    print("="*60)
    
    results = {
        "Desteklenen Kurumlar": test_supported_institutions(),
        "Firecrawl Baglantisi": test_firecrawl_connection(),
        "Celiki Analizi": test_market_conflict_analysis(),
    }
    
    print("\n" + "="*60)
    print("TEST SONUCLARI")
    print("="*60)
    
    all_passed = True
    for test_name, status in results.items():
        icon = "[OK]" if status else "[X]"
        print(f"   {icon} {test_name}: {'BASARILI' if status else 'BASARISIZ'}")
        if not status:
            all_passed = False
    
    print("="*60)
    
    if all_passed:
        print("\n[OK] Kurumsal Zeka modulu hazir.")
    else:
        print("\n[!] Bazi testler basarisiz. .env dosyasini kontrol edin.")
    
    return all_passed


if __name__ == "__main__":
    main()
