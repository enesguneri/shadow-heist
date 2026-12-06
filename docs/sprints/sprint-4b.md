# Sprint 4b — Görsel Cila

> **Başlangıç:** 06.12.2026
> **Durum:** ✅ Tamamlandı (06.12.2026)
> **Dayandığı kararlar:** `sprint-4a-design.md` (5.5, 5.6, 7.1), aşağıdaki 4b kararları (06.12.2026)
> **Rapordaki yeri:** Uygulama → Görselleştirme (dürüst görselleştirme ilkesi: süs ile veri ayrımı)

## Hedef

Sunumda kullanılabilecek kalitede, internet bağlantısı olmadan çalışan bir demo. Yalnızca `web/` değişir;
Python ve oyun kuralları aynı kalır.

## Dayanak (06.12.2026 itibarıyla ölçülen / okunan)

- Gardiyanın görüşü: menzil 4 hücre, koni 90°; duvar arkası **hücre çizgisiyle** (Bresenham) denetlenir (`env/vision.py`).
  Three.js gölgesi ise ışığı geometrik izler. Bu yüzden bazı köşe hücrelerinde ışık ile kural farklı sonuç verir.
- Isı rengi zemin karosunun malzeme rengine yazılıyordu ve karo ışıkla gölgeleniyordu: ekrandaki renk lejanttakiyle birebir değildi.
- Oynatıcı 1×'te adım başına 167 ms, 4×'te 42 ms; karakterler hücreden hücreye zıplıyordu.
- Bloom (gerçek parlama) Three.js `addons` klasöründeki EffectComposer'ı ister; projede yalnızca çekirdek dosyalar var.

## Kararlar (06.12.2026, Enes onayladı)

| # | Karar |
|---|---|
| 4b.1 | **Fener yalnızca görsel efekt.** Görüş alanını kehribar karolar göstermeye devam eder; kuralla birebir uyuşan tek gösterim onlar. *Güncelleme (06.12.2026, 4b.3'ün sonucu): fener kaldırıldı; aydınlık sahnede görünmüyordu.* |
| 4b.2 | **Isı haritası ışıktan etkilenmez:** açıkken hücre rengi lejanttakiyle birebir aynı (ışıksız malzeme). Bedeli: ısı haritası açıkken fener zeminde görünmez. |
| 4b.3 | **Sahne karanlığı Enes'e iki ekran görüntüsüyle sorulur** (4b-2'nin başında). *Sonuç (06.12.2026): **yalnızca Bright**, aşağıdaki "Işık kararı".* |
| 4b.4 | ~~**Night / Bright düğmesi** sahne köşesinde.~~ *Kaldırıldı (06.12.2026): tek ışık düzeyi kaldığı için düğmeye gerek yok.* |
| 4b.5 | **Bloom yok;** parlama yarı saydam, toplamalı (additive) bir halkayla taklit edilir. Yeni dosya eklenmez. |
| 4b.6 | **Kayma animasyonu yalnızca oynatırken.** Zaman çubuğu, kare ileri/geri ve olay işaretleri konumu anında değiştirir: bir kare incelenirken ekranda o karenin gerçek konumu görünür. |
| 4b.7 | **"Hareketi azalt" ayarı** (`prefers-reduced-motion`) açıksa animasyonlar kapanır. |
| 4b.8 | **Zaman kutusu 2 gün.** Yetmezse ilk kısılanlar Night / Bright düğmesi ve okların animasyonu. |

**Varsayım:** Onay 06.12.2026'da geldiği için 2 günlük zaman kutusu bu tarihten başlar (08.12.2026'ya kadar).

## Kapsam

- **4b-1 — Hareket ve renk geçişleri:** hırsız ve gardiyan hücreler arasında kayar, gardiyan en kısa yönden döner;
  PATROL → INVESTIGATE renk geçişi; ısı haritası renk geçişi (~0,4 sn); politika okları dönerek yön değiştirir ve solarak
  belirir/kaybolur; EXPLORE kararında halka nabız atar ve parlar. Hesap mantığı `js/logic/tween.js`'te, `node --test` ile.
