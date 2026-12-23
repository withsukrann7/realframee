// ÖRNEK SONUÇLAR
// Buradaki yüzdeler tasarımı göstermek için yazıldı, gerçek bir ölçüm değildir.
// kutu: yüzün yeri, görselin yüzdesi olarak [sol, üst, genişlik, yükseklik]
const ORNEKLER = {
  deepfake: {
    ornek: true,
    gorsel: "gorsel/ornek-iki-yuz.webp",
    gorselAciklama: "Noktalarla çizilmiş iki yüz",
    isiHaritasi: "gorsel/ornek-iki-yuz-isi.webp",
    sonuclar: [
      {
        ad: "Yüz 1",
        kutu: [4, 13, 43.5, 76],
        skor: 82,
        aciklama: "Ağız çevresinde ve çene hattında yüzün geri kalanıyla uyuşmayan geçişler var. Bu izler yüz değiştirmede sık görülür.",
        bolgeler: [["Ağız çevresi", "Yüksek"], ["Çene hattı", "Yüksek"], ["Göz çevresi", "Orta"]],
      },
      {
        ad: "Yüz 2",
        kutu: [58, 17, 35.5, 73],
        skor: 12,
        aciklama: "Bu yüzde belirgin bir oynama izi görünmüyor. Işık yönü ve doku yüzün tamamında tutarlı.",
        bolgeler: [["Ağız çevresi", "Düşük"], ["Çene hattı", "Düşük"], ["Göz çevresi", "Düşük"]],
      },
    ],
  },
  "yapay-gorsel": {
    ornek: true,
    gorsel: "gorsel/ornek-manzara.webp",
    gorselAciklama: "Noktalarla çizilmiş, güneşli bir dağ manzarası",
    isiHaritasi: "gorsel/ornek-manzara-isi.webp",
    sonuclar: [
      {
        ad: "Görselin tamamı",
        skor: 58,
        aciklama: "Güneşin çevresindeki ışık doğal görünüyor, fakat tepelerin gölgesi ışığın yönüne tam uymuyor. İşaretler tek başına karar vermeye yetmiyor.",
        bolgeler: [["Işık ve gölge", "Yüksek"], ["Doku tekrarı", "Orta"], ["Kenar geçişleri", "Orta"]],
      },
    ],
  },
};
