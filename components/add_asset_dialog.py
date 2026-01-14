"""
Varlik Ekleme Dialog Componenti
===============================
Sidebar'dan acilan popup dialog ile varlik ekleme/satma.
"""

import streamlit as st
from datetime import datetime
from typing import Optional, Tuple

# AI Sembol dogrulama icin yfinance
import yfinance as yf


def validate_symbol_with_ai(user_input: str) -> Tuple[bool, str, str]:
    """
    Kullanicinin girdigi sembolu AI/yfinance ile dogrular.
    
    Args:
        user_input: Kullanicinin girdigi sembol veya isim
    
    Returns:
        Tuple[bool, str, str]: (gecerli_mi, sembol, aciklama)
    """
    user_input = user_input.strip().upper()
    
    if not user_input:
        return False, "", "Sembol bos olamaz"
    
    # Ozel durumlar - Turkce girisleri cevir
    special_mappings = {
        "GUMUS": ("XAG", "Gumus (Silver)"),
        "GÜMÜS": ("XAG", "Gumus (Silver)"),
        "SILVER": ("XAG", "Gumus (Silver)"),
        "ALTIN": ("GC=F", "Altin (Gold Futures)"),
        "GOLD": ("GC=F", "Altin (Gold Futures)"),
        "DOLAR": ("USDTRY=X", "Amerikan Dolari"),
        "USD": ("USDTRY=X", "Amerikan Dolari"),
        "EURO": ("EURTRY=X", "Euro"),
        "EUR": ("EURTRY=X", "Euro"),
        "BITCOIN": ("BTC-USD", "Bitcoin"),
        "BTC": ("BTC-USD", "Bitcoin"),
        "ETHEREUM": ("ETH-USD", "Ethereum"),
        "ETH": ("ETH-USD", "Ethereum"),
    }
    
    # Ozel mapping kontrolu
    if user_input in special_mappings:
        symbol, name = special_mappings[user_input]
        return True, symbol, name
    
    # XAG ozel durumu (gumus)
    if user_input == "XAG":
        return True, "XAG", "Gumus (Silver) - gram bazinda"
    
    # yfinance ile dogrula
    try:
        ticker = yf.Ticker(user_input)
        info = ticker.fast_info
        
        # Fiyat var mi kontrol et
        if info.get("lastPrice") or info.get("regularMarketPrice"):
            # Isim almaya calis
            try:
                full_info = ticker.info
                name = full_info.get("shortName", full_info.get("longName", user_input))
            except:
                name = user_input
            
            return True, user_input, name
        else:
            return False, user_input, "Gecersiz sembol veya fiyat alinamadi"
            
    except Exception as e:
        return False, user_input, f"Sembol dogrulanamadi: {str(e)[:50]}"


