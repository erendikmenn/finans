"""
Veritabanı ORM Modelleri
========================
SQLAlchemy ile tanımlanmış varlık, işlem ve fiyat geçmişi tabloları.

Tablolar:
    - Asset: Portföydeki varlıklar (hisse, kripto, vb.)
    - Transaction: Alım/Satım işlemleri
    - PriceHistory: Varlıkların fiyat geçmişi (OHLCV)
"""

from datetime import datetime
from enum import Enum as PyEnum
from typing import Optional, List, TYPE_CHECKING

from sqlalchemy import (
    Column, Integer, String, Float, DateTime, 
    ForeignKey, Enum, Index, UniqueConstraint
)
from sqlalchemy.orm import declarative_base, relationship

# Base class for all models
Base = declarative_base()


class AssetType(PyEnum):
    """Varlık türleri."""
    STOCK = "STOCK"           # Hisse senedi
    CRYPTO = "CRYPTO"         # Kripto para
    ETF = "ETF"               # Borsa yatırım fonu
    BOND = "BOND"             # Tahvil
    COMMODITY = "COMMODITY"   # Emtia
    FOREX = "FOREX"           # Döviz
    OTHER = "OTHER"           # Diğer


class TransactionType(PyEnum):
    """İşlem türleri."""
    BUY = "BUY"     # Alım
    SELL = "SELL"   # Satım


class Asset(Base):
    """
    Varlık Tablosu
    ==============
    Portföyde takip edilen tüm finansal varlıkları temsil eder.
    
    Attributes:
        id (int): Benzersiz varlık kimliği
        symbol (str): Hisse/kripto sembolü (ör: AAPL, BTC-USD)
        name (str): Varlığın tam adı
        type (AssetType): Varlık türü (STOCK, CRYPTO, vb.)
        currency (str): Para birimi (USD, TRY, EUR)
        created_at (datetime): Kayıt oluşturulma tarihi
        updated_at (datetime): Son güncelleme tarihi
    """
    __tablename__ = "assets"
    __allow_unmapped__ = True
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    symbol = Column(String(20), nullable=False, unique=True, index=True)
    name = Column(String(100), nullable=False)
    type = Column(Enum(AssetType), nullable=False, default=AssetType.STOCK)
    currency = Column(String(10), nullable=False, default="USD")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # İlişkiler
    transactions = relationship(
        "Transaction", 
        back_populates="asset",
        cascade="all, delete-orphan"
    )
    price_history = relationship(
        "PriceHistory", 
        back_populates="asset",
        cascade="all, delete-orphan"
    )
    
    def __repr__(self) -> str:
        return f"<Asset(id={self.id}, symbol='{self.symbol}', type={self.type.value})>"
    
    def to_dict(self) -> dict:
        """Varlığı sözlük formatına dönüştürür."""
        return {
            "id": self.id,
            "symbol": self.symbol,
            "name": self.name,
            "type": self.type.value,
            "currency": self.currency,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class Transaction(Base):
    """
    İşlem Tablosu
    =============
    Alım ve satım işlemlerini kaydeder.
    
    Attributes:
        id (int): Benzersiz işlem kimliği
        asset_id (int): İlişkili varlık kimliği (Foreign Key)
        type (TransactionType): İşlem türü (BUY/SELL)
        amount (float): İşlem miktarı (adet)
        price (float): Birim fiyat
        total_value (float): Toplam değer (amount * price)
        fee (float): İşlem ücreti/komisyon
        date (datetime): İşlem tarihi
        notes (str): İsteğe bağlı notlar
    """
    __tablename__ = "transactions"
    __allow_unmapped__ = True
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    asset_id = Column(Integer, ForeignKey("assets.id", ondelete="CASCADE"), nullable=False)
    type = Column(Enum(TransactionType), nullable=False)
    amount = Column(Float, nullable=False)
    price = Column(Float, nullable=False)
    total_value = Column(Float, nullable=False)
    fee = Column(Float, default=0.0)
    date = Column(DateTime, nullable=False, default=datetime.utcnow)
    notes = Column(String(500), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # İlişkiler
    asset = relationship("Asset", back_populates="transactions")
    
    # İndeksler
    __table_args__ = (
        Index("idx_transaction_date", "date"),
        Index("idx_transaction_asset_date", "asset_id", "date"),
    )
    
    def __repr__(self) -> str:
        return f"<Transaction(id={self.id}, type={self.type.value}, amount={self.amount}, price={self.price})>"
    
    def to_dict(self) -> dict:
        """İşlemi sözlük formatına dönüştürür."""
        return {
            "id": self.id,
            "asset_id": self.asset_id,
            "asset_symbol": self.asset.symbol if self.asset else None,
            "type": self.type.value,
            "amount": self.amount,
            "price": self.price,
            "total_value": self.total_value,
            "fee": self.fee,
            "date": self.date.isoformat() if self.date else None,
            "notes": self.notes,
        }


class PriceHistory(Base):
    """
    Fiyat Geçmişi Tablosu (OHLCV)
    =============================
    Varlıkların günlük fiyat verilerini saklar.
    
    Attributes:
        id (int): Benzersiz kayıt kimliği
        asset_id (int): İlişkili varlık kimliği (Foreign Key)
        date (datetime): Fiyat tarihi
        open (float): Açılış fiyatı
        high (float): En yüksek fiyat
        low (float): En düşük fiyat
        close (float): Kapanış fiyatı
        volume (int): İşlem hacmi
        adj_close (float): Düzeltilmiş kapanış fiyatı
    """
    __tablename__ = "price_history"
    __allow_unmapped__ = True
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    asset_id = Column(Integer, ForeignKey("assets.id", ondelete="CASCADE"), nullable=False)
    date = Column(DateTime, nullable=False)
    open = Column(Float, nullable=True)
    high = Column(Float, nullable=True)
    low = Column(Float, nullable=True)
    close = Column(Float, nullable=False)
    volume = Column(Integer, nullable=True)
    adj_close = Column(Float, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # İlişkiler
    asset = relationship("Asset", back_populates="price_history")
    
    # İndeksler ve kısıtlamalar
    __table_args__ = (
        UniqueConstraint("asset_id", "date", name="uq_asset_date"),
        Index("idx_price_date", "date"),
        Index("idx_price_asset_date", "asset_id", "date"),
    )
    
    def __repr__(self) -> str:
        return f"<PriceHistory(asset_id={self.asset_id}, date={self.date}, close={self.close})>"
    
    def to_dict(self) -> dict:
        """Fiyat kaydını sözlük formatına dönüştürür."""
        return {
            "id": self.id,
            "asset_id": self.asset_id,
            "asset_symbol": self.asset.symbol if self.asset else None,
            "date": self.date.isoformat() if self.date else None,
            "open": self.open,
            "high": self.high,
            "low": self.low,
            "close": self.close,
            "volume": self.volume,
            "adj_close": self.adj_close,
        }
