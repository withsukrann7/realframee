"""Deepfake Analizi. Model bu dosyaya eklenecek (Şeyma).

Yapılacak iş: analiz_et fonksiyonunun içini doldurmak. Fotoğrafı almak, kontrol
etmek ve sonucu siteye göndermek ana.py dosyasında hazır.

Kurallar:
- Her yüz için bir Bulgu döndür. skor 0 ise gerçek, 100 ise deepfake demektir.
- Fotoğrafta yüz yoksa: raise FotografHatasi("Bu fotoğrafta yüz bulunamadı.")
- Modeli her fotoğrafta yeniden yükleme; bir kez yükleyip sakla.

Örnek dönüş:

    return Sonuc(sonuclar=[
        Bulgu(
            ad="Yüz 1",
            kutu=yuzde_kutu(foto, sol, ust, genislik, yukseklik),
            skor=82,
            aciklama="Model bu yüzde oynama izi buldu.",
        )
    ])
"""

from PIL import Image

from ortak import Bulgu, FotografHatasi, HazirDegil, Sonuc, yuzde_kutu  # noqa: F401


def analiz_et(foto: Image.Image) -> Sonuc:
    raise HazirDegil
