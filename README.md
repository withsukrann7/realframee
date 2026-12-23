# RealFrame

Bir fotoğrafın gerçek mi, deepfake mi, yoksa yapay zekâ üretimi mi olduğunu incelemek için hazırlanan site. Bu sürümde **Yapay Zekâ Görsel Analizi çalışıyor, Deepfake Analizi henüz eklenmedi.**

## Siteyi açmak

1. VS Code'da `Ctrl + Shift + P` tuşlarına bas, **Git: Clone** yaz ve bu reponun adresini yapıştır.
2. Klasörü aç, `index.html` dosyasına çift tıkla. Kurulum gerekmez.

İstersen VS Code'a **Live Server** eklentisini kur ve `index.html` üzerinde sağ tıklayıp **Open with Live Server** seç. Dosyayı her kaydettiğinde sayfa kendiliğinden yenilenir.

## Sunucuyla açmak (analiz için)

Python 3.10 veya üstü gerekir. Proje klasöründe, VS Code terminalinde:

```
python -m pip install -r sunucu/gereksinimler.txt
python sunucu/ana.py
```

Mac'te `python` yerine `python3` yaz. Sonra tarayıcıda `http://localhost:8000` adresini aç. İlk açılışta yaklaşık 1,3 GB veri indirilir ve diskte 640 MB yer kaplar; terminalde **"Yapay görsel modeli hazır"** yazınca analiz yapılabilir. Fotoğraflar saklanmaz.

| Dosya | Görevi |
| --- | --- |
| `sunucu/ana.py` | Siteyi açar, fotoğrafı alıp kontrol eder, doğru araca gönderir |
| `sunucu/araclar/deepfake.py` | **Deepfake modeli buraya eklenecek**, kurallar dosyanın başında |
| `sunucu/araclar/yapay_gorsel.py` | Yapay görsel modeli |
| `sunucu/araclar/yapay_gorsel_katmani.json` | Kaggle'da eğitilen karar katmanı (yalnızca ödev için) |
| `sunucu/uyelik.py` | Kayıt, giriş, analiz geçmişi ve iletişim mesajları |
| `sunucu/mesajlar.py` | İletişim formundan gelen mesajları gösterir: `python sunucu/mesajlar.py` |
| `sunucu/ortak.py` | İki aracın ortak sonuç biçimi |

Üyeler ve mesajlar GitHub'a gitmez; bilgisayarında kullanıcı klasöründeki `realframe-veri/realframe.db` dosyasında durur. Bu yüzden her bilgisayarın üyeleri ayrıdır.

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
| Giriş, kayıt, panel ve iletişim formu | `js/uyelik.js` |

## Sayfalar

- **Araçlar:** `yapay-gorsel-analizi`, `deepfake-analizi`
- **Bilgi:** `index`, `deepfake-nedir`, `nasil-calisir`, `hakkimizda`, `iletisim`
- **Hesap:** `giris`, `panel`
- **Yasal (taslak):** `gizlilik`, `kvkk`, `kosullar`

## Yapay görsel dedektörü

`kaggle/01_deneme_yapay_gorsel.ipynb` dosyası Kaggle'da çalıştırılır. 1.000 fotoğrafla bütün eğitim adımlarını dener ve süreyi ölçer. Denemenin sonucu (800 fotoğrafla eğitim, 200 fotoğrafla test):

| | Normal | WhatsApp benzeri bozulmuş |
| --- | --- | --- |
| Dengeli doğruluk | %87,5 | %84 |
| Gerçeğe "yapay" deme | %11 | %16 |
| Yapayı kaçırma | %14 | %16 |

Test küçük olduğu için bu sayılar birkaç puan oynayabilir. Yalnızca dosya boyutu ve türüyle de %82,5 çıktığından, başarının bir kısmı boyut farkından geliyor olabilir. Bu henüz ölçülmedi.

Kullandığı veri setleri (OpenFake, Community Forensics) **ticari kullanıma izin vermez**; buradan çıkan karar katmanı yalnızca ödev içindir.

## Henüz çalışmayanlar

- **Deepfake Analizi:** Fotoğraf seçilip önizlenir, ama model eklenmediği için sonuç üretilmez.
- **Örnekler:** Ekrandaki sonuçlar "Örnek sonuç" etiketi taşır ve gerçek ölçüm değildir.
- **Şifremi unuttum ve e-posta doğrulama:** E-posta gönderen bir hizmet gerektirir, eklenmedi.
- **Yasal metinler:** Köşeli parantezli yerler doldurulmalı, metinler bir hukukçuya gösterilmelidir.

## Görsellerin kaynağı

- **Logo ve el sıkışma görseli:** Proje sahibinden geldi. El görseli büyütülüp netleştirildi. **Kaynağı ve lisansı ticari kullanımdan önce doğrulanmalı.**
- **Yüz görselleri:** Gerçek bir kişiye ait değildir. Google MediaPipe'ın standart yüz modelinden (Apache 2.0) bu proje için çizildi.
- **Manzara ve elma görselleri:** Bu proje için kodla üretildi.
- **Yazı tipi:** Montserrat (SIL Open Font License, `fontlar/LISANS-Montserrat.txt`).
