"""Veritabani baglantisi ve yardimci fonksiyonlar."""
import pandas as pd
import psycopg2
import streamlit as st


def baglan():
    """secrets.toml'daki bilgilerle PostgreSQL'e baglanir."""
    ayar = st.secrets["veritabani"]
    return psycopg2.connect(
        host=ayar["host"],
        port=ayar["port"],
        dbname=ayar["dbname"],
        user=ayar["user"],
        password=ayar["password"],
    )


def sorgu(sql, parametreler=None):
    """SELECT sorgusu calistirir, sonucu tablo (DataFrame) olarak dondurur."""
    with baglan() as baglanti:
        with baglanti.cursor() as imlec:
            imlec.execute(sql, parametreler)
            sutunlar = [s[0] for s in imlec.description]
            satirlar = imlec.fetchall()
    return pd.DataFrame(satirlar, columns=sutunlar)


def calistir(sql, parametreler=None):
    """INSERT / UPDATE gibi veri degistiren komutlari calistirir."""
    with baglan() as baglanti:
        with baglanti.cursor() as imlec:
            imlec.execute(sql, parametreler)
