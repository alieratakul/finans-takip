"""Kisisel Finans Takip Uygulamasi - Streamlit arayuzu.

Calistirmak icin:  streamlit run app.py
"""
from datetime import date

import altair as alt
import streamlit as st

from db import calistir, sorgu

KULLANICI_ID = 1  # Simdilik tek kullanici (Ahmet Yilmaz)

st.set_page_config(page_title="Finans Takip", page_icon="💰", layout="wide")


def tl(tutar):
    """1234.5 -> '1.234,50 ₺' (Turkce para bicimi)."""
    metin = f"{float(tutar):,.2f}"
    metin = metin.replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{metin} ₺"


# ---------------------------------------------------------------
# KENAR CUBUGU: ay secimi
# ---------------------------------------------------------------
aylar_df = sorgu(
    """
    SELECT DISTINCT TO_CHAR(i.tarih, 'YYYY-MM') AS ay
    FROM islemler i
    JOIN hesaplar h ON i.hesap_id = h.hesap_id
    WHERE h.kullanici_id = %s
    ORDER BY ay DESC
    """,
    (KULLANICI_ID,),
)
aylar = list(aylar_df["ay"]) if not aylar_df.empty else []
bu_ay = date.today().strftime("%Y-%m")
if bu_ay not in aylar:
    aylar.insert(0, bu_ay)

st.sidebar.title("💰 Finans Takip")
secilen_ay = st.sidebar.selectbox("Ay seçin", aylar)
yil, ay = [int(x) for x in secilen_ay.split("-")]

kullanici = sorgu(
    "SELECT ad, soyad FROM kullanicilar WHERE kullanici_id = %s",
    (KULLANICI_ID,),
)
if not kullanici.empty:
    ad = kullanici.iloc[0]
    st.sidebar.caption(f"Kullanıcı: {ad['ad'].title()} {ad['soyad'].title()}")

# ---------------------------------------------------------------
# 1) AYLIK OZET
# ---------------------------------------------------------------
st.title(f"Aylık özet: {secilen_ay}")

ozet = sorgu(
    """
    SELECT
      COALESCE(SUM(CASE WHEN k.tur = 'gelir' THEN i.tutar END), 0) AS gelir,
      COALESCE(SUM(CASE WHEN k.tur = 'gider' THEN i.tutar END), 0) AS gider
    FROM islemler i
    JOIN kategoriler k ON i.kategori_id = k.kategori_id
    JOIN hesaplar h ON i.hesap_id = h.hesap_id
    WHERE h.kullanici_id = %s
      AND TO_CHAR(i.tarih, 'YYYY-MM') = %s
    """,
    (KULLANICI_ID, secilen_ay),
).iloc[0]

gelir, gider = float(ozet["gelir"]), float(ozet["gider"])
c1, c2, c3 = st.columns(3)
c1.metric("Gelir", tl(gelir))
c2.metric("Gider", tl(gider))
c3.metric("Net (kalan)", tl(gelir - gider))

# ---------------------------------------------------------------
# 2) BUTCE DURUMU
# ---------------------------------------------------------------
st.subheader("Bütçe durumu")
butceler = sorgu(
    """
    SELECT k.kategori_adi,
           b.limit_tutari,
           COALESCE(SUM(i.tutar), 0) AS harcanan
    FROM butceler b
    JOIN kategoriler k ON b.kategori_id = k.kategori_id
    LEFT JOIN islemler i
      ON i.kategori_id = b.kategori_id
     AND EXTRACT(MONTH FROM i.tarih) = b.ay
     AND EXTRACT(YEAR FROM i.tarih) = b.yil
    WHERE b.kullanici_id = %s AND b.ay = %s AND b.yil = %s
    GROUP BY k.kategori_adi, b.limit_tutari
    ORDER BY k.kategori_adi
    """,
    (KULLANICI_ID, ay, yil),
)

if butceler.empty:
    st.info("Bu ay için tanımlı bütçe yok.")
else:
    for _, satir in butceler.iterrows():
        limit = float(satir["limit_tutari"])
        harcanan = float(satir["harcanan"])
        oran = harcanan / limit if limit else 0
        etiket = f"**{satir['kategori_adi']}**: {tl(harcanan)} / {tl(limit)}"
        if harcanan > limit:
            st.error(f"⚠️ {etiket}  (bütçe {tl(harcanan - limit)} aşıldı!)")
        else:
            st.write(etiket)
        st.progress(min(oran, 1.0))

