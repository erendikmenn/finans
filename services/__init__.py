# Services Package
# İş mantığı ve veri katmanı servisleri

from services.database import (
    DatabaseManager,
    get_database,
    reset_database,
)

from services.data_provider import (
    DataProvider,
    DataSource,
    PriceData,
    HistoricalData,
    DataProviderError,
    get_data_provider,
    reset_data_provider,
)

from services.portfolio_service import (
    PortfolioService,
    Holding,
    PortfolioSummary,
    PnLRecord,
    get_portfolio_service,
    reset_portfolio_service,
)

from services.ai_analyst import (
    AIAnalyst,
    NewsProvider,
    NewsItem,
    get_ai_analyst,
    get_news_provider,
    reset_ai_services,
)

from services.market_research import (
    MarketResearchService,
    Institution,
    InstitutionType,
    ScrapedReport,
    FirecrawlError,
    SUPPORTED_INSTITUTIONS,
    get_market_research_service,
    reset_market_research_service,
)

__all__ = [
    # Database
    "DatabaseManager",
    "get_database",
    "reset_database",
    # Data Provider
    "DataProvider",
    "DataSource",
    "PriceData",
    "HistoricalData",
    "DataProviderError",
    "get_data_provider",
    "reset_data_provider",
    # Portfolio Service
    "PortfolioService",
    "Holding",
    "PortfolioSummary",
    "PnLRecord",
    "get_portfolio_service",
    "reset_portfolio_service",
    # AI Analyst
    "AIAnalyst",
    "NewsProvider",
    "NewsItem",
    "get_ai_analyst",
    "get_news_provider",
    "reset_ai_services",
    # Market Research
    "MarketResearchService",
    "Institution",
    "InstitutionType",
    "ScrapedReport",
    "FirecrawlError",
    "SUPPORTED_INSTITUTIONS",
    "get_market_research_service",
    "reset_market_research_service",
]
