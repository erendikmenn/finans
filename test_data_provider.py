#!/usr/bin/env python3
"""
Veri Saglayici Test Scripti
===========================
DataProvider servisini test eder.
API anahtarlari .env dosyasindan okunur.
"""

import os
import sys
from pathlib import Path
from datetime import datetime

# Proje kok dizinini Python path'e ekle
sys.path.insert(0, str(Path(__file__).parent))

# .env dosyasindan API anahtarlarini yukle
from dotenv import load_dotenv
load_dotenv()

from services.data_provider import (
    DataProvider, 
    DataSource, 
    PriceData, 
    HistoricalData,
    DataProviderError
)

# API Anahtarlari (.env'den)
TIINGO_API_KEY = os.getenv("TIINGO_API_KEY", "")
ALPHAVANTAGE_API_KEY = os.getenv("ALPHAVANTAGE_API_KEY", "")


def test_api_status():
    """API durumlarini kontrol eder."""
    print("\n" + "="*60)
    print("TEST 1: API Durum Kontrolu")
    print("="*60)
    
    provider = DataProvider(
        tiingo_key=TIINGO_API_KEY,
        alphavantage_key=ALPHAVANTAGE_API_KEY,
    )
    
    status = provider.check_api_status()
    
    print("\n   API Durumlari:")
    for api, is_working in status.items():
        icon = "[OK]" if is_working else "[X]"
        print(f"      {icon} {api.upper()}: {'Calisiyor' if is_working else 'Calismiyor'}")
    
    return any(status.values())


def test_current_price():
    """Anlik fiyat cekmeyi test eder."""
    print("\n" + "="*60)
    print("TEST 2: Anlik Fiyat Cekme")
    print("="*60)
    
    provider = DataProvider(
        tiingo_key=TIINGO_API_KEY,
        alphavantage_key=ALPHAVANTAGE_API_KEY,
    )
    
    test_symbols = ["AAPL", "GOOGL", "MSFT"]
    results = {}
    
    for symbol in test_symbols:
        try:
            price_data = provider.get_current_price(symbol)
            results[symbol] = price_data
            
            change_str = f"{price_data.change_percent:+.2f}%" if price_data.change_percent else "N/A"
            
            print(f"\n   {symbol}:")
            print(f"      Fiyat: ${price_data.price:.2f}")
            print(f"      Degisim: {change_str}")
            print(f"      Kaynak: {price_data.source.value}")
            
        except DataProviderError as e:
            print(f"\n   [X] {symbol}: {e}")
            results[symbol] = None
    
    success_count = sum(1 for v in results.values() if v is not None)
    print(f"\n   [OK] {success_count}/{len(test_symbols)} sembol basarili")
    
    return success_count > 0


def test_historical_data():
    """Gecmis veri cekmeyi test eder."""
    print("\n" + "="*60)
    print("TEST 3: Gecmis Veri Cekme (30 Gun)")
    print("="*60)
    
    provider = DataProvider(
        tiingo_key=TIINGO_API_KEY,
        alphavantage_key=ALPHAVANTAGE_API_KEY,
    )
    
    symbol = "AAPL"
    days = 30
    
    try:
        history = provider.get_historical_data(symbol, days=days)
        
        print(f"\n   {symbol} - Son {days} Gunluk Veri")
        print(f"   Toplam kayit: {len(history)}")
        
        # Ozet istatistikler
        closes = [d.close for d in history]
        avg_price = sum(closes) / len(closes)
        min_price = min(closes)
        max_price = max(closes)
        
        print(f"\n   Istatistikler:")
        print(f"      Ortalama: ${avg_price:.2f}")
        print(f"      Minimum: ${min_price:.2f}")
        print(f"      Maksimum: ${max_price:.2f}")
        
        print(f"\n   [OK] Gecmis veri testi BASARILI!")
        return True
        
    except DataProviderError as e:
        print(f"\n   [X] Hata: {e}")
        return False


def test_fallback_mechanism():
    """Fallback mekanizmasini test eder."""
    print("\n" + "="*60)
    print("TEST 4: Fallback Mekanizmasi")
    print("="*60)
    
    # Sadece yfinance ile test (API key'siz)
    provider_yfinance_only = DataProvider()
    
    try:
        price = provider_yfinance_only.get_current_price("AAPL")
        print(f"\n   [OK] yfinance fallback calisiyor!")
        print(f"      AAPL: ${price.price:.2f}")
        print(f"      Kaynak: {price.source.value}")
        return True
    except DataProviderError as e:
        print(f"\n   [X] Fallback basarisiz: {e}")
        return False


def test_multiple_prices():
    """Coklu sembol fiyat cekmeyi test eder."""
    print("\n" + "="*60)
    print("TEST 5: Coklu Sembol Fiyat Cekme")
    print("="*60)
    
    provider = DataProvider(
        tiingo_key=TIINGO_API_KEY,
        alphavantage_key=ALPHAVANTAGE_API_KEY,
    )
    
    symbols = ["AAPL", "GOOGL", "AMZN", "NVDA", "TSLA"]
    
    print(f"\n   Cekilen semboller: {', '.join(symbols)}")
    
    results = provider.get_multiple_prices(symbols)
    
    print(f"\n   {'Sembol':<8} {'Fiyat':>12} {'Degisim':>12} {'Kaynak':<12}")
    print("   " + "-"*50)
    
    success_count = 0
    for symbol, data in results.items():
        if data:
            change_str = f"{data.change_percent:+.2f}%" if data.change_percent else "N/A"
            print(f"   {symbol:<8} ${data.price:>10.2f} {change_str:>12} {data.source.value:<12}")
            success_count += 1
        else:
            print(f"   {symbol:<8} {'HATA':>12}")
    
    print(f"\n   [OK] {success_count}/{len(symbols)} basarili")
    return success_count > 0


def main():
    """Tum testleri calistirir."""
    print("\n" + "="*60)
    print("       VERI SAGLAYICI TEST ARACI")
    print("="*60)
    
    if not TIINGO_API_KEY and not ALPHAVANTAGE_API_KEY:
        print("\n   [!] API anahtarlari .env dosyasinda tanimli degil.")
        print("   [!] Sadece yfinance fallback kullanilacak.")
    
    results = {
        "API Durum Kontrolu": test_api_status(),
        "Anlik Fiyat": test_current_price(),
        "Gecmis Veri": test_historical_data(),
        "Fallback Mekanizmasi": test_fallback_mechanism(),
        "Coklu Sembol": test_multiple_prices(),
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
        print("\n[OK] Veri saglayici servisi hazir.")
    else:
        print("\n[!] Bazi testler basarisiz.")
    
    return all_passed


if __name__ == "__main__":
    main()