# ---------------------------------------------------------------
# 3) KATEGORIYE GORE HARCAMA (grafik)
# ---------------------------------------------------------------
st.subheader("Kategoriye göre harcama")
kategori_harcama = sorgu(
    """
    SELECT k.kategori_adi AS kategori, SUM(i.tutar) AS toplam
    FROM islemler i
    JOIN kategoriler k ON i.kategori_id = k.kategori_id
    JOIN hesaplar h ON i.hesap_id = h.hesap_id
    WHERE h.kullanici_id = %s
      AND k.tur = 'gider'
      AND TO_CHAR(i.tarih, 'YYYY-MM') = %s
    GROUP BY k.kategori_adi
    ORDER BY toplam DESC
    """,
    (KULLANICI_ID, secilen_ay),
)
if kategori_harcama.empty:
    st.info("Bu ay gider kaydı yok.")
else:
    kategori_harcama["toplam"] = kategori_harcama["toplam"].astype(float)
    kategori_harcama["etiket"] = kategori_harcama["toplam"].map(tl)
    temel = alt.Chart(kategori_harcama).encode(
        y=alt.Y("kategori:N", sort="-x", title=None),
        x=alt.X(
            "toplam:Q",
            title="Tutar (₺)",
            scale=alt.Scale(domain=[0, kategori_harcama["toplam"].max() * 1.25]),
        ),
    )
    cubuklar = temel.mark_bar(cornerRadiusEnd=4).encode(
        tooltip=[
            alt.Tooltip("kategori:N", title="Kategori"),
            alt.Tooltip("etiket:N", title="Tutar"),
        ]
    )
    yazilar = temel.mark_text(
        align="left", dx=6, color="#d0d0d0", fontSize=13
    ).encode(text="etiket:N")
    st.altair_chart(
        (cubuklar + yazilar).properties(height=40 * len(kategori_harcama) + 40),
        use_container_width=True,
    )

# ---------------------------------------------------------------
# 4) YENI ISLEM EKLEME FORMU
# ---------------------------------------------------------------
st.subheader("Yeni işlem ekle")
hesaplar = sorgu(
    "SELECT hesap_id, hesap_adi FROM hesaplar WHERE kullanici_id = %s ORDER BY hesap_id",
    (KULLANICI_ID,),
)
kategoriler = sorgu(
    """SELECT kategori_id, kategori_adi, tur FROM kategoriler
       WHERE kullanici_id = %s ORDER BY tur DESC, kategori_adi""",
    (KULLANICI_ID,),
)

with st.form("islem_formu", clear_on_submit=True):
    f1, f2 = st.columns(2)
    hesap_adi = f1.selectbox("Hesap", list(hesaplar["hesap_adi"]))
    kategori_secenekleri = [
        f"{r.kategori_adi} ({r.tur})" for r in kategoriler.itertuples()
    ]
    kategori_etiketi = f2.selectbox("Kategori", kategori_secenekleri)
    tutar = f1.number_input(
        "Tutar (₺)", min_value=0.01, value=None, step=10.0, format="%.2f",
        placeholder="Örn. 250,00",
    )
    tarih = f2.date_input("Tarih", value=date.today(), format="DD.MM.YYYY")
    aciklama = st.text_input("Açıklama (isteğe bağlı)", max_chars=200)
    kaydet = st.form_submit_button("Kaydet")

if kaydet and tutar is None:
    st.error("Lütfen bir tutar girin.")
elif kaydet:
    hesap_id = int(hesaplar.loc[hesaplar["hesap_adi"] == hesap_adi, "hesap_id"].iloc[0])
    secilen = kategoriler.iloc[kategori_secenekleri.index(kategori_etiketi)]
    kategori_id = int(secilen["kategori_id"])
    calistir(
        """INSERT INTO islemler (hesap_id, kategori_id, tutar, tarih, aciklama)
           VALUES (%s, %s, %s, %s, %s)""",
        (hesap_id, kategori_id, tutar, tarih, aciklama or None),
    )
    st.session_state["mesaj"] = f"İşlem kaydedildi: {secilen['kategori_adi']} - {tl(tutar)}"
    st.rerun()

if "mesaj" in st.session_state:
    st.success(st.session_state.pop("mesaj"))

# ---------------------------------------------------------------
# 5) BU AYIN ISLEMLERI
# ---------------------------------------------------------------
st.subheader("Bu ayın işlemleri")
islemler = sorgu(
    """
    SELECT i.tarih AS "Tarih",
           h.hesap_adi AS "Hesap",
           k.kategori_adi AS "Kategori",
           k.tur AS "Tür",
           i.tutar AS "Tutar",
           i.aciklama AS "Açıklama"
    FROM islemler i
    JOIN hesaplar h ON i.hesap_id = h.hesap_id
    JOIN kategoriler k ON i.kategori_id = k.kategori_id
    WHERE h.kullanici_id = %s
      AND TO_CHAR(i.tarih, 'YYYY-MM') = %s
    ORDER BY i.tarih DESC, i.islem_id DESC
    """,
    (KULLANICI_ID, secilen_ay),
)
if islemler.empty:
    st.info("Bu ay işlem yok.")
else:
    islemler["Tutar"] = islemler["Tutar"].astype(float).map(tl)
    st.dataframe(islemler, hide_index=True, width="stretch")
