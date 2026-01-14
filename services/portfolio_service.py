"""
Portföy Servisi
===============
Portföy hesaplamaları ve analizleri için iş mantığı katmanı.

Özellikler:
    - Eldeki varlık hesaplama (holdings)
    - Toplam portföy değeri (net worth)
    - Kar/Zarar analizi (PnL - Profit and Loss)
    - Ortalama maliyet hesabı (average cost basis)
    - Varlık dağılımı (allocation)

Not:
    Tüm hesaplamalar bu serviste yapılır, arayüzde değil.
    Bu, test edilebilirlik ve bakım kolaylığı sağlar.
"""

from datetime import datetime
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field
from decimal import Decimal, ROUND_HALF_UP
import logging

from sqlalchemy.orm import Session

from models.models import Asset, Transaction, TransactionType, AssetType
from services.database import get_database
from services.data_provider import DataProvider, PriceData, get_data_provider

# Logging yapılandırması
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class Holding:
    """
    Tek bir varlık için pozisyon bilgisi.
    
    Attributes:
        asset_id: Varlık ID
        symbol: Sembol
        name: Varlık adı
        quantity: Eldeki miktar
        avg_cost: Ortalama maliyet (birim başına)
        total_cost: Toplam maliyet (quantity * avg_cost)
        current_price: Güncel fiyat
        market_value: Piyasa değeri (quantity * current_price)
        unrealized_pnl: Gerçekleşmemiş kar/zarar
        unrealized_pnl_percent: Gerçekleşmemiş kar/zarar yüzdesi
        currency: Para birimi
        asset_type: Varlık türü
    """
    asset_id: int
    symbol: str
    name: str
    quantity: float
    avg_cost: float
    total_cost: float
    current_price: Optional[float] = None
    market_value: Optional[float] = None
    unrealized_pnl: Optional[float] = None
    unrealized_pnl_percent: Optional[float] = None
    currency: str = "USD"
    asset_type: str = "STOCK"
    
    def to_dict(self) -> dict:
        """Sözlük formatına dönüştürür."""
        return {
            "asset_id": self.asset_id,
            "symbol": self.symbol,
            "name": self.name,
            "quantity": self.quantity,
            "avg_cost": self.avg_cost,
            "total_cost": self.total_cost,
            "current_price": self.current_price,
            "market_value": self.market_value,
            "unrealized_pnl": self.unrealized_pnl,
            "unrealized_pnl_percent": self.unrealized_pnl_percent,
            "currency": self.currency,
            "asset_type": self.asset_type,
        }


@dataclass
class PortfolioSummary:
    """
    Portföy özeti.
    
    Attributes:
        total_cost: Toplam maliyet
        total_market_value: Toplam piyasa değeri
        total_unrealized_pnl: Toplam gerçekleşmemiş kar/zarar
        total_unrealized_pnl_percent: Toplam kar/zarar yüzdesi
        total_realized_pnl: Toplam gerçekleşmiş kar/zarar
        holdings_count: Pozisyon sayısı
        allocation: Varlık dağılımı (sembol -> yüzde)
        currency: Ana para birimi
    """
    total_cost: float = 0.0
    total_market_value: float = 0.0
    total_unrealized_pnl: float = 0.0
    total_unrealized_pnl_percent: float = 0.0
    total_realized_pnl: float = 0.0
    holdings_count: int = 0
    allocation: Dict[str, float] = field(default_factory=dict)
    currency: str = "USD"
    
    def to_dict(self) -> dict:
        """Sözlük formatına dönüştürür."""
        return {
            "total_cost": self.total_cost,
            "total_market_value": self.total_market_value,
            "total_unrealized_pnl": self.total_unrealized_pnl,
            "total_unrealized_pnl_percent": self.total_unrealized_pnl_percent,
            "total_realized_pnl": self.total_realized_pnl,
            "holdings_count": self.holdings_count,
            "allocation": self.allocation,
            "currency": self.currency,
        }


