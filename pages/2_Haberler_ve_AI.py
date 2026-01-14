"""
Haberler ve AI Analiz Sayfasi
=============================
Hisse haberleri ve DeepSeek AI ile analiz.
"""

import streamlit as st
import re
from datetime import datetime
from typing import List, Dict, Optional

st.set_page_config(
    page_title="Haberler ve AI",
    page_icon="$",
    layout="wide",
)

# ============================================================================
# SESSION STATE - Sembol saklamak icin
# ============================================================================

if "news_symbol" not in st.session_state:
    st.session_state.news_symbol = "AAPL"

if "show_sentiments" not in st.session_state:
    st.session_state.show_sentiments = False


def clean_html(text: str) -> str:
    """HTML tag'lerini temizle."""
    if not text:
        return ""
    # HTML tag'lerini kaldir
    clean = re.sub(r'<[^>]+>', '', text)
    # HTML entity'lerini temizle
    clean = re.sub(r'&[a-zA-Z]+;', ' ', clean)
    return clean.strip()

# CSS
st.markdown("""
<style>
    .main .block-container { padding-top: 2rem; max-width: 1100px; }
    
    .news-card {
        background-color: #FFFFFF;
        border: 1px solid #E5E7EB;
        border-radius: 12px;
        padding: 1rem;
        margin-bottom: 0.75rem;
        transition: box-shadow 0.2s;
    }
    
    .news-card:hover {
        box-shadow: 0 4px 12px rgba(0,0,0,0.1);
    }
    
    .news-title {
        font-weight: 600;
        color: #1E1E1E;
        margin-bottom: 0.25rem;
        cursor: pointer;
    }
    
    .news-title:hover {
        color: #4A90A4;
        text-decoration: underline;
    }
    
    .news-meta {
        font-size: 0.8rem;
        color: #6B7280;
    }
    
    .sentiment-positive {
        background-color: #D1FAE5;
        color: #065F46;
        padding: 2px 8px;
        border-radius: 4px;
        font-size: 0.75rem;
        font-weight: 500;
    }
    
    .sentiment-negative {
        background-color: #FEE2E2;
        color: #991B1B;
        padding: 2px 8px;
        border-radius: 4px;
        font-size: 0.75rem;
        font-weight: 500;
    }
    
    .sentiment-neutral {
        background-color: #F3F4F6;
        color: #4B5563;
        padding: 2px 8px;
        border-radius: 4px;
        font-size: 0.75rem;
        font-weight: 500;
    }
    
    .ai-response {
        background-color: #F0F9FF;
        border-left: 4px solid #4A90A4;
        padding: 1.5rem;
        border-radius: 0 12px 12px 0;
        margin-top: 1rem;
    }
</style>
""", unsafe_allow_html=True)

# ============================================================================
# SIDEBAR
# ============================================================================

with st.sidebar:
    st.markdown("### Finansal Dashboard")
    st.divider()
    
    from components.add_asset_dialog import show_add_asset_dialog
    
    if st.button("[+] Varlik Ekle", use_container_width=True, type="primary"):
        show_add_asset_dialog()
    
    st.divider()
    st.caption(f"Son guncelleme: {datetime.now().strftime('%H:%M')}")

# ============================================================================
# ANA ICERIK
# ============================================================================

st.title("Haberler ve AI Analiz")
st.caption("Hisse haberleri ve yapay zeka destekli analiz")

st.divider()

def format_date(dt: Optional[datetime], fmt: str = "full") -> str:
    """Tarih formatla."""
    if dt is None:
        return "Tarih yok"
    if fmt == "full":
        return dt.strftime("%d %b %Y %H:%M")
    return dt.strftime("%d %b %Y")

def get_sentiment_badge(sentiment: str, reason: str = "") -> str:
    """Sentiment badge HTML'i olustur."""
    if sentiment == "positive":
        return f'<span class="sentiment-positive" title="{reason}">Pozitif</span>'
    elif sentiment == "negative":
        return f'<span class="sentiment-negative" title="{reason}">Negatif</span>'
    else:
        return f'<span class="sentiment-neutral" title="{reason}">Notr</span>'

