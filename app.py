"""Kisisel Finans Takip Uygulamasi - ana dosya (sayfa menusu).

Calistirmak icin:  streamlit run app.py
"""
import streamlit as st

from db import sorgu
from ortak import KULLANICI_ID

st.set_page_config(page_title="Finans Takip", page_icon="💰", layout="wide")

# Sayfalar: (dosya, menudeki ad, ikon)
menu = st.navigation(
    [
        st.Page("sayfalar/ozet.py", title="Özet", icon="📊", default=True),
        st.Page("sayfalar/hesaplarim.py", title="Hesaplarım", icon="🏦"),
        st.Page("sayfalar/hedeflerim.py", title="Hedeflerim", icon="🎯"),
        st.Page("sayfalar/ayarlar.py", title="Ayarlar", icon="⚙️"),
    ]
)

# Kenar cubugu: her sayfada gorunen baslik ve kullanici adi
st.sidebar.title("💰 Finans Takip")
kullanici = sorgu(
    "SELECT ad, soyad FROM kullanicilar WHERE kullanici_id = %s",
    (KULLANICI_ID,),
)
if not kullanici.empty:
    ad = kullanici.iloc[0]
    st.sidebar.caption(f"Kullanıcı: {ad['ad'].title()} {ad['soyad'].title()}")

menu.run()
