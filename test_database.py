#!/usr/bin/env python3
"""
Veritabanı Test Scripti
=======================
Faz 1'de oluşturulan ORM modellerini ve veritabanı motorunu test eder.
"""

import sys
from datetime import datetime, timedelta
from pathlib import Path

# Proje kök dizinini Python path'e ekle
sys.path.insert(0, str(Path(__file__).parent))

from models.models import Asset, AssetType, Transaction, TransactionType, PriceHistory
from services.database import DatabaseManager, get_database


def test_database_connection():
    """Veritabanı bağlantısını test eder."""
    print("\n" + "="*60)
    print("🔍 TEST 1: Veritabanı Bağlantısı")
    print("="*60)
    
    db = get_database()
    
    if db.check_connection():
        print("✅ Veritabanı bağlantısı BAŞARILI!")
        
        info = db.get_db_info()
        print(f"   📁 Yol: {info['path']}")
        print(f"   📊 Boyut: {info['size_mb']} MB")
        print(f"   📋 Tablolar: {', '.join(info['tables']) or 'Henüz yok'}")
        print(f"   ⚡ WAL Modu: {'Aktif' if info['wal_mode'] else 'Pasif'}")
        return True
    else:
        print("❌ Veritabanı bağlantısı BAŞARISIZ!")
        return False


def test_asset_crud():
    """Asset tablosu CRUD işlemlerini test eder."""
    print("\n" + "="*60)
    print("🔍 TEST 2: Asset CRUD İşlemleri")
    print("="*60)
    
    db = get_database()
    
    try:
        with db.get_session() as session:
            # CREATE - Yeni varlık oluştur
            print("\n   📝 CREATE: Yeni varlıklar ekleniyor...")
            
            assets_data = [
                {"symbol": "AAPL", "name": "Apple Inc.", "type": AssetType.STOCK, "currency": "USD"},
                {"symbol": "GOOGL", "name": "Alphabet Inc.", "type": AssetType.STOCK, "currency": "USD"},
                {"symbol": "BTC-USD", "name": "Bitcoin", "type": AssetType.CRYPTO, "currency": "USD"},
                {"symbol": "THYAO.IS", "name": "Türk Hava Yolları", "type": AssetType.STOCK, "currency": "TRY"},
            ]
            
            for data in assets_data:
                # Önce var mı kontrol et
                existing = session.query(Asset).filter_by(symbol=data["symbol"]).first()
                if not existing:
                    asset = Asset(**data)
                    session.add(asset)
                    print(f"      ✅ {data['symbol']} eklendi")
                else:
                    print(f"      ⏭️  {data['symbol']} zaten mevcut")
            
            session.commit()
            
            # READ - Varlıkları oku
            print("\n   📖 READ: Varlıklar okunuyor...")
            all_assets = session.query(Asset).all()
            print(f"      Toplam varlık sayısı: {len(all_assets)}")
            
            for asset in all_assets:
                print(f"      - {asset.symbol}: {asset.name} ({asset.type.value})")
            
            # UPDATE - Varlık güncelle
            print("\n   ✏️  UPDATE: AAPL güncelleniyor...")
            aapl = session.query(Asset).filter_by(symbol="AAPL").first()
            if aapl:
                aapl.name = "Apple Inc. (Updated)"
                session.commit()
                print(f"      ✅ AAPL adı güncellendi: {aapl.name}")
            
            # DELETE - Test varlığı oluştur ve sil
            print("\n   🗑️  DELETE: Test varlığı siliniyor...")
            test_asset = Asset(symbol="TEST123", name="Test Asset", type=AssetType.OTHER)
            session.add(test_asset)
            session.commit()
            
            session.delete(test_asset)
            session.commit()
            print("      ✅ Test varlığı silindi")
            
        print("\n   ✅ Asset CRUD testi BAŞARILI!")
        return True
        
    except Exception as e:
        print(f"\n   ❌ Asset CRUD testi BAŞARISIZ: {e}")
        return False


