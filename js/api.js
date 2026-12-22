// ANALİZ BAĞLANTISI
// Siteyi analiz motoruna (Python + DeepFace vb.) bağlayacağımız tek yer burası.
// Şu an motor yok; bu yüzden fonksiyon "bağlı değil" hatası verir ve site
// kullanıcıya uydurma bir sonuç göstermez.
//
// arac     : "deepfake" | "yapay-gorsel" | "yuz-karsilastirma"
// dosyalar : kullanıcının seçtiği fotoğraf(lar)
// Dönmesi gereken veri: js/ornekler.js dosyasındaki örneklerle aynı biçimde olmalı.
//
// Motor hazır olunca SUNUCU adresini yazmak yeterli olacak, örneğin:
// const SUNUCU = "http://localhost:5000";
const SUNUCU = "";

async function analizEt(arac, dosyalar) {
  if (!SUNUCU) {
    const hata = new Error("Analiz motoru bağlı değil");
    hata.kod = "bagli-degil";
    throw hata;
  }
  const form = new FormData();
  dosyalar.forEach((dosya) => form.append("gorsel", dosya));
  const yanit = await fetch(`${SUNUCU}/analiz/${arac}`, { method: "POST", body: form });
  if (!yanit.ok) throw new Error(`Sunucu hatası: ${yanit.status}`);
  return yanit.json();
}
