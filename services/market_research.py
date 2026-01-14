"""
Piyasa Araştırma Modülü (Market Research)
=========================================
Firecrawl ile kurumsal rapor çekme ve analiz altyapısı.

Özellikler:
    - Firecrawl API ile web scraping (Markdown formatında)
    - Kurumsal yatırım raporlarının çekilmesi
    - JPMorgan, BlackRock, İş Yatırım vb. kaynaklardan veri toplama
    - Hata yönetimi ve rate limiting koruması

Kullanım:
    ```python
    from services.market_research import MarketResearchService
    
    service = MarketResearchService(api_key="fc-xxx")
    content = service.fetch_report("https://example.com/report")
    print(content)
    ```
"""

import logging
from typing import Optional, Dict, List, Any
from dataclasses import dataclass
from datetime import datetime
from enum import Enum

import requests

# Logging yapılandırması
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class InstitutionType(Enum):
    """Kurum türleri."""
    INVESTMENT_BANK = "investment_bank"      # Yatırım Bankası
    ASSET_MANAGER = "asset_manager"          # Varlık Yöneticisi
    BROKERAGE = "brokerage"                  # Aracı Kurum
    RESEARCH_FIRM = "research_firm"          # Araştırma Firması


@dataclass
class Institution:
    """
    Kurumsal kaynak tanımı.
    
    Attributes:
        name: Kurum adı
        code: Kısa kod
        type: Kurum türü
        insights_url: Analiz/içgörü sayfası URL'i
        reports_url: Rapor sayfası URL'i (opsiyonel)
        description: Açıklama
    """
    name: str
    code: str
    type: InstitutionType
    insights_url: str
    reports_url: Optional[str] = None
    description: str = ""
    
    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "code": self.code,
            "type": self.type.value,
            "insights_url": self.insights_url,
            "reports_url": self.reports_url,
            "description": self.description,
        }


# Desteklenen kurumsal kaynaklar
SUPPORTED_INSTITUTIONS: Dict[str, Institution] = {
    "blackrock": Institution(
        name="BlackRock",
        code="blackrock",
        type=InstitutionType.ASSET_MANAGER,
        insights_url="https://www.blackrock.com/corporate/insights",
        reports_url="https://www.blackrock.com/corporate/insights/blackrock-investment-institute",
        description="Dünyanın en büyük varlık yöneticisi",
    ),
    "jpmorgan": Institution(
        name="JPMorgan Chase",
        code="jpmorgan",
        type=InstitutionType.INVESTMENT_BANK,
        insights_url="https://www.jpmorgan.com/insights",
        reports_url="https://www.jpmorgan.com/insights/research",
        description="Küresel yatırım bankası",
    ),
    "goldman": Institution(
        name="Goldman Sachs",
        code="goldman",
        type=InstitutionType.INVESTMENT_BANK,
        insights_url="https://www.goldmansachs.com/insights/",
        description="Yatırım bankacılığı ve varlık yönetimi",
    ),
    "morgan_stanley": Institution(
        name="Morgan Stanley",
        code="morgan_stanley",
        type=InstitutionType.INVESTMENT_BANK,
        insights_url="https://www.morganstanley.com/ideas",
        description="Küresel finansal hizmetler",
    ),
    "fidelity": Institution(
        name="Fidelity Investments",
        code="fidelity",
        type=InstitutionType.ASSET_MANAGER,
        insights_url="https://www.fidelity.com/learning-center/trading-investing/markets-sectors",
        description="Yatırım yönetimi şirketi",
    ),
    "is_yatirim": Institution(
        name="İş Yatırım",
        code="is_yatirim",
        type=InstitutionType.BROKERAGE,
        insights_url="https://www.isyatirim.com.tr/tr-tr/analiz/hisse/Sayfalar/default.aspx",
        reports_url="https://www.isyatirim.com.tr/tr-tr/analiz/strateji/Sayfalar/default.aspx",
        description="Türkiye'nin önde gelen aracı kurumu",
    ),
    "yapi_kredi": Institution(
        name="Yapı Kredi Yatırım",
        code="yapi_kredi",
        type=InstitutionType.BROKERAGE,
        insights_url="https://www.yapikredi.com.tr/yatirimci-kosesi/arastirma-raporlari",
        description="Yapı Kredi Bankası yatırım kolu",
    ),
    "garanti": Institution(
        name="Garanti BBVA Yatırım",
        code="garanti",
        type=InstitutionType.BROKERAGE,
        insights_url="https://www.garantibbvayatirim.com.tr/Raporlar",
        description="Garanti BBVA yatırım hizmetleri",
    ),
}


