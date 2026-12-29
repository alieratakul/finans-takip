# Kişisel Finans Takip Uygulaması

PostgreSQL ve Python (Streamlit) ile geliştirilmiş bir kişisel finans takip uygulaması. Kullanıcıların hesaplarını, gelir ve giderlerini, hesaplar arası para aktarımlarını, her ay tekrar eden ödemelerini, aylık bütçelerini ve birikim hedeflerini takip etmesini sağlar.

Arnavutköy Belediyesi Bilgi İşlem Müdürlüğü stajı kapsamında hazırlanmıştır.

## Veritabanı Tasarımı

### Kavramsal model

Sistemdeki varlıklar, aralarındaki ilişkiler ve kardinaliteler. Varlıkların nitelikleri, ilişkilerin açıklamaları ve iş kuralları için: **[docs/kavramsal-model.md](docs/kavramsal-model.md)**

![Kavramsal model](diyagram/kavramsal-model.png)

### ER diyagramı

Kavramsal modelin PostgreSQL tablolarına dönüştürülmüş hâli: tablolar, sütunlar, birincil (PK) ve yabancı (FK) anahtarlar.

![ER Diyagramı](diyagram/er-diyagrami.png)

## Tablolar

| Tablo | Açıklama |
|---|---|
| `kullanicilar` | Uygulamayı kullanan kişiler |
| `hesaplar` | Kullanıcının nakit, banka ve kredi kartı hesapları |
| `kategoriler` | Gelir ve gider kategorileri (Maaş, Market, Kira vb.) |
| `islemler` | Her bir gelir veya gider kaydı |
| `transferler` | Kullanıcının kendi hesapları arasındaki para aktarımları (ör. kart borcu ödeme) |
| `tekrarlayan_islemler` | Her ay tekrar eden işlemlerin tanımı (kira, maaş, fatura) |
| `butceler` | Kategori bazında aylık harcama limitleri |
| `hedefler` | Birikim hedefleri (tatil fonu, laptop vb.) |

## Raporlar

`sql/02_raporlar.sql` dosyasında dört rapor sorgusu bulunur:

1. **Kategoriye göre aylık giderler:** Hangi kategoriye ne kadar harcandığı
2. **Aylık gelir-gider özeti:** Her ay için gelir, gider ve aradaki fark
3. **Bütçe durumu:** Her kategoride limit, harcanan, kalan tutar ve bütçenin aşılıp aşılmadığı
4. **Hesap bakiyeleri:** Gelir, gider ve transferlerle hesaplanan güncel bakiye

## Arayüz

Streamlit ile hazırlanan web arayüzü dört sayfadan oluşur. Sol menüden sayfalar arasında geçiş yapılır.

### 📊 Özet

- **Tekrarlayan işlemler:** O ay henüz eklenmemiş kira, maaş gibi tekrarlayan işlemler sayfanın üstünde listelenir, seçilenler tek tıkla eklenir
- **Aylık özet:** Seçilen ayın geliri, gideri ve net kalan tutarı
- **Bütçe durumu:** Kategori bütçelerinin doluluk çubukları ve aşım uyarısı
- **Kategoriye göre harcama:** Giderlerin grafikle gösterimi
- **Yeni işlem ekle:** Formdan gelir/gider kaydı girme
- **Bu ayın işlemleri:** Tablodan bir işlem seçilerek düzenlenebilir veya (onay ile) silinebilir

![Özet sayfası](ekran-goruntuleri/ozet.png)

![Bekleyen tekrarlayan işlemler](ekran-goruntuleri/ozet-tekrarlayan.png)

### 🏦 Hesaplarım

- Her hesabın güncel bakiyesi: **açılış bakiyesi + gelirler − giderler + gelen transferler − giden transferler**
- Toplam varlık, toplam borç (ör. kredi kartı) ve net değer
- **Hesaplar arası transfer:** Bir hesaptan diğerine para aktarma (ör. bankadan kredi kartı borcunu ödeme, nakit çekme). Transfer gelir ya da gider sayılmaz, aylık özeti ve bütçeyi etkilemez. Son transferler listelenir ve silinebilir.
- Yeni hesap ekleme (banka, nakit, kredi kartı)

![Hesaplarım sayfası](ekran-goruntuleri/hesaplarim.png)

![Hesaplar arası transfer](ekran-goruntuleri/transfer.png)

### 🎯 Hedeflerim

- Birikim hedeflerinin ilerleme çubukları ve yüzdeleri
- Son tarihe kalan gün ve hedefe yetişmek için **aylık biriktirilmesi gereken tutar**
- Hedefe para ekleme / çıkarma ve yeni hedef oluşturma

![Hedeflerim sayfası](ekran-goruntuleri/hedeflerim.png)

### ⚙️ Ayarlar

- **Kategoriler:** Ekleme, adını değiştirme ve silme (işlemi olan kategori silinemez)
- **Bütçeler:** Seçilen ay için kategori limitlerini belirleme, önceki ayın bütçesini tek tıkla kopyalama
- **Tekrarlayan işlemler:** Her ay aynı gün tekrar eden işlemleri (kira, maaş, fatura) tanımlama, durdurma/devam ettirme ve silme

![Ayarlar sayfası](ekran-goruntuleri/ayarlar.png)

![Tekrarlayan işlemler](ekran-goruntuleri/tekrarlayan.png)

## Kurulum

1. pgAdmin'de `finans_takip` adında boş bir veritabanı oluşturun.
2. Query Tool ile `sql/01_veritabani.sql` dosyasını açıp çalıştırın. Tablolar ve örnek veriler oluşur.
3. `sql/04_gorunumler.sql` dosyasını çalıştırın. Uygulamanın kullandığı `hesap_bakiyeleri` görünümünü (VIEW) oluşturur; bu adım atlanırsa Hesaplarım sayfası açılmaz.
4. Raporları görmek için `sql/02_raporlar.sql` dosyasındaki sorguları çalıştırın.

> **Veritabanını daha önce kurduysanız:** önce `sql/03_guncelleme.sql`, ardından `sql/04_gorunumler.sql` dosyasını bir kez çalıştırın. Mevcut verilerinize dokunmadan `transferler` ve `tekrarlayan_islemler` tablolarını ve `hesap_bakiyeleri` görünümünü ekler.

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
│   ├── 02_raporlar.sql     # Rapor sorguları
│   ├── 03_guncelleme.sql   # Eski kurulumlara yeni tabloları ekler
│   └── 04_gorunumler.sql   # Görünümler (VIEW): hesap bakiyeleri
├── docs/
│   └── kavramsal-model.md  # Varlıklar, ilişkiler ve iş kuralları
├── diyagram/
│   ├── kavramsal-model.png # Kavramsal model görseli
│   ├── kavramsal-model.dot # Kavramsal modelin kaynağı (Graphviz)
│   ├── er-diyagrami.png    # ER diyagramı görseli
│   ├── er-diyagrami.mmd    # ER diyagramının kaynağı (Mermaid)
│   └── er-diyagrami.pgerd  # pgAdmin ERD dosyası (ilk sürüm, 6 tablo)
└── ekran-goruntuleri/      # README'deki ekran görüntüleri
```

## Kullanılan Teknolojiler

- PostgreSQL
- pgAdmin 4
- Graphviz ve Mermaid (diyagramlar)
- Python 3
- Streamlit, pandas, Altair, psycopg2

## Geliştirici

Alier Atakul, Yönetim Bilişim Sistemleri
