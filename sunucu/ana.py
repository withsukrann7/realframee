"""RealFrame sunucusu: siteyi açar ve fotoğrafları analiz araçlarına gönderir.

Çalıştırmak için proje klasöründe: python sunucu/ana.py
Sonra tarayıcıda: http://localhost:8000
"""

import base64
import io
import threading
from pathlib import Path

import uvicorn
from fastapi import Cookie, FastAPI, HTTPException, UploadFile
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from PIL import Image, ImageOps

from araclar import deepfake, yapay_gorsel
from ortak import FotografHatasi, HazirDegil
from uyelik import analizi_kaydet, yollar

SITE = Path(__file__).resolve().parent.parent
EN_BUYUK_MB = 10
EN_BUYUK_PIKSEL = 50_000_000
ARACLAR = {"deepfake": deepfake.analiz_et, "yapay-gorsel": yapay_gorsel.analiz_et}

app = FastAPI(title="RealFrame")
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1"])
app.include_router(yollar)


def fotografi_ac(ham: bytes) -> Image.Image:
    try:
        foto = Image.open(io.BytesIO(ham), formats=["JPEG", "PNG", "WEBP"])
        if foto.width * foto.height > EN_BUYUK_PIKSEL:
            raise HTTPException(413, "Bu fotoğrafın boyutları çok büyük. Daha küçük bir fotoğraf seç.")
        # Telefonların yan kaydettiği fotoğrafları düzelt
        foto = ImageOps.exif_transpose(foto)
        if foto.mode in ("RGBA", "LA", "P"):  # saydam yerleri beyaz yap
            foto = foto.convert("RGBA")
            foto = Image.alpha_composite(Image.new("RGBA", foto.size, "white"), foto)
        return foto.convert("RGB")
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError):
        raise HTTPException(422, "Bu fotoğraf okunamadı. JPG, PNG veya WEBP bir fotoğraf seç.")


def adrese_cevir(gorsel: Image.Image, bicim: str) -> str:
    """Görseli diske yazmadan sayfaya gönderilebilecek bir adrese çevirir."""
    gorsel = gorsel.copy()
    gorsel.thumbnail((1600, 1600))
    bellek = io.BytesIO()
    gorsel.save(bellek, bicim)
    return f"data:image/{bicim.lower()};base64,{base64.b64encode(bellek.getvalue()).decode()}"


@app.post("/analiz/{arac}")
def analiz(arac: str, gorsel: UploadFile, realframe_oturum: str | None = Cookie(None)):
    if arac not in ARACLAR:
        raise HTTPException(404, "Böyle bir araç yok.")
    ham = gorsel.file.read(EN_BUYUK_MB * 1024 * 1024 + 1)
    if len(ham) > EN_BUYUK_MB * 1024 * 1024:
        raise HTTPException(413, f"Bu dosya {EN_BUYUK_MB} MB sınırını aşıyor.")
    foto = fotografi_ac(ham)
    try:
        sonuc = ARACLAR[arac](foto)
    except HazirDegil:
        raise HTTPException(501, "Bu aracın modeli henüz eklenmedi.")
    except FotografHatasi as hata:
        raise HTTPException(422, str(hata))

    # Birden fazla yüz varsa geçmişe en şüpheli olanın skoru yazılır
    analizi_kaydet(realframe_oturum, gorsel.filename or "fotoğraf", arac, max(b.skor for b in sonuc.sonuclar))

    yanit = {
        "gorsel": adrese_cevir(foto, "JPEG"),
        "sonuclar": [b.model_dump(exclude_none=True) for b in sonuc.sonuclar],
    }
    if sonuc.isi_haritasi is not None:
        yanit["isiHaritasi"] = adrese_cevir(sonuc.isi_haritasi, "PNG")
    return yanit


# Site dosyaları. Yalnızca bu klasörler ve .html sayfaları dışarı açılır.
for klasor in ("css", "js", "gorsel", "fontlar"):
    app.mount(f"/{klasor}", StaticFiles(directory=SITE / klasor))


@app.get("/")
def ana_sayfa():
    return FileResponse(SITE / "index.html")


@app.get("/{sayfa}.html")
def sayfa_ac(sayfa: str):
    dosya = SITE / f"{sayfa}.html"
    if dosya not in SITE.glob("*.html"):
        raise HTTPException(404, "Sayfa bulunamadı.")
    return FileResponse(dosya)


def modeli_hazirla():
    print("Yapay görsel modeli yükleniyor. İlk seferde yaklaşık 1,3 GB indirilir, diskte 640 MB yer kaplar.", flush=True)
    try:
        yapay_gorsel.yukle()
        print("Yapay görsel modeli hazır.", flush=True)
    except HazirDegil:
        print("Yapay görsel modeli için gereken kütüphaneler eksik: python -m pip install -r sunucu/gereksinimler.txt", flush=True)
    except Exception as hata:
        print("Yapay görsel modeli yüklenemedi:", hata, flush=True)


if __name__ == "__main__":
    # Site hemen açılsın diye model arka planda yüklenir
    threading.Thread(target=modeli_hazirla, daemon=True).start()
    uvicorn.run(app, host="127.0.0.1", port=8000)
