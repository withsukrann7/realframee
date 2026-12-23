// ANALİZ BAĞLANTISI
// Siteyi sunucuya (sunucu/ana.py) bağlayan tek yer burası.
//
// Site http://localhost:8000 adresinden açılınca fotoğraf sunucuya gider.
// index.html çift tıklanarak açılırsa sunucu yoktur; site bunu söyler ve
// kullanıcıya uydurma bir sonuç göstermez.
//
// arac     : "deepfake" | "yapay-gorsel"
// dosyalar : kullanıcının seçtiği fotoğraf
// Dönen veri js/ornekler.js dosyasındaki örneklerle aynı biçimdedir.
const SUNUCU = location.port === "8000" ? location.origin : "";

function analizHatasi(kod, mesaj) {
  const hata = new Error(mesaj);
  hata.kod = kod;
  return hata;
}

async function analizEt(arac, dosyalar) {
  if (!SUNUCU) throw analizHatasi("bagli-degil", "Analiz motoru bağlı değil");
  const form = new FormData();
  dosyalar.forEach((dosya) => form.append("gorsel", dosya));
  const yanit = await fetch(`${SUNUCU}/analiz/${arac}`, { method: "POST", body: form });
  if (yanit.ok) return yanit.json();
  if (yanit.status === 501) throw analizHatasi("bagli-degil", "Bu aracın modeli henüz eklenmedi");
  // 413 ve 422: fotoğrafla ilgili, kullanıcıya gösterilecek bir açıklama var
  if (yanit.status === 413 || yanit.status === 422) throw analizHatasi("fotograf", (await yanit.json()).detail);
  throw analizHatasi("sunucu", `Sunucu hatası: ${yanit.status}`);
}