try:
    from utils.config import config
    from services.database import get_database
    from services.data_provider import DataProvider
    from services.ai_analyst import AIAnalyst, NewsProvider, NewsItem
    from components.news_detail_dialog import show_news_detail_dialog
    from models.models import Asset
    
    # Config'den API anahtarlarini al
    tiingo_key = config.TIINGO_API_KEY
    alphavantage_key = config.ALPHAVANTAGE_API_KEY
    openrouter_key = config.OPENROUTER_API_KEY
    openrouter_model = config.OPENROUTER_MODEL
    
    # Servisler
    db = get_database()
    data_provider = DataProvider(tiingo_key=tiingo_key, alphavantage_key=alphavantage_key)
    news_provider = NewsProvider()
    
    # AI Analyst (eger API key varsa)
    ai_analyst = None
    if openrouter_key:
        ai_analyst = AIAnalyst(api_key=openrouter_key, model=openrouter_model)
    
    # ========================================================================
    # SIDEBAR AYARLARI
    # ========================================================================
    
    with st.sidebar:
        st.subheader("Analiz Ayarlari")
        
        with db.get_session() as session:
            assets = session.query(Asset).all()
            portfolio_symbols = [a.symbol for a in assets]
        
        # Session state ile sembol sakla
        symbol_input = st.text_input(
            "Hisse Sembolu",
            value=st.session_state.news_symbol,
            placeholder="AAPL, GOOGL, TSLA...",
            key="symbol_text_input",
        ).upper().strip()
        
        # Sembol degistiyse session state'i guncelle
        if symbol_input and symbol_input != st.session_state.news_symbol:
            st.session_state.news_symbol = symbol_input
            st.session_state.show_sentiments = False  # Yeni sembolde sentiment sifirla
        
        if portfolio_symbols:
            st.caption("**Portfoydeki varliklar:**")
            for sym in portfolio_symbols[:6]:
                if st.button(sym, key=f"btn_{sym}", use_container_width=True):
                    st.session_state.news_symbol = sym
                    st.session_state.show_sentiments = False
                    st.rerun()
        
        news_count = st.slider("Haber Sayisi", 3, 15, 8)
        
        st.divider()
        st.caption("**API Durumu:**")
        st.caption(f"{'[OK]' if openrouter_key else '[X]'} DeepSeek AI")
    
    # ========================================================================
    # HISSE BILGISI
    # ========================================================================
    
    # Session state'den sembolu al
    current_symbol = st.session_state.news_symbol
    
    if current_symbol:
        col1, col2 = st.columns([3, 1])
        
        with col1:
            st.subheader(f"{current_symbol}")
        
        with col2:
            if st.button("Yenile", use_container_width=True):
                st.cache_data.clear()
                st.session_state.show_sentiments = False
                st.rerun()
        
        # Fiyat bilgisi (cache ile)
        @st.cache_data(ttl=300)  # 5 dakika cache
        def fetch_price(symbol: str):
            return data_provider.get_current_price(symbol)
        
        try:
            price_data = fetch_price(current_symbol)
            
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Guncel Fiyat", f"${price_data.price:.2f}")
            with col2:
                st.metric("Onceki Kapanis", f"${price_data.prev_close:.2f}" if price_data.prev_close else "-")
            with col3:
                if price_data.change_percent:
                    st.metric("Degisim", f"{price_data.change_percent:+.2f}%", 
                             delta=f"{price_data.change_percent:+.2f}%")
                else:
                    st.metric("Degisim", "-")
        except Exception as e:
            st.warning(f"Fiyat bilgisi alinamadi: {e}")
            price_data = None
        
        st.divider()
        
        # ====================================================================
        # HABERLER (Cache ile)
        # ====================================================================
        
        st.subheader("Son Haberler")
        
        @st.cache_data(ttl=600)  # 10 dakika cache
        def fetch_news(symbol: str, count: int) -> List[dict]:
            """Haberleri cek ve sirala."""
            items = news_provider.get_news(symbol, limit=count)
            
            # Guncellige gore sirala (en yeni en ustte)
            items_sorted = sorted(
                items, 
                key=lambda x: x.published if x.published else datetime.min,
                reverse=True
            )
            
            # Dict'e cevir (cache icin)
            return [item.to_dict() for item in items_sorted]
        
        @st.cache_data(ttl=600)
        def fetch_sentiments(symbol: str, news_titles: str) -> List[Dict]:
            """Sentiment analizi yap (cache ile)."""
            if not openrouter_key or not news_titles:
                return []
            
            # Basliktan NewsItem olustur (sadece sentiment icin baslik yeterli)
            titles = news_titles.split("|||")
            items = [NewsItem(title=t, link="", source="") for t in titles if t]
            
            analyst = AIAnalyst(api_key=openrouter_key, model=openrouter_model)
            return analyst.analyze_news_sentiment(symbol, items)
        
        with st.spinner("Haberler yukleniyor..."):
            news_data = fetch_news(current_symbol, news_count)
        
        if news_data:
            # Sentiment analizi (butonla tetikleme - performans icin)
            sentiments = []
            
            col_sent1, col_sent2 = st.columns([3, 1])
            with col_sent2:
                if ai_analyst and not st.session_state.show_sentiments:
                    if st.button("Etkileri Hesapla", use_container_width=True, type="secondary"):
                        st.session_state.show_sentiments = True
                        st.rerun()
            
            if ai_analyst and st.session_state.show_sentiments:
                with st.spinner("Potansiyel etkiler hesaplaniyor..."):
                    # Basiklari birlesitir (cache icin hashable)
                    news_titles = "|||".join([n["title"] for n in news_data])
                    sentiments = fetch_sentiments(current_symbol, news_titles)
            
            # Sentiment'leri dict'e cevir (index bazli)
            sentiment_map = {}
            for s in sentiments:
                idx = s.get("index", 0)
                sentiment_map[idx] = {
                    "sentiment": s.get("sentiment", "neutral"),
                    "reason": s.get("reason", ""),
                }
            
            # Haberleri goster
            for i, news in enumerate(news_data, 1):
                # Sentiment bilgisi
                sent_info = sentiment_map.get(i, {"sentiment": "neutral", "reason": ""})
                sentiment_badge = get_sentiment_badge(sent_info["sentiment"], sent_info["reason"])
                
                # Tarih
                pub_date = datetime.fromisoformat(news["published"]) if news["published"] else None
                date_str = format_date(pub_date, "short")
                
                # Haber karti
                col1, col2 = st.columns([5, 1])
                
                with col1:
                    # Tiklanabilir baslik
                    st.markdown(f"""
                    <div class="news-card">
                        <div style="display: flex; justify-content: space-between; align-items: flex-start;">
                            <div style="flex: 1;">
                                <a href="{news['link']}" target="_blank" style="text-decoration: none;">
                                    <div class="news-title">{news['title']}</div>
                                </a>
                                <div class="news-meta">{news['source']} | {date_str}</div>
                            </div>
                            <div style="margin-left: 12px;">
                                {sentiment_badge}
                            </div>
                        </div>
                    </div>
                    """, unsafe_allow_html=True)
                
                with col2:
                    # Detay butonu
                    if st.button("Detay", key=f"detail_{i}", use_container_width=True):
                        # HTML temizlenmis summary
                        clean_summary = clean_html(news["summary"])
                        show_news_detail_dialog(
                            title=news["title"],
                            link=news["link"],
                            source=news["source"],
                            published=pub_date,
                            summary=clean_summary,
                            symbol=current_symbol,
                            ai_analyst=ai_analyst,
                        )
            
            # Sentiment ozeti
            if sentiments:
                st.divider()
                
                positive_count = sum(1 for s in sentiments if s.get("sentiment") == "positive")
                negative_count = sum(1 for s in sentiments if s.get("sentiment") == "negative")
                neutral_count = len(sentiments) - positive_count - negative_count
                
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric("Pozitif Haberler", positive_count)
                with col2:
                    st.metric("Negatif Haberler", negative_count)
                with col3:
                    st.metric("Notr Haberler", neutral_count)
        
        else:
            st.info("Bu sembol icin haber bulunamadi.")
        
        st.divider()
        
        # ====================================================================
        # GENEL HISSE ANALIZI
        # ====================================================================
        
        st.subheader("AI Hisse Analizi")
        
        if not openrouter_key:
            st.warning("OpenRouter API anahtari bulunamadi. .env dosyasini kontrol edin.")
        else:
            if st.button("Tum Haberleri Analiz Et", use_container_width=True, type="primary"):
                if price_data and news_data:
                    # NewsItem listesi olustur
                    news_items = [
                        NewsItem(
                            title=n["title"],
                            link=n["link"],
                            published=datetime.fromisoformat(n["published"]) if n["published"] else None,
                            source=n["source"],
                            summary=clean_html(n["summary"]),
                        )
                        for n in news_data
                    ]
                    
                    analysis_placeholder = st.empty()
                    
                    with st.spinner("AI analiz yapiyor..."):
                        full_response = ""
                        try:
                            for chunk in ai_analyst.analyze_stock_stream(
                                symbol=current_symbol,
                                price=price_data.price,
                                prev_close=price_data.prev_close or price_data.price,
                                change_percent=price_data.change_percent or 0,
                                news=news_items,
                            ):
                                full_response += chunk
                                analysis_placeholder.markdown(
                                    f'<div class="ai-response">{full_response}</div>',
                                    unsafe_allow_html=True
                                )
                            st.success("Analiz tamamlandi!")
                        except Exception as e:
                            st.error(f"AI analiz hatasi: {e}")
                else:
                    st.error("Fiyat verisi veya haber olmadan analiz yapilamaz.")
        
        st.divider()
        st.caption("**Uyari:** Bu analizler yapay zeka tarafindan uretilmistir ve yatirim tavsiyesi degildir. Yatirim kararlarinizi vermeden once kendi arastirmanizi yapin.")
    
    else:
        st.info("Lutfen analiz icin bir hisse sembolu girin.")

except ImportError as e:
    st.error(f"Modul yuklenemedi: {e}")
    import traceback
    st.code(traceback.format_exc())

except Exception as e:
    st.error(f"Bir hata olustu: {e}")
    import traceback
    st.code(traceback.format_exc())
