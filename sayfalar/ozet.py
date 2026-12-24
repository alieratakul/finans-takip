"""Ozet sayfasi: aylik gelir/gider, butce durumu, grafik, islem ekleme."""
from datetime import date

import altair as alt
import streamlit as st

from db import calistir, sorgu
from ortak import KULLANICI_ID, tl, yuzde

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

secilen_ay = st.sidebar.selectbox("Ay seçin", aylar)
yil, ay = [int(x) for x in secilen_ay.split("-")]
if ay == 1:
    onceki_ay = f"{yil - 1}-12"
else:
    onceki_ay = f"{yil}-{ay - 1:02d}"

# ---------------------------------------------------------------
# 1) AYLIK OZET
# ---------------------------------------------------------------
st.title(f"Aylık özet: {secilen_ay}")
st.caption(f"Karşılaştırılan ay: {onceki_ay}")

# ---------------------------------------------------------------
# 0) BU AY EKLENMEYI BEKLEYEN TEKRARLAYAN ISLEMLER
#    Aktif tanimlardan, secilen ayda henuz kaydi olusturulmamis olanlar.
#    Gelecek aylar icin gosterilmez.
# ---------------------------------------------------------------
if secilen_ay <= bu_ay:
    bekleyenler = sorgu(
        """
        SELECT t.tekrar_id, t.hesap_id, t.kategori_id, t.tutar, t.ayin_gunu,
               t.aciklama, h.hesap_adi, k.kategori_adi,
               -- Ayni hesap, kategori ve tutarla bu ay elle girilmis bir kayit var mi?
               EXISTS (
                 SELECT 1 FROM islemler i
                 WHERE i.hesap_id = t.hesap_id AND i.kategori_id = t.kategori_id
                   AND i.tutar = t.tutar AND TO_CHAR(i.tarih, 'YYYY-MM') = %s
               ) AS benzeri_var
        FROM tekrarlayan_islemler t
        JOIN hesaplar h ON t.hesap_id = h.hesap_id
        JOIN kategoriler k ON t.kategori_id = k.kategori_id
        WHERE h.kullanici_id = %s
          AND t.aktif
          AND NOT EXISTS (
            SELECT 1 FROM islemler i
            WHERE i.tekrar_id = t.tekrar_id AND TO_CHAR(i.tarih, 'YYYY-MM') = %s
          )
        ORDER BY t.ayin_gunu
        """,
        (secilen_ay, KULLANICI_ID, secilen_ay),
    )
    if not bekleyenler.empty:
        with st.expander(
            f"🔁 Bu ay eklenmeyi bekleyen {len(bekleyenler)} tekrarlayan işlem var",
            expanded=True,
        ):
            secilenler = []
            for b in bekleyenler.itertuples():
                gun = date(yil, ay, int(b.ayin_gunu))
                metin = (
                    f"{gun.strftime('%d.%m.%Y')} · {b.aciklama or b.kategori_adi} · "
                    f"{b.hesap_adi} · {tl(b.tutar)}"
                )
                # Benzer kayit zaten varsa (elle girilmis olabilir) isaretsiz gelsin
                if st.checkbox(metin, value=not b.benzeri_var, key=f"bekleyen_{secilen_ay}_{b.tekrar_id}"):
                    secilenler.append((b, gun))
                if b.benzeri_var:
                    st.caption("↑ Bu ay aynı tutarda benzer bir kayıt zaten var, iki kez eklememeye dikkat.")
            if st.button("Seçilenleri ekle", type="primary", disabled=not secilenler):
                for b, gun in secilenler:
                    calistir(
                        """INSERT INTO islemler
                               (hesap_id, kategori_id, tutar, tarih, aciklama, tekrar_id)
                           VALUES (%s, %s, %s, %s, %s, %s)""",
                        (int(b.hesap_id), int(b.kategori_id), b.tutar, gun,
                         b.aciklama, int(b.tekrar_id)),
                    )
                st.session_state["mesaj"] = f"{len(secilenler)} tekrarlayan işlem eklendi."
                st.rerun()

def ay_toplami(hangi_ay):
    return sorgu(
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
        (KULLANICI_ID, hangi_ay),
    ).iloc[0]

