"""Tum sayfalarin ortak kullandigi ayarlar ve fonksiyonlar."""

KULLANICI_ID = 1  # Simdilik tek kullanici (Ahmet Yilmaz)


def tl(tutar):
    """1234.5 -> '1.234,50 ₺' (Turkce para bicimi)."""
    metin = f"{float(tutar):,.2f}"
    metin = metin.replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{metin} ₺"
