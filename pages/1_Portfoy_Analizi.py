"""
Portfoy Analizi Sayfasi
=======================
Detayli portfoy gorunumu ve K/Z analizi.
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime

st.set_page_config(
    page_title="Portfoy Analizi",
    page_icon="$",
    layout="wide",
)

# CSS
st.markdown("""
<style>
    .main .block-container { padding-top: 2rem; max-width: 1200px; }
    [data-testid="stMetric"] {
        background-color: #FFFFFF;
        border: 1px solid #E5E7EB;
        border-radius: 12px;
        padding: 1rem;
    }
</style>
""", unsafe_allow_html=True)

# ============================================================================
# SIDEBAR (Varlik Ekle butonu dahil)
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

st.title("Portfoy Analizi")
st.caption("Detayli portfoy performansi ve analizler")

st.divider()

# Yardimci fonksiyonlar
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
    except:
        return None

try:
    from services.database import get_database
    from models.models import Asset, Transaction, TransactionType
    
    db = get_database()
    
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
    
    with st.spinner("Fiyat aliniyor..."):
        current_xag_price = get_xag_try_price()
    
    if current_xag_price:
        current_value = total_quantity * current_xag_price
        pnl = current_value - total_invested
        pnl_percent = (pnl / total_invested * 100) if total_invested > 0 else 0
    else:
        current_value = None
        pnl = None
        pnl_percent = None
    
    # TABS
    tab1, tab2, tab3 = st.tabs(["Genel Bakis", "Islem Gecmisi", "Performans"])
    
    # TAB 1: GENEL BAKIS
    with tab1:
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric("Toplam Yuklenen", format_currency_try(total_invested))
        
        with col2:
            if current_value:
                st.metric("Guncel Deger", format_currency_try(current_value), delta=format_percent(pnl_percent))
            else:
                st.metric("Guncel Deger", "-")
        
        with col3:
            if pnl is not None:
                st.metric("Kar / Zarar", format_currency_try(pnl, show_sign=True),
                         delta=format_percent(pnl_percent),
                         delta_color="normal" if pnl >= 0 else "inverse")
            else:
                st.metric("Kar / Zarar", "-")
        
        st.divider()
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("Varlik Bilgileri")
            if assets:
                for asset in assets:
                    st.markdown(f"**{asset.symbol}** - {asset.name}")
                    st.caption(f"Tur: {asset.type.value} | Para Birimi: {asset.currency}")
                    
                    st.markdown(f"""
                    | Bilgi | Deger |
                    |-------|-------|
                    | Miktar | {total_quantity:.2f} gram |
                    | Ortalama Maliyet | {avg_cost:.4f} TL/gr |
                    | Guncel Fiyat | {current_xag_price:.4f} TL/gr |
                    | Toplam Deger | {format_currency_try(current_value)} |
                    """)
        
        with col2:
            st.subheader("Ozet Istatistikler")
            st.markdown(f"""
            | Metrik | Deger |
            |--------|-------|
            | Toplam Islem Sayisi | {len(transactions)} |
            | Toplam Yuklenen | {format_currency_try(total_invested)} |
            | Guncel Deger | {format_currency_try(current_value) if current_value else '-'} |
            | Kar/Zarar | {format_currency_try(pnl, show_sign=True) if pnl else '-'} |
            | Kar/Zarar % | {format_percent(pnl_percent) if pnl_percent else '-'} |
            """)
    
    # TAB 2: ISLEM GECMISI
    with tab2:
        st.subheader("Tum Islemler")
        
        if transactions:
            tx_data = []
            for tx in transactions:
                tx_data.append({
                    "Tarih": tx.date.strftime("%Y-%m-%d %H:%M"),
                    "Tur": "ALIS" if tx.type == TransactionType.BUY else "SATIS",
                    "Miktar (gr)": tx.amount,
                    "Birim Fiyat (TL)": tx.price,
                    "Toplam (TL)": tx.total_value,
                    "Not": tx.notes or "",
                })
            
            df = pd.DataFrame(tx_data)
            
            st.dataframe(
                df,
                column_config={
                    "Tarih": st.column_config.TextColumn("Tarih", width="medium"),
                    "Tur": st.column_config.TextColumn("Tur", width="small"),
                    "Miktar (gr)": st.column_config.NumberColumn("Miktar", format="%.2f"),
                    "Birim Fiyat (TL)": st.column_config.NumberColumn("Fiyat", format="%.4f"),
                    "Toplam (TL)": st.column_config.NumberColumn("Toplam", format="%.2f"),
                },
                hide_index=True,
                use_container_width=True,
            )
            
            st.divider()
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Toplam Islem", len(transactions))
            with col2:
                buy_count = sum(1 for t in transactions if t.type == TransactionType.BUY)
                st.metric("Alis Islemi", buy_count)
            with col3:
                sell_count = len(transactions) - buy_count
                st.metric("Satis Islemi", sell_count)
        else:
            st.info("Henuz islem bulunmuyor.")
    
    # TAB 3: PERFORMANS
    with tab3:
        st.subheader("Yatirim Performansi")
        
        if transactions and len(transactions) > 1:
            tx_sorted = sorted(transactions, key=lambda x: x.date)
            
            cumulative_data = []
            cumulative = 0
            cumulative_qty = 0
            
            for tx in tx_sorted:
                if tx.type == TransactionType.BUY:
                    cumulative += tx.total_value
                    cumulative_qty += tx.amount
                else:
                    cumulative -= tx.total_value
                    cumulative_qty -= tx.amount
                
                cumulative_data.append({
                    "Tarih": tx.date,
                    "Kumulatif Yatirim (TL)": cumulative,
                    "Kumulatif Miktar (gr)": cumulative_qty,
                })
            
            df = pd.DataFrame(cumulative_data)
            
            fig = go.Figure()
            fig.add_trace(go.Scatter(
                x=df["Tarih"],
                y=df["Kumulatif Yatirim (TL)"],
                mode="lines+markers",
                name="Toplam Yatirim",
                line=dict(color="#4A90A4", width=2),
                marker=dict(size=8),
                fill="tozeroy",
                fillcolor="rgba(74, 144, 164, 0.1)",
            ))
            
            fig.update_layout(
                title="Kumulatif Yatirim Grafigi",
                xaxis_title="Tarih",
                yaxis_title="Toplam Yatirim (TL)",
                height=400,
            )
            
            st.plotly_chart(fig, use_container_width=True)
            
            # Fiyat analizi
            st.divider()
            st.subheader("Fiyat Analizi")
            
            first_price = tx_sorted[0].price
            last_price = tx_sorted[-1].price
            price_change = ((last_price - first_price) / first_price) * 100
            
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Ilk Alis Fiyati", f"{first_price:.4f} TL/gr")
            with col2:
                st.metric("Son Alis Fiyati", f"{last_price:.4f} TL/gr")
            with col3:
                st.metric("Fiyat Degisimi", f"{price_change:+.2f}%",
                         delta=f"{price_change:+.2f}%",
                         delta_color="normal" if price_change >= 0 else "inverse")
        else:
            st.info("Performans analizi icin en az 2 islem gerekli.")

except ImportError as e:
    st.error(f"Modul yuklenemedi: {e}")

except Exception as e:
    st.error(f"Bir hata olustu: {e}")
    import traceback
    st.code(traceback.format_exc())