ozet = ay_toplami(secilen_ay)
onceki = ay_toplami(onceki_ay)
gelir, gider = float(ozet["gelir"]), float(ozet["gider"])
onceki_gelir, onceki_gider = float(onceki["gelir"]), float(onceki["gider"])

c1, c2, c3 = st.columns(3)
if onceki_gelir == 0 and onceki_gider == 0:
    c1.metric("Gelir", tl(gelir))
    c2.metric("Gider", tl(gider))
    c3.metric("Net (kalan)", tl(gelir-gider))
else: 
    c1.metric("Gelir", tl(gelir), tl(gelir - onceki_gelir))
    c2.metric("Gider", tl(gider), tl(gider - onceki_gider), delta_color="inverse")
    c3.metric("Net (kalan)", tl(gelir - gider), tl((gelir - gider) - (onceki_gelir - onceki_gider)))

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
    asilan = 0
    yaklasan = 0
    for _, satir in butceler.iterrows():
        limit = float(satir["limit_tutari"])
        harcanan = float(satir["harcanan"])
        oran = harcanan / limit if limit else 0
        etiket = f"**{satir['kategori_adi']}**: {tl(harcanan)} / {tl(limit)}  ({yuzde(oran)})"
        if harcanan > limit:
            st.error(f"⚠️ {etiket}  (bütçe {tl(harcanan - limit)} aşıldı!)")
            asilan += 1
        elif oran >= 0.8:
            st.warning(f"{etiket}  (limite yaklaştın!)")
            yaklasan += 1
        else:
            st.write(etiket)
        st.progress(min(oran, 1.0))
    st.caption(f"{asilan} kategoride limit aşıldı, {yaklasan} kategori limite yaklaştı.")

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
            axis=alt.Axis(labelExpr="replace(format(datum.value, ',.0f'), /,/g, '.')"),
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
# 3b) SON 6 AYIN GELIR-GIDER TRENDI
# ---------------------------------------------------------------
st.subheader("Son 6 ay: gelir ve gider")
trend = sorgu(
    """
    SELECT TO_CHAR(ay_basi, 'YYYY-MM') AS ay,
           COALESCE(SUM(CASE WHEN k.tur = 'gelir' THEN i.tutar END), 0) AS gelir,
           COALESCE(SUM(CASE WHEN k.tur = 'gider' THEN i.tutar END), 0) AS gider
    FROM generate_series(
           (TO_DATE(%s, 'YYYY-MM') - INTERVAL '5 months'),
           TO_DATE(%s, 'YYYY-MM'),
           INTERVAL '1 month'
         ) AS ay_basi
    LEFT JOIN islemler i
      ON DATE_TRUNC('month', i.tarih) = ay_basi
     AND i.hesap_id IN (SELECT hesap_id FROM hesaplar WHERE kullanici_id = %s)
    LEFT JOIN kategoriler k ON i.kategori_id = k.kategori_id
    GROUP BY ay_basi
    ORDER BY ay_basi
    """,
    (secilen_ay, secilen_ay, KULLANICI_ID),
)
trend["gelir"] = trend["gelir"].astype(float)
trend["gider"] = trend["gider"].astype(float)

if (trend["gelir"] + trend["gider"]).sum() == 0:
    st.info("Son 6 ayda işlem yok.")
