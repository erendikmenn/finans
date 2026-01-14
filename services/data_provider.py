"""
Veri Sağlayıcı Servisi
======================
Finansal piyasa verilerini çeken hibrit API modülü.

Strateji (Fallback Mekanizması):
    1. Tiingo API (Birincil) - En güvenilir, ücretsiz tier limitleri var
    2. Alpha Vantage (İkincil) - Yedek kaynak
    3. yfinance (Son çare) - Resmi olmayan, bazen yavaş

Özellikler:
    - Otomatik fallback: Bir API başarısız olursa diğerine geçer
    - Rate limiting koruması
    - Kapsamlı hata yönetimi
    - Önbellek desteği (Streamlit cache ile)
"""

import os
from datetime import datetime, timedelta
from typing import Optional, Dict, List, Any, Tuple
from dataclasses import dataclass
from enum import Enum
import logging

import requests

# Logging yapılandırması
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class DataSource(Enum):
    """Veri kaynakları."""
    TIINGO = "tiingo"
    ALPHAVANTAGE = "alphavantage"
    YFINANCE = "yfinance"


@dataclass
class PriceData:
    """
    Fiyat verisi veri sınıfı.
    
    Attributes:
        symbol: Hisse/kripto sembolü
        price: Son fiyat
        open: Açılış fiyatı
        high: En yüksek fiyat
        low: En düşük fiyat
        close: Kapanış fiyatı
        volume: İşlem hacmi
        timestamp: Veri zamanı
        source: Veri kaynağı
        currency: Para birimi
    """
    symbol: str
    price: float
    open: Optional[float] = None
    high: Optional[float] = None
    low: Optional[float] = None
    close: Optional[float] = None
    volume: Optional[int] = None
    timestamp: Optional[datetime] = None
    source: DataSource = DataSource.TIINGO
    currency: str = "USD"
    prev_close: Optional[float] = None
    change: Optional[float] = None
    change_percent: Optional[float] = None
    
    def to_dict(self) -> dict:
        """Sözlük formatına dönüştürür."""
        return {
            "symbol": self.symbol,
            "price": self.price,
            "open": self.open,
            "high": self.high,
            "low": self.low,
            "close": self.close,
            "volume": self.volume,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
            "source": self.source.value,
            "currency": self.currency,
            "prev_close": self.prev_close,
            "change": self.change,
            "change_percent": self.change_percent,
        }


@dataclass
class HistoricalData:
    """
    Geçmiş fiyat verisi (OHLCV).
    
    Attributes:
        date: Tarih
        open: Açılış
        high: En yüksek
        low: En düşük
        close: Kapanış
        volume: Hacim
        adj_close: Düzeltilmiş kapanış
    """
    date: datetime
    open: float
    high: float
    low: float
    close: float
    volume: int
    adj_close: Optional[float] = None
    
    def to_dict(self) -> dict:
        """Sözlük formatına dönüştürür."""
        return {
            "date": self.date.isoformat() if self.date else None,
            "open": self.open,
            "high": self.high,
            "low": self.low,
            "close": self.close,
            "volume": self.volume,
            "adj_close": self.adj_close,
        }


class DataProviderError(Exception):
    """Veri sağlayıcı hatası."""
    pass