- **4b-2 — Işık ve gölge:** gardiyanın feneri (SpotLight; 90°, 4 hücre), kısılmış genel ışık, duvar ve karakter gölgeleri,
  Night / Bright düğmesi; internetsiz çalışma kontrolü; 1366×768 ve 1920×1080'de FPS ölçümü.

## Doğrulama

pytest, ruff, `node --test`; tarayıcıda kontrol listesi ve ekran görüntüleri; ağ kaydında yalnızca `127.0.0.1` istekleri.
Projeksiyondaki gerçek kontrast burada doğrulanamaz; sunumdan önce Enes dener.

## 4b-1 — Hareket ve renk geçişleri ✅ (06.12.2026)

| Dosya | Değişiklik |
|---|---|
| `js/logic/tween.js` (yeni) | `Tween` (sayı dizisi ara değeri; hareket sürerken hedef değişirse o anki değerden devam eder), yumuşatma eğrisi, en kısa açı, tek adım denetimi, nabız |
| `js/scene/scene.js` | Karakterler ve gardiyanın dönüşü `Tween` ile; görüş rengi tek paylaşılan malzemede; ısı katmanı zeminden ayrı ve ışıksız (karar 4b.2); oklar ve WAIT noktaları hücreye özel malzemeyle solar ve döner; EXPLORE'da toplamalı parlama diski ve nabız atan halka |
| `js/player.js` | Yalnızca oynatma sırasındaki bir sonraki kareye geçişte `{ stepMs }` gönderir; atlama ve kare ileri/geri `null` (anında) |
| `js/modes/*.js`, `js/main.js` | `motion` bilgisini sahneye iletir; Human modunda hamle 160 ms'de kayar |
| `tests/tween.test.js` (yeni) | 9 test |

**Süreler:** hareket = adım aralığının %80'i (1×'te 133 ms, 4×'te 33 ms); görüş rengi 250 ms; ısı haritası 400 ms; oklar 300 ms.
Çapraz ya da daha uzun bir "adım" (yeni bölüm) kaydırılmaz, karakter yerine konur.

**Tarayıcıda doğrulananlar** (sahnenin her ekran karesi kaydedilerek):
- Trained agent oynarken hırsız ve gardiyan ara konumlardan geçiyor (ör. x: 6,06 → 6,37 → 6,85 → 7,0); gardiyan 180° → 90° dönüşünü en kısa yönden yapıyor.
- Kare ileri/geri sonrası kaydedilen konumların hepsi tek değer: anında konumlanıyor (karar 4b.6).
- Human modunda bir hamle: 1,00 → 1,28 → 1,80 → 2,00.
- PATROL → INVESTIGATE: görüş rengi 250 ms'de `#e8a33d` → `#c8463d`.
- Isı katmanı: görünen 81 hücrenin hepsinde ekrandaki renk `heatColor(V)` ile birebir aynı.
- Canlı eğitimde (deneme eğitimi, sonra silindi) harita saniyede bir geliyor, değişen 22–26 hücre ~0,4 sn içinde geçişini tamamlıyor; yeni ziyaret edilen hücreler nötr renkten belirerek ekleniyor.
- EXPLORE kararında halka ve parlama görünüyor (episode 3.000, adım 1).

**Doğrulanamayan:** "Hareketi azalt" ayarı (karar 4b.7) bu tarayıcı panelinde taklit edilemedi; kod her geçiş süresini bu ayar açıkken 0 yapıyor, ama gerçek ayarla denenmedi.

## 4b-2 — Işık ve gölge ✅ (06.12.2026)

| Dosya | Değişiklik |
|---|---|
| `js/scene/scene.js` | Gölge haritası açık; güneş (`DirectionalLight`) haritanın kuzeybatısından, gölge kutusu haritayı tam kaplar; duvarlar ve karakterler gölge düşürür, zemin karoları gölge alır; karakterler ve hazine kendi renklerinde hafif ışık yayar (`emissiveIntensity` 0,35) |

### Işık kararı (karar 4b.3)

Üç ışık düzeyi aynı kareden görüntülendi (level_02, Trained agent, ısı haritası ve oklar kapalı):

