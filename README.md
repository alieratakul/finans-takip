# Kişisel Finans Takip Uygulaması

PostgreSQL ve Python (Streamlit) ile geliştirilmiş bir kişisel finans takip uygulaması. Kullanıcıların hesaplarını, gelir ve giderlerini, aylık bütçelerini ve birikim hedeflerini takip etmesini sağlar.

Arnavutköy Belediyesi Bilgi İşlem Müdürlüğü stajı kapsamında hazırlanmıştır.

## ER Diyagramı

![ER Diyagramı](diyagram/er-diyagrami.png)

## Tablolar

| Tablo | Açıklama |
|---|---|
| `kullanicilar` | Uygulamayı kullanan kişiler |
| `hesaplar` | Kullanıcının nakit, banka ve kredi kartı hesapları |
| `kategoriler` | Gelir ve gider kategorileri (Maaş, Market, Kira vb.) |
| `islemler` | Her bir gelir veya gider kaydı |
| `butceler` | Kategori bazında aylık harcama limitleri |
| `hedefler` | Birikim hedefleri (tatil fonu, laptop vb.) |

## Raporlar

`sql/02_raporlar.sql` dosyasında üç rapor sorgusu bulunur:

1. **Kategoriye göre aylık giderler:** Hangi kategoriye ne kadar harcandığı
2. **Aylık gelir-gider özeti:** Her ay için gelir, gider ve aradaki fark
3. **Bütçe durumu:** Her kategoride limit, harcanan, kalan tutar ve bütçenin aşılıp aşılmadığı

## Arayüz

Streamlit ile hazırlanan web arayüzünde şunlar bulunur:

- **Aylık özet:** Seçilen ayın geliri, gideri ve net kalan tutarı
- **Bütçe durumu:** Kategori bütçelerinin doluluk çubukları ve aşım uyarısı
- **Kategoriye göre harcama:** Giderlerin grafikle gösterimi
- **Yeni işlem ekle:** Formdan gelir/gider kaydı girme
- **Bu ayın işlemleri:** Seçilen aydaki tüm işlemlerin listesi

## Kurulum

1. pgAdmin'de `finans_takip` adında boş bir veritabanı oluşturun.
2. Query Tool ile `sql/01_veritabani.sql` dosyasını açıp çalıştırın. Tablolar ve örnek veriler oluşur.
3. Raporları görmek için `sql/02_raporlar.sql` dosyasındaki sorguları çalıştırın.

### Arayüzü çalıştırma

```bash
cd finans-takip
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .streamlit/secrets.example.toml .streamlit/secrets.toml
```

`.streamlit/secrets.toml` dosyasına kendi PostgreSQL şifrenizi yazın, ardından:

```bash
streamlit run app.py
```

Uygulama tarayıcıda `http://localhost:8501` adresinde açılır.

## Klasör Yapısı

```
finans-takip/
├── README.md
├── app.py                  # Streamlit arayüzü
├── db.py                   # Veritabanı bağlantısı
├── requirements.txt        # Python kütüphaneleri
├── .streamlit/
│   └── secrets.example.toml  # Örnek bağlantı ayarları
├── sql/
│   ├── 01_veritabani.sql   # Tablolar ve örnek veriler
│   └── 02_raporlar.sql     # Rapor sorguları
└── diyagram/
    ├── er-diyagrami.png    # ER diyagramı görseli
    └── er-diyagrami.pgerd  # pgAdmin ERD dosyası
```

## Kullanılan Teknolojiler

- PostgreSQL
- pgAdmin 4
- Python 3
- Streamlit, pandas, Altair, psycopg2

## Geliştirici

Alier Atakul, Yönetim Bilişim Sistemleri
