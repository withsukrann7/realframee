"""Genel AI-görsel dedektörünü projeye ait etiketli fotoğraflarla ince ayarlar.

Veri klasörleri sunucu/egitim_verisi/{train,validation,test}/{gercek,ai_uretilmis}
şeklinde olmalıdır. Test klasörü eğitim veya eşik seçimi için kullanılmaz.
"""

import json
import random
from pathlib import Path

import torch
from PIL import Image, UnidentifiedImageError
from torch.utils.data import DataLoader, Dataset
from transformers import AutoImageProcessor, AutoModelForImageClassification

MODEL_REPOSU = "buildborderless/CommunityForensics-DeepfakeDet-ViT"
PROJE = Path(__file__).resolve().parent
VERI = PROJE / "egitim_verisi"
CIKTI = Path.home() / ".cache" / "realframe" / "gemini-detector"
UZANTILAR = {".jpg", ".jpeg", ".png", ".webp"}
ETIKET = {"gercek": 0, "ai_uretilmis": 1}
TOHUM = 42
DONEM = 8
YIGIN = 2
OGRENME_HIZI = 2e-5


class Fotograflar(Dataset):
    def __init__(self, kok: Path, isleyici):
        self.ornekler = []
        self.isleyici = isleyici
        for klasor, etiket in ETIKET.items():
            dizin = kok / klasor
            yollar = sorted(
                yol for yol in dizin.rglob("*") if yol.is_file() and yol.suffix.lower() in UZANTILAR
            ) if dizin.exists() else []
            self.ornekler.extend((yol, etiket) for yol in yollar)

        sayilar = {etiket: sum(y == etiket for _, y in self.ornekler) for etiket in ETIKET.values()}
        if not all(sayilar.values()):
            raise ValueError(
                f"{kok} içinde hem gercek hem ai_uretilmis fotoğraflar olmalı; "
                f"bulunan sayılar: gerçek={sayilar[0]}, AI={sayilar[1]}"
            )

    def __len__(self):
        return len(self.ornekler)

    def __getitem__(self, sira):
        yol, etiket = self.ornekler[sira]
        try:
            with Image.open(yol) as foto:
                girdi = self.isleyici(images=foto.convert("RGB"), return_tensors="pt")
        except (OSError, UnidentifiedImageError) as hata:
            raise ValueError(f"Fotoğraf okunamadı: {yol}") from hata
        return girdi["pixel_values"][0], torch.tensor(etiket, dtype=torch.float32)


def cihaz_sec(torch):
    if torch.cuda.is_available():
        return torch.device("cuda")
    if hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
        return torch.device("mps")
    return torch.device("cpu")


def skorlar(model, loader, cihaz):
    olasiliklar, etiketler = [], []
    model.eval()
    with torch.inference_mode():
        for pikseller, etiket in loader:
            logit = model(pixel_values=pikseller.to(cihaz)).logits.reshape(-1)
            olasiliklar.extend(torch.sigmoid(logit).cpu().tolist())
            etiketler.extend(etiket.int().tolist())
    return olasiliklar, etiketler


def esik_sec(olasiliklar, etiketler):
    """Doğrulama kümesinde dengeli doğruluğu en yüksek eşiği seçer."""
    en_iyi = (-1.0, 0.5)
    for adim in range(5, 96):
        esik = adim / 100
        dogru_gercek = sum(y == 0 and p < esik for p, y in zip(olasiliklar, etiketler))
        dogru_ai = sum(y == 1 and p >= esik for p, y in zip(olasiliklar, etiketler))
        gercek_sayisi = sum(y == 0 for y in etiketler)
        ai_sayisi = sum(y == 1 for y in etiketler)
        dengeli = 0.5 * (dogru_gercek / gercek_sayisi + dogru_ai / ai_sayisi)
        if (dengeli, -abs(esik - 0.5)) > (en_iyi[0], -abs(en_iyi[1] - 0.5)):
            en_iyi = (dengeli, esik)
    return en_iyi[1]


def metrikler(olasiliklar, etiketler, esik):
    gercek_sayisi = sum(y == 0 for y in etiketler)
    ai_sayisi = sum(y == 1 for y in etiketler)
    gercek_dogru = sum(y == 0 and p < esik for p, y in zip(olasiliklar, etiketler))
    ai_dogru = sum(y == 1 and p >= esik for p, y in zip(olasiliklar, etiketler))
    toplam = len(etiketler)
    return {
        "esik": round(esik, 4),
        "dogruluk": round((gercek_dogru + ai_dogru) / toplam, 4),
        "gercekleri_dogru_bulma": round(gercek_dogru / gercek_sayisi, 4),
        "ai_gorselleri_dogru_bulma": round(ai_dogru / ai_sayisi, 4),
        "ornek_sayisi": toplam,
    }