@dataclass
class PnLRecord:
    """
    Kar/Zarar kaydı (gerçekleşmiş).
    
    Attributes:
        symbol: Sembol
        transaction_id: İşlem ID
        sell_date: Satış tarihi
        quantity: Satılan miktar
        sell_price: Satış fiyatı
        avg_cost: Ortalama maliyet
        realized_pnl: Gerçekleşmiş kar/zarar
        realized_pnl_percent: Kar/zarar yüzdesi
    """
    symbol: str
    transaction_id: int
    sell_date: datetime
    quantity: float
    sell_price: float
    avg_cost: float
    realized_pnl: float
    realized_pnl_percent: float
    
    def to_dict(self) -> dict:
        """Sözlük formatına dönüştürür."""
        return {
            "symbol": self.symbol,
            "transaction_id": self.transaction_id,
            "sell_date": self.sell_date.isoformat() if self.sell_date else None,
            "quantity": self.quantity,
            "sell_price": self.sell_price,
            "avg_cost": self.avg_cost,
            "realized_pnl": self.realized_pnl,
            "realized_pnl_percent": self.realized_pnl_percent,
        }


class PortfolioService:
    """
    Portföy Hesaplama Servisi
    =========================
    Tüm portföy hesaplamalarını yönetir.
    
    Örnek Kullanım:
        ```python
        service = PortfolioService(
            tiingo_key="xxx",
            alphavantage_key="yyy"
        )
        
        # Eldeki varlıklar
        holdings = service.calculate_holdings()
        for h in holdings:
            print(f"{h.symbol}: {h.quantity} adet @ ${h.current_price}")
        
        # Toplam değer
        net_worth = service.calculate_net_worth()
        print(f"Toplam: ${net_worth}")
        
        # Kar/Zarar
        pnl = service.calculate_pnl()
        print(f"Toplam K/Z: ${pnl.total_unrealized_pnl}")
        ```
    """
    
    def __init__(
        self,
        tiingo_key: Optional[str] = None,
        alphavantage_key: Optional[str] = None,
        session: Optional[Session] = None,
    ) -> None:
        """
        PortfolioService'i başlatır.
        
        Args:
            tiingo_key: Tiingo API anahtarı
            alphavantage_key: Alpha Vantage API anahtarı
            session: SQLAlchemy session (opsiyonel)
        """
        self.data_provider = DataProvider(
            tiingo_key=tiingo_key,
            alphavantage_key=alphavantage_key,
        )
        self._session = session
        self._db = get_database()
    
    def _get_session(self) -> Session:
        """Session döndürür veya yeni oluşturur."""
        if self._session:
            return self._session
        return self._db.create_session()
    
    def calculate_holdings(self, include_prices: bool = True) -> List[Holding]:
        """
        Eldeki tüm varlıkları ve miktarlarını hesaplar.
        
        Algoritma:
            1. Tüm varlıkları çek
            2. Her varlık için işlemleri topla
            3. Alımları ekle, satımları çıkar
            4. Ortalama maliyet hesapla (FIFO yerine ağırlıklı ortalama)
            5. Güncel fiyatları çek (opsiyonel)
        
        Args:
            include_prices: Güncel fiyatları çeksin mi?
        
        Returns:
            List[Holding]: Pozisyon listesi
        """
        holdings = []
        session = self._get_session()
        
        try:
            # Tüm varlıkları çek
            assets = session.query(Asset).all()
            symbols_to_fetch = []
            
            for asset in assets:
                # Bu varlık için işlemleri hesapla
                transactions = session.query(Transaction).filter_by(
                    asset_id=asset.id
                ).order_by(Transaction.date).all()
                
                if not transactions:
                    continue
                
                # Miktar ve maliyet hesapla
                total_quantity = 0.0
                total_cost = 0.0
                
                for tx in transactions:
                    if tx.type == TransactionType.BUY:
                        # Alım: miktarı ve maliyeti ekle
                        total_quantity += tx.amount
                        total_cost += tx.total_value + (tx.fee or 0)
                    elif tx.type == TransactionType.SELL:
                        # Satım: sadece miktarı azalt
                        # Maliyet hesabı için oransal azaltma
                        if total_quantity > 0:
                            sell_ratio = tx.amount / total_quantity
                            cost_reduction = total_cost * sell_ratio
                            total_cost -= cost_reduction
                        total_quantity -= tx.amount
                
                # Negatif miktar kontrolü
                if total_quantity <= 0:
                    continue
                
                # Ortalama maliyet
                avg_cost = total_cost / total_quantity if total_quantity > 0 else 0
                
                holding = Holding(
                    asset_id=asset.id,
                    symbol=asset.symbol,
                    name=asset.name,
                    quantity=round(total_quantity, 6),
                    avg_cost=round(avg_cost, 4),
                    total_cost=round(total_cost, 2),
                    currency=asset.currency,
                    asset_type=asset.type.value,
                )
                
                holdings.append(holding)
                symbols_to_fetch.append(asset.symbol)
            
            # Güncel fiyatları çek
            if include_prices and symbols_to_fetch:
                prices = self.data_provider.get_multiple_prices(symbols_to_fetch)
                
                for holding in holdings:
                    price_data = prices.get(holding.symbol)
                    if price_data:
                        holding.current_price = price_data.price
                        holding.market_value = round(holding.quantity * price_data.price, 2)
                        holding.unrealized_pnl = round(
                            holding.market_value - holding.total_cost, 2
                        )
                        if holding.total_cost > 0:
                            holding.unrealized_pnl_percent = round(
                                (holding.unrealized_pnl / holding.total_cost) * 100, 2
                            )
            
            return holdings
            
        finally:
            if not self._session:
                session.close()
    
    def calculate_net_worth(self) -> float:
        """
        Toplam portföy değerini hesaplar.
        
        Returns:
            float: Toplam piyasa değeri (USD)
        """
        holdings = self.calculate_holdings(include_prices=True)
        
        total_value = sum(
            h.market_value for h in holdings 
            if h.market_value is not None
        )
        
        return round(total_value, 2)
    
    def calculate_pnl(self) -> PortfolioSummary:
        """
        Portföy kar/zarar analizini hesaplar.
        
        İçerir:
            - Gerçekleşmemiş K/Z (unrealized): Hâlâ eldeki pozisyonlar
            - Gerçekleşmiş K/Z (realized): Satılmış pozisyonlar
            - Varlık dağılımı (allocation)
        
        Returns:
            PortfolioSummary: Portföy özeti
        """
        holdings = self.calculate_holdings(include_prices=True)
        
        summary = PortfolioSummary()
        summary.holdings_count = len(holdings)
        
        # Gerçekleşmemiş K/Z hesapla
        for h in holdings:
            summary.total_cost += h.total_cost
            if h.market_value:
                summary.total_market_value += h.market_value
            if h.unrealized_pnl:
                summary.total_unrealized_pnl += h.unrealized_pnl
        
        # Yüzde hesapla
        if summary.total_cost > 0:
            summary.total_unrealized_pnl_percent = round(
                (summary.total_unrealized_pnl / summary.total_cost) * 100, 2
            )
        
        # Varlık dağılımı
        if summary.total_market_value > 0:
            for h in holdings:
                if h.market_value:
                    allocation_pct = round(
                        (h.market_value / summary.total_market_value) * 100, 2
                    )
                    summary.allocation[h.symbol] = allocation_pct
        
        # Gerçekleşmiş K/Z hesapla (satış işlemlerinden)
        summary.total_realized_pnl = self._calculate_realized_pnl()
        
        # Değerleri yuvarla
        summary.total_cost = round(summary.total_cost, 2)
        summary.total_market_value = round(summary.total_market_value, 2)
        summary.total_unrealized_pnl = round(summary.total_unrealized_pnl, 2)
        summary.total_realized_pnl = round(summary.total_realized_pnl, 2)
        
        return summary
    
    def _calculate_realized_pnl(self) -> float:
        """
        Gerçekleşmiş kar/zararı hesaplar.
        
        Satış işlemlerindeki kar/zararı toplar.
        
        Returns:
            float: Toplam gerçekleşmiş K/Z
        """
        session = self._get_session()
        total_realized = 0.0
        
        try:
            assets = session.query(Asset).all()
            
            for asset in assets:
                transactions = session.query(Transaction).filter_by(
                    asset_id=asset.id
                ).order_by(Transaction.date).all()
                
                # Ağırlıklı ortalama maliyet takibi
                running_quantity = 0.0
                running_cost = 0.0
                
                for tx in transactions:
                    if tx.type == TransactionType.BUY:
                        running_quantity += tx.amount
                        running_cost += tx.total_value + (tx.fee or 0)
                    
                    elif tx.type == TransactionType.SELL:
                        if running_quantity > 0:
                            # Satış anındaki ortalama maliyet
                            avg_cost_at_sale = running_cost / running_quantity
                            
                            # Gerçekleşen kar/zarar
                            sale_proceeds = tx.total_value - (tx.fee or 0)
                            cost_of_sold = avg_cost_at_sale * tx.amount
                            realized = sale_proceeds - cost_of_sold
                            total_realized += realized
                            
                            # Running değerleri güncelle
                            cost_ratio = tx.amount / running_quantity
                            running_cost -= running_cost * cost_ratio
                            running_quantity -= tx.amount
            
            return total_realized
            
        finally:
            if not self._session:
                session.close()
    
    def get_realized_pnl_details(self) -> List[PnLRecord]:
        """
        Gerçekleşmiş kar/zarar detaylarını döndürür.
        
        Her satış işlemi için ayrı kayıt.
        
        Returns:
            List[PnLRecord]: K/Z kayıtları
        """
        session = self._get_session()
        records = []
        
        try:
            assets = session.query(Asset).all()
            
            for asset in assets:
                transactions = session.query(Transaction).filter_by(
                    asset_id=asset.id
                ).order_by(Transaction.date).all()
                
                running_quantity = 0.0
                running_cost = 0.0
                
                for tx in transactions:
                    if tx.type == TransactionType.BUY:
                        running_quantity += tx.amount
                        running_cost += tx.total_value + (tx.fee or 0)
                    
                    elif tx.type == TransactionType.SELL:
                        if running_quantity > 0:
                            avg_cost_at_sale = running_cost / running_quantity
                            sale_proceeds = tx.total_value - (tx.fee or 0)
                            cost_of_sold = avg_cost_at_sale * tx.amount
                            realized = sale_proceeds - cost_of_sold
                            realized_pct = (realized / cost_of_sold) * 100 if cost_of_sold > 0 else 0
                            
                            records.append(PnLRecord(
                                symbol=asset.symbol,
                                transaction_id=tx.id,
                                sell_date=tx.date,
                                quantity=tx.amount,
                                sell_price=tx.price,
                                avg_cost=round(avg_cost_at_sale, 4),
                                realized_pnl=round(realized, 2),
                                realized_pnl_percent=round(realized_pct, 2),
                            ))
                            
                            cost_ratio = tx.amount / running_quantity
                            running_cost -= running_cost * cost_ratio
                            running_quantity -= tx.amount
            
            return sorted(records, key=lambda x: x.sell_date, reverse=True)
            
        finally:
            if not self._session:
                session.close()
    
    def get_holding_by_symbol(self, symbol: str) -> Optional[Holding]:
        """
        Belirli bir sembol için pozisyon bilgisi döndürür.
        
        Args:
            symbol: Varlık sembolü
        
        Returns:
            Holding veya None
        """
        holdings = self.calculate_holdings(include_prices=True)
        
        for h in holdings:
            if h.symbol.upper() == symbol.upper():
                return h
        
        return None
    
    def get_allocation_by_type(self) -> Dict[str, float]:
        """
        Varlık türüne göre dağılım hesaplar.
        
        Returns:
            Dict[str, float]: Tür -> Yüzde eşlemesi
        """
        holdings = self.calculate_holdings(include_prices=True)
        
        type_totals: Dict[str, float] = {}
        total_value = 0.0
        
        for h in holdings:
            if h.market_value:
                total_value += h.market_value
                asset_type = h.asset_type
                type_totals[asset_type] = type_totals.get(asset_type, 0) + h.market_value
        
        # Yüzdeye çevir
        allocation = {}
        if total_value > 0:
            for asset_type, value in type_totals.items():
                allocation[asset_type] = round((value / total_value) * 100, 2)
        
        return allocation


# =============================================================================
# FABRİKA FONKSİYONU
# =============================================================================

_portfolio_service: Optional[PortfolioService] = None


def get_portfolio_service(
    tiingo_key: Optional[str] = None,
    alphavantage_key: Optional[str] = None,
) -> PortfolioService:
    """
    Global PortfolioService instance'ını döndürür (Singleton).
    
    Args:
        tiingo_key: Tiingo API anahtarı
        alphavantage_key: Alpha Vantage API anahtarı
    
    Returns:
        PortfolioService: Portföy servisi instance'ı
    """
    global _portfolio_service
    
    if _portfolio_service is None:
        _portfolio_service = PortfolioService(
            tiingo_key=tiingo_key,
            alphavantage_key=alphavantage_key,
        )
    
    return _portfolio_service


def reset_portfolio_service() -> None:
    """Global PortfolioService instance'ını sıfırlar."""
    global _portfolio_service
    _portfolio_service = None
