# Sprint 4c — Oyun Görünümü

> **Tarih:** 10.12.2026
> **Durum:** ✅ Tamamlandı
> **Çıkış noktası:** Enes'in isteği: "karakterleri ve haritayı daha güzelleştirebilir miyiz, gerçek bir oyun gibi görünsün"
> **Rapordaki yeri:** Uygulama → Görselleştirme

## Hedef

Basit geometrilerin (kapsül, silindir, kutu) yerine karakterler ve bir müze. Oyunun kuralları, eğitim ve sunucu değişmez;
yalnızca `web/` değişir.

## Kararlar (10.12.2026, Enes onayladı)

| # | Karar |
|---|---|
| 4c.1 | **Renk: A · Night Museum.** Uygulamanın paletine uyuyor; diğer seçenekte (B · Grand Gallery, ahşap zemin) kehribar görüş alanı zeminde kayboluyordu. |
| 4c.2 | **Modeller kodla çizilir.** Hazır 3D model dosyası, lisans ve yeni bir yükleyici gerekmez. |
| 4c.3 | **Isı haritası Trained agent ve Human'da kapalı başlar** (zemini boyayıp müzeyi örttüğü için), Live training ve Episode viewer'da açık. Ayar her sekmede ayrı hatırlanır. |
| 4c.4 | **Fener geri geldi:** gardiyanın elinde, kısa ve yalnızca süs. Karar 4b.1 geçerli: gardiyanın gördüğü yer boyalı karolardır. (4b'de aydınlık sahnede görünmediği için kaldırılan, sahneyi aydınlatan bir ışıktı; bu, çizilmiş bir koni.) |

## Yapılanlar

| Dosya | Sorumluluk |
|---|---|
| `js/scene/characters.js` (yeni) | Hırsız (çizgili kazak, maske, bere, hazine alınca çuval) ve gardiyan (üniforma, fener, INVESTIGATE'te kırmızı "!") |
| `js/scene/museum.js` (yeni) | Zemin, duvarlar, halı (gölge hücresi), tablolar, kapı, heykel, hazine |
| `js/scene/parts.js` (yeni) | Ortak parçalar; `StaticMesh` sabit parçaları tek mesh'te birleştirir |
| `js/logic/museum.js` (yeni) | Çizim yapmayan hesaplar: duvar türü, tablo yerleri, yön, adım, kamera çerçevesi → `node --test` |
| `js/scene/scene.js` | Yeni modeller, yürüyüş, bölüm sonu efekti; kamera haritayı tam sığdırır |
| `js/main.js` | Isı haritası ayarı sekme başına |
| `js/modes/*.js` | Son karede bölümün sonucunu sahneye iletir |
| `styles/theme.css` | Müze renkleri (renklerin tek kaynağı hâlâ burası) |

- **Duvarlar kamerayı kapatmaz:** kamera güneybatıda. Kuzey ve doğu duvarları bu yüzden yüksek (tablolar orada), güney ve batı alçak.
- **Görünüş kareden gelir:** hırsızın yönü karedeki `executed_action`'dan (kaydıysa gerçekten gittiği yön), çuval `has_item`'dan,
  "!" gardiyanın modundan. Bacaklar yalnızca oynatırken oynar; kare ileri/geri yine anında (karar 4b.6).
- **Bölüm sonu:** kaçınca hırsız sevinir ve yeşil halka yayılır; yakalanınca ellerini kaldırır ve kırmızı halka yayılır (1,1 sn,
  yalnızca oynatırken).

## Karşılaşılan sorunlar

- **Doku sızıntısı:** harita her değiştiğinde eski dokular ekran kartında kalıyordu (10 değişimde 28 → 128). Kök neden: Three.js
  kaynakları kendiliğinden bırakmaz, malzemenin `dispose()`'u dokusunu kapsamaz. Artık dokular da bırakılıyor (14 → 13).
- **Işık sayısı:** hazine alınınca ışığını gizlemek tüm malzemelerin yeniden derlenmesine yol açardı; onun yerine parlaklığı 0 yapılıyor.

## Doğrulama

| Kontrol | Sonuç |
|---|---|
| `node --test "web/tests/*.test.js"` | 43 test geçti (6'sı yeni) |
| Isı haritası rengi lejantla aynı | 81 / 81 hücre |
| Fare ipucu doğru hücreyi buluyor | 82 / 82 hücre |
| Yürüyüş | Oynatırken bacak açısı −0,74 … +0,75 rad |
| Bölüm sonu | Kaçış ve tespit duruşları; efekt yalnızca oynatırken |
| Sekmeler | Trained, Human: ısı haritası kapalı; Viewer: Auto. Live formu açılıyor. Konsolda hata yok |
| Bir karenin çizimi | 1366×768: 3,19 ms · 1920×1080: 2,66 ms (60 FPS sınırı 16,7 ms); 123 çizim çağrısı, 50.280 üçgen |

Performans, 4b'deki yöntemle ölçüldü (sahne elle çizdirilip `gl.finish()` ile beklendi; gerçek FPS değil) ve o sırada arka planda
5c eğitimleri koşuyordu; boştaki bilgisayarda daha iyi olması beklenir.

**Doğrulanmayan:** gerçek projeksiyondaki görünüm ve "hareketi azalt" ayarı (4b'deki gibi).

Görüntüler: `sprint-4c-play.jpg` (seed 42, adım 45), `sprint-4c-detected.jpg` (Shortest path, seed 42, son kare).
