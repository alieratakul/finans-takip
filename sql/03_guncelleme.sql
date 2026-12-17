-- =================================================================
-- 03_guncelleme.sql
-- Veritabanini 01_veritabani.sql'in ESKI surumuyle kurduysan
-- bu dosyayi bir kez calistir. Yeni tablolari ekler, mevcut
-- verilerine dokunmaz. (Iki kez calistirilirsa da sorun cikmaz.)
-- =================================================================

-- 1) Hesaplar arasi para aktarimi
CREATE TABLE IF NOT EXISTS transferler (
    transfer_id      SERIAL PRIMARY KEY,
    kaynak_hesap_id  INT NOT NULL REFERENCES hesaplar(hesap_id),
    hedef_hesap_id   INT NOT NULL REFERENCES hesaplar(hesap_id),
    tutar            NUMERIC(12,2) NOT NULL CHECK (tutar > 0),
    tarih            DATE NOT NULL DEFAULT CURRENT_DATE,
    aciklama         VARCHAR(200),
    CHECK (kaynak_hesap_id <> hedef_hesap_id)
);

-- 2) Her ay tekrar eden islem tanimlari
CREATE TABLE IF NOT EXISTS tekrarlayan_islemler (
    tekrar_id    SERIAL PRIMARY KEY,
    hesap_id     INT NOT NULL REFERENCES hesaplar(hesap_id),
    kategori_id  INT NOT NULL REFERENCES kategoriler(kategori_id),
    tutar        NUMERIC(12,2) NOT NULL CHECK (tutar > 0),
    ayin_gunu    INT NOT NULL CHECK (ayin_gunu BETWEEN 1 AND 28),
    aciklama     VARCHAR(200),
    aktif        BOOLEAN NOT NULL DEFAULT TRUE
);

-- 3) Islemler tablosuna "hangi tekrarlayan tanimdan geldi" sutunu
ALTER TABLE islemler
    ADD COLUMN IF NOT EXISTS tekrar_id INT
    REFERENCES tekrarlayan_islemler(tekrar_id) ON DELETE SET NULL;
