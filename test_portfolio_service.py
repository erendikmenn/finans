#!/usr/bin/env python3
"""
Portfolio Service Test Scripti
==============================
PortfolioService'i test eder.
API anahtarlari .env dosyasindan okunur.
"""

import os
import sys
from pathlib import Path
from datetime import datetime, timedelta

# Proje kok dizinini Python path'e ekle
sys.path.insert(0, str(Path(__file__).parent))

# .env dosyasindan API anahtarlarini yukle
from dotenv import load_dotenv
load_dotenv()

from models.models import Asset, AssetType, Transaction, TransactionType
from services.database import get_database
from services.portfolio_service import PortfolioService, Holding, PortfolioSummary

# API Anahtarlari (.env'den)
TIINGO_API_KEY = os.getenv("TIINGO_API_KEY", "")
ALPHAVANTAGE_API_KEY = os.getenv("ALPHAVANTAGE_API_KEY", "")


def setup_test_data():
    """Test icin ornek veri olusturur."""
    print("\n" + "="*60)
    print("TEST VERISI HAZIRLANIYOR")
    print("="*60)
    
    db = get_database()
    
    with db.get_session() as session:
        existing_assets = session.query(Asset).count()
        existing_tx = session.query(Transaction).count()
        
        print(f"\n   Mevcut varlik sayisi: {existing_assets}")
        print(f"   Mevcut islem sayisi: {existing_tx}")
        
        if existing_tx >= 3:
            print("\n   [OK] Test verisi zaten mevcut, atlaniyor...")
            return True
        
        print("\n   Yeni test verisi ekleniyor...")
        
        # AAPL yoksa ekle
        aapl = session.query(Asset).filter_by(symbol="AAPL").first()
        if not aapl:
            aapl = Asset(
                symbol="AAPL",
                name="Apple Inc.",
                type=AssetType.STOCK,
                currency="USD"
            )
            session.add(aapl)
            session.flush()
        
        # GOOGL yoksa ekle
        googl = session.query(Asset).filter_by(symbol="GOOGL").first()
        if not googl:
            googl = Asset(
                symbol="GOOGL",
                name="Alphabet Inc.",
                type=AssetType.STOCK,
                currency="USD"
            )
            session.add(googl)
            session.flush()
        
        # Islem sayisini kontrol et
        aapl_tx_count = session.query(Transaction).filter_by(asset_id=aapl.id).count()
        
        if aapl_tx_count < 3:
            test_transactions = [
                Transaction(
                    asset_id=aapl.id,
                    type=TransactionType.BUY,
                    amount=10,
                    price=150.00,
                    total_value=1500.00,
                    fee=1.99,
                    date=datetime.now() - timedelta(days=60),
                    notes="Ilk AAPL alimi"
                ),
                Transaction(
                    asset_id=aapl.id,
                    type=TransactionType.BUY,
                    amount=5,
                    price=155.00,
                    total_value=775.00,
                    fee=0.99,
                    date=datetime.now() - timedelta(days=30),
                    notes="Ek AAPL alimi"
                ),
                Transaction(
                    asset_id=aapl.id,
                    type=TransactionType.SELL,
                    amount=3,
                    price=165.00,
                    total_value=495.00,
                    fee=0.99,
                    date=datetime.now() - timedelta(days=10),
                    notes="Kismi satis"
                ),
            ]
            
            for tx in test_transactions:
                session.add(tx)
        
        session.commit()
        print("   [OK] Test verisi eklendi!")
        
    return True


def test_calculate_holdings():
    """calculate_holdings() fonksiyonunu test eder."""
    print("\n" + "="*60)
    print("TEST 1: calculate_holdings()")
    print("="*60)
    
    service = PortfolioService(
        tiingo_key=TIINGO_API_KEY,
        alphavantage_key=ALPHAVANTAGE_API_KEY,
    )
    
    try:
        holdings = service.calculate_holdings(include_prices=True)
        
        print(f"\n   Toplam pozisyon sayisi: {len(holdings)}")
        
        for h in holdings:
            pnl_str = f"${h.unrealized_pnl:+,.2f}" if h.unrealized_pnl else "N/A"
            print(f"\n   {h.symbol}:")
            print(f"      Adet: {h.quantity:.2f}")
            print(f"      Ort.Maliyet: ${h.avg_cost:.2f}")
            print(f"      K/Z: {pnl_str}")
        
        print(f"\n   [OK] calculate_holdings() testi BASARILI!")
        return True
        
    except Exception as e:
        print(f"\n   [X] Hata: {e}")
        return False


def test_calculate_net_worth():
    """calculate_net_worth() fonksiyonunu test eder."""
    print("\n" + "="*60)
    print("TEST 2: calculate_net_worth()")
    print("="*60)
    
    service = PortfolioService(
        tiingo_key=TIINGO_API_KEY,
        alphavantage_key=ALPHAVANTAGE_API_KEY,
    )
    
    try:
        net_worth = service.calculate_net_worth()
        
        print(f"\n   Toplam Portfoy Degeri: ${net_worth:,.2f}")
        
        holdings = service.calculate_holdings(include_prices=False)
        total_cost = sum(h.total_cost for h in holdings)
        
        print(f"   Toplam Maliyet: ${total_cost:,.2f}")
        
        if total_cost > 0:
            change = net_worth - total_cost
            change_pct = (change / total_cost) * 100
            print(f"   Degisim: ${change:+,.2f} ({change_pct:+.2f}%)")
        
        print(f"\n   [OK] calculate_net_worth() testi BASARILI!")
        return True
        
    except Exception as e:
        print(f"\n   [X] Hata: {e}")
        return False


def test_calculate_pnl():
    """calculate_pnl() fonksiyonunu test eder."""
    print("\n" + "="*60)
    print("TEST 3: calculate_pnl()")
    print("="*60)
    
    service = PortfolioService(
        tiingo_key=TIINGO_API_KEY,
        alphavantage_key=ALPHAVANTAGE_API_KEY,
    )
    
    try:
        summary = service.calculate_pnl()
        
        print(f"\n   PORTFOY OZETI")
        print("   " + "-"*40)
        print(f"   Pozisyon sayisi: {summary.holdings_count}")
        print(f"   Toplam maliyet: ${summary.total_cost:,.2f}")
        print(f"   Piyasa degeri: ${summary.total_market_value:,.2f}")
        print(f"\n   Gerceklesmemis K/Z: ${summary.total_unrealized_pnl:+,.2f}")
        print(f"   Gerceklesmis K/Z: ${summary.total_realized_pnl:+,.2f}")
        
        print(f"\n   [OK] calculate_pnl() testi BASARILI!")
        return True
        
    except Exception as e:
        print(f"\n   [X] Hata: {e}")
        return False


def main():
    """Tum testleri calistirir."""
    print("\n" + "="*60)
    print("       PORTFOLIO SERVICE TEST ARACI")
    print("="*60)
    
    if not TIINGO_API_KEY and not ALPHAVANTAGE_API_KEY:
        print("\n   [!] API anahtarlari .env dosyasinda tanimli degil.")
        print("   [!] Sadece yfinance fallback kullanilacak.")
    
    setup_test_data()
    
    results = {
        "calculate_holdings()": test_calculate_holdings(),
        "calculate_net_worth()": test_calculate_net_worth(),
        "calculate_pnl()": test_calculate_pnl(),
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
        print("\n[OK] Portfolio Service hazir.")
    else:
        print("\n[!] Bazi testler basarisiz.")
    
    return all_passed


if __name__ == "__main__":
    main()
