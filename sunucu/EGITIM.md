# Gemini görselleri için ince ayar

Gönderdiğin Gemini fotoğrafı eğitim örneği olarak `egitim_verisi/train/ai_uretilmis/` içine eklendi. Başka Gemini örneği `test/ai_uretilmis/gemini_ornek.jpeg` olarak testte tutuluyor. Bu, tek örneğe uyumu ölçer; Gemini'nin farklı istemlerle ürettiği görsellere genelleme garantisi vermez.

Klasör düzeni:

```text
sunucu/egitim_verisi/
├── train/
│   ├── gercek/
│   └── ai_uretilmis/
├── validation/
│   ├── gercek/
│   └── ai_uretilmis/
└── test/
    ├── gercek/
    └── ai_uretilmis/
        └── gemini_ornek.jpeg
```

Gerçek ve AI görsellerini mümkün olduğunca dengeli tut. Çeşitli yüzler, Gemini istemleri, çıktı boyutları ve JPEG kaliteleri kullan. Aynı kişinin veya aynı üretim denemesinin benzer görsellerini farklı bölümlere koyma; yoksa test sonucu olduğundan iyi görünür. Mevcut görseli `train` veya `validation` klasörüne taşımak testini geçersiz kılar.

Veri hazır olunca proje kökünde çalıştır:

```bash
python3.11 sunucu/egit_genel_model.py
```

Script genel AI-görsel modelini `train` klasörüyle ince ayarlar, `validation` ile erken durdurma ve karar eşiğini seçer, `test` ile son ölçümü yapar. İnce ayarlı model `sunucu/modeller/gemini-detector` konumuna kaydedilir. Bu klasör GitHub'a gönderildiğinde ekipteki herkes aynı modeli kullanır; eğitim fotoğrafları gönderilmez.

Veri klasörlerine gerçek kişilerin fotoğraflarını eklerken kullanım iznini ve saklama amacını gözet.
