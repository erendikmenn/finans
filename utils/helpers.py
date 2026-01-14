"""
Yardımcı Fonksiyonlar
=====================
Tarih formatlama, sayı yuvarlama ve diğer yardımcı işlemler.
"""

from datetime import datetime, timedelta
from typing import Optional, Union
import locale


def format_currency(
    value: Optional[float], 
    currency: str = "USD",
    show_sign: bool = False
) -> str:
    """
    Para birimini formatlar.
    
    Args:
        value: Sayısal değer
        currency: Para birimi kodu
        show_sign: Artı/eksi işareti gösterilsin mi?
    
    Returns:
        str: Formatlanmış para birimi
    
    Örnek:
        format_currency(1234.56) -> "$1,234.56"
        format_currency(-50.5, show_sign=True) -> "-$50.50"
    """
    if value is None:
        return "—"
    
    symbols = {
        "USD": "$",
        "TRY": "₺",
        "EUR": "€",
        "GBP": "£",
    }
    
    symbol = symbols.get(currency, currency + " ")
    
    if show_sign and value > 0:
        return f"+{symbol}{value:,.2f}"
    elif value < 0:
        return f"-{symbol}{abs(value):,.2f}"
    else:
        return f"{symbol}{value:,.2f}"


def format_percent(
    value: Optional[float],
    show_sign: bool = True,
    decimals: int = 2
) -> str:
    """
    Yüzdeyi formatlar.
    
    Args:
        value: Yüzde değeri
        show_sign: Artı/eksi işareti gösterilsin mi?
        decimals: Ondalık basamak sayısı
    
    Returns:
        str: Formatlanmış yüzde
    
    Örnek:
        format_percent(5.5) -> "+5.50%"
        format_percent(-3.2) -> "-3.20%"
    """
    if value is None:
        return "—"
    
    if show_sign and value > 0:
        return f"+{value:.{decimals}f}%"
    else:
        return f"{value:.{decimals}f}%"


def format_number(
    value: Optional[Union[int, float]],
    decimals: int = 2,
    compact: bool = False
) -> str:
    """
    Sayıyı formatlar.
    
    Args:
        value: Sayısal değer
        decimals: Ondalık basamak sayısı
        compact: Kısa format kullan (1.2M, 500K vb.)
    
    Returns:
        str: Formatlanmış sayı
    """
    if value is None:
        return "—"
    
    if compact:
        if abs(value) >= 1_000_000_000:
            return f"{value / 1_000_000_000:.1f}B"
        elif abs(value) >= 1_000_000:
            return f"{value / 1_000_000:.1f}M"
        elif abs(value) >= 1_000:
            return f"{value / 1_000:.1f}K"
    
    if isinstance(value, int):
        return f"{value:,}"
    else:
        return f"{value:,.{decimals}f}"


def format_date(
    date: Optional[datetime],
    format: str = "short"
) -> str:
    """
    Tarihi formatlar.
    
    Args:
        date: Datetime objesi
        format: "short" (14 Oca), "medium" (14 Ocak 2024), "long" (14 Ocak 2024, 15:30)
    
    Returns:
        str: Formatlanmış tarih
    """
    if date is None:
        return "—"
    
    months_tr = [
        "", "Oca", "Şub", "Mar", "Nis", "May", "Haz",
        "Tem", "Ağu", "Eyl", "Eki", "Kas", "Ara"
    ]
    
    months_tr_full = [
        "", "Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran",
        "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"
    ]
    
    if format == "short":
        return f"{date.day} {months_tr[date.month]}"
    elif format == "medium":
        return f"{date.day} {months_tr_full[date.month]} {date.year}"
    elif format == "long":
        return f"{date.day} {months_tr_full[date.month]} {date.year}, {date.strftime('%H:%M')}"
    else:
        return date.strftime("%Y-%m-%d")


def time_ago(date: Optional[datetime]) -> str:
    """
    Geçen süreyi insan okunabilir formatta döndürür.
    
    Args:
        date: Datetime objesi
    
    Returns:
        str: "5 dakika önce", "2 saat önce" vb.
    """
    if date is None:
        return "—"
    
    now = datetime.now()
    diff = now - date
    
    seconds = diff.total_seconds()
    
    if seconds < 60:
        return "Az önce"
    elif seconds < 3600:
        minutes = int(seconds / 60)
        return f"{minutes} dakika önce"
    elif seconds < 86400:
        hours = int(seconds / 3600)
        return f"{hours} saat önce"
    elif seconds < 604800:
        days = int(seconds / 86400)
        return f"{days} gün önce"
    else:
        return format_date(date, "medium")


def get_change_color(value: Optional[float]) -> str:
    """
    Değişim değerine göre renk döndürür.
    
    Args:
        value: Değişim değeri
    
    Returns:
        str: Hex renk kodu
    """
    if value is None:
        return "#6B7280"  # Gri
    elif value > 0:
        return "#10B981"  # Yeşil
    elif value < 0:
        return "#EF4444"  # Kırmızı
    else:
        return "#6B7280"  # Gri


def get_change_icon(value: Optional[float]) -> str:
    """
    Değişim değerine göre emoji döndürür.
    
    Args:
        value: Değişim değeri
    
    Returns:
        str: Emoji
    """
    if value is None:
        return "➖"
    elif value > 0:
        return "📈"
    elif value < 0:
        return "📉"
    else:
        return "➖"


def truncate_text(text: str, max_length: int = 50) -> str:
    """
    Metni belirli uzunlukta keser.
    
    Args:
        text: Metin
        max_length: Maksimum uzunluk
    
    Returns:
        str: Kesilmiş metin
    """
    if len(text) <= max_length:
        return text
    return text[:max_length - 3] + "..."
