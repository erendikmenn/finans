"""
AI Analist Servisi
==================
DeepSeek LLM ile finansal analiz ve haber yorumlama.

Özellikler:
    - OpenRouter üzerinden DeepSeek entegrasyonu
    - Chain of Thought (CoT) prompt mühendisliği
    - Haber çekme ve analiz
    - Streaming yanıt desteği
"""

import os
import logging
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Generator, Any
from dataclasses import dataclass
import xml.etree.ElementTree as ET

import requests

# Logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class NewsItem:
    """
    Haber öğesi.
    
    Attributes:
        title: Haber başlığı
        link: Haber linki
        published: Yayın tarihi
        source: Kaynak
        summary: Özet (varsa)
    """
    title: str
    link: str
    published: Optional[datetime] = None
    source: str = ""
    summary: str = ""
    
    def to_dict(self) -> dict:
        return {
            "title": self.title,
            "link": self.link,
            "published": self.published.isoformat() if self.published else None,
            "source": self.source,
            "summary": self.summary,
        }


class NewsProvider:
    """
    Haber Sağlayıcı
    ===============
    Finansal haberler için RSS ve API entegrasyonu.
    """
    
    # Google Finance RSS (alternatif kaynaklar)
    RSS_SOURCES = {
        "yahoo": "https://feeds.finance.yahoo.com/rss/2.0/headline?s={symbol}&region=US&lang=en-US",
        "google": "https://news.google.com/rss/search?q={symbol}+stock&hl=en-US&gl=US&ceid=US:en",
    }
    
    def __init__(self, timeout: int = 10) -> None:
        self.timeout = timeout
    
    def get_news(self, symbol: str, limit: int = 5) -> List[NewsItem]:
        """
        Belirli bir sembol için haberleri çeker.
        
        Args:
            symbol: Hisse sembolü
            limit: Maksimum haber sayısı
        
        Returns:
            List[NewsItem]: Haber listesi
        """
        news_items = []
        
        # Google News RSS dene
        try:
            google_news = self._fetch_google_news(symbol, limit)
            news_items.extend(google_news)
        except Exception as e:
            logger.warning(f"Google News hatası: {e}")
        
        # Yahoo Finance RSS dene
        if len(news_items) < limit:
            try:
                yahoo_news = self._fetch_yahoo_news(symbol, limit - len(news_items))
                news_items.extend(yahoo_news)
            except Exception as e:
                logger.warning(f"Yahoo Finance hatası: {e}")
        
        return news_items[:limit]
    
    def _fetch_google_news(self, symbol: str, limit: int) -> List[NewsItem]:
        """Google News RSS'den haber çeker."""
        url = self.RSS_SOURCES["google"].format(symbol=symbol)
        
        response = requests.get(url, timeout=self.timeout)
        response.raise_for_status()
        
        return self._parse_rss(response.text, "Google News", limit)
    
    def _fetch_yahoo_news(self, symbol: str, limit: int) -> List[NewsItem]:
        """Yahoo Finance RSS'den haber çeker."""
        url = self.RSS_SOURCES["yahoo"].format(symbol=symbol)
        
        response = requests.get(url, timeout=self.timeout)
        response.raise_for_status()
        
        return self._parse_rss(response.text, "Yahoo Finance", limit)
    
    def _parse_rss(self, xml_content: str, source: str, limit: int) -> List[NewsItem]:
        """RSS XML'ini parse eder."""
        items = []
        
        try:
            root = ET.fromstring(xml_content)
            
            # RSS 2.0 formatı
            for item in root.findall(".//item")[:limit]:
                title = item.find("title")
                link = item.find("link")
                pub_date = item.find("pubDate")
                description = item.find("description")
                
                if title is not None and link is not None:
                    published = None
                    if pub_date is not None and pub_date.text:
                        try:
                            # RSS tarih formatını parse et
                            from email.utils import parsedate_to_datetime
                            published = parsedate_to_datetime(pub_date.text)
                        except:
                            pass
                    
                    items.append(NewsItem(
                        title=title.text or "",
                        link=link.text or "",
                        published=published,
                        source=source,
                        summary=description.text[:200] if description is not None and description.text else "",
                    ))
        
        except ET.ParseError as e:
            logger.error(f"RSS parse hatası: {e}")
        
        return items