@st.dialog("Varlik Ekle / Sat")
def show_add_asset_dialog():
    """
    Varlik ekleme dialog'unu gosterir.
    """
    from services.database import get_database
    from models.models import Asset, Transaction, TransactionType, AssetType
    
    db = get_database()
    
    st.markdown("Yeni islem eklemek icin asagidaki formu doldurun.")
    
    # ========================================================================
    # SEMBOL GIRISI VE AI DOGRULAMA
    # ========================================================================
    
    col1, col2 = st.columns([3, 1])
    
    with col1:
        symbol_input = st.text_input(
            "Sembol veya Varlik Adi",
            value="XAG",
            placeholder="XAG, AAPL, gumus, altin...",
            help="Varlik sembolunu veya Turkce adini girin",
        )
    
    with col2:
        validate_btn = st.button("Dogrula", use_container_width=True)
    
    # Session state ile dogrulama sonucu
    if "validated_symbol" not in st.session_state:
        st.session_state.validated_symbol = None
        st.session_state.validated_name = None
        st.session_state.symbol_valid = False
    
    if validate_btn and symbol_input:
        is_valid, symbol, name = validate_symbol_with_ai(symbol_input)
        st.session_state.symbol_valid = is_valid
        st.session_state.validated_symbol = symbol
        st.session_state.validated_name = name
    
    # Dogrulama sonucunu goster
    if st.session_state.validated_symbol:
        if st.session_state.symbol_valid:
            st.success(f"Gecerli: **{st.session_state.validated_symbol}** - {st.session_state.validated_name}")
        else:
            st.error(f"Gecersiz: {st.session_state.validated_name}")
    
    st.divider()
    
    # ========================================================================
    # ISLEM FORMU
    # ========================================================================
    
    col1, col2 = st.columns(2)
    
    with col1:
        tx_type = st.selectbox(
            "Islem Turu",
            options=["ALIS", "SATIS"],
            index=0,
        )
        
        amount = st.number_input(
            "Miktar",
            min_value=0.01,
            step=0.01,
            value=1.0,
            format="%.4f",
            help="Alinacak/satilacak miktar",
        )
    
    with col2:
        price = st.number_input(
            "Birim Fiyat (TL)",
            min_value=0.01,
            step=0.01,
            value=100.0,
            format="%.4f",
            help="Birim basina fiyat",
        )
        
        tx_date = st.date_input(
            "Islem Tarihi",
            value=datetime.now(),
        )
    
    # Toplam hesapla
    total = amount * price
    st.info(f"**Toplam Tutar:** {total:,.2f} TL")
    
    st.divider()
    
    # ========================================================================
    # BUTONLAR
    # ========================================================================
    
    col1, col2 = st.columns(2)
    
    with col1:
        cancel_btn = st.button("Vazgec", use_container_width=True)
    
    with col2:
        save_btn = st.button("Kaydet", type="primary", use_container_width=True)
    
    if cancel_btn:
        # Dialog'u kapat
        st.session_state.validated_symbol = None
        st.session_state.validated_name = None
        st.session_state.symbol_valid = False
        st.rerun()
    
    if save_btn:
        # Sembol dogrulandi mi kontrol et
        final_symbol = st.session_state.validated_symbol or symbol_input.upper().strip()
        final_name = st.session_state.validated_name or final_symbol
        
        if not final_symbol:
            st.error("Lutfen bir sembol girin!")
            return
        
        try:
            with db.get_session() as session:
                # Varligi bul veya olustur
                asset = session.query(Asset).filter(Asset.symbol == final_symbol).first()
                
                if not asset:
                    # Yeni varlik olustur
                    asset_type = AssetType.COMMODITY if final_symbol in ["XAG", "GC=F"] else AssetType.STOCK
                    if "USD" in final_symbol or "EUR" in final_symbol or "TRY" in final_symbol:
                        asset_type = AssetType.FOREX
                    if "BTC" in final_symbol or "ETH" in final_symbol:
                        asset_type = AssetType.CRYPTO
                    
                    asset = Asset(
                        symbol=final_symbol,
                        name=final_name,
                        type=asset_type,
                        currency="TRY",
                    )
                    session.add(asset)
                    session.flush()
                
                # Islem olustur
                new_tx = Transaction(
                    asset_id=asset.id,
                    type=TransactionType.BUY if tx_type == "ALIS" else TransactionType.SELL,
                    amount=amount,
                    price=price,
                    total_value=total,
                    fee=0.0,
                    date=datetime.combine(tx_date, datetime.min.time()),
                    notes=f"Manuel {tx_type.lower()}",
                )
                session.add(new_tx)
                session.commit()
            
            st.success("Islem basariyla kaydedildi!")
            
            # Session state temizle
            st.session_state.validated_symbol = None
            st.session_state.validated_name = None
            st.session_state.symbol_valid = False
            
            st.cache_data.clear()
            st.rerun()
            
        except Exception as e:
            st.error(f"Hata: {e}")


def render_sidebar_add_button():
    """
    Sidebar'a Varlik Ekle butonunu ekler.
    Butona tiklaninca dialog acilir.
    """
    if st.button("[+] Varlik Ekle", use_container_width=True, key="sidebar_add_asset"):
        show_add_asset_dialog()
