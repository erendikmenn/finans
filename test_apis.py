#!/usr/bin/env python3
"""
API Baglanti Test Scripti
=========================
Bu script tum API'larin dogru calistigini dogrular.
API anahtarlari .env dosyasindan okunur.
"""

import os
import sys
from pathlib import Path

# Proje kok dizinini Python path'e ekle
sys.path.insert(0, str(Path(__file__).parent))

import requests
import json

# .env dosyasindan API anahtarlarini yukle
from dotenv import load_dotenv
load_dotenv()

TIINGO_API_KEY = os.getenv("TIINGO_API_KEY", "")
ALPHAVANTAGE_API_KEY = os.getenv("ALPHAVANTAGE_API_KEY", "")
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")


def test_tiingo():
    """Tiingo API'dan Apple hisse fiyati ceker."""
    print("\n" + "="*50)
    print("TIINGO API TESTI")
    print("="*50)
    
    if not TIINGO_API_KEY:
        print("   [!] TIINGO_API_KEY .env dosyasinda tanimli degil")
        return False
    
    url = "https://api.tiingo.com/iex/?tickers=AAPL"
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Token {TIINGO_API_KEY}"
    }
    
    try:
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        data = response.json()
        
        if data:
            print(f"   [OK] Tiingo API BASARILI!")
            print(f"   Sembol: {data[0].get('ticker', 'N/A')}")
            price = data[0].get('tngoLast') or data[0].get('last') or data[0].get('close')
            print(f"   Son Fiyat: ${price}")
            return True
        else:
            print("   [X] Tiingo API: Veri bos dondu")
            return False
            
    except requests.exceptions.RequestException as e:
        print(f"   [X] Tiingo API HATA: {e}")
        return False


def test_alphavantage():
    """Alpha Vantage API'dan Apple hisse fiyati ceker."""
    print("\n" + "="*50)
    print("ALPHA VANTAGE API TESTI")
    print("="*50)
    
    if not ALPHAVANTAGE_API_KEY:
        print("   [!] ALPHAVANTAGE_API_KEY .env dosyasinda tanimli degil")
        return False
    
    url = f"https://www.alphavantage.co/query?function=GLOBAL_QUOTE&symbol=AAPL&apikey={ALPHAVANTAGE_API_KEY}"
    
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        data = response.json()
        
        if "Global Quote" in data and data["Global Quote"]:
            quote = data["Global Quote"]
            print(f"   [OK] Alpha Vantage API BASARILI!")
            print(f"   Sembol: {quote.get('01. symbol', 'N/A')}")
            print(f"   Fiyat: ${quote.get('05. price', 'N/A')}")
            return True
        elif "Note" in data:
            print(f"   [!] Alpha Vantage: Rate limit")
            return True
        else:
            print(f"   [X] Alpha Vantage: Beklenmeyen yanit")
            return False
            
    except requests.exceptions.RequestException as e:
        print(f"   [X] Alpha Vantage API HATA: {e}")
        return False


def test_openrouter_deepseek():
    """OpenRouter uzerinden DeepSeek LLM'i test eder."""
    print("\n" + "="*50)
    print("OPENROUTER (DEEPSEEK) API TESTI")
    print("="*50)
    
    if not OPENROUTER_API_KEY:
        print("   [!] OPENROUTER_API_KEY .env dosyasinda tanimli degil")
        return False
    
    url = "https://openrouter.ai/api/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json",
        "HTTP-Referer": "http://localhost:8501",
        "X-Title": "Financial Dashboard"
    }
    
    payload = {
        "model": "deepseek/deepseek-chat",
        "messages": [
            {
                "role": "user",
                "content": "Merhaba! Sadece 'API baglantisi basarili!' yaz, baska bir sey yazma."
            }
        ],
        "max_tokens": 50
    }
    
    try:
        response = requests.post(url, headers=headers, json=payload, timeout=30)
        response.raise_for_status()
        data = response.json()
        
        if "choices" in data and len(data["choices"]) > 0:
            message = data["choices"][0]["message"]["content"]
            print(f"   [OK] OpenRouter/DeepSeek API BASARILI!")
            print(f"   Model: {data.get('model', 'deepseek/deepseek-chat')}")
            print(f"   Yanit: {message.strip()}")
            return True
        else:
            print(f"   [X] OpenRouter: Beklenmeyen yanit yapisi")
            return False
            
    except requests.exceptions.RequestException as e:
        print(f"   [X] OpenRouter API HATA: {e}")
        return False


def main():
    """Tum API testlerini calistirir."""
    print("\n" + "="*50)
    print("      FINANSAL DASHBOARD - API TEST ARACI")
    print("="*50)
    
    results = {
        "Tiingo": test_tiingo(),
        "Alpha Vantage": test_alphavantage(),
        "OpenRouter/DeepSeek": test_openrouter_deepseek()
    }
    
    print("\n" + "="*50)
    print("TEST SONUCLARI")
    print("="*50)
    
    all_passed = True
    for api, status in results.items():
        icon = "[OK]" if status else "[X]"
        print(f"   {icon} {api}: {'BASARILI' if status else 'BASARISIZ'}")
        if not status:
            all_passed = False
    
    print("="*50)
    
    if all_passed:
        print("\n[OK] TUM API'LAR CALISIYOR!")
    else:
        print("\n[!] Bazi API'larda sorun var. .env dosyasini kontrol edin.")
    
    return all_passed


if __name__ == "__main__":
    main()
