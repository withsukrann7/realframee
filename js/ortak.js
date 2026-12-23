// Üst menü ve alt bilgi. Bütün sayfalar burayı kullanır:
// menüye bir şey eklemek için yalnızca bu dosyayı değiştirmek yeter.

const ARACLAR = [
  ["yapay-gorsel-analizi.html", "Yapay Zekâ Görsel Analizi"],
  ["deepfake-analizi.html", "Deepfake Analizi"],
];
const SAYFALAR = [
  ["deepfake-nedir.html", "Deepfake Nedir?"],
  ["nasil-calisir.html", "Nasıl Çalışır?"],
  ["hakkimizda.html", "Hakkımızda"],
  ["iletisim.html", "İletişim"],
];
const YASAL = [
  ["gizlilik.html", "Gizlilik Politikası"],
  ["kvkk.html", "KVKK Aydınlatma Metni"],
  ["kosullar.html", "Kullanım Koşulları"],
];

// Site http://localhost:8000 adresinden açılınca sunucu (sunucu/ana.py) kullanılır.
// index.html çift tıklanarak açılırsa sunucu yoktur.
const SUNUCU = location.port === "8000" ? location.origin : "";

// Sunucuya istek gönderir. Sorun olursa kullanıcıya gösterilebilecek bir mesajla hata verir.
async function istek(yontem, yol, bilgi) {
  if (!SUNUCU) throw new Error("Bu bölüm için siteyi sunucuyla açmalısın: python sunucu/ana.py, sonra http://localhost:8000");
  let yanit;
  try {
    yanit = await fetch(SUNUCU + yol, {
      method: yontem,
      headers: bilgi ? { "Content-Type": "application/json" } : {},
      body: bilgi ? JSON.stringify(bilgi) : undefined,
    });
  } catch {
    throw new Error("Sunucuya ulaşılamadı. Biraz sonra yeniden dene.");
  }
  const veri = await yanit.json().catch(() => ({}));
  if (!yanit.ok) throw new Error(typeof veri.detail === "string" ? veri.detail : "Bir sorun oldu. Biraz sonra yeniden dene.");
  return veri;
}

const buSayfa = location.pathname.split("/").pop() || "index.html";
const baglantilar = (liste) =>
  liste
    .map(([adres, ad]) => `<a href="${adres}"${adres === buSayfa ? ' aria-current="page"' : ""}>${ad}</a>`)
    .join("");

document.getElementById("ust").innerHTML = `
  <div class="ust-ic">
    <a class="logo" href="index.html"><img src="gorsel/logo-acik.svg" width="82" height="57" alt="RealFrame ana sayfa"></a>
    <button class="menu-ac" type="button" aria-expanded="false" aria-controls="menu">Menü</button>
    <nav class="menu" id="menu" aria-label="Ana menü">
      <div class="acilir">
        <button class="menu-baslik" type="button" aria-expanded="false">Araçlar</button>
        <div class="acilir-liste">${baglantilar(ARACLAR)}</div>
      </div>
      ${baglantilar(SAYFALAR)}
      <a class="giris" href="giris.html">Giriş yap</a>
    </nav>
  </div>`;

// Giriş yapılmışsa menüdeki "Giriş yap" yerine "Hesabım" yazar
if (SUNUCU)
  istek("GET", "/api/ben").then(({ uye }) => {
    if (!uye) return;
    const baglanti = document.querySelector(".menu .giris");
    baglanti.href = "panel.html";
    baglanti.textContent = "Hesabım";
  }, () => {});

// Telefonda menüyü aç / kapat
const menu = document.getElementById("menu");
const menuAc = document.querySelector(".menu-ac");
menuAc.addEventListener("click", () => {
  const acik = menu.classList.toggle("acik");
  menuAc.setAttribute("aria-expanded", acik);
  menuAc.textContent = acik ? "Kapat" : "Menü";
});

// Bilgisayarda "Araçlar" listesini aç / kapat
const acilir = document.querySelector(".acilir");
const acilirDugme = acilir.querySelector("button");
function araclariAc(acik) {
  acilir.classList.toggle("acik", acik);
  acilirDugme.setAttribute("aria-expanded", acik);
}
acilirDugme.addEventListener("click", () => araclariAc(!acilir.classList.contains("acik")));
document.addEventListener("click", (olay) => {
  if (!acilir.contains(olay.target)) araclariAc(false);
});
document.addEventListener("keydown", (olay) => {
  if (olay.key === "Escape") araclariAc(false);
});

// Alt bilgi, sayfanın geri kalanı yüklendikten sonra eklenir
document.addEventListener("DOMContentLoaded", () => {
  document.getElementById("alt").innerHTML = `
    <div class="alt-ic">
      <div>
        <a class="logo" href="index.html"><img src="gorsel/logo-acik.svg" width="104" height="72" alt="RealFrame ana sayfa"></a>
        <p>Bir görselin gerçek mi, yapay mı olduğunu anlamana yardım eder.</p>
      </div>
      <nav aria-label="Araçlar"><h2>Araçlar</h2>${baglantilar(ARACLAR)}</nav>
      <nav aria-label="RealFrame"><h2>RealFrame</h2>${baglantilar(SAYFALAR)}</nav>
      <nav aria-label="Yasal metinler"><h2>Yasal</h2>${baglantilar(YASAL)}</nav>
    </div>
    <p class="alt-son" style="max-width:none">© ${new Date().getFullYear()} RealFrame. Sonuçlar olasılık bildirir, kesin kanıt yerine geçmez.</p>`;
});

// Sekmeler (giriş/kayıt ve panel sayfaları)
document.addEventListener("DOMContentLoaded", () => {
  document.querySelectorAll(".sekmeler").forEach((grup) => {
    const dugmeler = [...grup.querySelectorAll("button")];
    const sec = (secilen) =>
      dugmeler.forEach((d) => {
        d.setAttribute("aria-selected", d === secilen);
        document.getElementById(d.getAttribute("aria-controls")).hidden = d !== secilen;
      });
    dugmeler.forEach((d) => d.addEventListener("click", () => sec(d)));
  });
});
