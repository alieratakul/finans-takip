
SELECT k.kategori_adi,
       SUM(i.tutar) AS toplam
FROM islemler i
JOIN kategoriler k
  ON i.kategori_id = k.kategori_id
WHERE k.tur = 'gider'
  AND i.tarih BETWEEN '2026-12-01'
                  AND '2026-12-31'
GROUP BY k.kategori_adi
ORDER BY toplam DESC;


SELECT TO_CHAR(i.tarih, 'YYYY-MM') AS ay,
  SUM(CASE WHEN k.tur = 'gelir'
      THEN i.tutar ELSE 0 END) AS gelir,
  SUM(CASE WHEN k.tur = 'gider'
      THEN i.tutar ELSE 0 END) AS gider,
  SUM(CASE WHEN k.tur = 'gelir'
      THEN i.tutar ELSE -i.tutar END) AS fark
FROM islemler i
JOIN kategoriler k
  ON i.kategori_id = k.kategori_id
GROUP BY ay
ORDER BY ay;


SELECT k.kategori_adi,
b.limit_tutari,
COALESCE(SUM(i.tutar), 0) AS harcanan,
b.limit_tutari
-COALESCE(SUM(i.tutar), 0) AS kalan,
CASE
WHEN COALESCE(SUM(i.tutar), 0)
> b.limit_tutari
THEN 'AŞILDI'
ELSE 'Normal'
END AS durum
FROM butceler b
JOIN kategoriler k 
ON b.kategori_id = k.kategori_id
LEFT JOIN islemler i
ON i.kategori_id = k.kategori_id
AND EXTRACT(MONTH FROM i.tarih) = b.ay
AND EXTRACT(YEAR FROM i.tarih) = b.yil
GROUP BY k.kategori_adi, b.limit_tutari
ORDER BY kalan;

-- 4) Hesap bakiyeleri
--    guncel bakiye = acilis + gelirler - giderler + gelen transfer - giden transfer
SELECT h.hesap_adi,
       h.hesap_turu,
       h.bakiye AS acilis,
       h.bakiye
       + (SELECT COALESCE(SUM(CASE WHEN k.tur = 'gelir' THEN i.tutar ELSE -i.tutar END), 0)
            FROM islemler i
            JOIN kategoriler k ON i.kategori_id = k.kategori_id
           WHERE i.hesap_id = h.hesap_id)
       + (SELECT COALESCE(SUM(t.tutar), 0) FROM transferler t
           WHERE t.hedef_hesap_id = h.hesap_id)
       - (SELECT COALESCE(SUM(t.tutar), 0) FROM transferler t
           WHERE t.kaynak_hesap_id = h.hesap_id) AS guncel_bakiye
FROM hesaplar h
ORDER BY h.hesap_id;
