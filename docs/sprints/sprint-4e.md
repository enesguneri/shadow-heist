# Sprint 4e — Aşamaları Karşılaştırma ve Gerçekçi Görünüm

> **Tarih:** 12.12.2026
> **Durum:** ✅ Tamamlandı (Enes görünümü 13.12.2026'da onayladı, karar 4e.8)
> **Çıkış noktası:** Enes'in istekleri: "evrim ekranını Episodes'a ekleyelim" ve "haritanın görüntüsünü ve karakterleri biraz daha
> gerçekçi yapabilir miyiz? görüntüleri gerekirse antigravity cli ile üret"
> **Rapordaki yeri:** Uygulama → Görselleştirme; Sonuçlar → öğrenmenin aşamaları

## Kararlar (12.12.2026, Enes onayladı)

| # | Karar |
|---|---|
| 4e.1 | **Evrim ekranı ayrı sekme değil, Episodes içinde "Compare stages" görünümü.** Episodes da aynı kontrol noktalarını kullanıyor ve seçili eğitim zaten orada. |
| 4e.2 | **Aşamalar otomatik:** başlangıç, eğitimin %10'u, %30'u ve sonu (kontrol noktası aralığına yuvarlanır). level_02: 0 / 5.000 / 15.000 / 50.000; level_01: 0 / 2.000 / 6.000 / 20.000. |
| 4e.3 | **Yerleşim 2×2 ızgara,** yan panel yok. Üstte ince bir çubuk: oynat, hız, *Next episode*, seed. |
| 4e.4 | **Her müzenin altında:** aşamanın adı, gösterilen bölümün sonucu ve 100 test bölümünde ölçülen oranlar (hazine, kaçış). |
| 4e.5 | **Dördü aynı bölüm seed'iyle aynı anda başlar, keşif kapalı.** Biten müze sonucunu gösterip bekler; *Next episode* dördünü yeni seed'le başlatır. Otomatik oynatma yok. |
| 4e.6 | **Karşılaştırmada ısı haritası kapalı;** sahneler sade kalır. |
| 4e.7 | **Gerçekçilik seviye 1 + 2:** ışık ve malzeme iyileştirmesi, Antigravity CLI (`agy`) ile üretilen zemin, duvar ve tablo dokuları. Seviye 3 (iskeletli 3D karakter modelleri) yeni bağımlılık ve dış indirme gerektirdiği için yapılmaz; raporda gelecek çalışma olarak yazılır. |
| 4e.8 | **Dokular soluk ve düşük kontrastlı** olur ki ısı haritası, oklar ve görüş konisi okunabilir kalsın. Önce birkaç örnek doku iki temada gösterilir, Enes beğenirse hepsine geçilir. |

### Episodes ile farkı

| | Episodes | Compare stages |
|---|---|---|
| Ne gösterir | Eğitim sırasında yaşanmış bölüm | Eğitimin bir anındaki ajanın test bölümü |
| Keşif (ε) | Açık | Kapalı |
| Bölüm koşulları | Her bölümde farklı | Dört aşamada aynı seed |

Episodes'ta erken bir bölümdeki yakalanma ya öğrenme eksikliğinden ya da ε'nin zorladığı rastgele bir hamleden gelebilir.
Karşılaştırma ikisini de sabitler; aradaki fark yalnızca ajanın ne kadar öğrendiğidir.

Karar 4e.3'ten küçük bir sapma: oynat, adım ve hız üst çubukta değil, alttaki ortak oynatma çubuğunda. Aynı düğmelerin
iki yerde olmaması için; üst çubukta geri dönüş, başlık, seed ve *Next episode* var.

## Yapılanlar

### Aşamaları karşılaştırma

| Dosya | Değişiklik |
|---|---|
| `server/protocol.py` | `PlayRequest.episode` (yalnızca Q-learning ve eğitimin kendi haritası; değilse 422), `StageRow`, `StagesView` |
| `server/runs.py` | `stage_episodes` (karar 4e.2), `stage_agent` (kontrol noktasının ya da son tablonun ajanı), `stages` (100 test bölümü, eğitim dosyası değişene kadar saklanır) |
| `server/sessions.py`, `server/app.py` | `play`'e hazır ajan verilebilir; `GET /api/runs/{id}/stages` |
| `web/js/logic/compare.js` (yeni) | Aşama başlığı, oranlar, ortak saatte kare seçimi, durum satırı |
| `web/js/modes/compare.js` (yeni) | 2×2 ızgara, dört sahne, aynı seed ile dört istek |
| `web/js/modes/viewer.js` | *Compare training stages* düğmesi, görünüme girip çıkma |
| `web/js/scene/scene.js`, `player.js` | `setActive` (görünmeyen sahne çizilmez), `bottomRoom`; olay işaretleri isteğe bağlı |

level_02_seed0'da ölçülen aşamalar (100 test bölümü, seed 10.000'den başlayarak):

