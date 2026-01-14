"""
Ayarlar Sayfasi
===============
API yapilandirmalari ve sistem bilgileri.
"""

import streamlit as st
from datetime import datetime

st.set_page_config(
    page_title="Ayarlar",
    page_icon="$",
    layout="wide",
)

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

st.title("Ayarlar")
st.caption("Sistem yapilandirmasi ve bilgileri")

st.divider()

try:
    from utils.config import config, reload_config
    from services.database import get_database
    
    db = get_database()
    
    # ========================================================================
    # API DURUMLARI
    # ========================================================================
    
    st.subheader("API Durumlari")
    
    api_status = config.get_api_status()
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        status = "[OK]" if api_status["tiingo"] else "[X]"
        st.markdown(f"**Tiingo:** {status}")
        if api_status["tiingo"]:
            st.caption(f"...{config.TIINGO_API_KEY[-8:]}")
    
    with col2:
        status = "[OK]" if api_status["alphavantage"] else "[X]"
        st.markdown(f"**AlphaVantage:** {status}")
        if api_status["alphavantage"]:
            st.caption(f"...{config.ALPHAVANTAGE_API_KEY[-8:]}")
    
    with col3:
        status = "[OK]" if api_status["openrouter"] else "[X]"
        st.markdown(f"**OpenRouter:** {status}")
        if api_status["openrouter"]:
            st.caption(f"...{config.OPENROUTER_API_KEY[-8:]}")
    
    with col4:
        status = "[OK]" if api_status["firecrawl"] else "[X]"
        st.markdown(f"**Firecrawl:** {status}")
        if api_status["firecrawl"]:
            st.caption(f"...{config.FIRECRAWL_API_KEY[-8:]}")
    
    # API eksikse bilgi ver
    missing_apis = [k for k, v in api_status.items() if not v]
    if missing_apis:
        st.warning(f"Eksik API anahtarlari: {', '.join(missing_apis)}")
        st.info("API anahtarlarinizi `.env` dosyasina ekleyin. Sablon icin `.env.example` dosyasini inceleyin.")
    
    st.divider()
    
    # ========================================================================
    # VERITABANI BILGILERI
    # ========================================================================
    
    st.subheader("Veritabani Bilgileri")
    
    db_info = db.get_db_info()
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown(f"**Dosya Yolu:** `{db_info['path']}`")
        st.markdown(f"**Boyut:** {db_info['size_mb']} MB")
        st.markdown(f"**WAL Modu:** {'Aktif' if db_info['wal_mode'] else 'Pasif'}")
    
    with col2:
        st.markdown("**Tablolar:**")
        for table in db_info.get("tables", []):
            st.caption(f"  - {table}")
    
    st.divider()
    
    # ========================================================================
    # ISLEMLER
    # ========================================================================
    
    st.subheader("Islemler")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        if st.button("Cache Temizle", use_container_width=True):
            st.cache_data.clear()
            st.cache_resource.clear()
            st.success("Cache temizlendi!")
            st.rerun()
    
    with col2:
        if st.button("Config Yenile", use_container_width=True):
            reload_config()
            st.success("Config yeniden yuklendi!")
            st.rerun()
    
    with col3:
        st.caption("Not: Veritabanini silmek icin manuel islem gerekir.")
    
    st.divider()
    
    # ========================================================================
    # ENV DOSYASI KURULUMU
    # ========================================================================
    
    st.subheader("Kurulum Rehberi")
    
    with st.expander(".env Dosyasi Nasil Olusturulur?"):
        st.markdown("""
        1. Proje kokunde `.env.example` dosyasini bulun
        2. Bu dosyayi `.env` olarak kopyalayin:
           ```bash
           cp .env.example .env
           ```
        3. `.env` dosyasini acin ve API anahtarlarinizi girin
        4. Uygulamayi yeniden baslatin
        
        **Ornek .env icerigi:**
        ```
        TIINGO_API_KEY=sizin_tiingo_anahtariniz
        ALPHAVANTAGE_API_KEY=sizin_alphavantage_anahtariniz
        OPENROUTER_API_KEY=sizin_openrouter_anahtariniz
        FIRECRAWL_API_KEY=sizin_firecrawl_anahtariniz
        ```
        """)
    
    with st.expander("API Anahtarlari Nereden Alinir?"):
        st.markdown("""
        | API | URL | Aciklama |
        |-----|-----|----------|
        | Tiingo | [tiingo.com](https://www.tiingo.com) | Finansal veri (ucretsiz) |
        | AlphaVantage | [alphavantage.co](https://www.alphavantage.co) | Alternatif veri kaynagi |
        | OpenRouter | [openrouter.ai](https://openrouter.ai) | DeepSeek AI icin |
        | Firecrawl | [firecrawl.dev](https://firecrawl.dev) | Kurumsal rapor scraping |
        """)
    
    st.divider()
    
    # ========================================================================
    # SISTEM BILGILERI
    # ========================================================================
    
    st.subheader("Sistem Bilgileri")
    
    import platform
    import sys
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown(f"**Python Surumu:** {sys.version.split()[0]}")
        st.markdown(f"**Platform:** {platform.system()} {platform.release()}")
    
    with col2:
        st.markdown(f"**Streamlit Surumu:** {st.__version__}")
        st.markdown(f"**Son Guncelleme:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

except Exception as e:
    st.error(f"Hata: {e}")
    import traceback
    st.code(traceback.format_exc())