class AIAnalyst:
    """
    AI Analist
    ==========
    DeepSeek LLM ile finansal analiz yapar.
    
    Örnek Kullanım:
        ```python
        analyst = AIAnalyst(api_key="sk-or-v1-xxx")
        
        # Analiz yap
        analysis = analyst.analyze_stock("AAPL", price=150.0, news=news_list)
        print(analysis)
        
        # Streaming ile
        for chunk in analyst.analyze_stock_stream("AAPL", ...):
            print(chunk, end="")
        ```
    """
    
    # OpenRouter endpoint
    API_URL = "https://openrouter.ai/api/v1/chat/completions"
    
    # Chain of Thought prompt şablonu
    ANALYSIS_PROMPT = """Sen deneyimli bir finansal analist ve yatırım danışmanısın. Verilen hisse senedi hakkında kapsamlı bir analiz yap.

## Analiz Edilecek Hisse: {symbol}
## Güncel Fiyat: ${price:.2f}
## Önceki Kapanış: ${prev_close:.2f}
## Günlük Değişim: {change_percent:+.2f}%

## Son Haberler:
{news_section}

---

## Analiz Talimatları:

Lütfen aşağıdaki yapıda, Türkçe ve detaylı bir analiz hazırla:

### 1. 📊 Piyasa Durumu
- Güncel fiyat hareketini değerlendir
- Kısa vadeli trend analizi yap

### 2. 📰 Haber Analizi
- Son haberlerin hisse üzerindeki olası etkilerini değerlendir
- Pozitif ve negatif faktörleri belirt

### 3. 💡 Yatırım Görüşü
- Kısa vadeli (1-4 hafta) beklentin
- Risk faktörleri

### 4. ⚠️ Uyarılar
- Bu analiz yatırım tavsiyesi değildir
- Kendi araştırmanızı yapın

---

Yanıtını Markdown formatında, açık ve anlaşılır bir dille yaz. Emoji kullanabilirsin ama abartma.
"""

    NEWS_TEMPLATE = """
**{index}. {title}**
- Kaynak: {source}
- Tarih: {date}
"""

    def __init__(
        self,
        api_key: str,
        model: str = "deepseek/deepseek-chat",
        base_url: str = "https://openrouter.ai/api/v1",
    ) -> None:
        """
        AIAnalyst'ı başlatır.
        
        Args:
            api_key: OpenRouter API anahtarı
            model: Kullanılacak model
            base_url: API base URL
        """
        self.api_key = api_key
        self.model = model
        self.base_url = base_url
        
        if not api_key:
            logger.warning("API anahtarı belirtilmedi!")
    
    def analyze_stock(
        self,
        symbol: str,
        price: float,
        prev_close: float = 0,
        change_percent: float = 0,
        news: Optional[List[NewsItem]] = None,
    ) -> str:
        """
        Hisse analizi yapar (non-streaming).
        
        Args:
            symbol: Hisse sembolü
            price: Güncel fiyat
            prev_close: Önceki kapanış
            change_percent: Değişim yüzdesi
            news: Haber listesi
        
        Returns:
            str: Analiz metni
        """
        prompt = self._build_prompt(symbol, price, prev_close, change_percent, news)
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "http://localhost:8501",
            "X-Title": "Financial Dashboard",
        }
        
        payload = {
            "model": self.model,
            "messages": [
                {"role": "user", "content": prompt}
            ],
            "max_tokens": 2000,
            "temperature": 0.7,
        }
        
        try:
            response = requests.post(
                f"{self.base_url}/chat/completions",
                headers=headers,
                json=payload,
                timeout=60,
            )
            response.raise_for_status()
            
            data = response.json()
            return data["choices"][0]["message"]["content"]
            
        except Exception as e:
            logger.error(f"AI analiz hatası: {e}")
            return f"Analiz yapılırken bir hata oluştu: {e}"
    
    def analyze_stock_stream(
        self,
        symbol: str,
        price: float,
        prev_close: float = 0,
        change_percent: float = 0,
        news: Optional[List[NewsItem]] = None,
    ) -> Generator[str, None, None]:
        """
        Hisse analizi yapar (streaming).
        
        Args:
            symbol: Hisse sembolü
            price: Güncel fiyat
            prev_close: Önceki kapanış
            change_percent: Değişim yüzdesi
            news: Haber listesi
        
        Yields:
            str: Analiz parçaları
        """
        prompt = self._build_prompt(symbol, price, prev_close, change_percent, news)
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "http://localhost:8501",
            "X-Title": "Financial Dashboard",
        }
        
        payload = {
            "model": self.model,
            "messages": [
                {"role": "user", "content": prompt}
            ],
            "max_tokens": 2000,
            "temperature": 0.7,
            "stream": True,
        }
        
        try:
            response = requests.post(
                f"{self.base_url}/chat/completions",
                headers=headers,
                json=payload,
                timeout=60,
                stream=True,
            )
            response.raise_for_status()
            
            for line in response.iter_lines():
                if line:
                    line = line.decode("utf-8")
                    if line.startswith("data: "):
                        data_str = line[6:]
                        if data_str == "[DONE]":
                            break
                        
                        try:
                            import json
                            data = json.loads(data_str)
                            delta = data.get("choices", [{}])[0].get("delta", {})
                            content = delta.get("content", "")
                            if content:
                                yield content
                        except:
                            pass
                            
        except Exception as e:
            logger.error(f"AI streaming hatası: {e}")
            yield f"\n\n⚠️ Analiz sırasında hata oluştu: {e}"
    
    def _build_prompt(
        self,
        symbol: str,
        price: float,
        prev_close: float,
        change_percent: float,
        news: Optional[List[NewsItem]],
    ) -> str:
        """Prompt oluşturur."""
        # Haber bölümünü hazırla
        news_section = ""
        if news:
            for i, item in enumerate(news, 1):
                date_str = item.published.strftime("%d %b %Y") if item.published else "Tarih yok"
                news_section += self.NEWS_TEMPLATE.format(
                    index=i,
                    title=item.title,
                    source=item.source,
                    date=date_str,
                )
        else:
            news_section = "Haber bulunamadı."
        
        return self.ANALYSIS_PROMPT.format(
            symbol=symbol,
            price=price,
            prev_close=prev_close or price,
            change_percent=change_percent,
            news_section=news_section,
        )
    
    # Kurumsal Rapor vs Haber Karşılaştırma Promptu
    MARKET_CONFLICT_PROMPT = """Sen kıdemli bir finansal analist ve piyasa stratejistsin. Görevin kurumsal yatırım raporları ile güncel piyasa haberlerini karşılaştırarak çelişkileri ve fırsatları tespit etmektir.

## 📊 KURUMSAL RAPOR
**Kaynak:** {institution_name}
**Rapor İçeriği:**
{institutional_report}

---

## 📰 GÜNCEL PİYASA HABERLERİ
{current_news}

---

## 🎯 ANALİZ TALİMATLARI

Lütfen "Chain of Thought" (Zincirleme Düşünce) yöntemiyle aşağıdaki yapıda Türkçe detaylı bir analiz hazırla:

### 1. 📋 Kurumsal Görüş Özeti
- {institution_name}'ın temel beklentileri neler?
- Hangi sektörler/hisseler için olumlu/olumsuz görüş var?
- Önerilen stratejiler neler?

### 2. 📰 Güncel Piyasa Durumu
- Haberlerde öne çıkan temalar
- Piyasadaki ana eğilimler
- Dikkat çeken gelişmeler

### 3. ⚔️ ÇELİŞKİ ANALİZİ (En Önemli Bölüm)
- Kurumun beklentileri ile sahadaki gerçeklik arasındaki farklar
- "Kurum X diyor ama piyasada Y oluyor" şeklinde net tespitler
- Bu çelişkilerin olası nedenleri

### 4. 💡 YATIRIMCI İÇİN ÇIKARIMLAR
- Bu bilgiler ışığında ne yapmalı?
- Dikkat edilmesi gereken riskler
- Potansiyel fırsatlar

### 5. 🎲 RİSK DEĞERLENDİRMESİ
- Kurumsal görüşün gerçekleşme olasılığı
- Alternatif senaryolar
- Zamanlamayla ilgili uyarılar

### 6. ⚠️ YASAL UYARI
- Bu analiz yatırım tavsiyesi değildir
- Kendi araştırmanızı yapın

---

**Format:** Markdown, açık ve profesyonel dil. Gerektiğinde emoji kullan ama abartma.
**Ton:** Objektif, analitik, yatırımcıya değer katan.
"""

    def analyze_market_conflict(
        self,
        institutional_report: str,
        current_news: str,
        institution_name: str = "Kurum",
    ) -> str:
        """
        Kurumsal rapor ile güncel haberleri karşılaştırarak çelişki analizi yapar.
        
        Bu fonksiyon "Chain of Thought" prompt stratejisi kullanarak:
        1. Kurumsal beklentileri özetler
        2. Güncel piyasa durumunu değerlendirir
        3. Çelişkileri tespit eder
        4. Yatırımcıya aksiyon önerileri sunar
        
        Args:
            institutional_report: Firecrawl'dan gelen kurumsal rapor metni
            current_news: RSS/API'den gelen güncel haber metni
            institution_name: Kurum adı (örn: "BlackRock", "JPMorgan")
        
        Returns:
            str: Markdown formatında detaylı karşılaştırma analizi
        
        Örnek:
            ```python
            analyst = AIAnalyst(api_key="sk-xxx")
            
            analysis = analyst.analyze_market_conflict(
                institutional_report="BlackRock 2024'te teknoloji sektörüne temkinli yaklaşıyor...",
                current_news="NVIDIA rekor kırdı, teknoloji rallisi sürüyor...",
                institution_name="BlackRock"
            )
            print(analysis)
            ```
        """
        prompt = self.MARKET_CONFLICT_PROMPT.format(
            institution_name=institution_name,
            institutional_report=institutional_report[:8000],  # Token limiti için kırp
            current_news=current_news[:4000],
        )
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "http://localhost:8501",
            "X-Title": "Financial Dashboard - Market Conflict Analysis",
        }
        
        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "system",
                    "content": "Sen deneyimli bir finansal analist ve piyasa stratejistsin. Kurumsal raporları güncel haberlerle karşılaştırarak yatırımcılara değerli içgörüler sunuyorsun."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "max_tokens": 3000,
            "temperature": 0.7,
        }
        
        try:
            logger.info(f"Market Conflict analizi başlatılıyor: {institution_name}")
            
            response = requests.post(
                f"{self.base_url}/chat/completions",
                headers=headers,
                json=payload,
                timeout=90,
            )
            response.raise_for_status()
            
            data = response.json()
            result = data["choices"][0]["message"]["content"]
            
            logger.info(f"Market Conflict analizi tamamlandı: {len(result)} karakter")
            return result
            
        except Exception as e:
            error_msg = f"Kurumsal analiz sırasında hata: {e}"
            logger.error(error_msg)
            return f"⚠️ {error_msg}"
    
    def analyze_market_conflict_stream(
        self,
        institutional_report: str,
        current_news: str,
        institution_name: str = "Kurum",
    ) -> Generator[str, None, None]:
        """
        Kurumsal rapor vs haber analizi yapar (streaming versiyonu).
        
        Args:
            institutional_report: Kurumsal rapor metni
            current_news: Güncel haber metni
            institution_name: Kurum adı
        
        Yields:
            str: Analiz parçaları (streaming)
        """
        prompt = self.MARKET_CONFLICT_PROMPT.format(
            institution_name=institution_name,
            institutional_report=institutional_report[:8000],
            current_news=current_news[:4000],
        )
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "http://localhost:8501",
            "X-Title": "Financial Dashboard - Market Conflict Analysis",
        }
        
        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "system",
                    "content": "Sen deneyimli bir finansal analist ve piyasa stratejistsin."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "max_tokens": 3000,
            "temperature": 0.7,
            "stream": True,
        }
        
        try:
            response = requests.post(
                f"{self.base_url}/chat/completions",
                headers=headers,
                json=payload,
                timeout=90,
                stream=True,
            )
            response.raise_for_status()
            
            for line in response.iter_lines():
                if line:
                    line = line.decode("utf-8")
                    if line.startswith("data: "):
                        data_str = line[6:]
                        if data_str == "[DONE]":
                            break
                        
                        try:
                            import json
                            data = json.loads(data_str)
                            delta = data.get("choices", [{}])[0].get("delta", {})
                            content = delta.get("content", "")
                            if content:
                                yield content
                        except:
                            pass
                            
        except Exception as e:
            logger.error(f"Streaming analiz hatası: {e}")
            yield f"\n\n⚠️ Analiz sırasında hata oluştu: {e}"
    
    # Haber Sentiment Analizi Promptu
    SENTIMENT_PROMPT = """Asagidaki haber basliklarinin {symbol} hissesi uzerindeki potansiyel etkisini analiz et.

HABERLER:
{news_list}

Her haber icin sadece asagidaki formatta JSON dizisi don (baska bir sey yazma):
[
  {{"index": 1, "sentiment": "positive", "reason": "kisa aciklama"}},
  {{"index": 2, "sentiment": "negative", "reason": "kisa aciklama"}},
  {{"index": 3, "sentiment": "neutral", "reason": "kisa aciklama"}}
]

sentiment degerleri: "positive", "negative", "neutral"
reason: maksimum 10 kelime
"""

    def analyze_news_sentiment(
        self,
        symbol: str,
        news_items: List[NewsItem],
    ) -> List[Dict[str, str]]:
        """
        Haber basliklarinin sentiment analizini yapar.
        
        Args:
            symbol: Hisse sembolu
            news_items: Haber listesi
        
        Returns:
            List[Dict]: Her haber icin sentiment ve aciklama
        """
        if not news_items:
            return []
        
        # Haber listesi olustur
        news_list = ""
        for i, item in enumerate(news_items, 1):
            news_list += f"{i}. {item.title}\n"
        
        prompt = self.SENTIMENT_PROMPT.format(
            symbol=symbol,
            news_list=news_list,
        )
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        
        payload = {
            "model": self.model,
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": 1000,
            "temperature": 0.3,
        }
        
        try:
            response = requests.post(
                f"{self.base_url}/chat/completions",
                headers=headers,
                json=payload,
                timeout=30,
            )
            response.raise_for_status()
            
            data = response.json()
            content = data["choices"][0]["message"]["content"]
            
            # JSON parse et
            import json
            # JSON'u bul
            start = content.find("[")
            end = content.rfind("]") + 1
            if start != -1 and end > start:
                json_str = content[start:end]
                return json.loads(json_str)
            
            return []
            
        except Exception as e:
            logger.error(f"Sentiment analiz hatasi: {e}")
            return []
    
    # Tek Haber Detay Analizi Promptu
    SINGLE_NEWS_PROMPT = """Sen finansal haber analistisin. Asagidaki haberi {symbol} hissesi acisindan analiz et.

HABER BASLIGI: {title}
HABER OZETI: {summary}
KAYNAK: {source}
TARIH: {date}

Turkce ve kisa bir analiz yaz (maksimum 150 kelime):
1. Bu haberin {symbol} hissesi uzerindeki olasi etkisi nedir?
2. Neden bu etkiyi bekliyorsun?
3. Yatirimci ne yapmali?

Markdown formatinda yaz, emoji kullanma.
"""

    def analyze_single_news(
        self,
        symbol: str,
        news_item: NewsItem,
    ) -> str:
        """
        Tek bir haberin detayli analizini yapar.
        
        Args:
            symbol: Hisse sembolu
            news_item: Haber
        
        Returns:
            str: AI yorumu
        """
        date_str = news_item.published.strftime("%d %b %Y %H:%M") if news_item.published else "Tarih yok"
        
        prompt = self.SINGLE_NEWS_PROMPT.format(
            symbol=symbol,
            title=news_item.title,
            summary=news_item.summary or "Ozet yok",
            source=news_item.source,
            date=date_str,
        )
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        
        payload = {
            "model": self.model,
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": 500,
            "temperature": 0.5,
        }
        
        try:
            response = requests.post(
                f"{self.base_url}/chat/completions",
                headers=headers,
                json=payload,
                timeout=30,
            )
            response.raise_for_status()
            
            data = response.json()
            return data["choices"][0]["message"]["content"]
            
        except Exception as e:
            logger.error(f"Haber analiz hatasi: {e}")
            return f"Analiz yapilamadi: {e}"
    
    def test_connection(self) -> bool:
        """API bağlantısını test eder."""
        if not self.api_key:
            return False
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        
        payload = {
            "model": self.model,
            "messages": [{"role": "user", "content": "Merhaba, sadece 'OK' yaz."}],
            "max_tokens": 10,
        }
        
        try:
            response = requests.post(
                f"{self.base_url}/chat/completions",
                headers=headers,
                json=payload,
                timeout=30,
            )
            response.raise_for_status()
            return True
        except:
            return False


# =============================================================================
# FABRİKA FONKSİYONLARI
# =============================================================================

_news_provider: Optional[NewsProvider] = None
_ai_analyst: Optional[AIAnalyst] = None


def get_news_provider() -> NewsProvider:
    """Global NewsProvider instance'ı döndürür."""
    global _news_provider
    if _news_provider is None:
        _news_provider = NewsProvider()
    return _news_provider


def get_ai_analyst(
    api_key: Optional[str] = None,
    model: str = "deepseek/deepseek-chat",
) -> AIAnalyst:
    """Global AIAnalyst instance'ı döndürür."""
    global _ai_analyst
    if _ai_analyst is None and api_key:
        _ai_analyst = AIAnalyst(api_key=api_key, model=model)
    return _ai_analyst


def reset_ai_services() -> None:
    """Tüm AI servislerini sıfırlar."""
    global _news_provider, _ai_analyst
    _news_provider = None
    _ai_analyst = None
