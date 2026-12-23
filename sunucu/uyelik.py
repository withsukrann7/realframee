"""Üyelik, analiz geçmişi ve iletişim mesajları.

Bilgiler bu bilgisayardaki tek bir dosyada durur: <kullanıcı klasörü>/realframe-veri/realframe.db
Şifrelerin kendisi saklanmaz, yalnızca geri çevrilemeyen özeti saklanır.
"""

import hashlib
import hmac
import os
import re
import secrets
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path

from fastapi import APIRouter, Cookie, HTTPException, Response
from pydantic import BaseModel

VERI = Path(os.environ.get("REALFRAME_VERI", Path.home() / "realframe-veri")) / "realframe.db"
OTURUM_SURESI = 30 * 24 * 3600
CEREZ = "realframe_oturum"
KONULAR = ("Genel soru", "Hatalı sonuç bildirimi", "İş birliği", "Kişisel veri talebi")

yollar = APIRouter(prefix="/api")

TABLOLAR = """
CREATE TABLE IF NOT EXISTS uyeler (
    id INTEGER PRIMARY KEY, ad TEXT NOT NULL, eposta TEXT NOT NULL UNIQUE,
    tuz BLOB NOT NULL, sifre_ozeti BLOB NOT NULL, tarih INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS oturumlar (
    anahtar_ozeti TEXT PRIMARY KEY, uye_id INTEGER NOT NULL REFERENCES uyeler(id) ON DELETE CASCADE,
    bitis INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS analizler (
    id INTEGER PRIMARY KEY, uye_id INTEGER NOT NULL REFERENCES uyeler(id) ON DELETE CASCADE,
    dosya TEXT NOT NULL, arac TEXT NOT NULL, skor REAL NOT NULL, tarih INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS mesajlar (
    id INTEGER PRIMARY KEY, ad TEXT NOT NULL, eposta TEXT NOT NULL, konu TEXT NOT NULL,
    mesaj TEXT NOT NULL, tarih INTEGER NOT NULL);
"""


@contextmanager
def veritabani():
    VERI.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(VERI, timeout=10)
    try:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys = ON")
        db.executescript(TABLOLAR)
        with db:  # hata olursa yapılan değişiklikler geri alınır
            yield db
    finally:
        db.close()


# ---------- Kontroller ----------


def ad_kontrol(ad: str) -> str:
    ad = " ".join(ad.split())
    if not 2 <= len(ad) <= 80:
        raise HTTPException(422, "Adın 2 ile 80 karakter arasında olmalı.")
    return ad


def eposta_kontrol(eposta: str) -> str:
    eposta = eposta.strip().lower()
    if len(eposta) > 200 or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", eposta):
        raise HTTPException(422, "Geçerli bir e-posta adresi yaz.")
    return eposta


def sifre_kontrol(sifre: str) -> str:
    if not 8 <= len(sifre) <= 200:
        raise HTTPException(422, "Şifren en az 8 karakter olmalı.")
    return sifre


def sifre_ozeti(sifre: str, tuz: bytes) -> bytes:
    return hashlib.scrypt(sifre.encode(), salt=tuz, n=2**14, r=8, p=1)


def sifre_dogru(uye, sifre: str) -> bool:
    return hmac.compare_digest(uye["sifre_ozeti"], sifre_ozeti(sifre[:200], uye["tuz"]))


# Şifre denemelerini yavaşlat: aynı e-postaya 5 dakikada en çok 5 yanlış deneme
_yanlislar: dict[str, list[float]] = {}


def deneme_kontrol(eposta: str):
    son = [t for t in _yanlislar.get(eposta, []) if time.time() - t < 300]
    if son:
        _yanlislar[eposta] = son
    else:
        _yanlislar.pop(eposta, None)
    if len(son) >= 5:
        raise HTTPException(429, "Çok fazla yanlış deneme yapıldı. 5 dakika sonra yeniden dene.")


# ---------- Oturum ----------


def anahtar_ozeti(anahtar: str) -> str:
    return hashlib.sha256(anahtar.encode()).hexdigest()


