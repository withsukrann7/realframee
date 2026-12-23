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

import numpy as np
from PIL import Image

from araclar.model_indir import indir
from ortak import Bulgu, FotografHatasi, HazirDegil, Sonuc

KATMAN = json.loads((Path(__file__).parent / "yapay_gorsel_katmani.json").read_text(encoding="utf-8"))
EN_KUCUK_KENAR = 128  # eğitimde bundan küçük fotoğraf kullanılmadı

_kilit = threading.Lock()
_model = None


def yukle():
    """Modeli bir kez yükler. İlk çalıştırmada yaklaşık 1,3 GB indirir."""
    global _model
    with _kilit:
        if _model is None:
            try:
                import timm
                import torch
                from safetensors import safe_open
            except ImportError as hata:
                raise HazirDegil from hata
            dosya = indir()
            goz = timm.create_model("vit_pe_core_large_patch14_336", num_classes=1024).eval().requires_grad_(False)
            with safe_open(dosya, framework="pt") as kayit:
                hedefler = goz.state_dict()
                if set(hedefler) != set(kayit.keys()):
                    raise RuntimeError("Model dosyası beklenen parçaları içermiyor.")
                for ad, hedef in hedefler.items():  # tek tek kopyalamak daha az bellek ister
                    hedef.copy_(kayit.get_tensor(ad))
            _model = goz, torch.tensor(KATMAN["agirlik"], dtype=torch.float32)
    return _model


def hazirla(foto: Image.Image) -> np.ndarray:
    """Eğitimdeki temiz fotoğraflarla aynı işlem. Değişirse sonuçlar bozulur."""
    oran = 1024 / max(foto.size)
    if oran < 1:
        foto = foto.resize((max(1, round(foto.width * oran)), max(1, round(foto.height * oran))), Image.BICUBIC)
    bellek = io.BytesIO()
    foto.save(bellek, "JPEG", quality=95)
    kucuk = Image.open(bellek).convert("RGB").resize((336, 336), Image.BILINEAR)
    # Modelin beklediği biçim: renk kanalı önde, değerler -1 ile 1 arasında
    return np.asarray(kucuk, dtype=np.float32).transpose(2, 0, 1) / 127.5 - 1


def olasilik(foto: Image.Image) -> float:
    """Fotoğrafın yapay olma olasılığı, 0 ile 1 arasında."""
    goz, agirlik = yukle()
    import torch

    with torch.inference_mode():
        ozet = torch.nn.functional.normalize(goz(torch.from_numpy(hazirla(foto))[None]), dim=-1)[0]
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
