"""Hedeflerim sayfasi: birikim hedefleri, ilerleme, para ekleme, yeni hedef."""
import math
from datetime import date

import streamlit as st

from db import calistir, sorgu
from ortak import KULLANICI_ID, tl, yuzde

st.title("🎯 Hedeflerim")

# Bir islemden sonra gosterilecek mesaj (sayfa yenilendikten sonra)
if "hedef_mesaj" in st.session_state:
    st.success(st.session_state.pop("hedef_mesaj"))

hedefler = sorgu(
    """
    SELECT hedef_id, hedef_adi, hedef_tutar, biriken_tutar, son_tarih
    FROM hedefler
    WHERE kullanici_id = %s
    ORDER BY son_tarih NULLS LAST, hedef_id
    """,
    (KULLANICI_ID,),
)

# ---------------------------------------------------------------
# 1) GENEL DURUM
# ---------------------------------------------------------------
if hedefler.empty:
    st.info("Henüz hedef yok. Aşağıdaki formdan ilk hedefini oluşturabilirsin.")
else:
    hedefler["hedef_tutar"] = hedefler["hedef_tutar"].astype(float)
    hedefler["biriken_tutar"] = hedefler["biriken_tutar"].astype(float)

    toplam_hedef = hedefler["hedef_tutar"].sum()
    toplam_biriken = hedefler["biriken_tutar"].sum()
    g1, g2, g3 = st.columns(3)
    g1.metric("Toplam hedef", tl(toplam_hedef))
    g2.metric("Biriken", tl(toplam_biriken))
    g3.metric("Genel ilerleme", yuzde(toplam_biriken / toplam_hedef ))

    st.divider()

    # -----------------------------------------------------------
    # 2) HER HEDEF ICIN BIR KART
    # -----------------------------------------------------------
    sutunlar = st.columns(2)
    for sira, h in enumerate(hedefler.itertuples()):
        kalan = max(h.hedef_tutar - h.biriken_tutar, 0)
        oran = min(h.biriken_tutar / h.hedef_tutar, 1.0) if h.hedef_tutar else 0

        with sutunlar[sira % 2].container(border=True):
            st.markdown(f"#### {h.hedef_adi}")
            st.markdown(f"**{tl(h.biriken_tutar)}** / {tl(h.hedef_tutar)}  ({yuzde(oran)})")
            st.progress(oran)

            # Son tarih ve aylik ne kadar biriktirmek gerektigi
            if kalan == 0:
                st.success("🎉 Hedefe ulaşıldı!")
            elif h.son_tarih is None:
                st.caption(f"Kalan: {tl(kalan)} · Son tarih yok")
            else:
                gun = (h.son_tarih - date.today()).days
                tarih_metni = h.son_tarih.strftime("%d.%m.%Y")
                if gun < 0:
                    st.warning(f"Son tarih ({tarih_metni}) geçti. Kalan: {tl(kalan)}")
                else:
                    ay_sayisi = max(math.ceil(gun / 30), 1)
                    st.caption(
                        f"Kalan: {tl(kalan)} · Son tarih {tarih_metni} ({gun} gün)\n\n"
                        f"Yetişmesi için ayda yaklaşık **{tl(kalan / ay_sayisi)}** biriktirmelisin."
                    )

            # Hedefe para ekleme / cikarma
            with st.popover("💰 Para ekle / çıkar"):
                with st.form(f"para_{h.hedef_id}", clear_on_submit=True):
                    miktar = st.number_input(
                        "Tutar (₺)", min_value=0.01, value=None, step=100.0,
                        format="%.2f", key=f"miktar_{h.hedef_id}",
                    )
                    islem = st.radio(
                        "İşlem", ["Ekle", "Çıkar"], horizontal=True,
                        key=f"islem_{h.hedef_id}",
                    )
                    tamam = st.form_submit_button("Kaydet")
                if tamam:
                    if miktar is None:
                        st.error("Lütfen bir tutar girin.")
                    elif islem == "Çıkar" and miktar > h.biriken_tutar:
                        st.error(f"En fazla {tl(h.biriken_tutar)} çıkarabilirsin.")
                    else:
                        degisim = miktar if islem == "Ekle" else -miktar
                        calistir(
                            """UPDATE hedefler
                               SET biriken_tutar = biriken_tutar + %s
                               WHERE hedef_id = %s AND kullanici_id = %s""",
                            (degisim, int(h.hedef_id), KULLANICI_ID),
                        )
                        fiil = "eklendi" if islem == "Ekle" else "çıkarıldı"
                        st.session_state["hedef_mesaj"] = (
                            f"{h.hedef_adi}: {tl(miktar)} {fiil}."
                        )
                        st.rerun()
            with st.popover("🗑️ Sil"):
                st.write("Bu hedef kalıcı olarak silinecek.")
                if st.button("Evet, sil", key=f"sil_{h.hedef_id}"):
                    calistir(
                        "DELETE FROM hedefler WHERE hedef_id = %s AND kullanici_id = %s",
                        (int(h.hedef_id), KULLANICI_ID),
                    )  
                    st.session_state["hedef_mesaj"] = f"Hedef silindi: {h.hedef_adi}"
                    st.rerun()          

# ---------------------------------------------------------------
# 3) YENI HEDEF FORMU
# ---------------------------------------------------------------
st.subheader("Yeni hedef oluştur")

with st.form("hedef_formu", clear_on_submit=True):
    f1, f2 = st.columns(2)
    hedef_adi = f1.text_input("Hedef adı", max_chars=100, placeholder="Örn. Acil durum fonu")
    hedef_tutar = f2.number_input(
        "Hedef tutar (₺)", min_value=1.0, value=None, step=1000.0, format="%.2f",
        placeholder="Örn. 30.000,00",
    )
    baslangic = f1.number_input(
        "Şu ana kadar biriken (₺)", min_value=0.0, value=0.0, step=100.0, format="%.2f"
    )
    son_tarih = f2.date_input(
        "Son tarih (isteğe bağlı)", value=None, min_value=date.today(), format="DD.MM.YYYY"
    )
    olustur = st.form_submit_button("Hedefi oluştur")

if olustur:
    hedef_adi = hedef_adi.strip()
    if not hedef_adi:
        st.error("Lütfen bir hedef adı yazın.")
    elif hedef_tutar is None:
        st.error("Lütfen hedef tutarını girin.")
    elif baslangic > hedef_tutar:
        st.error("Biriken tutar hedef tutarından büyük olamaz.")
    else:
        calistir(
            """INSERT INTO hedefler (kullanici_id, hedef_adi, hedef_tutar, biriken_tutar, son_tarih)
               VALUES (%s, %s, %s, %s, %s)""",
            (KULLANICI_ID, hedef_adi, hedef_tutar, baslangic, son_tarih),
        )
        st.session_state["hedef_mesaj"] = f"Yeni hedef oluşturuldu: {hedef_adi}"
        st.rerun()
