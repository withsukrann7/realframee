# RealFrame

Bir fotoğrafın gerçek mi, deepfake mi, yoksa yapay zekâ üretimi mi olduğunu incelemek için hazırlanan site. Bu sürümde **tasarım, sayfalar ve sunucu hazır; analiz modelleri henüz eklenmedi.**

## Siteyi açmak

1. VS Code'da `Ctrl + Shift + P` tuşlarına bas, **Git: Clone** yaz ve bu reponun adresini yapıştır.
2. Klasörü aç, `index.html` dosyasına çift tıkla. Kurulum gerekmez.

İstersen VS Code'a **Live Server** eklentisini kur ve `index.html` üzerinde sağ tıklayıp **Open with Live Server** seç. Dosyayı her kaydettiğinde sayfa kendiliğinden yenilenir.

## Sunucuyla açmak (analiz için)

Python 3.11 veya üstü gerekir. Proje klasöründe, VS Code terminalinde:

```
python -m pip install -r sunucu/gereksinimler.txt
python sunucu/ana.py
```

Mac'te `python` yerine `python3` yaz. Sonra tarayıcıda `http://localhost:8000` adresini aç. Fotoğraflar diske kaydedilmez.

| Dosya | Görevi |
| --- | --- |
| `sunucu/ana.py` | Siteyi açar, fotoğrafı alıp kontrol eder, doğru araca gönderir |
| `sunucu/araclar/deepfake.py` | **Deepfake modeli buraya eklenecek**, kurallar dosyanın başında |
| `sunucu/araclar/yapay_gorsel.py` | Yapay görsel modeli buraya eklenecek |
| `sunucu/ortak.py` | İki aracın ortak sonuç biçimi |

Modelin yeni bir kütüphaneye ihtiyacı olursa `sunucu/gereksinimler.txt` dosyasına ekle. Büyük model dosyalarını GitHub'a koyma.

## Neyi nerede değiştiririm?

| Değiştirmek istediğin | Dosya |
| --- | --- |
| Bir sayfanın yazıları | O sayfanın `.html` dosyası |
| Renkler, boşluklar, yazı boyutları | `css/stil.css` (renkler en üstte) |
| Üst menü ve alt bilgi | `js/ortak.js` |
| Örnek sonuçlardaki yazı ve yüzdeler | `js/ornekler.js` |
| Yükleme alanı ve sonuç ekranı | `js/analiz.js` |
| Analiz motoruna bağlantı | `js/api.js` |

## Sayfalar

- **Araçlar:** `yapay-gorsel-analizi`, `deepfake-analizi`
- **Bilgi:** `index`, `deepfake-nedir`, `nasil-calisir`, `hakkimizda`, `iletisim`
- **Hesap:** `giris`, `panel`
- **Yasal (taslak):** `gizlilik`, `kvkk`, `kosullar`

## Yapay görsel dedektörü

`kaggle/01_deneme_yapay_gorsel.ipynb` dosyası Kaggle'da çalıştırılır. 1.000 fotoğrafla bütün eğitim adımlarını dener ve süreyi ölçer. Kullandığı veri setleri (OpenFake, Community Forensics) **ticari kullanıma izin vermez**; buradan çıkan karar katmanı yalnızca ödev içindir.

## Henüz çalışmayanlar

- **Analiz:** Sunucu hazır, modeller henüz eklenmedi. Fotoğraf seçilip önizlenir, ama sonuç üretilmez. Ekrandaki sonuçlar "Örnek sonuç" etiketi taşır ve gerçek ölçüm değildir.
- **Giriş, kayıt, iletişim formu ve panel:** Yalnızca tasarımdır, hiçbir bilgi gönderilmez veya saklanmaz.
- **Yasal metinler:** Köşeli parantezli yerler doldurulmalı, metinler bir hukukçuya gösterilmelidir.

## Görsellerin kaynağı

- **Logo ve el sıkışma görseli:** Proje sahibinden geldi. El görseli büyütülüp netleştirildi. **Kaynağı ve lisansı ticari kullanımdan önce doğrulanmalı.**
- **Yüz görselleri:** Gerçek bir kişiye ait değildir. Google MediaPipe'ın standart yüz modelinden (Apache 2.0) bu proje için çizildi.
- **Manzara ve elma görselleri:** Bu proje için kodla üretildi.
- **Yazı tipi:** Montserrat (SIL Open Font License, `fontlar/LISANS-Montserrat.txt`).