| Aşama | Hazine | Kaçış |
|---|---|---|
| Başlangıç | %0 | %0 |
| 5.000. bölüm | %40 | %0 |
| 15.000. bölüm | %98 | %76 |
| Eğitim sonu | %100 | %99 |

Dört aşamanın ölçümü level_02'de yaklaşık 1,5 saniye sürüyor; sonuç saklandığı için bir kez yapılır.

### Gerçekçi görünüm

- **Dokular** (`web/assets/textures/`): Antigravity CLI (`agy`, `image-generator` alt ajanı) ile üretildi, sonra gri ayrıntı
  dokusuna çevrildi (ortalama 0,9–0,94, düşük kontrast). Köşe rengiyle çarpıldıkları için temanın rengi ve dama deseni korunur.
  Zemin: mermer (her karoda levhanın başka bir çeyreği, başka yöne dönük). Duvar ve çiçeklik yanları: damask duvar kâğıdı.
  Halılar ve kıyafetler: dokuma kumaş. Üretilen parke dokusu kullanılmadı.
- **Tablolar:** dört özgün yağlı boya (manzara, portre, deniz, natürmort). Gerçek bir eser ya da kişi değildir.
- **Seviye 1:** karakterlerin altında yumuşak temas gölgesi; kıyafetlerde kumaş dokusu; baş %12 küçük, burun ve kulak eklendi;
  mermer zemin biraz daha parlak (pürüzlülük 0,42).
- `parts.js`: `StaticMesh` artık doku koordinatı (UV) taşıyor; `sharedTexture` her resmi bir kez yükler, sahneler paylaşır.

![Compare training stages](sprint-4e-compare.jpg)
![Watch, açık tema](sprint-4e-watch.jpg)
![Yakın çekim: mermer zemin, duvar kâğıdı, temas gölgesi](sprint-4e-closeup.jpg)

### Karşılaşılan sorun

- **Aşama oranları her hesaplamada biraz değişiyordu.** Kök neden: ajanın eşitlik bozan rastgele üreteci tohumsuz kurulmuştu;
  boş Q-tablosunda bütün eylemler eşit olduğu için her çalıştırmada başka hamleler seçiliyordu. `evaluate` komutundaki gibi
  `seed=0` ile kurulunca sonuç sabitlendi. Hatayı yazılan test yakaladı.

## Doğrulama

| Kontrol | Sonuç |
|---|---|
| `pytest` | 294 test geçti (14 yeni) |
| `node --test` | 57 test geçti (5 yeni) |
| `ruff check`, `ruff format --check` | temiz |
| Tarayıcı, 1366×768 | Karşılaştırma iki temada açılıyor; biten aşama sonucunu gösterip bekliyor; *Back to episodes* bölümü geri getiriyor; karşılaştırma açıkken eğitim değişince yeni eğitimle sürüyor; sekme değişince kapanıyor; Watch ve Episodes'ta dokular yükleniyor, ısı haritası okunabilir; konsolda hata yok |
| Doğrulanmayan | 1920×1080, projeksiyon cihazı; dokuların ilk açılıştaki yüklenme süresi ölçülmedi (toplam ~260 KB) |
