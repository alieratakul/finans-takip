"""Ayarlar sayfasi: kategori yonetimi ve aylik butce limitleri."""
from datetime import date

import streamlit as st

from db import calistir, sorgu
from ortak import KULLANICI_ID, tl

TURLER = {"gider": "🔻 Gider", "gelir": "🔺 Gelir"}
AY_ADLARI = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz",
             "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]

st.title("⚙️ Ayarlar")

if "ayar_mesaj" in st.session_state:
    st.success(st.session_state.pop("ayar_mesaj"))


def kategorileri_getir():
    """Kategoriler ve her birinde kac islem/butce oldugu."""
    return sorgu(
        """
        SELECT k.kategori_id, k.kategori_adi, k.tur,
               (SELECT COUNT(*) FROM islemler i WHERE i.kategori_id = k.kategori_id) AS islem_sayisi,
               (SELECT COUNT(*) FROM butceler b WHERE b.kategori_id = k.kategori_id) AS butce_sayisi
        FROM kategoriler k
        WHERE k.kullanici_id = %s
        ORDER BY k.tur DESC, k.kategori_adi
        """,
        (KULLANICI_ID,),
    )


kategoriler = kategorileri_getir()
sekme_kategori, sekme_butce = st.tabs(["🏷️ Kategoriler", "📅 Bütçeler"])

# ===============================================================
# SEKME 1: KATEGORILER
# ===============================================================
with sekme_kategori:
    for tur in ["gider", "gelir"]:
        st.subheader(TURLER[tur] + " kategorileri")
        grup = kategoriler[kategoriler["tur"] == tur]
        if grup.empty:
            st.caption("Bu türde kategori yok.")
        for k in grup.itertuples():
            s1, s2, s3 = st.columns([4, 1, 1])
            s1.markdown(f"**{k.kategori_adi}**  ·  {k.islem_sayisi} işlem")

            # Adini degistir
            with s2.popover("✏️ Düzenle", use_container_width=True):
                with st.form(f"duzenle_{k.kategori_id}"):
                    yeni_ad = st.text_input("Yeni ad", value=k.kategori_adi, max_chars=50)
                    if st.form_submit_button("Kaydet"):
                        yeni_ad = yeni_ad.strip()
                        ayni_ad = kategoriler[
                            (kategoriler["tur"] == tur)
                            & (kategoriler["kategori_adi"].str.lower() == yeni_ad.lower())
                            & (kategoriler["kategori_id"] != k.kategori_id)
                        ]
                        if not yeni_ad:
                            st.error("Ad boş olamaz.")
                        elif not ayni_ad.empty:
                            st.error("Bu adda bir kategori zaten var.")
                        else:
                            calistir(
                                """UPDATE kategoriler SET kategori_adi = %s
                                   WHERE kategori_id = %s AND kullanici_id = %s""",
                                (yeni_ad, int(k.kategori_id), KULLANICI_ID),
                            )
                            st.session_state["ayar_mesaj"] = (
                                f"'{k.kategori_adi}' adı '{yeni_ad}' olarak değiştirildi."
                            )
                            st.rerun()

            # Sil: islemi olan kategori silinemez (islemler ona bagli)
            with s3.popover("🗑️ Sil", use_container_width=True):
                if k.islem_sayisi > 0:
                    st.warning(
                        f"Bu kategoride {k.islem_sayisi} işlem var, silinemez. "
                        "Önce işlemleri başka kategoriye taşıman ya da silmen gerekir."
                    )
                else:
                    st.write(f"**{k.kategori_adi}** silinsin mi? Bu geri alınamaz.")
                    if k.butce_sayisi > 0:
                        st.caption(f"Bu kategoriye ait {k.butce_sayisi} bütçe kaydı da silinecek.")
                    if st.button("Evet, sil", key=f"sil_{k.kategori_id}", type="primary"):
                        calistir("DELETE FROM butceler WHERE kategori_id = %s",
                                 (int(k.kategori_id),))
                        calistir(
                            "DELETE FROM kategoriler WHERE kategori_id = %s AND kullanici_id = %s",
                            (int(k.kategori_id), KULLANICI_ID),
                        )
                        st.session_state["ayar_mesaj"] = f"Kategori silindi: {k.kategori_adi}"
                        st.rerun()

    st.subheader("Yeni kategori ekle")
    with st.form("kategori_formu", clear_on_submit=True):
        f1, f2 = st.columns([3, 1])
        kategori_adi = f1.text_input("Kategori adı", max_chars=50, placeholder="Örn. Sağlık")
        tur_secimi = f2.selectbox("Tür", list(TURLER), format_func=lambda t: TURLER[t])
        ekle = st.form_submit_button("Kategoriyi ekle")

    if ekle:
        kategori_adi = kategori_adi.strip()
        ayni = kategoriler[
            (kategoriler["tur"] == tur_secimi)
            & (kategoriler["kategori_adi"].str.lower() == kategori_adi.lower())
        ]
        if not kategori_adi:
            st.error("Lütfen bir kategori adı yazın.")
        elif not ayni.empty:
            st.error(f"'{kategori_adi}' adında bir {tur_secimi} kategorisi zaten var.")
        else:
            calistir(
                "INSERT INTO kategoriler (kullanici_id, kategori_adi, tur) VALUES (%s, %s, %s)",
                (KULLANICI_ID, kategori_adi, tur_secimi),
            )
            st.session_state["ayar_mesaj"] = f"Kategori eklendi: {kategori_adi}"
            st.rerun()