def main():
    random.seed(TOHUM)
    torch.manual_seed(TOHUM)
    cihaz = cihaz_sec(torch)
    print(f"Cihaz: {cihaz}")

    isleyici = AutoImageProcessor.from_pretrained(MODEL_REPOSU)
    model = AutoModelForImageClassification.from_pretrained(MODEL_REPOSU)
    egitim = Fotograflar(VERI / "train", isleyici)
    dogrulama = Fotograflar(VERI / "validation", isleyici)
    test = Fotograflar(VERI / "test", isleyici)
    egitim_yukleyici = DataLoader(egitim, batch_size=YIGIN, shuffle=True, num_workers=0)
    dogrulama_yukleyici = DataLoader(dogrulama, batch_size=YIGIN, shuffle=False, num_workers=0)
    test_yukleyici = DataLoader(test, batch_size=YIGIN, shuffle=False, num_workers=0)

    model.to(cihaz)
    etiket_sayilari = [sum(y == hedef for _, y in egitim.ornekler) for hedef in (0, 1)]
    pozitif_agirligi = torch.tensor([etiket_sayilari[0] / etiket_sayilari[1]], device=cihaz)
    kayip_fonksiyonu = torch.nn.BCEWithLogitsLoss(pos_weight=pozitif_agirligi)
    optimizer = torch.optim.AdamW(model.parameters(), lr=OGRENME_HIZI, weight_decay=0.01)

    en_iyi_dogruluk = -1.0
    en_iyi_durum = None
    sabir = 0
    for donem in range(1, DONEM + 1):
        model.train()
        toplam_kayip = 0.0
        for pikseller, etiket in egitim_yukleyici:
            pikseller, etiket = pikseller.to(cihaz), etiket.to(cihaz)
            optimizer.zero_grad(set_to_none=True)
            logit = model(pixel_values=pikseller).logits.reshape(-1)
            kayip = kayip_fonksiyonu(logit, etiket)
            kayip.backward()
            optimizer.step()
            toplam_kayip += float(kayip.item())

        dogrulama_olasiliklari, dogrulama_etiketleri = skorlar(model, dogrulama_yukleyici, cihaz)
        gecici_esik = esik_sec(dogrulama_olasiliklari, dogrulama_etiketleri)
        dogrulama_sonucu = metrikler(dogrulama_olasiliklari, dogrulama_etiketleri, gecici_esik)
        print(
            f"Tur {donem}/{DONEM} · kayıp {toplam_kayip / len(egitim_yukleyici):.4f} · "
            f"doğrulama dengeli doğruluk {0.5 * (dogrulama_sonucu['gercekleri_dogru_bulma'] + dogrulama_sonucu['ai_gorselleri_dogru_bulma']):.3f}"
        )

        dengeli_dogruluk = 0.5 * (
            dogrulama_sonucu["gercekleri_dogru_bulma"] + dogrulama_sonucu["ai_gorselleri_dogru_bulma"]
        )
        if dengeli_dogruluk > en_iyi_dogruluk:
            en_iyi_dogruluk = dengeli_dogruluk
            en_iyi_durum = {ad: deger.detach().cpu().clone() for ad, deger in model.state_dict().items()}
            sabir = 0
        else:
            sabir += 1
            if sabir >= 3:
                break

    if en_iyi_durum is None:
        raise RuntimeError("Eğitimde geçerli model durumu üretilemedi.")
    model.load_state_dict(en_iyi_durum)

    dogrulama_olasiliklari, dogrulama_etiketleri = skorlar(model, dogrulama_yukleyici, cihaz)
    esik = esik_sec(dogrulama_olasiliklari, dogrulama_etiketleri)
    test_olasiliklari, test_etiketleri = skorlar(model, test_yukleyici, cihaz)
    test_sonucu = metrikler(test_olasiliklari, test_etiketleri, esik)

    CIKTI.mkdir(parents=True, exist_ok=True)
    model.save_pretrained(CIKTI, safe_serialization=True)
    isleyici.save_pretrained(CIKTI)
    rapor = {
        "model": MODEL_REPOSU,
        "siniflar": ETIKET,
        "dogrulama_esigi": esik,
        "egitim_ornegi": len(egitim),
        "dogrulama_ornegi": len(dogrulama),
        "test_sonucu": test_sonucu,
        "not": "Test kümesi eğitim ve eşik seçiminde kullanılmadı.",
    }
    (CIKTI / "egitim_raporu.json").write_text(json.dumps(rapor, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Model kaydedildi: {CIKTI}")
    print(f"Test sonucu: {json.dumps(test_sonucu, ensure_ascii=False)}")


if __name__ == "__main__":
    main()
