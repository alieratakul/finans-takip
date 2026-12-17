"""Hesaplarim sayfasi: hesap bakiyeleri, hesaplar arasi transfer, yeni hesap."""
from datetime import date

import streamlit as st

from db import calistir, sorgu
from ortak import KULLANICI_ID, tl

# Veritabanindaki tur degerleri ve ekranda gorunen adlari
HESAP_TURLERI = {"banka": "🏦 Banka", "nakit": "💵 Nakit", "kredi_karti": "💳 Kredi kartı"}

st.title("🏦 Hesaplarım")

# Bir islemden sonra gosterilecek mesaj (sayfa yenilendikten sonra)
if "hesap_mesaj" in st.session_state:
    st.success(st.session_state.pop("hesap_mesaj"))

# ---------------------------------------------------------------
# 1) HESAPLARIN GUNCEL BAKIYESI
#    guncel bakiye = acilis bakiyesi + gelirler - giderler
#                    + gelen transferler - giden transferler
#    (Her toplam ayri bir alt sorguyla hesaplanir; boylece islem ve
#     transfer satirlari birbirini cogaltmaz.)
# ---------------------------------------------------------------
hesaplar = sorgu(
    """
    SELECT h.hesap_id,
           h.hesap_adi,
           h.hesap_turu,
           h.bakiye AS acilis,
           (SELECT COALESCE(SUM(i.tutar), 0) FROM islemler i
             JOIN kategoriler k ON i.kategori_id = k.kategori_id
             WHERE i.hesap_id = h.hesap_id AND k.tur = 'gelir') AS gelir,
           (SELECT COALESCE(SUM(i.tutar), 0) FROM islemler i
             JOIN kategoriler k ON i.kategori_id = k.kategori_id
             WHERE i.hesap_id = h.hesap_id AND k.tur = 'gider') AS gider,
           (SELECT COALESCE(SUM(t.tutar), 0) FROM transferler t
             WHERE t.hedef_hesap_id = h.hesap_id) AS gelen,
           (SELECT COALESCE(SUM(t.tutar), 0) FROM transferler t
             WHERE t.kaynak_hesap_id = h.hesap_id) AS giden,
           (SELECT COUNT(*) FROM islemler i
             WHERE i.hesap_id = h.hesap_id) AS islem_sayisi
    FROM hesaplar h
    WHERE h.kullanici_id = %s
    ORDER BY h.hesap_id
    """,
    (KULLANICI_ID,),
)

if hesaplar.empty:
    st.info("Henüz hesap yok. Aşağıdaki formdan ilk hesabını ekleyebilirsin.")
else:
    for sutun in ["acilis", "gelir", "gider", "gelen", "giden"]:
        hesaplar[sutun] = hesaplar[sutun].astype(float)
    hesaplar["guncel"] = (
        hesaplar["acilis"] + hesaplar["gelir"] - hesaplar["gider"]
        + hesaplar["gelen"] - hesaplar["giden"]
    )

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
            aciklama = f"Açılış {tl(h.acilis)} · +{tl(h.gelir)} · −{tl(h.gider)}"
            transfer_net = h.gelen - h.giden
            if transfer_net:
                isaret = "+" if transfer_net > 0 else "−"
                aciklama += f" · transfer {isaret}{tl(abs(transfer_net))}"
            st.caption(f"{aciklama} · {h.islem_sayisi} işlem")

# ---------------------------------------------------------------
# 2) HESAPLAR ARASI TRANSFER
#    Ornek: bankadan kredi kartina borc odemesi, bankadan nakit cekme.
#    Transfer gelir/gider degildir; aylik ozeti ve butceyi etkilemez.
# ---------------------------------------------------------------
st.subheader("Hesaplar arası transfer")

if len(hesaplar) < 2:
    st.caption("Transfer yapmak için en az iki hesabın olmalı.")
else:
    hesap_idler = list(hesaplar["hesap_id"])
    hesap_adi_bul = dict(zip(hesaplar["hesap_id"], hesaplar["hesap_adi"]))

    with st.form("transfer_formu", clear_on_submit=True):
        r1, r2 = st.columns(2)
        kaynak = r1.selectbox("Nereden", hesap_idler, format_func=hesap_adi_bul.get)
        # Varsayilan olarak ikinci hesap secili gelsin (ayni hesap olmasin)
        hedef = r2.selectbox("Nereye", hesap_idler, index=1, format_func=hesap_adi_bul.get)
        t_tutar = r1.number_input(
            "Tutar (₺)", min_value=0.01, value=None, step=100.0, format="%.2f",
            placeholder="Örn. 5.000,00",
        )
        t_tarih = r2.date_input("Tarih", value=date.today(), format="DD.MM.YYYY")
        t_aciklama = st.text_input(
            "Açıklama (isteğe bağlı)", max_chars=200, placeholder="Örn. Kart borcu ödemesi"
        )
        aktar = st.form_submit_button("Transferi kaydet")

    if aktar:
        if kaynak == hedef:
            st.error("Kaynak ve hedef hesap aynı olamaz.")
        elif t_tutar is None:
            st.error("Lütfen bir tutar girin.")
        else:
            calistir(
                """INSERT INTO transferler
                       (kaynak_hesap_id, hedef_hesap_id, tutar, tarih, aciklama)
                   VALUES (%s, %s, %s, %s, %s)""",
                (int(kaynak), int(hedef), t_tutar, t_tarih, t_aciklama.strip() or None),
            )
            st.session_state["hesap_mesaj"] = (
                f"Transfer kaydedildi: {hesap_adi_bul[kaynak]} → "
                f"{hesap_adi_bul[hedef]}, {tl(t_tutar)}"
            )
            st.rerun()

    # Son transferler listesi ve silme
    transferler = sorgu(
        """
        SELECT t.transfer_id, t.tarih, hk.hesap_adi AS kaynak,
               hh.hesap_adi AS hedef, t.tutar, t.aciklama
        FROM transferler t
        JOIN hesaplar hk ON t.kaynak_hesap_id = hk.hesap_id
        JOIN hesaplar hh ON t.hedef_hesap_id = hh.hesap_id
        WHERE hk.kullanici_id = %s
        ORDER BY t.tarih DESC, t.transfer_id DESC
        LIMIT 10
        """,
        (KULLANICI_ID,),
    )
    if not transferler.empty:
        with st.expander(f"Son transferler ({len(transferler)})"):
            for t in transferler.itertuples():
                k1, k2 = st.columns([5, 1])
                metin = (
                    f"{t.tarih.strftime('%d.%m.%Y')} · **{t.kaynak} → {t.hedef}** · "
                    f"{tl(t.tutar)}"
                )
                if t.aciklama:
                    metin += f" · {t.aciklama}"
                k1.markdown(metin)
                # Yanlislikla silinmesin diye once kucuk bir onay penceresi acilir
                onay = k2.popover("🗑️ Sil", use_container_width=True)
                onay.caption("Bu transfer silinsin mi?")
                if onay.button("Evet, sil", key=f"transfer_sil_{t.transfer_id}", type="primary"):
                    calistir("DELETE FROM transferler WHERE transfer_id = %s",
                             (int(t.transfer_id),))
                    st.session_state["hesap_mesaj"] = "Transfer silindi."
                    st.rerun()

# ---------------------------------------------------------------
# 3) YENI HESAP EKLEME FORMU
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