# ===============================================================
# SEKME 2: AYLIK BUTCELER
# ===============================================================
with sekme_butce:
    bugun = date.today()
    a1, a2 = st.columns(2)
    yil = a1.selectbox("Yıl", [bugun.year - 1, bugun.year, bugun.year + 1], index=1)
    ay = a2.selectbox("Ay", list(range(1, 13)), index=bugun.month - 1,
                      format_func=lambda a: AY_ADLARI[a - 1])

    gider_kategorileri = kategoriler[kategoriler["tur"] == "gider"]
    mevcut = sorgu(
        """SELECT kategori_id, limit_tutari FROM butceler
           WHERE kullanici_id = %s AND ay = %s AND yil = %s""",
        (KULLANICI_ID, ay, yil),
    )
    limitler = {int(r.kategori_id): float(r.limit_tutari) for r in mevcut.itertuples()}

    if gider_kategorileri.empty:
        st.info("Önce bir gider kategorisi eklemelisin.")
    else:
        st.caption("Limiti 0 bırakılan kategori için bütçe tutulmaz.")
        with st.form(f"butce_formu_{yil}_{ay}"):
            girilen = {}
            for k in gider_kategorileri.itertuples():
                girilen[int(k.kategori_id)] = st.number_input(
                    k.kategori_adi,
                    min_value=0.0,
                    value=limitler.get(int(k.kategori_id), 0.0),
                    step=250.0,
                    format="%.2f",
                    key=f"limit_{yil}_{ay}_{k.kategori_id}",
                )
            toplam = sum(girilen.values())
            kaydet = st.form_submit_button(f"{AY_ADLARI[ay - 1]} {yil} bütçesini kaydet")

        if kaydet:
            for kategori_id, limit in girilen.items():
                if limit > 0:
                    # Varsa guncelle, yoksa ekle (UPSERT)
                    calistir(
                        """INSERT INTO butceler (kullanici_id, kategori_id, ay, yil, limit_tutari)
                           VALUES (%s, %s, %s, %s, %s)
                           ON CONFLICT (kullanici_id, kategori_id, ay, yil)
                           DO UPDATE SET limit_tutari = EXCLUDED.limit_tutari""",
                        (KULLANICI_ID, kategori_id, ay, yil, limit),
                    )
                else:
                    calistir(
                        """DELETE FROM butceler
                           WHERE kullanici_id = %s AND kategori_id = %s AND ay = %s AND yil = %s""",
                        (KULLANICI_ID, kategori_id, ay, yil),
                    )
            st.session_state["ayar_mesaj"] = (
                f"{AY_ADLARI[ay - 1]} {yil} bütçesi kaydedildi (toplam {tl(toplam)})."
            )
            st.rerun()

        # Onceki ayin butcesini bu aya kopyala
        onceki_ay, onceki_yil = (12, yil - 1) if ay == 1 else (ay - 1, yil)
        if st.button(f"↩️ {AY_ADLARI[onceki_ay - 1]} {onceki_yil} bütçesini bu aya kopyala"):
            onceki = sorgu(
                """SELECT kategori_id, limit_tutari FROM butceler
                   WHERE kullanici_id = %s AND ay = %s AND yil = %s""",
                (KULLANICI_ID, onceki_ay, onceki_yil),
            )
            if onceki.empty:
                st.warning(f"{AY_ADLARI[onceki_ay - 1]} {onceki_yil} için kayıtlı bütçe yok.")
            else:
                for r in onceki.itertuples():
                    calistir(
                        """INSERT INTO butceler (kullanici_id, kategori_id, ay, yil, limit_tutari)
                           VALUES (%s, %s, %s, %s, %s)
                           ON CONFLICT (kullanici_id, kategori_id, ay, yil)
                           DO UPDATE SET limit_tutari = EXCLUDED.limit_tutari""",
                        (KULLANICI_ID, int(r.kategori_id), ay, yil, float(r.limit_tutari)),
                    )
                st.session_state["ayar_mesaj"] = (
                    f"{len(onceki)} bütçe kalemi {AY_ADLARI[ay - 1]} {yil} ayına kopyalandı."
                )
                st.rerun()
