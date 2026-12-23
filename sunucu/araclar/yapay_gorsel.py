"""Yapay Zekâ Görsel Analizi.

Hazır PE modeli (Apache 2.0) fotoğrafı 1.024 sayıya çevirir. Kaggle'da eğittiğimiz
karar katmanı bu sayılardan yapay olma olasılığını hesaplar.

Karar katmanı yalnızca ödev içindir: eğitim verisinin lisansı ticari kullanıma
izin vermiyor. Yeni bir katman eğitilince yapay_gorsel_katmani.json değiştirilir.
"""

import io
import json
import threading
from pathlib import Path

from PIL import Image

from ortak import Bulgu, FotografHatasi, HazirDegil, Sonuc

KATMAN = json.loads((Path(__file__).parent / "yapay_gorsel_katmani.json").read_text(encoding="utf-8"))
EN_KUCUK_KENAR = 128  # eğitimde bundan küçük fotoğraf kullanılmadı

_kilit = threading.Lock()
_model = None


def yukle():
    """Modeli bir kez yükler. İlk çalıştırmada yaklaşık 2,7 GB indirir."""
    global _model
    with _kilit:
        if _model is None:
            try:
                import open_clip
                import torch
            except ImportError as hata:
                raise HazirDegil from hata
            tam_model, _, on_isleme = open_clip.create_model_and_transforms(KATMAN["model"])
            goz = tam_model.visual.eval().requires_grad_(False)  # yazı kısmı gerekmiyor
            agirlik = torch.tensor(KATMAN["agirlik"], dtype=torch.float32)
            _model = goz, on_isleme, agirlik
    return _model


def hazirla(foto: Image.Image) -> Image.Image:
    """Eğitimdeki temiz fotoğraflarla aynı işlem. Değişirse sonuçlar bozulur."""
    oran = 1024 / max(foto.size)
    if oran < 1:
        foto = foto.resize((max(1, round(foto.width * oran)), max(1, round(foto.height * oran))), Image.BICUBIC)
    bellek = io.BytesIO()
    foto.save(bellek, "JPEG", quality=95)
    return Image.open(bellek).convert("RGB")


def olasilik(foto: Image.Image) -> float:
    """Fotoğrafın yapay olma olasılığı, 0 ile 1 arasında."""
    goz, on_isleme, agirlik = yukle()
    import torch

    with torch.inference_mode():
        ozet = torch.nn.functional.normalize(goz(on_isleme(hazirla(foto)).unsqueeze(0)), dim=-1)[0]
        return torch.sigmoid(ozet @ agirlik + KATMAN["sabit"]).item()


def aciklama_yaz(skor: float) -> str:
    # Sınırlar js/analiz.js dosyasındakilerle aynı: 35 ve 65
    if skor < 35:
        return "Model bu fotoğrafı eğitimde gördüğü gerçek fotoğraflara daha yakın buldu."
    if skor < 65:
        return "Model kararsız kaldı. Bu sonuca bakarak karar verme, fotoğrafın kaynağını araştır."
    return "Model bu görseli eğitimde gördüğü yapay zekâ üretimi görsellere daha yakın buldu."


def analiz_et(foto: Image.Image) -> Sonuc:
    if min(foto.size) < EN_KUCUK_KENAR:
        raise FotografHatasi(f"Bu fotoğraf çok küçük. Kısa kenarı en az {EN_KUCUK_KENAR} piksel olmalı.")
    if _model is None and _kilit.locked():
        raise FotografHatasi("Model hâlâ yükleniyor. Birkaç dakika sonra yeniden dene.")
    skor = 100 * olasilik(foto)
    return Sonuc(sonuclar=[Bulgu(ad="Görselin tamamı", skor=skor, aciklama=aciklama_yaz(skor))])
