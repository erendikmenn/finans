"""
Haber Detay Dialog Componenti
=============================
Habere tiklaninca acilan popup - icerik ve AI yorumu gosterir.
"""

import streamlit as st
import re
from typing import Optional
from datetime import datetime


def format_date(dt: Optional[datetime]) -> str:
    """Tarih formatla."""
    if dt is None:
        return "Tarih yok"
    return dt.strftime("%d %b %Y %H:%M")


def clean_html(text: str) -> str:
    """HTML tag'lerini temizle."""
    if not text:
        return ""
    # HTML tag'lerini kaldir
    clean = re.sub(r'<[^>]+>', '', text)
    # HTML entity'lerini temizle
    clean = re.sub(r'&[a-zA-Z]+;', ' ', clean)
    return clean.strip()


@st.dialog("Haber Detayi", width="large")
def show_news_detail_dialog(
    title: str,
    link: str,
    source: str,
    published: Optional[datetime],
    summary: str,
    symbol: str,
    ai_analyst = None,
):
    """
    Haber detay dialog'unu gosterir.
    
    Args:
        title: Haber basligi
        link: Haber linki
        source: Kaynak
        published: Yayin tarihi
        summary: Haber ozeti
        symbol: Hisse sembolu
        ai_analyst: AIAnalyst instance (AI yorumu icin)
    """
    from services.ai_analyst import NewsItem
    
    # Summary'i temizle
    clean_summary = clean_html(summary) if summary else ""
    
    # Baslik
    st.markdown(f"### {title}")
    st.caption(f"Kaynak: {source} | {format_date(published)}")
    
    st.divider()
    
    # Haber ozeti
    st.markdown("**Haber Ozeti:**")
    if clean_summary:
        st.markdown(clean_summary)
    else:
        st.info("Bu haber icin ozet bulunmuyor.")
    
    st.divider()
    
    # AI Yorumu
    st.markdown("**AI Yorumu:**")
    
    if ai_analyst:
        with st.spinner("AI analiz yapiyor..."):
            # NewsItem olustur (temizlenmis summary ile)
            news_item = NewsItem(
                title=title,
                link=link,
                published=published,
                source=source,
                summary=clean_summary,
            )
            
            analysis = ai_analyst.analyze_single_news(symbol, news_item)
            st.markdown(analysis)
    else:
        st.warning("AI analizi icin OpenRouter API anahtari gerekli.")
    
    st.divider()
    
    # Butonlar
    col1, col2 = st.columns(2)
    
    with col1:
        st.link_button("Kaynaga Git", link, use_container_width=True)
    
    with col2:
        if st.button("Kapat", use_container_width=True):
            st.rerun()
