-- 04_gorunumler.sql
-- Sik kullanilan sorgulari kaydeden gorunumler (VIEW).
-- 03_guncelleme.sql'den sonra calistirilmalidir.

-- 1) Sadece gelir islemleri (kategori adiyla)
CREATE OR REPLACE VIEW gelir_islemleri AS
SELECT i.tarih, i.tutar, i.aciklama, k.kategori_adi
FROM islemler i
JOIN kategoriler k ON i.kategori_id = k.kategori_id
WHERE k.tur = 'gelir';

-- 2) Her hesabin bakiye bilesenleri
--    guncel bakiye = acilis + gelir - gider + gelen - giden
CREATE OR REPLACE VIEW hesap_bakiyeleri AS
SELECT h.hesap_id,
       h.kullanici_id,
       h.hesap_adi,
       h.hesap_turu,
       h.bakiye AS acilis,
       (SELECT COALESCE(SUM(i.tutar), 0)
          FROM islemler i
          JOIN kategoriler k ON i.kategori_id = k.kategori_id
         WHERE i.hesap_id = h.hesap_id AND k.tur = 'gelir') AS gelir,
       (SELECT COALESCE(SUM(i.tutar), 0)
          FROM islemler i
          JOIN kategoriler k ON i.kategori_id = k.kategori_id
         WHERE i.hesap_id = h.hesap_id AND k.tur = 'gider') AS gider,
       (SELECT COALESCE(SUM(t.tutar), 0)
          FROM transferler t
         WHERE t.hedef_hesap_id = h.hesap_id) AS gelen,
       (SELECT COALESCE(SUM(t.tutar), 0)
          FROM transferler t
         WHERE t.kaynak_hesap_id = h.hesap_id) AS giden,
       (SELECT COUNT(*)
          FROM islemler i
         WHERE i.hesap_id = h.hesap_id) AS islem_sayisi
FROM hesaplar h;