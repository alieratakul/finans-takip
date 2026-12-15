# Kişisel Finans Takip Uygulaması

PostgreSQL ile geliştirilmiş bir kişisel finans takip veritabanı. Kullanıcıların hesaplarını, gelir ve giderlerini, aylık bütçelerini ve birikim hedeflerini takip etmesini sağlar.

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

## Kurulum

1. pgAdmin'de `finans_takip` adında boş bir veritabanı oluşturun.
2. Query Tool ile `sql/01_veritabani.sql` dosyasını açıp çalıştırın. Tablolar ve örnek veriler oluşur.
3. Raporları görmek için `sql/02_raporlar.sql` dosyasındaki sorguları çalıştırın.

## Klasör Yapısı

```
finans-takip/
├── README.md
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

## Geliştirici

Alier Atakul, Yönetim Bilişim Sistemleri
