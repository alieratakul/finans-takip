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

Streamlit ile hazırlanan web arayüzü dört sayfadan oluşur. Sol menüden sayfalar arasında geçiş yapılır.

### 📊 Özet

- **Aylık özet:** Seçilen ayın geliri, gideri ve net kalan tutarı
- **Bütçe durumu:** Kategori bütçelerinin doluluk çubukları ve aşım uyarısı
- **Kategoriye göre harcama:** Giderlerin grafikle gösterimi
- **Yeni işlem ekle:** Formdan gelir/gider kaydı girme
- **Bu ayın işlemleri:** Tablodan bir işlem seçilerek düzenlenebilir veya (onay ile) silinebilir

![Özet sayfası](ekran-goruntuleri/ozet.png)

### 🏦 Hesaplarım

- Her hesabın güncel bakiyesi: **açılış bakiyesi + gelirler − giderler**
- Toplam varlık, toplam borç (ör. kredi kartı) ve net değer
- Yeni hesap ekleme (banka, nakit, kredi kartı)

![Hesaplarım sayfası](ekran-goruntuleri/hesaplarim.png)

### 🎯 Hedeflerim

- Birikim hedeflerinin ilerleme çubukları ve yüzdeleri
- Son tarihe kalan gün ve hedefe yetişmek için **aylık biriktirilmesi gereken tutar**
- Hedefe para ekleme / çıkarma ve yeni hedef oluşturma

![Hedeflerim sayfası](ekran-goruntuleri/hedeflerim.png)

### ⚙️ Ayarlar

- **Kategoriler:** Ekleme, adını değiştirme ve silme (işlemi olan kategori silinemez)
- **Bütçeler:** Seçilen ay için kategori limitlerini belirleme, önceki ayın bütçesini tek tıkla kopyalama

![Ayarlar sayfası](ekran-goruntuleri/ayarlar.png)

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
├── app.py                  # Ana dosya: sayfa menüsü
├── db.py                   # Veritabanı bağlantısı
├── ortak.py                # Ortak ayarlar ve TL biçimlendirme
├── requirements.txt        # Python kütüphaneleri
├── sayfalar/
│   ├── ozet.py             # Aylık özet, bütçe, grafik, işlemler
│   ├── hesaplarim.py       # Hesap bakiyeleri
│   ├── hedeflerim.py       # Birikim hedefleri
│   └── ayarlar.py          # Kategori ve bütçe yönetimi
├── .streamlit/
│   └── secrets.example.toml  # Örnek bağlantı ayarları
├── sql/
│   ├── 01_veritabani.sql   # Tablolar ve örnek veriler
│   └── 02_raporlar.sql     # Rapor sorguları
├── diyagram/
│   ├── er-diyagrami.png    # ER diyagramı görseli
│   └── er-diyagrami.pgerd  # pgAdmin ERD dosyası
└── ekran-goruntuleri/      # README'deki ekran görüntüleri
```

## Kullanılan Teknolojiler

- PostgreSQL
- pgAdmin 4
- Python 3
- Streamlit, pandas, Altair, psycopg2

## Geliştirici

Alier Atakul, Yönetim Bilişim Sistemleri
