// Üst menü ve alt bilgi. Bütün sayfalar burayı kullanır:
// menüye bir şey eklemek için yalnızca bu dosyayı değiştirmek yeter.

const ARACLAR = [
  ["deepfake-analizi.html", "Deepfake Analizi"],
  ["yapay-gorsel-analizi.html", "Yapay Zekâ Görsel Analizi"],
  ["yuz-karsilastirma.html", "Yüz Karşılaştırma"],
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

  // Henüz sunucuya bağlı olmayan formlar: hiçbir bilgi gönderilmez veya saklanmaz
  document.querySelectorAll("form[data-bagli-degil]").forEach((form) =>
    form.addEventListener("submit", (olay) => {
      olay.preventDefault();
      form.querySelector(".form-not").hidden = false;
    })
  );
});
