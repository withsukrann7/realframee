"""Fotoğraflardaki yüz değiştirme ve sentetik yüz izlerini analiz eder."""

from functools import lru_cache
from pathlib import Path

from PIL import Image

from ortak import Bulgu, FotografHatasi, HazirDegil, Sonuc, yuzde_kutu

MODEL_REPOSU = "ThinothW/DFDS-EfficientNet-B2-Deepfake-Detection-Engine"
MODEL_DOSYASI = "pytorch_model.bin"
GENEL_MODEL_REPOSU = "buildborderless/CommunityForensics-DeepfakeDet-ViT"
INCE_AYARLI_MODEL = Path(__file__).resolve().parents[1] / "modeller" / "gemini-detector"
ONBELLEK_MODEL = Path.home() / ".cache" / "realframe" / "gemini-detector"
MODEL_GUVEN_ESIGI = 0.90
MIN_YUZ_BOYUTU = 50
YUZ_KENAR_PAYI = 20
MODEL_GIRDI_BOYUTU = 260


@lru_cache(maxsize=1)
def _modeli_yukle():
    """Ağırlıkları ve çıkarım araçlarını bir kez yükleyip bellekte tutar."""
    try:
        import torch
        from huggingface_hub import hf_hub_download
        from torchvision import models, transforms
    except ImportError as hata:
        raise HazirDegil from hata

    ag = models.efficientnet_b2(weights=None)
    ag.classifier = torch.nn.Sequential(
        torch.nn.Dropout(0.3),
        torch.nn.Linear(1408, 2),
    )

    try:
        yol = hf_hub_download(repo_id=MODEL_REPOSU, filename=MODEL_DOSYASI)
        # Yalnızca tensör ve temel Python tiplerini yükle; pickle nesnelerini çalıştırma.
        kontrol_noktasi = torch.load(yol, map_location="cpu", weights_only=True)
        ag.load_state_dict(kontrol_noktasi["model_state_dict"])
    except Exception as hata:
        raise HazirDegil from hata

    if torch.cuda.is_available():
        cihaz = torch.device("cuda")
    elif hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
        cihaz = torch.device("mps")
    else:
        cihaz = torch.device("cpu")

    ag.to(cihaz).eval()
    donustur = transforms.Compose(
        [
            transforms.Resize(
                (MODEL_GIRDI_BOYUTU, MODEL_GIRDI_BOYUTU),
                interpolation=transforms.InterpolationMode.BICUBIC,
            ),
            transforms.ToTensor(),
            transforms.Normalize(
                mean=[0.485, 0.456, 0.406],
                std=[0.229, 0.224, 0.225],
            ),
        ]
    )
    return torch, ag, cihaz, donustur


@lru_cache(maxsize=1)
def _yuz_tespit_edici_yukle():
    try:
        from retinaface import RetinaFace
    except ImportError as hata:
        raise HazirDegil from hata
    return RetinaFace


@lru_cache(maxsize=1)
def _genel_modeli_yukle():
    """Genel AI-görsel modelini bir kez indirip bellekte tutar."""
    try:
        from transformers import AutoImageProcessor, AutoModelForImageClassification
    except ImportError as hata:
        raise HazirDegil from hata

    try:
        if (INCE_AYARLI_MODEL / "config.json").is_file():
            model_kaynagi = str(INCE_AYARLI_MODEL)
        elif (ONBELLEK_MODEL / "config.json").is_file():
            model_kaynagi = str(ONBELLEK_MODEL)
        else:
            model_kaynagi = GENEL_MODEL_REPOSU
        isleyici = AutoImageProcessor.from_pretrained(model_kaynagi)
        ag = AutoModelForImageClassification.from_pretrained(model_kaynagi)
    except Exception as hata:
        raise HazirDegil from hata

    ag.eval()
    return ag, isleyici


def _genel_sahte_skoru(foto: Image.Image, torch, cihaz) -> float:
    """Fotoğrafın tamamında AI üretim izlerini arar."""
    ag, isleyici = _genel_modeli_yukle()
    ag.to(cihaz)
    girdiler = isleyici(images=foto.convert("RGB"), return_tensors="pt")
    girdiler = {ad: deger.to(cihaz) for ad, deger in girdiler.items()}
    with torch.inference_mode():
        logits = ag(**girdiler).logits[0]

    # Bu checkpoint tek logit ve sigmoid kullanır; sınıf tabanlı checkpoint
    # gelirse model etiketlerinden fake sınıfını seç.
    if logits.numel() == 1:
        return float(torch.sigmoid(logits[0]).item() * 100)

    olasiliklar = torch.softmax(logits, dim=0)
    etiketler = {int(k): str(v).lower() for k, v in ag.config.id2label.items()}
    fake_sinif = next(
        (i for i, ad in etiketler.items() if "fake" in ad or "artificial" in ad or "synthetic" in ad),
        int(torch.argmax(olasiliklar).item()),
    )
    return float(olasiliklar[fake_sinif].item() * 100)


