#!/usr/bin/env python3
"""
AI Analyst Test Scripti
=======================
AI servislerini test eder.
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

from services.ai_analyst import AIAnalyst, NewsProvider, NewsItem

# API Anahtarlari (.env'den)
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")


def test_news_provider():
    """Haber saglayiciyi test eder."""
    print("\n" + "="*60)
    print("TEST 1: Haber Saglayici")
    print("="*60)
    
    provider = NewsProvider()
    
    try:
        news = provider.get_news("AAPL", limit=5)
        
        print(f"\n   AAPL icin {len(news)} haber bulundu:")
        
        for i, item in enumerate(news, 1):
            date_str = item.published.strftime("%Y-%m-%d") if item.published else "Tarih yok"
            title = item.title[:60] + "..." if len(item.title) > 60 else item.title
            print(f"\n   {i}. {title}")
            print(f"      Kaynak: {item.source}")
            print(f"      Tarih: {date_str}")
        
        print(f"\n   [OK] Haber cekme testi BASARILI!")
        return True, news
        
    except Exception as e:
        print(f"\n   [X] Hata: {e}")
        return False, []


def test_ai_connection():
    """AI API baglantisini test eder."""
    print("\n" + "="*60)
    print("TEST 2: AI API Baglantisi")
    print("="*60)
    
    if not OPENROUTER_API_KEY:
        print("\n   [!] OPENROUTER_API_KEY .env dosyasinda tanimli degil")
        return False
    
    analyst = AIAnalyst(api_key=OPENROUTER_API_KEY)
    
    if analyst.test_connection():
        print("\n   [OK] OpenRouter/DeepSeek baglantisi BASARILI!")
        return True
    else:
        print("\n   [X] API baglantisi basarisiz!")
        return False


def test_ai_analysis(news_items):
    """AI analizini test eder."""
    print("\n" + "="*60)
    print("TEST 3: AI Analiz (Kisa)")
    print("="*60)
    
    if not OPENROUTER_API_KEY:
        print("\n   [!] OPENROUTER_API_KEY .env dosyasinda tanimli degil")
        return False
    
    analyst = AIAnalyst(api_key=OPENROUTER_API_KEY)
    
    try:
        print("\n   AI'dan yanit bekleniyor...")
        
        # Streaming test
        response = ""
        for chunk in analyst.analyze_stock_stream(
            symbol="AAPL",
            price=261.05,
            prev_close=260.25,
            change_percent=0.31,
            news=news_items[:3] if news_items else None,
        ):
            response += chunk
            print(chunk, end="", flush=True)
        
        print("\n")
        
        if len(response) > 50:
            print("\n   [OK] AI analiz testi BASARILI!")
            return True
        else:
            print("\n   [!] Yanit cok kisa")
            return False
            
    except Exception as e:
        print(f"\n   [X] AI analiz hatasi: {e}")
        return False


def main():
    """Tum testleri calistirir."""
    print("\n" + "="*60)
    print("       AI ANALYST TEST ARACI")
    print("="*60)
    
    # Haber testi
    news_success, news_items = test_news_provider()
    
    # AI baglanti testi
    connection_success = test_ai_connection()
    
    # AI analiz testi
    analysis_success = False
    if connection_success:
        analysis_success = test_ai_analysis(news_items)
    
    print("\n" + "="*60)
    print("TEST SONUCLARI")
    print("="*60)
    
    results = {
        "Haber Saglayici": news_success,
        "AI API Baglantisi": connection_success,
        "AI Analiz": analysis_success,
    }
    
    all_passed = True
    for test_name, status in results.items():
        icon = "[OK]" if status else "[X]"
        print(f"   {icon} {test_name}: {'BASARILI' if status else 'BASARISIZ'}")
        if not status:
            all_passed = False
    
    print("="*60)
    
    if all_passed:
        print("\n[OK] AI Analyst hazir.")
    else:
        print("\n[!] Bazi testler basarisiz. .env dosyasini kontrol edin.")
    
    return all_passed


if __name__ == "__main__":
    main()