else:
    # Grafik icin "uzun" tabloya ceviriyoruz: her satir bir ay + tur + tutar
    uzun = trend.melt(id_vars="ay", value_vars=["gelir", "gider"],
                      var_name="tur", value_name="tutar")
    uzun["Tür"] = uzun["tur"].map({"gelir": "Gelir", "gider": "Gider"})
    uzun["etiket"] = uzun["tutar"].map(tl)
    trend_grafik = (
        alt.Chart(uzun)
        .mark_bar(cornerRadiusTopLeft=3, cornerRadiusTopRight=3)
        .encode(
            x=alt.X("ay:N", title=None, axis=alt.Axis(labelAngle=0)),
            xOffset="Tür:N",
            y=alt.Y(
                "tutar:Q", title="Tutar (₺)",
                # 40,000 yerine 40.000 yazsin (Turkce binlik ayraci)
                axis=alt.Axis(labelExpr="replace(format(datum.value, ',.0f'), /,/g, '.')"),
            ),
            color=alt.Color(
                "Tür:N",
                scale=alt.Scale(domain=["Gelir", "Gider"], range=["#4caf7d", "#e5675e"]),
                legend=alt.Legend(orient="top", title=None),
            ),
            tooltip=[
                alt.Tooltip("ay:N", title="Ay"),
                alt.Tooltip("Tür:N"),
                alt.Tooltip("etiket:N", title="Tutar"),
            ],
        )
        .properties(height=300)
    )
    st.altair_chart(trend_grafik, use_container_width=True)

    # Ortalama ve tasarruf orani
    aktif = trend[(trend["gelir"] + trend["gider"]) > 0]
    ort_gelir, ort_gider = aktif["gelir"].mean(), aktif["gider"].mean()
    t1, t2, t3 = st.columns(3)
    t1.metric("Aylık ortalama gelir", tl(ort_gelir))
    t2.metric("Aylık ortalama gider", tl(ort_gider))
    if ort_gelir > 0:
        t3.metric("Tasarruf oranı", yuzde((ort_gelir - ort_gider) / ort_gelir),
                  help="Gelirin ne kadarının harcanmadan kaldığı (işlem olan aylara göre)")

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
# 5) BU AYIN ISLEMLERI (secilebilir tablo)
# ---------------------------------------------------------------
st.subheader("Bu ayın işlemleri")
islemler = sorgu(
    """
    SELECT i.islem_id,
           i.hesap_id,
           i.kategori_id,
           i.tarih AS "Tarih",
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
    # -----------------------------------------------------------
    # ARAMA VE FILTRE
    # -----------------------------------------------------------
    def kucult(metin):
        """Turkce harflere uygun kucuk harf: 'İSTANBUL' -> 'istanbul'."""
        return str(metin).replace("I", "ı").replace("İ", "i").lower()

    a1, a2, a3, a4 = st.columns([2, 1, 1.5, 1.5])
    aranan = a1.text_input("🔎 Açıklamada ara", placeholder="Örn. market")
    tur_filtre = a2.selectbox("Tür", ["Hepsi", "Gelir", "Gider"])
    kategori_filtre = a3.multiselect(
        "Kategori", sorted(islemler["Kategori"].unique()), placeholder="Hepsi"
    )
    hesap_filtre = a4.multiselect(
        "Hesap", sorted(islemler["Hesap"].unique()), placeholder="Hepsi"
    )

    # Filtreleri sirayla uyguluyoruz; bos birakilan filtre hicbir seyi elemez
    filtreli = islemler.copy()
    if aranan.strip():
        filtreli = filtreli[
            filtreli["Açıklama"].fillna("").map(kucult).str.contains(
                kucult(aranan.strip()), regex=False
            )
        ]
    if tur_filtre != "Hepsi":
        filtreli = filtreli[filtreli["Tür"] == tur_filtre.lower()]
    if kategori_filtre:
        filtreli = filtreli[filtreli["Kategori"].isin(kategori_filtre)]
    if hesap_filtre:
        filtreli = filtreli[filtreli["Hesap"].isin(hesap_filtre)]
    filtreli = filtreli.reset_index(drop=True)
    # Filtre degisince tablodaki secim sifirlansin diye tablonun anahtarina ekliyoruz
    filtre_anahtari = f"{aranan}|{tur_filtre}|{','.join(kategori_filtre)}|{','.join(hesap_filtre)}"

    filtre_var = bool(aranan.strip()) or tur_filtre != "Hepsi" or bool(kategori_filtre) or bool(hesap_filtre)
    if filtre_var:
        f_gelir = filtreli.loc[filtreli["Tür"] == "gelir", "Tutar"].astype(float).sum()
        f_gider = filtreli.loc[filtreli["Tür"] == "gider", "Tutar"].astype(float).sum()
        st.caption(
            f"{len(filtreli)} / {len(islemler)} işlem gösteriliyor · "
            f"Gelir: {tl(f_gelir)} · Gider: {tl(f_gider)}"
        )

if not islemler.empty and filtreli.empty:
    st.warning("Aramana uyan işlem yok. Filtreleri değiştirmeyi dene.")
elif not islemler.empty:
    islemler = filtreli  # tablo, duzenleme ve CSV artik filtrelenmis liste ile calisir
    gosterim = islemler.copy()
    gosterim["Tutar"] = gosterim["Tutar"].astype(float).map(tl)
    gosterim["Açıklama"] = gosterim["Açıklama"].fillna("")  # bos aciklama "None" gorunmesin
    b1, b2 = st.columns([3, 1])
    b1.caption("Düzenlemek ya da silmek için tablonun solundaki kutudan bir işlem seç.")

    # CSV olarak indir (utf-8-sig + noktali virgul: Turkce Excel'de duzgun acilir)
    indirilecek = islemler[["Tarih", "Hesap", "Kategori", "Tür", "Tutar", "Açıklama"]].copy()
    indirilecek["Tutar"] = indirilecek["Tutar"].astype(float)
    csv = indirilecek.to_csv(index=False, sep=";", decimal=",", float_format="%.2f").encode("utf-8-sig")
    b2.download_button(
        "⬇️ CSV indir", data=csv, file_name=f"islemler_{secilen_ay}.csv",
        mime="text/csv", use_container_width=True,
    )

    # Islemden sonra secimi temizlemek icin tablonun anahtarini degistiriyoruz
    surum = st.session_state.get("tablo_surum", 0)
    secim = st.dataframe(
        gosterim,
        hide_index=True,
        width="stretch",
        column_order=["Tarih", "Hesap", "Kategori", "Tür", "Tutar", "Açıklama"],
        on_select="rerun",
        selection_mode="single-row",
        key=f"islem_tablosu_{secilen_ay}_{surum}_{filtre_anahtari}",
    )

    # -----------------------------------------------------------
    # 6) SECILEN ISLEMI DUZENLE / SIL
    # -----------------------------------------------------------
    secilen_satirlar = secim["selection"]["rows"]
    if secilen_satirlar:
        s = islemler.iloc[secilen_satirlar[0]]
        islem_id = int(s["islem_id"])

        with st.container(border=True):
            st.markdown(
                f"**Seçilen işlem:** {s['Tarih'].strftime('%d.%m.%Y')} · "
                f"{s['Kategori']} · {tl(s['Tutar'])}"
            )

            with st.form(f"duzenle_{islem_id}"):
                d1, d2 = st.columns(2)
                hesap_idler = list(hesaplar["hesap_id"])
                yeni_hesap = d1.selectbox(
                    "Hesap", hesap_idler,
                    index=hesap_idler.index(s["hesap_id"]),
                    format_func=lambda x: hesaplar.loc[hesaplar["hesap_id"] == x, "hesap_adi"].iloc[0],
                )
                kategori_idler = list(kategoriler["kategori_id"])
                yeni_kategori = d2.selectbox(
                    "Kategori", kategori_idler,
                    index=kategori_idler.index(s["kategori_id"]),
                    format_func=lambda x: kategori_secenekleri[kategori_idler.index(x)],
                )
                yeni_tutar = d1.number_input(
                    "Tutar (₺)", min_value=0.01, value=float(s["Tutar"]), step=10.0, format="%.2f"
                )
                yeni_tarih = d2.date_input("Tarih", value=s["Tarih"], format="DD.MM.YYYY")
                yeni_aciklama = st.text_input(
                    "Açıklama (isteğe bağlı)", value=s["Açıklama"] or "", max_chars=200
                )
                guncelle = st.form_submit_button("💾 Değişiklikleri kaydet", type="primary")

            if guncelle:
                calistir(
                    """UPDATE islemler
                       SET hesap_id = %s, kategori_id = %s, tutar = %s,
                           tarih = %s, aciklama = %s
                       WHERE islem_id = %s""",
                    (int(yeni_hesap), int(yeni_kategori), yeni_tutar,
                     yeni_tarih, yeni_aciklama.strip() or None, islem_id),
                )
                st.session_state["mesaj"] = "İşlem güncellendi."
                st.session_state["tablo_surum"] = surum + 1
                st.rerun()

            # Silme: once onay kutusu isaretlenmeli
            onay = st.checkbox("Bu işlemi silmek istiyorum (geri alınamaz)", key=f"onay_{islem_id}")
            if st.button("🗑️ İşlemi sil", disabled=not onay, key=f"sil_{islem_id}"):
                calistir("DELETE FROM islemler WHERE islem_id = %s", (islem_id,))
                st.session_state["mesaj"] = (
                    f"İşlem silindi: {s['Kategori']} - {tl(s['Tutar'])}"
                )
                st.session_state["tablo_surum"] = surum + 1
                st.rerun()
