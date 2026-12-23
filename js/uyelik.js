// Giriş, kayıt, panel ve iletişim formu. Bilgiler sunucu/uyelik.py dosyasına gider.

const sayfa = document.getElementById("icerik");

function formuBagla(kimlik, gonder) {
  const form = document.getElementById(kimlik);
  if (!form) return;
  const not = form.querySelector(".form-not");
  const dugme = form.querySelector("button[type=submit]");
  form.addEventListener("submit", async (olay) => {
    olay.preventDefault();
    not.hidden = true;
    dugme.disabled = true;
    try {
      const mesaj = await gonder(Object.fromEntries(new FormData(form)), form);
      if (mesaj) not.textContent = mesaj;
      not.hidden = !mesaj;
    } catch (hata) {
      not.textContent = hata.message;
      not.hidden = false;
    }
    dugme.disabled = false;
  });
}

/* ---------- Giriş ve kayıt ---------- */

const panelegit = () => location.assign("panel.html");
formuBagla("giris-formu", (bilgi) => istek("POST", "/api/giris", bilgi).then(panelegit));
formuBagla("kayit-formu", (bilgi) => istek("POST", "/api/kayit", bilgi).then(panelegit));

/* ---------- İletişim ---------- */

formuBagla("iletisim-formu", async (bilgi, form) => {
  await istek("POST", "/api/mesaj", bilgi);
  form.reset();
  return "Mesajın bize ulaştı. Teşekkürler.";
});

/* ---------- Panel ---------- */

const ARAC_ADLARI = { "yapay-gorsel": "Yapay Zekâ Görsel Analizi", deepfake: "Deepfake Analizi" };

function satirYap(kayit) {
  const karar = kararBul(kayit.skor);
  const satir = document.createElement("tr");
  const tarih = new Date(kayit.tarih * 1000).toLocaleString("tr-TR", { dateStyle: "short", timeStyle: "short" });
  [kayit.dosya, ARAC_ADLARI[kayit.arac], tarih].forEach((yazi) => (satir.insertCell().textContent = yazi));
  const sonuc = document.createElement("b");
  sonuc.className = karar;
  sonuc.textContent = `${KARARLAR[kayit.arac][karar]}, %${yuzdeYaz(kayit.skor)}`;
  satir.insertCell().append(sonuc);
  const sil = document.createElement("button");
  sil.type = "button";
  sil.className = "satir-sil";
  sil.textContent = "Sil";
  sil.setAttribute("aria-label", `${kayit.dosya} kaydını sil`);
  sil.addEventListener("click", async () => {
    sil.disabled = true;
    try {
      await istek("DELETE", `/api/analizler/${kayit.id}`);
      satir.remove();
      gecmisiGoster();
    } catch {
      sil.disabled = false;
    }
  });
  satir.insertCell().append(sil);
  return satir;
}

function gecmisiGoster() {
  const bos = !sayfa.querySelector("#gecmis tbody").children.length;
  sayfa.querySelector("#gecmis .tablo").hidden = bos;
  sayfa.querySelector("#gecmis .form-kart").hidden = !bos;
}

async function paneliAc() {
  const uyari = sayfa.querySelector(".panel-not");
  try {
    const { uye } = await istek("GET", "/api/ben");
    if (!uye) return location.replace("giris.html");
    sayfa.querySelector("h1").textContent = `Merhaba, ${uye.ad}`;
    document.getElementById("ayar-ad").value = uye.ad;
    document.getElementById("ayar-eposta").value = uye.eposta;
    const kayitlar = await istek("GET", "/api/analizler");
    sayfa.querySelector("#gecmis tbody").append(...kayitlar.map(satirYap));
    gecmisiGoster();
    document.getElementById("panel-icerik").hidden = false;
  } catch (hata) {
    uyari.textContent = hata.message;
    uyari.hidden = false;
  }
}

if (document.getElementById("panel-icerik")) {
  paneliAc();
  formuBagla("ayar-formu", async (bilgi, form) => {
    await istek("PUT", "/api/hesap", bilgi);
    form.querySelectorAll("[type=password]").forEach((g) => (g.value = ""));
    sayfa.querySelector("h1").textContent = `Merhaba, ${bilgi.ad}`;
    return "Değişikliklerin kaydedildi.";
  });
  formuBagla("sil-formu", async (bilgi) => {
    await istek("POST", "/api/hesap/sil", bilgi);
    location.assign("index.html");
  });
  document.getElementById("cikis").addEventListener("click", async () => {
    await istek("POST", "/api/cikis").catch(() => {});
    location.assign("index.html");
  });
}

// Giriş yapmış kişi giriş sayfasını açarsa paneline gider
if (document.getElementById("giris-formu") && SUNUCU)
  istek("GET", "/api/ben").then(({ uye }) => uye && location.replace("panel.html"), () => {});