def test_transaction_crud():
    """Transaction tablosu CRUD işlemlerini test eder."""
    print("\n" + "="*60)
    print("🔍 TEST 3: Transaction CRUD İşlemleri")
    print("="*60)
    
    db = get_database()
    
    try:
        with db.get_session() as session:
            # AAPL varlığını bul
            aapl = session.query(Asset).filter_by(symbol="AAPL").first()
            if not aapl:
                print("   ❌ AAPL varlığı bulunamadı!")
                return False
            
            # CREATE - İşlem ekle
            print("\n   📝 CREATE: Yeni işlemler ekleniyor...")
            
            transactions_data = [
                {
                    "asset_id": aapl.id,
                    "type": TransactionType.BUY,
                    "amount": 10,
                    "price": 150.50,
                    "total_value": 10 * 150.50,
                    "fee": 1.99,
                    "date": datetime.now() - timedelta(days=30),
                    "notes": "İlk alım"
                },
                {
                    "asset_id": aapl.id,
                    "type": TransactionType.BUY,
                    "amount": 5,
                    "price": 145.00,
                    "total_value": 5 * 145.00,
                    "fee": 0.99,
                    "date": datetime.now() - timedelta(days=15),
                    "notes": "Ek alım"
                },
                {
                    "asset_id": aapl.id,
                    "type": TransactionType.SELL,
                    "amount": 3,
                    "price": 160.00,
                    "total_value": 3 * 160.00,
                    "fee": 0.99,
                    "date": datetime.now() - timedelta(days=5),
                    "notes": "Kısmi satış"
                },
            ]
            
            for data in transactions_data:
                tx = Transaction(**data)
                session.add(tx)
                print(f"      ✅ {data['type'].value} - {data['amount']} adet @ ${data['price']}")
            
            session.commit()
            
            # READ - İşlemleri oku
            print("\n   📖 READ: İşlemler okunuyor...")
            all_tx = session.query(Transaction).filter_by(asset_id=aapl.id).all()
            print(f"      AAPL için toplam işlem: {len(all_tx)}")
            
            total_bought = sum(tx.amount for tx in all_tx if tx.type == TransactionType.BUY)
            total_sold = sum(tx.amount for tx in all_tx if tx.type == TransactionType.SELL)
            print(f"      Alınan: {total_bought} adet")
            print(f"      Satılan: {total_sold} adet")
            print(f"      Eldeki: {total_bought - total_sold} adet")
            
        print("\n   ✅ Transaction CRUD testi BAŞARILI!")
        return True
        
    except Exception as e:
        print(f"\n   ❌ Transaction CRUD testi BAŞARISIZ: {e}")
        return False


