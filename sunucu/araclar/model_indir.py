"""PE modelinin yalnızca görüntü kısmını indirir.

Hazır dosya 2,7 GB. Yarısı bize gerekmeyen yazı kısmı, bu yüzden dosyanın yalnızca
görüntü bölümünü istiyoruz ve sayıları yarı boyutta saklıyoruz. Diskte yaklaşık
640 MB yer kaplar.
"""

import json
import os
import shutil
import struct
import time
import urllib.request
from pathlib import Path

import numpy as np

ADRES = (
    "https://huggingface.co/timm/PE-Core-L-14-336/resolve/"
    "8eff41b3f687e50a323662c2dda5eb3588c6dd35/open_clip_model.safetensors"
)
ON_EK = "visual.trunk."
# Proje klasörüne koymuyoruz: orası OneDrive ve GitHub ile eşitleniyor
DOSYA = Path.home() / ".cache" / "realframe" / "pe_goruntu_yarim.safetensors"
PARCA = 32 * 1024 * 1024


def _aralik_oku(bas: int, son: int) -> bytes:
    """Dosyanın bas ile son arasındaki kısmını indirir, bağlantı koparsa yeniden dener."""
    for deneme in range(5):
        try:
            istek = urllib.request.Request(ADRES, headers={"Range": f"bytes={bas}-{son - 1}"})
            with urllib.request.urlopen(istek, timeout=60) as yanit:
                if yanit.status != 206:
                    raise OSError("Sunucu dosyanın bir bölümünü vermedi")
                veri = yanit.read()
            if len(veri) == son - bas:
                return veri
            raise OSError("İndirme yarıda kesildi")
        except OSError:
            if deneme == 4:
                raise
            time.sleep(3 * (deneme + 1))


def indir() -> Path:
    if DOSYA.exists():
        return DOSYA
    DOSYA.parent.mkdir(parents=True, exist_ok=True)

    # Dosyanın başında, her parçanın nerede durduğunu yazan bir liste var
    liste_boyu = struct.unpack("<Q", _aralik_oku(0, 8))[0]
    liste = json.loads(_aralik_oku(8, 8 + liste_boyu))
    parcalar = {ad: bilgi for ad, bilgi in liste.items() if ad.startswith(ON_EK)}
    ilk = min(b["data_offsets"][0] for b in parcalar.values())
    son = max(b["data_offsets"][1] for b in parcalar.values())

    gereken = (son - ilk) // 2
    bos = shutil.disk_usage(DOSYA.parent).free
    if bos < gereken + 300_000_000:
        raise RuntimeError(f"Diskte yer yok: en az 1 GB boş alan gerekiyor, şu an {bos / 1e9:.1f} GB var.")

    yeni_liste = {
        ad[len(ON_EK):]: {
            "dtype": "F16",
            "shape": b["shape"],
            "data_offsets": [(b["data_offsets"][0] - ilk) // 2, (b["data_offsets"][1] - ilk) // 2],
        }
        for ad, b in parcalar.items()
    }
    baslik = json.dumps(yeni_liste).encode()
    baslik += b" " * (-len(baslik) % 8)

    gecici = DOSYA.with_suffix(".yarim")
    veri_basi = 8 + liste_boyu
    try:
        with open(gecici, "wb") as f:
            f.write(struct.pack("<Q", len(baslik)) + baslik)
            for yer in range(ilk, son, PARCA):
                bitis = min(yer + PARCA, son)
                ham = _aralik_oku(veri_basi + yer, veri_basi + bitis)
                f.write(np.frombuffer(ham, "<f4").astype("<f2").tobytes())
                print(f"\rModel indiriliyor: %{100 * (bitis - ilk) // (son - ilk)}", end="", flush=True)
        print(flush=True)
        os.replace(gecici, DOSYA)
    finally:
        gecici.unlink(missing_ok=True)
    return DOSYA
