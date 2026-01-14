"""
Kisisel Finansal Dashboard - Ana Sayfa
======================================
Portfoy ozeti ve kar/zarar gosterimi.
"""

import streamlit as st
from datetime import datetime

# Sayfa yapilandirmasi
st.set_page_config(
    page_title="Finansal Dashboard",
    page_icon="$",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Ozel CSS
st.markdown("""
<style>
    .main .block-container {
        padding-top: 2rem;
        padding-bottom: 2rem;
        max-width: 1200px;
    }
    
    h1 { color: #1E1E1E; font-weight: 600; margin-bottom: 0.5rem; }
    
    [data-testid="stMetric"] {
        background-color: #FFFFFF;
        border: 1px solid #E5E7EB;
        border-radius: 12px;
        padding: 1rem;
        box-shadow: 0 1px 3px rgba(0,0,0,0.05);
    }
    
    [data-testid="stMetricLabel"] { color: #6B7280; font-size: 0.875rem; }
    [data-testid="stMetricValue"] { color: #1E1E1E; font-size: 1.5rem; font-weight: 600; }
    [data-testid="stSidebar"] { background-color: #FFFFFF; }
    
    hr { margin: 1.5rem 0; border-color: #E5E7EB; }
</style>
""", unsafe_allow_html=True)

# ============================================================================
# YARDIMCI FONKSIYONLAR
# ============================================================================

def format_currency_try(value: float, show_sign: bool = False) -> str:
    if value is None:
        return "-"
    sign = "+" if show_sign and value > 0 else ""
    return f"{sign}{value:,.2f} TL"

def format_percent(value: float) -> str:
    if value is None:
        return "-"
    sign = "+" if value > 0 else ""
    return f"{sign}{value:.2f}%"

def get_xag_try_price() -> float:
    try:
        import yfinance as yf
        xag_usd = yf.Ticker("SI=F")
        xag_price = xag_usd.fast_info.get("lastPrice", 30.0)
        usd_try = yf.Ticker("USDTRY=X")
        usd_try_price = usd_try.fast_info.get("lastPrice", 35.0)
        xag_gram_try = (xag_price * usd_try_price) / 31.1035
        return xag_gram_try
    except Exception as e:
        return None

# ============================================================================
# SIDEBAR (Varlik Ekle butonu dahil)
# ============================================================================

with st.sidebar:
    st.markdown("### Finansal Dashboard")
    st.caption("Kisisel portfoy yonetimi")
    
    st.divider()
    
    # Sayfa listesi (otomatik Streamlit tarafindan eklenir)
    st.markdown("**Sayfalar**")
    st.caption("- Home")
    st.caption("- Portfoy Analizi")
    st.caption("- Haberler ve AI")
    st.caption("- Ayarlar")
    
    st.divider()
    
    # VARLIK EKLE BUTONU
    from components.add_asset_dialog import show_add_asset_dialog
    
    if st.button("[+] Varlik Ekle", use_container_width=True, type="primary"):
        show_add_asset_dialog()
    
    st.divider()
    
    # Son guncelleme
    st.caption(f"Son guncelleme: {datetime.now().strftime('%H:%M')}")

# ============================================================================
# ANA ICERIK
# ============================================================================

st.title("Portfoy Ozeti")
st.caption("Finansal durumunuzun anlik gorunumu")

st.divider()

try:
    from services.database import get_database
    from models.models import Asset, Transaction, TransactionType
    
    db = get_database()
    
    # Veritabanindan verileri cek
    with db.get_session() as session:
        assets = session.query(Asset).all()
        transactions = session.query(Transaction).order_by(Transaction.date.desc()).all()
        
        total_invested = 0.0
        total_quantity = 0.0
        
        for tx in transactions:
            if tx.type == TransactionType.BUY:
                total_invested += tx.total_value
                total_quantity += tx.amount
            else:
                total_invested -= tx.total_value
                total_quantity -= tx.amount
        
        avg_cost = total_invested / total_quantity if total_quantity > 0 else 0
    
    # XAG/TRY canli fiyat
    with st.spinner("Gumus fiyati aliniyor..."):
        current_xag_price = get_xag_try_price()
    
    if current_xag_price:
        current_value = total_quantity * current_xag_price
        pnl = current_value - total_invested
        pnl_percent = (pnl / total_invested * 100) if total_invested > 0 else 0
    else:
        current_value = None
        pnl = None
        pnl_percent = None
    
    # ========================================================================
    # METRIK KARTLARI
    # ========================================================================
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.metric(
            label="Toplam Yuklenen",
            value=format_currency_try(total_invested),
            help="Toplam yatirim tutari (TRY)",
        )
    
    with col2:
        if current_value:
            st.metric(
                label="Guncel Deger",
                value=format_currency_try(current_value),
                delta=format_percent(pnl_percent),
                help="Simdi satsan alacagin tutar",
            )
        else:
            st.metric(label="Guncel Deger", value="-", help="Fiyat alinamadi")
    
    col3, col4 = st.columns(2)
    
    with col3:
        if pnl is not None:
            st.metric(
                label="Kar / Zarar",
                value=format_currency_try(pnl, show_sign=True),
                delta=format_percent(pnl_percent),
                delta_color="normal" if pnl >= 0 else "inverse",
            )
        else:
            st.metric(label="Kar / Zarar", value="-")
    
    with col4:
        st.metric(
            label="Ortalama Maliyet",
            value=f"{avg_cost:.4f} TL/gr",
            help="Agirlikli ortalama alis fiyati",
        )
    
    st.divider()
    
    # ========================================================================
    # VARLIK LISTESI
    # ========================================================================
    
    st.subheader("Varliklarim")
    
    if assets:
        for asset in assets:
            with st.container():
                col1, col2, col3, col4 = st.columns([2, 2, 2, 2])
                
                with col1:
                    st.markdown(f"**{asset.symbol}**")
                    st.caption(asset.name)
                
                with col2:
                    st.markdown(f"**{total_quantity:.2f}** gram")
                    st.caption(f"Ort. maliyet: {avg_cost:.4f} TL")
                
                with col3:
                    if current_xag_price:
                        st.markdown(f"**{current_xag_price:.4f} TL/gr**")
                        st.caption(f"Deger: {format_currency_try(current_value)}")
                    else:
                        st.markdown("-")
                        st.caption("Fiyat alinamadi")
                
                with col4:
                    if pnl is not None:
                        pnl_color = "#10B981" if pnl >= 0 else "#EF4444"
                        st.markdown(
                            f"<span style='color:{pnl_color}; font-weight:600;'>"
                            f"{format_currency_try(pnl, show_sign=True)}</span>",
                            unsafe_allow_html=True
                        )
                        st.caption(format_percent(pnl_percent))
                    else:
                        st.markdown("-")
                
                st.divider()
    else:
        st.info("Henuz portfoyunuzde varlik bulunmuyor. Sol menuden 'Varlik Ekle' butonuna tiklayin.")
    
    # ========================================================================
    # YATIRIM GECMISI GRAFIGI
    # ========================================================================
    
    if transactions:
        st.subheader("Yatirim Gecmisi")
        
        import plotly.graph_objects as go
        import pandas as pd
        
        tx_data = []
        cumulative = 0
        cumulative_qty = 0
        
        for tx in sorted(transactions, key=lambda x: x.date):
            if tx.type == TransactionType.BUY:
                cumulative += tx.total_value
                cumulative_qty += tx.amount
            else:
                cumulative -= tx.total_value
                cumulative_qty -= tx.amount
            
            tx_data.append({
                "Tarih": tx.date,
                "Toplam Yatirim (TL)": cumulative,
                "Toplam Miktar (gr)": cumulative_qty,
            })
        
        df = pd.DataFrame(tx_data)
        
        fig = go.Figure()
        
        fig.add_trace(go.Scatter(
            x=df["Tarih"],
            y=df["Toplam Yatirim (TL)"],
            mode="lines+markers",
            name="Toplam Yatirim",
            line=dict(color="#4A90A4", width=2),
            marker=dict(size=8),
            hovertemplate="<b>%{x}</b><br>Toplam: %{y:,.2f} TL<extra></extra>",
        ))
        
        fig.update_layout(
            title=None,
            xaxis_title="Tarih",
            yaxis_title="Toplam Yatirim (TL)",
            hovermode="x unified",
            showlegend=False,
            margin=dict(t=20, b=40, l=60, r=20),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            xaxis=dict(gridcolor="#E5E7EB"),
            yaxis=dict(gridcolor="#E5E7EB"),
        )
        
        st.plotly_chart(fig, use_container_width=True)

except ImportError as e:
    st.error(f"Modul yuklenemedi: {e}")
    st.info("Lutfen gerekli paketlerin yuklendiginden emin olun.")
    
except Exception as e:
    st.error(f"Bir hata olustu: {e}")
    import traceback
    st.code(traceback.format_exc())

# ============================================================================
# FOOTER
# ============================================================================

st.divider()
st.caption("Ipucu: Detayli analiz icin sol menuden Portfoy Analizi sayfasina gidin.")
