// Fotoğraf yükleme alanı ve sonuç ekranı (üç araç da bunu kullanır)

const IZINLI_TURLER = ["image/jpeg", "image/png", "image/webp"];
const EN_BUYUK_MB = 10;

// Karar sınırları: 0-35 gerçek, 35-65 belirsiz, 65-100 sahte.
// Model test edilince bu iki sayı test sonucuna göre ayarlanmalı.
const SINIR_BELIRSIZ = 35;
const SINIR_SAHTE = 65;

const KARARLAR = {
  deepfake: { gercek: "Gerçek görünüyor", belirsiz: "Belirsiz", sahte: "Deepfake olabilir", oran: "deepfake olasılığı", uclar: ["Gerçek", "Belirsiz", "Sahte"] },
  "yapay-gorsel": { gercek: "Gerçek görünüyor", belirsiz: "Belirsiz", sahte: "Yapay zekâ üretimi olabilir", oran: "yapay zekâ olasılığı", uclar: ["Gerçek", "Belirsiz", "Yapay"] },
};

const kararBul = (skor) => (skor < SINIR_BELIRSIZ ? "gercek" : skor < SINIR_SAHTE ? "belirsiz" : "sahte");

// Dışarıdan gelen yazıları HTML içine güvenle koymak için
const temiz = (yazi) =>
  String(yazi).replace(/[&<>"']/g, (h) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[h]));

/* ---------- Sonuç ekranı ---------- */

function olcek(deger, sinirlar, renkler, yazilar) {
  const uclar = [0, ...sinirlar, 100];
  const sutun = `grid-template-columns:${renkler.map((_, i) => `${uclar[i + 1] - uclar[i]}fr`).join(" ")}`;
  return `
    <div class="olcek" style="${sutun}" aria-hidden="true">
      ${renkler.map((r) => `<i style="background:var(--${r})"></i>`).join("")}
      <span class="imlec" style="left:${Number(deger)}%"></span>
    </div>
    <div class="olcek-yazi" style="${sutun}" aria-hidden="true">${yazilar.map((y) => `<span>${y}</span>`).join("")}</div>`;
}

const ornekEtiketi = (veri) => (veri.ornek ? '<span class="ornek-etiket">Örnek sonuç, gerçek ölçüm değil</span>' : "");
const sonucAltligi = `
  <div class="dugmeler">
    <button class="dugme" type="button" data-rapor>Rapor indir</button>
    <a class="dugme cizgili" href="#yukle" data-yeni>Yeni analiz</a>
  </div>
  <p class="kesin-degil">Sonuç bir olasılıktır, kesin kanıt değildir.</p>`;

function sonucCiz(kap, arac, veri) {
  if (arac === "yuz-karsilastirma") karsilastirmaCiz(kap, veri);
  else analizCiz(kap, arac, veri);

  kap.querySelector("[data-rapor]").addEventListener("click", () => {
    document.body.classList.add("rapor");
    window.print();
    document.body.classList.remove("rapor");
  });
  // Ana sayfada yükleme alanı yok; düğme o aracın sayfasına götürür
  if (!document.getElementById("yukle")) kap.querySelector("[data-yeni]").href = `${arac}-analizi.html`;
}

function analizCiz(kap, arac, veri) {
  const yazi = KARARLAR[arac];
  kap.innerHTML = `
    <div class="sonuc">
      <div class="sonuc-gorsel">
        <div class="cerceve">
          <img src="${temiz(veri.gorsel)}" alt="${temiz(veri.gorselAciklama || "Analiz edilen fotoğraf")}">
          ${veri.isiHaritasi ? `<img class="isi" src="${temiz(veri.isiHaritasi)}" alt="">` : ""}
          ${veri.sonuclar
            .map((s, i) =>
              s.kutu
                ? `<button class="yuz" type="button" data-sira="${i}" style="left:${+s.kutu[0]}%;top:${+s.kutu[1]}%;width:${+s.kutu[2]}%;height:${+s.kutu[3]}%"><span>${temiz(s.ad)}</span></button>`
                : ""
            )
            .join("")}
        </div>
        <div class="gorsel-alt">
          <span>${veri.sonuclar.length > 1 ? "Sonucunu görmek için bir yüze dokun." : "Renkli yerler şüpheli bölgeleri gösterir."}</span>
          ${veri.isiHaritasi ? '<label class="anahtar"><input type="checkbox" checked> Isı haritası</label>' : ""}
        </div>
      </div>
      <div class="sonuc-metin">
        ${ornekEtiketi(veri)}
        <div data-detay aria-live="polite"></div>
        ${sonucAltligi}
      </div>
    </div>`;

  const sec = (sira) => {
    const s = veri.sonuclar[sira];
    const karar = kararBul(s.skor);
    kap.querySelectorAll(".yuz").forEach((d) => d.setAttribute("aria-pressed", +d.dataset.sira === sira));
    kap.querySelector("[data-detay]").innerHTML = `
      <p>${temiz(s.ad)}</p>
      <p class="karar ${karar}">${yazi[karar]}</p>
      <p class="oran"><b>%${Math.round(s.skor)}</b> ${yazi.oran}</p>
      ${olcek(s.skor, [SINIR_BELIRSIZ, SINIR_SAHTE], ["gercek", "altin", "sahte"], yazi.uclar)}
      <p class="aciklama">${temiz(s.aciklama)}</p>
      <ul class="bolgeler">${s.bolgeler.map(([ad, seviye]) => `<li>${temiz(ad)} <b>${temiz(seviye)} şüphe</b></li>`).join("")}</ul>`;
  };
  kap.querySelectorAll(".yuz").forEach((d) => d.addEventListener("click", () => sec(+d.dataset.sira)));
  kap.querySelector(".anahtar input")?.addEventListener("change", (olay) =>
    kap.querySelector(".isi").classList.toggle("kapali", !olay.target.checked)
  );
  sec(0);
}

function karsilastirmaCiz(kap, veri) {
  kap.innerHTML = `
    <div class="sonuc">
      <div class="sonuc-gorsel"><div class="cift-gorsel">
        ${veri.gorseller.map((g, i) => `<img src="${temiz(g)}" alt="Karşılaştırılan ${i + 1}. fotoğraf">`).join("")}
      </div></div>
      <div class="sonuc-metin">
        ${ornekEtiketi(veri)}
        <p class="karar ${veri.ayniKisi ? "gercek" : "sahte"}">${veri.ayniKisi ? "Aynı kişi olabilir" : "Farklı kişiler olabilir"}</p>
        <p class="oran"><b>%${Math.round(veri.benzerlik)}</b> benzerlik</p>
        ${olcek(veri.benzerlik, [+veri.esik], ["sahte", "gercek"], ["Farklı kişi", "Aynı kişi"])}
        <p class="aciklama">${temiz(veri.aciklama)}</p>
        ${sonucAltligi}
      </div>
    </div>`;
}

/* ---------- Yükleme alanı ---------- */

function yuklemeAlani(kap, degisti) {
  const no = kap.id;
  kap.innerHTML = `
    <div class="birak">
      <h2>${kap.dataset.baslik || "Görseli buraya sürükle"}</h2>
      <p>JPG, PNG veya WEBP · en fazla ${EN_BUYUK_MB} MB</p>
      <input type="file" id="${no}-dosya" accept="${IZINLI_TURLER.join(",")}">
      <label class="dugme acik" for="${no}-dosya">Dosya seç</label>
    </div>
    <div class="onizleme" hidden>
      <img alt="Seçtiğin fotoğraf">
      <div class="dosya"><div><b></b><span></span></div><button type="button">Kaldır</button></div>
    </div>
    <p class="hata" role="alert" hidden></p>`;

  const birak = kap.querySelector(".birak");
  const girdi = kap.querySelector("input");
  const onizleme = kap.querySelector(".onizleme");
  const resim = onizleme.querySelector("img");
  const hata = kap.querySelector(".hata");
  let adres = null;

  const hataGoster = (mesaj) => {
    hata.textContent = mesaj;
    hata.hidden = !mesaj;
  };
  const temizle = () => {
    if (adres) URL.revokeObjectURL(adres);
    adres = null;
    girdi.value = "";
    onizleme.hidden = true;
    birak.hidden = false;
    degisti(null);
  };
  const al = (dosya) => {
    if (!dosya) return;
    hataGoster("");
    if (!IZINLI_TURLER.includes(dosya.type)) return hataGoster("Bu dosya türü açılamıyor. JPG, PNG veya WEBP bir fotoğraf seç.");
    if (dosya.size > EN_BUYUK_MB * 1024 * 1024) return hataGoster(`Bu dosya ${EN_BUYUK_MB} MB sınırını aşıyor. Daha küçük bir fotoğraf seç.`);
    adres = URL.createObjectURL(dosya);
    resim.onload = () => {
      const boyut = dosya.size < 1048576 ? `${Math.max(1, Math.round(dosya.size / 1024))} KB` : `${(dosya.size / 1048576).toFixed(1).replace(".", ",")} MB`;
      onizleme.querySelector("b").textContent = dosya.name;
      onizleme.querySelector("span").textContent = `${resim.naturalWidth} × ${resim.naturalHeight} piksel, ${boyut}`;
      birak.hidden = true;
      onizleme.hidden = false;
      degisti(dosya);
    };
    resim.onerror = () => {
      temizle();
      hataGoster("Bu fotoğraf okunamadı. Dosya bozuk olabilir, başka bir fotoğraf dene.");
    };
    resim.src = adres;
  };

  girdi.addEventListener("change", () => al(girdi.files[0]));
  onizleme.querySelector("button").addEventListener("click", temizle);
  ["dragenter", "dragover"].forEach((t) =>
    birak.addEventListener(t, (olay) => {
      olay.preventDefault();
      birak.classList.add("uzerinde");
    })
  );
  ["dragleave", "drop"].forEach((t) => birak.addEventListener(t, () => birak.classList.remove("uzerinde")));
  birak.addEventListener("drop", (olay) => {
    olay.preventDefault();
    al(olay.dataTransfer.files[0]);
  });
}

/* ---------- Sayfayı başlat ---------- */

document.querySelectorAll("[data-ornek]").forEach((kap) => sonucCiz(kap, kap.dataset.ornek, ORNEKLER[kap.dataset.ornek]));

const arac = document.querySelector("[data-arac]");
if (arac) {
  const alanlar = [...arac.querySelectorAll("[data-yukleme]")];
  const dosyalar = alanlar.map(() => null);
  const baslat = arac.querySelector("[data-baslat]");
  const onay = arac.querySelector("[data-onay]");
  const durum = arac.querySelector("[data-durum]");
  const guncelle = () => {
    baslat.disabled = dosyalar.some((d) => !d) || (onay && !onay.checked);
    durum.hidden = true;
  };
  alanlar.forEach((kap, i) =>
    yuklemeAlani(kap, (dosya) => {
      dosyalar[i] = dosya;
      guncelle();
    })
  );
  onay?.addEventListener("change", guncelle);

  baslat.addEventListener("click", async () => {
    const yazi = baslat.textContent;
    baslat.disabled = true;
    baslat.textContent = "Analiz ediliyor";
    try {
      const veri = await analizEt(arac.dataset.arac, dosyalar);
      const bolum = document.getElementById("sonuc");
      bolum.querySelector("h2").textContent = "Analiz sonucu";
      sonucCiz(bolum.querySelector("[data-ornek]"), arac.dataset.arac, veri);
      bolum.scrollIntoView();
    } catch (hata) {
      durum.innerHTML =
        hata.kod === "bagli-degil"
          ? '<b>Analiz henüz yapılamıyor</b>Fotoğrafın hazır, ama analiz motoru siteye daha bağlanmadı. <a href="#sonuc">Örnek sonucu gör</a>'
          : "<b>Analiz tamamlanamadı</b>Sunucuya ulaşılamadı. Biraz sonra yeniden dene.";
      durum.hidden = false;
    }
    baslat.textContent = yazi;
    baslat.disabled = false;
  });
}