def oturum_ac(db, yanit: Response, uye_id: int):
    anahtar = secrets.token_urlsafe(32)
    db.execute("DELETE FROM oturumlar WHERE bitis < ?", (int(time.time()),))
    db.execute("INSERT INTO oturumlar VALUES (?, ?, ?)", (anahtar_ozeti(anahtar), uye_id, int(time.time()) + OTURUM_SURESI))
    # Site internete konunca buraya secure=True eklenmeli (yalnızca https)
    yanit.set_cookie(CEREZ, anahtar, max_age=OTURUM_SURESI, httponly=True, samesite="strict")


def uyeyi_bul(db, anahtar: str | None):
    if not anahtar:
        return None
    return db.execute(
        "SELECT uyeler.* FROM uyeler JOIN oturumlar ON uye_id = uyeler.id WHERE anahtar_ozeti = ? AND bitis > ?",
        (anahtar_ozeti(anahtar), int(time.time())),
    ).fetchone()


def uye_gerekli(db, anahtar: str | None):
    uye = uyeyi_bul(db, anahtar)
    if not uye:
        raise HTTPException(401, "Önce giriş yapmalısın.")
    return uye


def analizi_kaydet(anahtar: str | None, dosya: str, arac: str, skor: float):
    """Giriş yapılmışsa sonucu geçmişe ekler. Fotoğrafın kendisi saklanmaz."""
    if not anahtar:
        return
    with veritabani() as db:
        if uye := uyeyi_bul(db, anahtar):
            db.execute(
                "INSERT INTO analizler (uye_id, dosya, arac, skor, tarih) VALUES (?, ?, ?, ?, ?)",
                (uye["id"], dosya[:200], arac, skor, int(time.time())),
            )


# ---------- Adresler ----------


class Kayit(BaseModel):
    ad: str
    eposta: str
    sifre: str


class Giris(BaseModel):
    eposta: str
    sifre: str


class Hesap(BaseModel):
    ad: str
    eposta: str
    mevcut_sifre: str
    yeni_sifre: str = ""


class HesapSil(BaseModel):
    mevcut_sifre: str


class Mesaj(BaseModel):
    ad: str
    eposta: str
    konu: str
    mesaj: str


@yollar.post("/kayit")
def kayit(bilgi: Kayit, yanit: Response):
    ad, eposta, sifre = ad_kontrol(bilgi.ad), eposta_kontrol(bilgi.eposta), sifre_kontrol(bilgi.sifre)
    tuz = secrets.token_bytes(16)
    with veritabani() as db:
        try:
            uye_id = db.execute(
                "INSERT INTO uyeler (ad, eposta, tuz, sifre_ozeti, tarih) VALUES (?, ?, ?, ?, ?)",
                (ad, eposta, tuz, sifre_ozeti(sifre, tuz), int(time.time())),
            ).lastrowid
        except sqlite3.IntegrityError:
            raise HTTPException(409, "Bu e-posta ile açılmış bir hesap var. Giriş yapmayı dene.")
        oturum_ac(db, yanit, uye_id)
    return {"tamam": True}


@yollar.post("/giris")
def giris(bilgi: Giris, yanit: Response):
    eposta = bilgi.eposta.strip().lower()[:200]
    deneme_kontrol(eposta)
    with veritabani() as db:
        uye = db.execute("SELECT * FROM uyeler WHERE eposta = ?", (eposta,)).fetchone()
        if not uye or not sifre_dogru(uye, bilgi.sifre):
            _yanlislar.setdefault(eposta, []).append(time.time())
            raise HTTPException(401, "E-posta veya şifre yanlış.")
        _yanlislar.pop(eposta, None)
        oturum_ac(db, yanit, uye["id"])
    return {"tamam": True}


@yollar.post("/cikis")
def cikis(yanit: Response, realframe_oturum: str | None = Cookie(None)):
    if realframe_oturum:
        with veritabani() as db:
            db.execute("DELETE FROM oturumlar WHERE anahtar_ozeti = ?", (anahtar_ozeti(realframe_oturum),))
    yanit.delete_cookie(CEREZ)
    return {"tamam": True}