| Seçenek | Genel ışık | Güneş / ay ışığı | Fener | Görüntü |
|---|---|---|---|---|
| A · Dark | 0,16 | 0,45 (mavimsi) | 22 | `sprint-4b-light-a-dark.jpg` |
| B · Dim | 0,40 | 0,90 (mavimsi) | 14 | `sprint-4b-light-b-dim.jpg` |
| **Bright** ✅ | 0,90 | 1,80 (beyaz) | yok | `sprint-4b-light-bright.jpg` |

- Fenerin ışığı büyük ölçüde zaten kehribar karoların altına düşüyordu; ayrı bir efekt olarak yalnızca A'da seçiliyordu.
- Enes'in sorusu üzerine projeksiyonun kaba bir taklidi yapıldı (`sprint-4b-projector-sim.jpg`): aydınlık bir sınıfta perdeye
  düşen oda ışığını temsilen tüm tonlar %22 griden başlatıldı (`0,22 + 0,78 · renk`). Bu bir ölçüm değil, yalnızca bir fikir verir.
  A'da gölge hücreleri (hırsızın daha zor görüldüğü `~` hücreleri; oyunun bir bilgisi) zeminle neredeyse aynı griye döndü;
  Bright'ta zemin, gölge hücresi ve duvar ayırt edilebiliyordu.
- **Karar (Enes, 06.12.2026): yalnızca Bright.** Fener (4b.1) ve Night / Bright düğmesi (4b.4) kaldırıldı.
- Bright yalnızca 3D sahnenin ışığıdır; arayüz panelleri koyu palette kalır. Panellerin perdede nasıl göründüğü ancak gerçek
  cihazda denenerek öğrenilebilir (karar 7.1'deki risk açık kalıyor).

Son görünüm (ısı haritası Auto): `sprint-4b-final.jpg`. Isı katmanı ışıksız olduğu için gölge almaz; duvar gölgeleri yalnızca
ısı haritası kapalıyken ya da ziyaret edilmemiş (taralı) hücrelerde görünür.

### Performans

Tarayıcı paneli bu oturumda gizli olduğu için ekran kareleri kısılıyordu; gerçek FPS ölçülemedi. Bunun yerine sahne elle 200 kez
çizdirilip her çizimden sonra `gl.finish()` ile GPU işi de beklendi (aynı bilgisayar, Chromium, `devicePixelRatio` 1,25):

| Pencere | Sahne tuvali | Bir kare | Gölgesiz |
|---|---|---|---|
| 1366×768 | 715×664 | 2,45 ms | — |
| 1920×1080 | 1248×976 | 1,84 ms | 1,22 ms |

60 FPS için bütçe 16,7 ms; ölçülen süreler bunun çok altında. Bir karede 309 çizim çağrısı, 3.384 üçgen. (1366×768 ölçümü ilk
koşudur, ısınma süresini de içerebilir.) Panel görünürken, gölgeler eklenmeden önce ölçülen gerçek hız 144 FPS idi (ekranın yenileme hızı).

### İnternetsiz çalışma

Sayfa yeniden yüklendiğinde ağ kaydındaki 35 isteğin hepsi `127.0.0.1:8000`'e gidiyor (Three.js, yazı tipleri, API). Kodda geçen
tek dış adres `http://www.w3.org/2000/svg`; bu SVG ad alanı tanımıdır, istek yapılmaz.

## Sapmalar

- Fener ve Night / Bright düğmesi kaldırıldı (yukarıdaki ışık kararı). Plandaki "Fener `SpotLight`'ı" maddesi bu yüzden yapılmadı.
- Karakterlere kendi ışığı (emissive) eklendi; planda yoktu. Koyu düzeyler denenirken karakterler seçilemiyordu; Bright'ta da
  projeksiyonda öne çıkmalarına yardım ettiği için bırakıldı.

## Doğrulama Özeti

| Kontrol | Sonuç |
|---|---|
| `node --test "web/tests/*.test.js"` | 37 test geçti (9'u yeni) |
| `pytest` | 201 test geçti (Python değişmedi) |
| `ruff check .`, `ruff format --check .` | temiz |
| Tarayıcı konsolu | hata yok (yeniden yüklemeden sonra) |
| "Hareketi azalt" ayarı | **doğrulanmadı** (panelde taklit edilemedi) |
| Projeksiyon kontrastı | **doğrulanmadı** (gerçek cihaz gerekiyor; sunumdan önce Enes dener) |