def _aciklama(skor: float) -> str:
    if skor >= 65:
        return (
            "Yüzde değiştirme veya sentetik yüz izleri bulunmuş olabilir. "
            "Bu model skoru kesin kanıt değildir."
        )
    if skor >= 35:
        return (
            "Model bazı oynama izleri gördü, ancak sonuç belirsiz. "
            "Bu model skoru kesin kanıt değildir."
        )
    return (
        "Model belirgin bir yüz değiştirme izi bulmadı. Bu sonuç, "
        "Photoshop dâhil tüm düzenlemelerin olmadığı anlamına gelmez."
    )


def _suphe_seviyesi(skor: float) -> str:
    if skor >= 65:
        return "Yüksek"
    if skor >= 35:
        return "Orta"
    return "Düşük"


def analiz_et(foto: Image.Image) -> Sonuc:
    """Her tespit edilen yüz için 0-100 arası deepfake olasılık skoru döndürür."""
    try:
        import numpy as np
        import torch
    except ImportError as hata:
        raise HazirDegil from hata

    retinaface = _yuz_tespit_edici_yukle()

    # RetinaFace OpenCV biçiminde BGR bekler; siteye giden fotoğraf RGB kalır.
    rgb = np.asarray(foto.convert("RGB"))
    bgr = np.ascontiguousarray(rgb[:, :, ::-1])
    try:
        tespitler = retinaface.detect_faces(bgr, threshold=MODEL_GUVEN_ESIGI)
    except Exception as hata:
        raise FotografHatasi("Yüzler bu fotoğrafta güvenilir biçimde bulunamadı.") from hata

    if not isinstance(tespitler, dict) or not tespitler:
        raise FotografHatasi("Bu fotoğrafta yüz bulunamadı.")

    try:
        torch, ag, cihaz, donustur = _modeli_yukle()
        genel_skor = _genel_sahte_skoru(foto, torch, cihaz)
    except HazirDegil:
        raise
    except Exception as hata:
        raise FotografHatasi("Model fotoğrafı analiz edemedi. Daha sonra tekrar dene.") from hata

    sonuclar = []
    for tespit in tespitler.values():
        if float(tespit.get("score", 0)) < MODEL_GUVEN_ESIGI:
            continue

        sol, ust, sag, alt = (int(v) for v in tespit["facial_area"])
        genislik, yukseklik = sag - sol, alt - ust
        if genislik < MIN_YUZ_BOYUTU or yukseklik < MIN_YUZ_BOYUTU:
            continue

        x1 = max(0, sol - YUZ_KENAR_PAYI)
        y1 = max(0, ust - YUZ_KENAR_PAYI)
        x2 = min(foto.width, sag + YUZ_KENAR_PAYI)
        y2 = min(foto.height, alt + YUZ_KENAR_PAYI)
        yuz = foto.crop((x1, y1, x2, y2)).convert("RGB")
        tensor = donustur(yuz).unsqueeze(0).to(cihaz)

        with torch.inference_mode():
            olasiliklar = torch.softmax(ag(tensor), dim=1)[0]
        # Model etiketleri: 0 = fake, 1 = real.
        yuz_degistirme_skoru = float(olasiliklar[0].item() * 100)
        # Yüz değiştirme ve bütün görselin AI ile üretilmesi farklı izlerdir.
        # Ekrandaki tek skor, iki dedektörden gelen en yüksek şüphe değeridir.
        skor = max(yuz_degistirme_skoru, genel_skor)
        sira = len(sonuclar) + 1
        sonuclar.append(
            Bulgu(
                ad=f"Yüz {sira}",
                kutu=yuzde_kutu(foto, sol, ust, genislik, yukseklik),
                skor=skor,
                aciklama=(
                    f"Yüz değiştirme modeli: %{yuz_degistirme_skoru:.0f} şüphe. "
                    f"Genel AI-görsel modeli: %{genel_skor:.0f} şüphe. "
                    f"{_aciklama(skor)}"
                ),
                bolgeler=[
                    ("Yüz değiştirme izi", _suphe_seviyesi(yuz_degistirme_skoru)),
                    ("AI ile üretilmiş görsel izi", _suphe_seviyesi(genel_skor)),
                ],
            )
        )

    if not sonuclar:
        raise FotografHatasi("Bu fotoğrafta analiz edilebilecek net bir yüz bulunamadı.")
    return Sonuc(sonuclar=sonuclar)
