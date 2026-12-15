-- =====================================================
-- Kişisel Finans Takip Uygulaması - Veritabanı Yedeği
-- Oluşturulma: 14.12.2026
-- Kullanım: Boş bir "finans_takip" veritabanında
-- Query Tool ile açıp tamamını çalıştırın.
-- =====================================================

-- 1) TABLOLAR ----------------------------------------

CREATE TABLE kullanicilar (
    kullanici_id   SERIAL PRIMARY KEY,
    ad             VARCHAR(50)  NOT NULL,
    soyad          VARCHAR(50)  NOT NULL,
    eposta         VARCHAR(100) NOT NULL UNIQUE,
    kayit_tarihi   DATE         NOT NULL DEFAULT CURRENT_DATE
);

CREATE TABLE hesaplar (
    hesap_id      SERIAL PRIMARY KEY,
    kullanici_id  INT NOT NULL REFERENCES kullanicilar(kullanici_id),
    hesap_adi     VARCHAR(50) NOT NULL,
    hesap_turu    VARCHAR(20) NOT NULL
                  CHECK (hesap_turu IN ('nakit', 'banka', 'kredi_karti')),
    bakiye        NUMERIC(12,2) NOT NULL DEFAULT 0
);

CREATE TABLE kategoriler (
    kategori_id   SERIAL PRIMARY KEY,
    kullanici_id  INT NOT NULL REFERENCES kullanicilar(kullanici_id),
    kategori_adi  VARCHAR(50) NOT NULL,
    tur           VARCHAR(10) NOT NULL CHECK (tur IN ('gelir', 'gider'))
);

CREATE TABLE islemler (
    islem_id     SERIAL PRIMARY KEY,
    hesap_id     INT NOT NULL REFERENCES hesaplar(hesap_id),
    kategori_id  INT NOT NULL REFERENCES kategoriler(kategori_id),
    tutar        NUMERIC(12,2) NOT NULL CHECK (tutar > 0),
    tarih        DATE NOT NULL DEFAULT CURRENT_DATE,
    aciklama     VARCHAR(200)
);

CREATE TABLE butceler (
    butce_id      SERIAL PRIMARY KEY,
    kullanici_id  INT NOT NULL REFERENCES kullanicilar(kullanici_id),
    kategori_id   INT NOT NULL REFERENCES kategoriler(kategori_id),
    ay            INT NOT NULL CHECK (ay BETWEEN 1 AND 12),
    yil           INT NOT NULL,
    limit_tutari  NUMERIC(12,2) NOT NULL,
    UNIQUE (kullanici_id, kategori_id, ay, yil)
);

CREATE TABLE hedefler (
    hedef_id       SERIAL PRIMARY KEY,
    kullanici_id   INT NOT NULL REFERENCES kullanicilar(kullanici_id),
    hedef_adi      VARCHAR(100) NOT NULL,
    hedef_tutar    NUMERIC(12,2) NOT NULL,
    biriken_tutar  NUMERIC(12,2) NOT NULL DEFAULT 0,
    son_tarih      DATE
);

-- 2) VERİLER (ID'ler orijinal veritabanıyla aynı) ---

INSERT INTO kullanicilar (kullanici_id, ad, soyad, eposta, kayit_tarihi) VALUES
(1, 'AHMET', 'YILMAZ', 'AHMET@mail.com', '2026-12-14');

INSERT INTO hesaplar (hesap_id, kullanici_id, hesap_adi, hesap_turu, bakiye) VALUES
(1, 1, 'Ziraat Maaş Hesabı', 'banka', 15000),
(3, 1, 'Cüzdan', 'nakit', 2000),
(4, 1, 'Bonus Kart', 'kredi_karti', 0);

INSERT INTO kategoriler (kategori_id, kullanici_id, kategori_adi, tur) VALUES
(1, 1, 'Maaş', 'gelir'),
(2, 1, 'Ek Gelir', 'gelir'),
(3, 1, 'Market', 'gider'),
(4, 1, 'Kira', 'gider'),
(5, 1, 'Ulaşım', 'gider'),
(6, 1, 'Eğlence', 'gider'),
(7, 1, 'Faturalar', 'gider');

INSERT INTO islemler (islem_id, hesap_id, kategori_id, tutar, tarih, aciklama) VALUES
(1, 1, 1, 35000, '2026-11-01', 'Kasım maaşı'),
(2, 1, 4, 12000, '2026-11-03', 'Kasım kirası'),
(3, 4, 3, 2350.50, '2026-11-08', 'Haftalık market'),
(4, 3, 5, 600, '2026-11-10', 'İstanbulkart dolum'),
(5, 1, 7, 1450, '2026-11-15', 'Elektrik ve su'),
(6, 4, 6, 900, '2026-11-22', 'Sinema ve yemek'),
(7, 4, 3, 1800, '2026-11-25', 'Market alışverişi'),
(8, 1, 1, 35000, '2026-12-01', 'Aralık maaşı'),
(9, 1, 4, 12000, '2026-12-03', 'Aralık kirası'),
(10, 4, 3, 3100, '2026-12-05', 'Haftalık market'),
(11, 3, 5, 750, '2026-12-07', 'İstanbulkart dolum'),
(12, 1, 2, 4000, '2026-12-09', 'Freelance iş'),
(13, 4, 6, 2200, '2026-12-12', 'Konser bileti'),
(14, 1, 7, 1900, '2026-12-13', 'Doğalgaz faturası');

INSERT INTO butceler (butce_id, kullanici_id, kategori_id, ay, yil, limit_tutari) VALUES
(1, 1, 3, 12, 2026, 5000),
(2, 1, 5, 12, 2026, 1000),
(3, 1, 6, 12, 2026, 1500);

INSERT INTO hedefler (hedef_id, kullanici_id, hedef_adi, hedef_tutar, biriken_tutar, son_tarih) VALUES
(1, 1, 'Tatil fonu', 50000, 12000, '2027-06-30'),
(2, 1, 'Yeni laptop', 40000, 8000, '2027-03-01');

-- 3) SAYAÇLARI GÜNCELLE (yeni kayıtlar doğru numaradan devam etsin)

SELECT setval('kullanicilar_kullanici_id_seq', (SELECT MAX(kullanici_id) FROM kullanicilar));
SELECT setval('hesaplar_hesap_id_seq',         (SELECT MAX(hesap_id)     FROM hesaplar));
SELECT setval('kategoriler_kategori_id_seq',   (SELECT MAX(kategori_id)  FROM kategoriler));
SELECT setval('islemler_islem_id_seq',         (SELECT MAX(islem_id)     FROM islemler));
SELECT setval('butceler_butce_id_seq',         (SELECT MAX(butce_id)     FROM butceler));
SELECT setval('hedefler_hedef_id_seq',         (SELECT MAX(hedef_id)     FROM hedefler));
