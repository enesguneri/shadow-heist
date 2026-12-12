# Sprint 4d — Sade Arayüz ve Açık Mod

> **Tarih:** 11.12.2026
> **Durum:** ✅ Tamamlandı
> **Çıkış noktası:** Enes'in isteği: "arayüz çok karışık görünüyor, biraz basitleştirip güzelleştirir misin, bir de açık mod ekleyelim"
> **Rapordaki yeri:** Uygulama → Görselleştirme

## Teşhis

Her ayar ve her bilgi aynı anda, aynı ağırlıkta ekrandaydı: sağ panelde yedi bölüm, 4–5 seçenekli düğme grupları yan yana,
sahnenin altında ısı haritası çubuğu, altta dokuz kontrollü oynatma çubuğu. Göz neye bakacağını bilemiyordu.

## Kararlar (11.12.2026, Enes onayladı)

| # | Karar |
|---|---|
| 4d.1 | **Sağ panel üç katman:** seçimler → tek büyük sonuç ve gardiyanın durumu → açılır bölümlerde ayrıntılar. Q-değerleri Trained agent ve Episode viewer'da açık başlar. |
| 4d.2 | **Sekme adları:** Train · Episodes · Watch · Play. Arayüz İngilizce kalır (karar 1.4). |
| 4d.3 | **4 ve daha fazla seçenek açılır liste** (ajan, müze, seviye, bölüm süzgeci); 2–3 seçenek düğme grubu kalır. |
| 4d.4 | **Isı haritası ve oklar tek "Heatmap ▾" menüsünde;** renk açıklaması yalnızca ısı haritası açıkken görünür. |
| 4d.5 | **Oynatma çubuğu:** oynat, ◀ ▶, olay işaretli zaman çizgisi, hız menüsü. "Başa dön" düğmesi kalkar (zaman çizgisini başa çekmek aynı işi görür). Play'deki tuş açıklaması sahnenin köşesine geçer. |
| 4d.6 | **Açık palet: A · Gün Işığı** (mavi duvarlar, açık mermer zemin). Gölge halıları iki temada da çivit: aynı renk aynı anlamı taşır. B · Yeşil Galeri'nin bordo halıları "yakalandı" kırmızısına fazla yakındı. |
| 4d.7 | **Varsayılan tema:** ilk açılışta bilgisayarın ayarı, sonra seçilen tema hatırlanır. Sunumda açık mod önerilir (projeksiyonda siyah griye döner). |
| 4d.8 | **Watch'ta otomatik oynatma kapalı başlar** (12.12.2026'da sonradan eklendi): bölüm bitince durur, sıradaki *Next episode* ile gelir. "Seed and playback" bölümündeki kutuyla açılabilir. Karar 4.1'deki "arka arkaya otomatik" davranışın yerini alır. |

Görüş alanı açık zeminde seçilsin diye açık temada daha koyu turuncu (`#F29A0C`) ve daha opak (0,62) çizilir.
Isı haritasının renkleri iki temada aynıdır (lejantla birebir aynı kalsın diye, karar 4b.2).

## Yapılanlar

| Dosya | Değişiklik |
|---|---|
| `styles/theme.css` | Açık tema (`:root[data-theme="light"]`); yeni değişkenler `--accent`, `--stage`, `--overlay`, `--vision-opacity` |
| `styles/app.css` | Yeni yerleşim: 340 px sağ panel, açılır bölümler, büyük sonuç, ısı haritası menüsü, yeni oynatma çubuğu |
| `index.html` | Tema sayfa çizilmeden konur; yeni sekme adları, tema düğmesi, ısı haritası menüsü, Play tuş açıklaması |
| `js/logic/theme.js` (yeni) | İlk tema ve düğme yazısı (test edilir) |
| `js/logic/play.js` | `agentHeadline`, `sessionLine`: Watch sekmesinin büyük sonucu (test edilir) |
| `js/hud/hud.js` | Açılır liste, etiketli alan, açılır bölüm, büyük sonuç, adım satırı; gardiyan tek satırda |
| `js/scene/scene.js` | `setTheme()`: renkler yeniden okunur, müze yeni renklerle kurulur, son kare ve ısı haritası yeniden çizilir |
| `js/main.js`, `js/player.js` | Tema düğmesi, ısı haritası menüsü; bağlantı yalnızca koptuğunda gösterilir; hız açılır listede |
| `js/modes/*.js` | Dört sekmenin paneli üç katmana indi |

- **Tema değişince sahne:** 3D sahne renklerini CSS değişkenlerinden okur, malzemeler bir kez oluşturulur. Bu yüzden tema
  değişince müze yeniden kurulur (eski malzemeler ve dokular bırakılır, 4c'deki sızıntı düzeltmesi geçerli) ve son kare
  karakterler kaymadan yeniden çizilir.
- **Politika okları** iki temada da açık renkli: yalnızca ısı haritasının üstünde görünürler ve ısı renkleri iki temada aynı.
- **Sayfa açılırken yanıp sönme yok:** tema, sayfa çizilmeden önce `index.html`'deki küçük bir betikle konur.

## Doğrulama

| Kontrol | Sonuç |
|---|---|
| `node --test "web/tests/*.test.js"` | 52 test geçti (8'i yeni) |
| `pytest` | 280 test geçti (sunucu değişmedi) |
| `ruff check`, `ruff format --check` | Temiz |
| Tarayıcı, 1366×768, iki tema | Dört sekme açılıyor, konsolda hata yok. Tema oynatma sırasında değişince karakterler yerinde kalıyor. Isı haritası menüsü ve oklar çalışıyor. Episodes paneli kaydırma olmadan sığıyor. Watch'ta yeni müze ve DQN başlığı doğru. Play'de tuşla hamle ve tavsiye bölümü çalışıyor |

**Doğrulanmayan:** gerçek projeksiyondaki görünüm; Train sekmesinde çalışan bir eğitimin yeni paneli (mevcut eğitimin
üzerine yazmamak için eğitim başlatılmadı, form ve sonuç ekranı denenmedi); 1920×1080.

Görüntüler: `sprint-4d-light.jpg` (Watch, açık), `sprint-4d-dark.jpg` (Episodes, koyu).
