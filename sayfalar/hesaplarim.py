"""Hesaplarim sayfasi: hesaplarin guncel bakiyesi ve yeni hesap ekleme."""
import streamlit as st

from db import calistir, sorgu
from ortak import KULLANICI_ID, tl

# Veritabanindaki tur degerleri ve ekranda gorunen adlari
HESAP_TURLERI = {"banka": "🏦 Banka", "nakit": "💵 Nakit", "kredi_karti": "💳 Kredi kartı"}

st.title("🏦 Hesaplarım")

# ---------------------------------------------------------------
# 1) HESAPLARIN GUNCEL BAKIYESI
#    guncel bakiye = acilis bakiyesi + gelirler - giderler
# ---------------------------------------------------------------
hesaplar = sorgu(
    """
    SELECT h.hesap_id,
           h.hesap_adi,
           h.hesap_turu,
           h.bakiye AS acilis,
           COALESCE(SUM(CASE WHEN k.tur = 'gelir' THEN i.tutar END), 0) AS gelir,
           COALESCE(SUM(CASE WHEN k.tur = 'gider' THEN i.tutar END), 0) AS gider,
           COUNT(i.islem_id) AS islem_sayisi
    FROM hesaplar h
    LEFT JOIN islemler i ON i.hesap_id = h.hesap_id
    LEFT JOIN kategoriler k ON i.kategori_id = k.kategori_id
    WHERE h.kullanici_id = %s
    GROUP BY h.hesap_id, h.hesap_adi, h.hesap_turu, h.bakiye
    ORDER BY h.hesap_id
    """,
    (KULLANICI_ID,),
)

if hesaplar.empty:
    st.info("Henüz hesap yok. Aşağıdaki formdan ilk hesabını ekleyebilirsin.")
else:
    for sutun in ["acilis", "gelir", "gider"]:
        hesaplar[sutun] = hesaplar[sutun].astype(float)
    hesaplar["guncel"] = hesaplar["acilis"] + hesaplar["gelir"] - hesaplar["gider"]

    # Ust kisim: toplamlar
    varlik = hesaplar.loc[hesaplar["guncel"] > 0, "guncel"].sum()
    borc = -hesaplar.loc[hesaplar["guncel"] < 0, "guncel"].sum()
    t1, t2, t3 = st.columns(3)
    t1.metric("Toplam varlık", tl(varlik))
    t2.metric("Toplam borç", tl(borc))
    t3.metric("Net değer", tl(varlik - borc))

    st.divider()

    # Her hesap icin bir kart (satirda 3 kart)
    sutunlar = st.columns(3)
    for sira, h in enumerate(hesaplar.itertuples()):
        with sutunlar[sira % 3].container(border=True):
            st.markdown(f"**{h.hesap_adi}**")
            st.caption(HESAP_TURLERI.get(h.hesap_turu, h.hesap_turu))
            if h.guncel < 0:
                st.markdown(f"### :red[{tl(h.guncel)}]")
                if h.hesap_turu == "kredi_karti":
                    st.caption("Kart borcu")
            else:
                st.markdown(f"### {tl(h.guncel)}")
            st.caption(
                f"Açılış {tl(h.acilis)} · +{tl(h.gelir)} · −{tl(h.gider)} "
                f"· {h.islem_sayisi} işlem"
            )

# ---------------------------------------------------------------
# 2) YENI HESAP EKLEME FORMU
# ---------------------------------------------------------------
st.subheader("Yeni hesap ekle")

with st.form("hesap_formu", clear_on_submit=True):
    f1, f2, f3 = st.columns(3)
    hesap_adi = f1.text_input("Hesap adı", max_chars=50, placeholder="Örn. Garanti Vadesiz")
    hesap_turu = f2.selectbox(
        "Hesap türü", list(HESAP_TURLERI), format_func=lambda t: HESAP_TURLERI[t]
    )
    acilis = f3.number_input(
        "Açılış bakiyesi (₺)", value=0.0, step=100.0, format="%.2f",
        help="Kredi kartında genelde 0 bırakılır; harcamalar borç olarak görünür.",
    )
    ekle = st.form_submit_button("Hesabı ekle")

if ekle:
    hesap_adi = hesap_adi.strip()
    mevcut_adlar = [] if hesaplar.empty else [a.lower() for a in hesaplar["hesap_adi"]]
    if not hesap_adi:
        st.error("Lütfen bir hesap adı yazın.")
    elif hesap_adi.lower() in mevcut_adlar:
        st.error(f"'{hesap_adi}' adında bir hesabın zaten var.")
    else:
        calistir(
            """INSERT INTO hesaplar (kullanici_id, hesap_adi, hesap_turu, bakiye)
               VALUES (%s, %s, %s, %s)""",
            (KULLANICI_ID, hesap_adi, hesap_turu, acilis),
        )
        st.session_state["hesap_mesaj"] = f"Hesap eklendi: {hesap_adi}"
        st.rerun()

if "hesap_mesaj" in st.session_state:
    st.success(st.session_state.pop("hesap_mesaj"))