class DataProvider:
    """
    Hibrit Veri Sağlayıcı
    =====================
    Birden fazla API kaynağından finansal veri çeker.
    Fallback mekanizması ile yüksek erişilebilirlik sağlar.
    
    Örnek Kullanım:
        ```python
        provider = DataProvider(
            tiingo_key="xxx",
            alphavantage_key="yyy"
        )
        
        # Anlık fiyat
        price = provider.get_current_price("AAPL")
        print(f"AAPL: ${price.price}")
        
        # Geçmiş veriler
        history = provider.get_historical_data("AAPL", days=30)
        for day in history:
            print(f"{day.date}: ${day.close}")
        ```
    """
    
    # API endpoint'leri
    TIINGO_IEX_URL = "https://api.tiingo.com/iex/"
    TIINGO_DAILY_URL = "https://api.tiingo.com/tiingo/daily/{symbol}/prices"
    ALPHAVANTAGE_URL = "https://www.alphavantage.co/query"
    
    def __init__(
        self,
        tiingo_key: Optional[str] = None,
        alphavantage_key: Optional[str] = None,
        timeout: int = 15
    ) -> None:
        """
        DataProvider'ı başlatır.
        
        Args:
            tiingo_key: Tiingo API anahtarı
            alphavantage_key: Alpha Vantage API anahtarı
            timeout: HTTP istek timeout süresi (saniye)
        """
        self.tiingo_key = tiingo_key
        self.alphavantage_key = alphavantage_key
        self.timeout = timeout
        
        # Kullanılabilir kaynakları belirle
        self._available_sources: List[DataSource] = []
        if tiingo_key:
            self._available_sources.append(DataSource.TIINGO)
        if alphavantage_key:
            self._available_sources.append(DataSource.ALPHAVANTAGE)
        # yfinance her zaman mevcut (fallback)
        self._available_sources.append(DataSource.YFINANCE)
        
        logger.info(f"DataProvider başlatıldı. Kaynaklar: {[s.value for s in self._available_sources]}")
    
    def get_current_price(self, symbol: str) -> PriceData:
        """
        Anlık fiyat verisini çeker.
        
        Args:
            symbol: Hisse/kripto sembolü (ör: AAPL, BTC-USD)
        
        Returns:
            PriceData: Fiyat verisi
        
        Raises:
            DataProviderError: Tüm kaynaklar başarısız olursa
        """
        symbol = symbol.upper().strip()
        errors = []
        
        for source in self._available_sources:
            try:
                logger.info(f"[{source.value}] {symbol} için anlık fiyat çekiliyor...")
                
                if source == DataSource.TIINGO:
                    return self._get_price_tiingo(symbol)
                elif source == DataSource.ALPHAVANTAGE:
                    return self._get_price_alphavantage(symbol)
                elif source == DataSource.YFINANCE:
                    return self._get_price_yfinance(symbol)
                    
            except Exception as e:
                error_msg = f"[{source.value}] Hata: {str(e)}"
                logger.warning(error_msg)
                errors.append(error_msg)
                continue
        
        # Tüm kaynaklar başarısız
        raise DataProviderError(
            f"{symbol} için fiyat alınamadı. Hatalar:\n" + "\n".join(errors)
        )
    
    def get_historical_data(
        self, 
        symbol: str, 
        days: int = 30,
        end_date: Optional[datetime] = None
    ) -> List[HistoricalData]:
        """
        Geçmiş fiyat verilerini çeker (OHLCV).
        
        Args:
            symbol: Hisse/kripto sembolü
            days: Kaç günlük veri çekilecek
            end_date: Bitiş tarihi (varsayılan: bugün)
        
        Returns:
            List[HistoricalData]: Fiyat geçmişi listesi
        
        Raises:
            DataProviderError: Tüm kaynaklar başarısız olursa
        """
        symbol = symbol.upper().strip()
        end_date = end_date or datetime.now()
        start_date = end_date - timedelta(days=days)
        errors = []
        
        for source in self._available_sources:
            try:
                logger.info(f"[{source.value}] {symbol} için {days} günlük veri çekiliyor...")
                
                if source == DataSource.TIINGO:
                    return self._get_history_tiingo(symbol, start_date, end_date)
                elif source == DataSource.ALPHAVANTAGE:
                    return self._get_history_alphavantage(symbol, days)
                elif source == DataSource.YFINANCE:
                    return self._get_history_yfinance(symbol, start_date, end_date)
                    
            except Exception as e:
                error_msg = f"[{source.value}] Hata: {str(e)}"
                logger.warning(error_msg)
                errors.append(error_msg)
                continue
        
        raise DataProviderError(
            f"{symbol} için geçmiş veri alınamadı. Hatalar:\n" + "\n".join(errors)
        )
    
    # =========================================================================
    # TIINGO API METODLARI
    # =========================================================================
    
    def _get_price_tiingo(self, symbol: str) -> PriceData:
        """Tiingo API'dan anlık fiyat çeker."""
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Token {self.tiingo_key}"
        }
        
        url = f"{self.TIINGO_IEX_URL}?tickers={symbol}"
        response = requests.get(url, headers=headers, timeout=self.timeout)
        response.raise_for_status()
        
        data = response.json()
        if not data:
            raise DataProviderError(f"Tiingo: {symbol} için veri bulunamadı")
        
        item = data[0]
        price = item.get("tngoLast") or item.get("last") or item.get("close")
        
        if price is None:
            raise DataProviderError(f"Tiingo: {symbol} için fiyat verisi yok")
        
        # Değişim hesapla
        prev_close = item.get("prevClose")
        change = None
        change_percent = None
        if prev_close and price:
            change = price - prev_close
            change_percent = (change / prev_close) * 100
        
        return PriceData(
            symbol=symbol,
            price=float(price),
            open=item.get("open"),
            high=item.get("high"),
            low=item.get("low"),
            close=price,
            volume=item.get("volume"),
            timestamp=datetime.fromisoformat(item["timestamp"].replace("Z", "+00:00")) if item.get("timestamp") else datetime.now(),
            source=DataSource.TIINGO,
            prev_close=prev_close,
            change=change,
            change_percent=change_percent,
        )
    
    def _get_history_tiingo(
        self, 
        symbol: str, 
        start_date: datetime, 
        end_date: datetime
    ) -> List[HistoricalData]:
        """Tiingo API'dan geçmiş verileri çeker."""
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Token {self.tiingo_key}"
        }
        
        url = self.TIINGO_DAILY_URL.format(symbol=symbol)
        params = {
            "startDate": start_date.strftime("%Y-%m-%d"),
            "endDate": end_date.strftime("%Y-%m-%d"),
        }
        
        response = requests.get(url, headers=headers, params=params, timeout=self.timeout)
        response.raise_for_status()
        
        data = response.json()
        if not data:
            raise DataProviderError(f"Tiingo: {symbol} için geçmiş veri bulunamadı")
        
        history = []
        for item in data:
            history.append(HistoricalData(
                date=datetime.fromisoformat(item["date"].replace("Z", "+00:00")),
                open=item.get("open", 0),
                high=item.get("high", 0),
                low=item.get("low", 0),
                close=item.get("close", 0),
                volume=item.get("volume", 0),
                adj_close=item.get("adjClose"),
            ))
        
        return sorted(history, key=lambda x: x.date)
    
    # =========================================================================
    # ALPHA VANTAGE API METODLARI
    # =========================================================================
    
    def _get_price_alphavantage(self, symbol: str) -> PriceData:
        """Alpha Vantage API'dan anlık fiyat çeker."""
        params = {
            "function": "GLOBAL_QUOTE",
            "symbol": symbol,
            "apikey": self.alphavantage_key,
        }
        
        response = requests.get(self.ALPHAVANTAGE_URL, params=params, timeout=self.timeout)
        response.raise_for_status()
        
        data = response.json()
        
        # Rate limit kontrolü
        if "Note" in data:
            raise DataProviderError(f"AlphaVantage rate limit: {data['Note'][:100]}")
        
        if "Global Quote" not in data or not data["Global Quote"]:
            raise DataProviderError(f"AlphaVantage: {symbol} için veri bulunamadı")
        
        quote = data["Global Quote"]
        price = float(quote.get("05. price", 0))
        prev_close = float(quote.get("08. previous close", 0))
        
        return PriceData(
            symbol=symbol,
            price=price,
            open=float(quote.get("02. open", 0)),
            high=float(quote.get("03. high", 0)),
            low=float(quote.get("04. low", 0)),
            close=price,
            volume=int(quote.get("06. volume", 0)),
            timestamp=datetime.now(),
            source=DataSource.ALPHAVANTAGE,
            prev_close=prev_close,
            change=float(quote.get("09. change", 0)),
            change_percent=float(quote.get("10. change percent", "0%").replace("%", "")),
        )
    
    def _get_history_alphavantage(self, symbol: str, days: int) -> List[HistoricalData]:
        """Alpha Vantage API'dan geçmiş verileri çeker."""
        # Compact: son 100 gün, full: 20+ yıl
        output_size = "compact" if days <= 100 else "full"
        
        params = {
            "function": "TIME_SERIES_DAILY_ADJUSTED",
            "symbol": symbol,
            "outputsize": output_size,
            "apikey": self.alphavantage_key,
        }
        
        response = requests.get(self.ALPHAVANTAGE_URL, params=params, timeout=self.timeout)
        response.raise_for_status()
        
        data = response.json()
        
        if "Note" in data:
            raise DataProviderError(f"AlphaVantage rate limit: {data['Note'][:100]}")
        
        time_series_key = "Time Series (Daily)"
        if time_series_key not in data:
            raise DataProviderError(f"AlphaVantage: {symbol} için geçmiş veri bulunamadı")
        
        history = []
        cutoff_date = datetime.now() - timedelta(days=days)
        
        for date_str, values in data[time_series_key].items():
            date = datetime.strptime(date_str, "%Y-%m-%d")
            if date < cutoff_date:
                continue
            
            history.append(HistoricalData(
                date=date,
                open=float(values.get("1. open", 0)),
                high=float(values.get("2. high", 0)),
                low=float(values.get("3. low", 0)),
                close=float(values.get("4. close", 0)),
                volume=int(values.get("6. volume", 0)),
                adj_close=float(values.get("5. adjusted close", 0)),
            ))
        
        return sorted(history, key=lambda x: x.date)
    
    # =========================================================================
    # YFINANCE API METODLARI (FALLBACK)
    # =========================================================================
    
    def _get_price_yfinance(self, symbol: str) -> PriceData:
        """yfinance kütüphanesi ile anlık fiyat çeker."""
        try:
            import yfinance as yf
        except ImportError:
            raise DataProviderError("yfinance kütüphanesi yüklü değil: pip install yfinance")
        
        ticker = yf.Ticker(symbol)
        info = ticker.info
        
        if not info or "regularMarketPrice" not in info:
            # Fast info dene
            fast_info = ticker.fast_info
            if hasattr(fast_info, "last_price") and fast_info.last_price:
                price = fast_info.last_price
            else:
                raise DataProviderError(f"yfinance: {symbol} için veri bulunamadı")
        else:
            price = info.get("regularMarketPrice") or info.get("currentPrice")
        
        prev_close = info.get("previousClose") or info.get("regularMarketPreviousClose")
        change = None
        change_percent = None
        if prev_close and price:
            change = price - prev_close
            change_percent = (change / prev_close) * 100
        
        return PriceData(
            symbol=symbol,
            price=float(price),
            open=info.get("regularMarketOpen"),
            high=info.get("regularMarketDayHigh"),
            low=info.get("regularMarketDayLow"),
            close=price,
            volume=info.get("regularMarketVolume"),
            timestamp=datetime.now(),
            source=DataSource.YFINANCE,
            currency=info.get("currency", "USD"),
            prev_close=prev_close,
            change=change,
            change_percent=change_percent,
        )
    
    def _get_history_yfinance(
        self, 
        symbol: str, 
        start_date: datetime, 
        end_date: datetime
    ) -> List[HistoricalData]:
        """yfinance kütüphanesi ile geçmiş verileri çeker."""
        try:
            import yfinance as yf
        except ImportError:
            raise DataProviderError("yfinance kütüphanesi yüklü değil: pip install yfinance")
        
        ticker = yf.Ticker(symbol)
        df = ticker.history(start=start_date, end=end_date)
        
        if df.empty:
            raise DataProviderError(f"yfinance: {symbol} için geçmiş veri bulunamadı")
        
        history = []
        for date, row in df.iterrows():
            history.append(HistoricalData(
                date=date.to_pydatetime(),
                open=float(row.get("Open", 0)),
                high=float(row.get("High", 0)),
                low=float(row.get("Low", 0)),
                close=float(row.get("Close", 0)),
                volume=int(row.get("Volume", 0)),
            ))
        
        return sorted(history, key=lambda x: x.date)
    
    # =========================================================================
    # YARDIMCI METODLAR
    # =========================================================================
    
    def get_multiple_prices(self, symbols: List[str]) -> Dict[str, PriceData]:
        """
        Birden fazla sembol için anlık fiyat çeker.
        
        Args:
            symbols: Sembol listesi
        
        Returns:
            Dict[str, PriceData]: Sembol -> Fiyat verisi eşlemesi
        """
        results = {}
        for symbol in symbols:
            try:
                results[symbol] = self.get_current_price(symbol)
            except DataProviderError as e:
                logger.error(f"{symbol} için fiyat alınamadı: {e}")
                results[symbol] = None
        return results
    
    def check_api_status(self) -> Dict[str, bool]:
        """
        Tüm API'ların durumunu kontrol eder.
        
        Returns:
            Dict[str, bool]: API -> Çalışıyor mu eşlemesi
        """
        status = {}
        test_symbol = "AAPL"
        
        # Tiingo
        if self.tiingo_key:
            try:
                self._get_price_tiingo(test_symbol)
                status["tiingo"] = True
            except Exception:
                status["tiingo"] = False
        
        # Alpha Vantage
        if self.alphavantage_key:
            try:
                self._get_price_alphavantage(test_symbol)
                status["alphavantage"] = True
            except Exception:
                status["alphavantage"] = False
        
        # yfinance
        try:
            self._get_price_yfinance(test_symbol)
            status["yfinance"] = True
        except Exception:
            status["yfinance"] = False
        
        return status


# =============================================================================
# FABRİKA FONKSİYONU
# =============================================================================

_provider_instance: Optional[DataProvider] = None


def get_data_provider(
    tiingo_key: Optional[str] = None,
    alphavantage_key: Optional[str] = None,
) -> DataProvider:
    """
    Global DataProvider instance'ını döndürür (Singleton).
    
    Args:
        tiingo_key: Tiingo API anahtarı
        alphavantage_key: Alpha Vantage API anahtarı
    
    Returns:
        DataProvider: Veri sağlayıcı instance'ı
    """
    global _provider_instance
    
    if _provider_instance is None:
        _provider_instance = DataProvider(
            tiingo_key=tiingo_key,
            alphavantage_key=alphavantage_key,
        )
    
    return _provider_instance


def reset_data_provider() -> None:
    """Global DataProvider instance'ını sıfırlar."""
    global _provider_instance
    _provider_instance = None