@yollar.get("/ben")
def ben(realframe_oturum: str | None = Cookie(None)):
    with veritabani() as db:
        uye = uyeyi_bul(db, realframe_oturum)
    return {"uye": {"ad": uye["ad"], "eposta": uye["eposta"]} if uye else None}


@yollar.get("/analizler")
def analizler(realframe_oturum: str | None = Cookie(None)):
    with veritabani() as db:
        uye = uye_gerekli(db, realframe_oturum)
        satirlar = db.execute(
            "SELECT id, dosya, arac, skor, tarih FROM analizler WHERE uye_id = ? ORDER BY id DESC LIMIT 200", (uye["id"],)
        ).fetchall()
    return [dict(s) for s in satirlar]


@yollar.delete("/analizler/{analiz_id}")
def analiz_sil(analiz_id: int, realframe_oturum: str | None = Cookie(None)):
    with veritabani() as db:
        uye = uye_gerekli(db, realframe_oturum)
        db.execute("DELETE FROM analizler WHERE id = ? AND uye_id = ?", (analiz_id, uye["id"]))
    return {"tamam": True}


def sifreyle_onayla(uye, sifre: str):
    deneme_kontrol(uye["eposta"])
    if not sifre_dogru(uye, sifre):
        _yanlislar.setdefault(uye["eposta"], []).append(time.time())
        raise HTTPException(403, "Mevcut şifren yanlış.")


@yollar.put("/hesap")
def hesap_degistir(bilgi: Hesap, yanit: Response, realframe_oturum: str | None = Cookie(None)):
    ad, eposta = ad_kontrol(bilgi.ad), eposta_kontrol(bilgi.eposta)
    with veritabani() as db:
        uye = uye_gerekli(db, realframe_oturum)
        sifreyle_onayla(uye, bilgi.mevcut_sifre)
        try:
            db.execute("UPDATE uyeler SET ad = ?, eposta = ? WHERE id = ?", (ad, eposta, uye["id"]))
        except sqlite3.IntegrityError:
            raise HTTPException(409, "Bu e-posta başka bir hesapta kullanılıyor.")
        if bilgi.yeni_sifre:
            tuz = secrets.token_bytes(16)
            db.execute(
                "UPDATE uyeler SET tuz = ?, sifre_ozeti = ? WHERE id = ?",
                (tuz, sifre_ozeti(sifre_kontrol(bilgi.yeni_sifre), tuz), uye["id"]),
            )
            # Şifre değişince diğer cihazlardaki oturumlar kapanır
            db.execute("DELETE FROM oturumlar WHERE uye_id = ?", (uye["id"],))
            oturum_ac(db, yanit, uye["id"])
    return {"tamam": True}


@yollar.post("/hesap/sil")
def hesap_sil(bilgi: HesapSil, yanit: Response, realframe_oturum: str | None = Cookie(None)):
    with veritabani() as db:
        uye = uye_gerekli(db, realframe_oturum)
        sifreyle_onayla(uye, bilgi.mevcut_sifre)
        db.execute("DELETE FROM uyeler WHERE id = ?", (uye["id"],))  # oturumlar ve geçmiş de silinir
    yanit.delete_cookie(CEREZ)
    return {"tamam": True}


@yollar.post("/mesaj")
def mesaj_gonder(bilgi: Mesaj):
    ad, eposta, metin = ad_kontrol(bilgi.ad), eposta_kontrol(bilgi.eposta), bilgi.mesaj.strip()
    if bilgi.konu not in KONULAR:
        raise HTTPException(422, "Listeden bir konu seç.")
    if not 5 <= len(metin) <= 5000:
        raise HTTPException(422, "Mesajın 5 ile 5.000 karakter arasında olmalı.")
    with veritabani() as db:
        db.execute(
            "INSERT INTO mesajlar (ad, eposta, konu, mesaj, tarih) VALUES (?, ?, ?, ?, ?)",
            (ad, eposta, bilgi.konu, metin, int(time.time())),
        )
    return {"tamam": True}
