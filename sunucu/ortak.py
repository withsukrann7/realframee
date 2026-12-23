"""İki aracın da kullandığı ortak tipler ve hatalar."""

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class HazirDegil(Exception):
    """Aracın modeli henüz eklenmedi."""


class FotografHatasi(Exception):
    """Fotoğraf analiz edilemiyor. Yazılan mesaj sitede kullanıcıya gösterilir."""


class Bulgu(BaseModel):
    """Tek bir yüzün (ya da görselin tamamının) sonucu."""

    ad: str
    skor: float = Field(ge=0, le=100, description="0 gerçek, 100 sahte veya yapay")
    aciklama: str
    # Yüzün yeri, fotoğrafın yüzdesi olarak: (sol, üst, genişlik, yükseklik)
    kutu: tuple[float, float, float, float] | None = None
    # Örneğin [("Ağız çevresi", "Yüksek")]
    bolgeler: list[tuple[str, Literal["Düşük", "Orta", "Yüksek"]]] = []


class Sonuc(BaseModel):
    model_config = ConfigDict(arbitrary_types_allowed=True)

    sonuclar: list[Bulgu] = Field(min_length=1)
    # İsteğe bağlı: fotoğrafın üstüne konacak, saydam zeminli PIL görseli
    isi_haritasi: Any = None


def yuzde_kutu(foto, sol, ust, genislik, yukseklik):
    """Piksel olarak verilen yüz kutusunu sitenin beklediği yüzdelere çevirir."""
    return (
        100 * sol / foto.width,
        100 * ust / foto.height,
        100 * genislik / foto.width,
        100 * yukseklik / foto.height,
    )