@dataclass
class ScrapedReport:
    """
    Çekilen rapor verisi.
    
    Attributes:
        institution: Kurum bilgisi
        url: Kaynak URL
        content: Markdown içerik
        title: Sayfa başlığı
        scraped_at: Çekilme zamanı
        success: Başarılı mı?
        error: Hata mesajı (varsa)
    """
    institution: Institution
    url: str
    content: str
    title: Optional[str] = None
    scraped_at: datetime = None
    success: bool = True
    error: Optional[str] = None
    
    def __post_init__(self):
        if self.scraped_at is None:
            self.scraped_at = datetime.now()
    
    def to_dict(self) -> dict:
        return {
            "institution": self.institution.to_dict(),
            "url": self.url,
            "content": self.content[:500] + "..." if len(self.content) > 500 else self.content,
            "title": self.title,
            "scraped_at": self.scraped_at.isoformat(),
            "success": self.success,
            "error": self.error,
        }


class FirecrawlError(Exception):
    """Firecrawl API hatası."""
    pass


class MarketResearchService:
    """
    Piyasa Araştırma Servisi
    ========================
    Firecrawl API ile kurumsal raporları çeker ve işler.
    
    Örnek Kullanım:
        ```python
        service = MarketResearchService(api_key="fc-xxx")
        
        # Tek URL çek
        report = service.fetch_report_from_url("https://example.com")
        
        # Kurum bazlı çek
        report = service.fetch_institution_report("blackrock")
        
        # Tüm kurumları listele
        institutions = service.get_available_institutions()
        ```
    """
    
    # Firecrawl API endpoint
    FIRECRAWL_API_URL = "https://api.firecrawl.dev/v1/scrape"
    
    def __init__(self, api_key: str) -> None:
        """
        MarketResearchService'i başlatır.
        
        Args:
            api_key: Firecrawl API anahtarı
        """
        self.api_key = api_key
        
        if not api_key:
            logger.warning("Firecrawl API anahtarı belirtilmedi!")
    
    def fetch_report_from_url(
        self,
        url: str,
        institution: Optional[Institution] = None,
        timeout: int = 30,
    ) -> ScrapedReport:
        """
        Verilen URL'den içeriği Markdown formatında çeker.
        
        Args:
            url: Çekilecek web sayfası URL'i
            institution: Kurum bilgisi (opsiyonel)
            timeout: HTTP timeout süresi
        
        Returns:
            ScrapedReport: Çekilen rapor verisi
        
        Raises:
            FirecrawlError: API hatası durumunda
        """
        if not self.api_key:
            return ScrapedReport(
                institution=institution or Institution("Unknown", "unknown", InstitutionType.RESEARCH_FIRM, url),
                url=url,
                content="",
                success=False,
                error="Firecrawl API anahtarı bulunamadı",
            )
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        
        payload = {
            "url": url,
            "formats": ["markdown"],
            "onlyMainContent": True,
        }
        
        try:
            logger.info(f"Firecrawl: {url} çekiliyor...")
            
            response = requests.post(
                self.FIRECRAWL_API_URL,
                headers=headers,
                json=payload,
                timeout=timeout,
            )
            
            # HTTP hata kontrolü
            if response.status_code == 401:
                raise FirecrawlError("Geçersiz API anahtarı")
            elif response.status_code == 402:
                raise FirecrawlError("Firecrawl kredisi tükendi")
            elif response.status_code == 429:
                raise FirecrawlError("Rate limit aşıldı, lütfen bekleyin")
            elif response.status_code != 200:
                raise FirecrawlError(f"HTTP {response.status_code}: {response.text[:200]}")
            
            data = response.json()
            
            # Başarı kontrolü
            if not data.get("success", False):
                error_msg = data.get("error", "Bilinmeyen hata")
                raise FirecrawlError(error_msg)
            
            # İçerik çıkarma
            result_data = data.get("data", {})
            markdown_content = result_data.get("markdown", "")
            title = result_data.get("metadata", {}).get("title", "")
            
            if not markdown_content:
                raise FirecrawlError("Sayfa içeriği boş döndü")
            
            logger.info(f"Firecrawl: {len(markdown_content)} karakter içerik çekildi")
            
            return ScrapedReport(
                institution=institution or Institution("Custom", "custom", InstitutionType.RESEARCH_FIRM, url),
                url=url,
                content=markdown_content,
                title=title,
                success=True,
            )
            
        except requests.exceptions.Timeout:
            error_msg = f"Zaman aşımı: {url}"
            logger.error(error_msg)
            return ScrapedReport(
                institution=institution or Institution("Unknown", "unknown", InstitutionType.RESEARCH_FIRM, url),
                url=url,
                content="",
                success=False,
                error=error_msg,
            )
            
        except requests.exceptions.RequestException as e:
            error_msg = f"Ağ hatası: {str(e)}"
            logger.error(error_msg)
            return ScrapedReport(
                institution=institution or Institution("Unknown", "unknown", InstitutionType.RESEARCH_FIRM, url),
                url=url,
                content="",
                success=False,
                error=error_msg,
            )
            
        except FirecrawlError as e:
            error_msg = f"Firecrawl hatası: {str(e)}"
            logger.error(error_msg)
            return ScrapedReport(
                institution=institution or Institution("Unknown", "unknown", InstitutionType.RESEARCH_FIRM, url),
                url=url,
                content="",
                success=False,
                error=error_msg,
            )
            
        except Exception as e:
            error_msg = f"Beklenmeyen hata: {str(e)}"
            logger.error(error_msg)
            return ScrapedReport(
                institution=institution or Institution("Unknown", "unknown", InstitutionType.RESEARCH_FIRM, url),
                url=url,
                content="",
                success=False,
                error=error_msg,
            )
    
    def fetch_institution_report(self, institution_code: str) -> ScrapedReport:
        """
        Belirli bir kurumun raporunu çeker.
        
        Args:
            institution_code: Kurum kodu (örn: "blackrock", "jpmorgan")
        
        Returns:
            ScrapedReport: Çekilen rapor
        """
        institution = SUPPORTED_INSTITUTIONS.get(institution_code.lower())
        
        if not institution:
            return ScrapedReport(
                institution=Institution("Unknown", institution_code, InstitutionType.RESEARCH_FIRM, ""),
                url="",
                content="",
                success=False,
                error=f"Desteklenmeyen kurum: {institution_code}",
            )
        
        return self.fetch_report_from_url(institution.insights_url, institution)
    
    def get_available_institutions(self) -> List[Institution]:
        """
        Desteklenen kurumların listesini döndürür.
        
        Returns:
            List[Institution]: Kurum listesi
        """
        return list(SUPPORTED_INSTITUTIONS.values())
    
    def get_institution_by_code(self, code: str) -> Optional[Institution]:
        """
        Kod ile kurum bilgisi döndürür.
        
        Args:
            code: Kurum kodu
        
        Returns:
            Institution veya None
        """
        return SUPPORTED_INSTITUTIONS.get(code.lower())
    
    def test_connection(self) -> bool:
        """
        Firecrawl API bağlantısını test eder.
        
        Returns:
            bool: Bağlantı başarılı mı?
        """
        try:
            # Basit bir test sayfası
            test_url = "https://example.com"
            report = self.fetch_report_from_url(test_url)
            return report.success
        except:
            return False


# =============================================================================
# FABRİKA FONKSİYONU
# =============================================================================

_market_research_service: Optional[MarketResearchService] = None


def get_market_research_service(api_key: Optional[str] = None) -> MarketResearchService:
    """
    Global MarketResearchService instance'ı döndürür.
    
    Args:
        api_key: Firecrawl API anahtarı
    
    Returns:
        MarketResearchService: Piyasa araştırma servisi
    """
    global _market_research_service
    
    if _market_research_service is None and api_key:
        _market_research_service = MarketResearchService(api_key=api_key)
    
    return _market_research_service


def reset_market_research_service() -> None:
    """Global instance'ı sıfırlar."""
    global _market_research_service
    _market_research_service = None