def test_price_history():
    """PriceHistory tablosunu test eder."""
    print("\n" + "="*60)
    print("🔍 TEST 4: PriceHistory İşlemleri")
    print("="*60)
    
    db = get_database()
    
    try:
        with db.get_session() as session:
            # AAPL varlığını bul
            aapl = session.query(Asset).filter_by(symbol="AAPL").first()
            if not aapl:
                print("   ❌ AAPL varlığı bulunamadı!")
                return False
            
            # CREATE - Fiyat geçmişi ekle
            print("\n   📝 CREATE: Fiyat geçmişi ekleniyor...")
            
            base_price = 150.00
            for i in range(7):  # Son 7 gün
                date = datetime.now() - timedelta(days=6-i)
                date = date.replace(hour=0, minute=0, second=0, microsecond=0)
                
                # Önce var mı kontrol et
                existing = session.query(PriceHistory).filter_by(
                    asset_id=aapl.id, 
                    date=date
                ).first()
                
                if not existing:
                    daily_change = (i - 3) * 2  # -6 ile +6 arası değişim
                    price = PriceHistory(
                        asset_id=aapl.id,
                        date=date,
                        open=base_price + daily_change - 1,
                        high=base_price + daily_change + 3,
                        low=base_price + daily_change - 2,
                        close=base_price + daily_change,
                        volume=1000000 + i * 100000,
                        adj_close=base_price + daily_change,
                    )
                    session.add(price)
            
            session.commit()
            print("      ✅ 7 günlük fiyat verisi eklendi")
            
            # READ - Fiyat geçmişini oku
            print("\n   📖 READ: Fiyat geçmişi okunuyor...")
            prices = session.query(PriceHistory).filter_by(
                asset_id=aapl.id
            ).order_by(PriceHistory.date.desc()).limit(5).all()
            
            print(f"\n      {'Tarih':<12} {'Açılış':>10} {'Yüksek':>10} {'Düşük':>10} {'Kapanış':>10}")
            print("      " + "-"*54)
            
            for p in prices:
                print(f"      {p.date.strftime('%Y-%m-%d'):<12} ${p.open:>9.2f} ${p.high:>9.2f} ${p.low:>9.2f} ${p.close:>9.2f}")
            
        print("\n   ✅ PriceHistory testi BAŞARILI!")
        return True
        
    except Exception as e:
        print(f"\n   ❌ PriceHistory testi BAŞARISIZ: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_relationships():
    """Model ilişkilerini test eder."""
    print("\n" + "="*60)
    print("🔍 TEST 5: Model İlişkileri")
    print("="*60)
    
    db = get_database()
    
    try:
        with db.get_session() as session:
            # AAPL ve ilişkili verileri çek
            aapl = session.query(Asset).filter_by(symbol="AAPL").first()
            
            if aapl:
                print(f"\n   📊 {aapl.symbol} - {aapl.name}")
                print(f"      İşlem sayısı: {len(aapl.transactions)}")
                print(f"      Fiyat kaydı sayısı: {len(aapl.price_history)}")
                
                # Son işlem
                if aapl.transactions:
                    last_tx = sorted(aapl.transactions, key=lambda x: x.date, reverse=True)[0]
                    print(f"      Son işlem: {last_tx.type.value} - {last_tx.amount} adet @ ${last_tx.price}")
                
                # Son fiyat
                if aapl.price_history:
                    last_price = sorted(aapl.price_history, key=lambda x: x.date, reverse=True)[0]
                    print(f"      Son kapanış: ${last_price.close} ({last_price.date.strftime('%Y-%m-%d')})")
            
        print("\n   ✅ Model ilişkileri testi BAŞARILI!")
        return True
        
    except Exception as e:
        print(f"\n   ❌ Model ilişkileri testi BAŞARISIZ: {e}")
        return False


def main():
    """Tüm testleri çalıştırır."""
    print("\n" + "🗄️ "*20)
    print("       FAZ 1 - VERİTABANI TEST ARACI")
    print("🗄️ "*20)
    
    results = {
        "Veritabanı Bağlantısı": test_database_connection(),
        "Asset CRUD": test_asset_crud(),
        "Transaction CRUD": test_transaction_crud(),
        "PriceHistory": test_price_history(),
        "Model İlişkileri": test_relationships(),
    }
    
    print("\n" + "="*60)
    print("📊 FAZ 1 TEST SONUÇLARI")
    print("="*60)
    
    all_passed = True
    for test_name, status in results.items():
        icon = "✅" if status else "❌"
        print(f"   {icon} {test_name}: {'BAŞARILI' if status else 'BAŞARISIZ'}")
        if not status:
            all_passed = False
    
    print("="*60)
    
    if all_passed:
        print("\n🎉 FAZ 1 TAMAMLANDI! Veritabanı katmanı hazır.")
        print("   Sonraki adım: Faz 2 - Veri Sağlayıcı Servisi")
    else:
        print("\n⚠️  Bazı testler başarısız. Yukarıdaki hataları kontrol et.")
    
    return all_passed


if __name__ == "__main__":
    main()
