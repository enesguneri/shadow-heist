# Sprint 4a — Arayüz Tasarım Görüşmesi

> **Başlangıç:** 22.11.2026
> **Durum:** ✅ Tamamlandı (02.12.2026). Yazılı plan: `PROJECT_PLAN.md` §7, Sprint 4a-1 / 4a-2 / 4a-3
> **Amaç:** Web arayüzünün ürün ve tasarım kararlarını kod yazılmadan önce Enes'le netleştirmek.
> Görüşme bittiğinde Sprint 4a'nın yazılı planı bu kararlara dayanır.

## Konu sırası

| # | Konu | Durum |
|---|---|---|
| 1 | Ekranlar, akış ve arayüz dili | ✅ Karara bağlandı (23.11.2026) |
| 2 | Canlı eğitim modu | ✅ Karara bağlandı (23.11.2026) |
| 3 | Bölüm izleme modu | ✅ Karara bağlandı (27.11.2026) |
| 4 | Eğitilmiş ajan modu ve insan modu | ✅ Karara bağlandı (30.11.2026) |
| 5 | Analiz katmanı (ısı haritası, keşif/sömürü işareti, Q-değerleri) | ✅ Karara bağlandı (30.11.2026) |
| 6 | Tüm ekranların renksiz tel kafes taslakları | ✅ Karara bağlandı (02.12.2026) |
| 7 | Renk ve yazı tipi seçenekleri | ✅ Karara bağlandı (02.12.2026) |
| 8 | Teknik kararlar ve yazılı sprint planı | ✅ Karara bağlandı (02.12.2026) |

## Konu 1 — Ekranlar, akış ve arayüz dili ✅

| # | Karar |
|---|---|
| 1.1 | **Tek sayfa**, üstte dört mod sekmesi: canlı eğitim · bölüm izle · eğitilmiş ajan · insan modu. Mod değişince sayfa yenilenmez, sahne yerinde kalır. |
| 1.2 | **Yerleşim:** sahne solda (genişliğin ~%65'i), sağ panelde durum + Q-değerleri + moda özel kontroller, altta oynatma çubuğu. |
| 1.3 | **Global eğitim seçici** (ör. `level_02 · seed0`). Bölüm izleme, eğitilmiş ajan ve ısı haritası seçili eğitimin klasöründen (`models/<level>_seed<N>/`) beslenir. |
| 1.4 | **Arayüz dili İngilizce** (rapor ve sunum İngilizce). HUD'da `EXPLORE` / `EXPLOIT` yazar. Terminal araçlarının Türkçe çıktısı değişmez. |
| 1.5 | **Hedef ekran:** masaüstü tarayıcı, 1366×768 – 1920×1080 (dizüstü ve projeksiyon). Mobil desteklenmez. |

**Varsayımlar:** Aynı anda tek kullanıcı ve tek oturum; sunucu yalnızca `localhost` üzerinde çalışır.

**Somut örnek:** Sunumda "Live training" sekmesinden "Episode viewer" sekmesine geçildiğinde sayfa
yenilenmez; aynı 3D harita yerinde kalır, yalnızca sağ panel değişir ve sahne seçili eğitimin
(ör. `level_02 · seed0`) istenen bölümünü oynatmaya başlar.

## Konu 2 — Canlı eğitim modu ✅

Dayanak (Sprint 3a ölçümleri): eğitim level_01'de saniyede ~600–700, level_02'de ~400 bölüm koşuyor;
bir bölümü izlenebilir hızda oynatmak ~5 saniye sürüyor. Eğitim gösterimden binlerce kat hızlı.

| # | Karar |
|---|---|
| 2.1 | **Üç hız modu** (sürekli kaydırıcı yerine): *Watch every episode* (eğitim gösterimi bekler) · *Sample* (eğitim tam hızda, her K bölümden biri kaydedilip oynatılır; K = 100 / 1000) · *Full speed* (sahne durur, yalnızca grafikler ve ısı haritası güncellenir). |
| 2.2 | **Başlatma formu:** harita (level_01 / level_02), gardiyan açık/kapalı, bölüm sayısı, seed. α, γ, ε varsayılan değerlerde; hiperparametre denemeleri Sprint 5'te terminalden. |
| 2.3 | **Kontroller:** Start, Pause/Resume, Stop. Adım adım ilerletme yalnızca Watch modunda. Stop'ta eğitim o ana kadarki haliyle kaydedilir, `run.json`'da yarım kaldığı işaretlenir. |
| 2.4 | **Kayıt:** `train` komutuyla aynı klasör düzeni (`models/<level>_seed<N>/`, kontrol noktaları dahil). Klasör varsa üzerine yazmadan önce onay penceresi. |
| 2.5 | **İki canlı grafik:** (a) son 200 bölümün sonuç oranları (kaçış · tespit/yakalanma · zaman aşımı), (b) son 200 bölümün ortalama getirisi. ε grafiğe çizilmez; sayı + ince ilerleme çubuğu. |
| 2.6 | **Eğitim sonunda otomatik değerlendirme:** 1000 greedy bölüm; Q-learning, en kısa yol ve rastgele ajan karşılaştırması panelde kısa tablo olarak. |

**Varsayımlar:** Aynı anda tek eğitim koşar; eğitim sürerken diğer sekmelere geçilebilir, eğitim arka planda
devam eder. Isı haritası canlı eğitimde en fazla saniyede bir güncellenir.

**Somut örnek:** level_02'de 50.000 bölümlük eğitim *Sample, K = 1000* ile başlatılır. Ekranda önce bölüm 0
oynar. Bir bölümün oynatılması ~5 sn sürerken eğitim ~2000 bölüm ilerler; bu yüzden sıradaki gösterilen,
o an en yeni örnek olur (ör. 2000, 4000…). Aradaki örnekler atlanır, eğitim hiç beklemez. Grafikler 10.000.
bölüm civarındaki sıçramayı canlı gösterir. Bitince panelde "Q-learning 99% · shortest path 21% · random 0%"
tablosu çıkar ve eğitim hemen *Episode viewer*'da açılabilir.

## Konu 3 — Bölüm izleme modu (Episode viewer) ✅

Dayanak: `history.csv` bölüm başına bir satır (level_02'de 50.000); yeniden simülasyon en fazla 999 bölüm
koşturur (level_02'de ≤ ~2.5 sn, sunucu açık olduğu için Python açılışı yok); her karede `slipped`,
`spotted`, `heard`, `has_item` kayıtlı.

| # | Karar |
|---|---|
| 3.1 | **Tıklanabilir grafik:** eğitimin tamamının sonuç oranı grafiği; tıklanan noktadaki bölüm açılır. |
| 3.2 | **Bölüm listesi:** sütunlar #, sonuç, getiri, adım, ε; sonuca göre filtre (all / escaped / detected / caught / timeout); sayfa başına 100 satır; "Go to episode N" kutusu. |
| 3.3 | **Hızlı atlama:** *First escape*, *First treasure pickup*, *Last episode*. |
| 3.4 | **Oynatma:** oynat/duraklat, bir kare ileri/geri, hız 0.5× / 1× / 2× / 4×, sürüklenebilir zaman çubuğu. |
| 3.5 | **Olay işaretleri** zaman çubuğunda: hazine alındı, görüldü, duyuldu, kayma. Tıklanınca o kareye gidilir. |
| 3.6 | **O anki ajan:** Q-değerleri ve ısı haritası bölüm N'in başındaki Q-tablosundan; panelde "as of episode N". |

**Varsayımlar:** Yükleme sırasında sahnede "Replaying from checkpoint …" durumu gösterilir; yarım kalmış
eğitimde yalnızca kaydedilmiş bölümler seçilebilir; iki bölümü yan yana karşılaştırma kapsam dışı.

**Görselleştirme notu (Enes'in sorusu üzerine):** Bölümler ASCII ile değil, Three.js 3D sahnesinde
oynar. `Frame` verisi JSON olarak tarayıcıya gider; ASCII çıktısı yalnızca terminal hata ayıklama aracı olarak kalır.

**Somut örnek:** level_01 eğitiminde *First escape*'e basılır. ~1 sn "Replaying from checkpoint 0…" yazar,
ardından bölüm 914 oynar; HUD'da hamlelerin çoğu `EXPLORE`, ε ≈ 0.84. Zaman çubuğunda hazinenin alındığı
an işaretlidir; tıklanınca oraya atlanır, geri tuşuyla bir önceki kareye dönülür.

## Konu 4 — Eğitilmiş ajan modu ve insan modu ✅

Dayanak: ortam sıra tabanlı (hırsız hamle yapar, sonra gardiyan algılar ve hareket eder; `stealth_env.py`).
Ortam üreteci her adımda aynı sayıda sayı çekmez (ör. "görüldü mü?" zarı yalnızca hırsız görüş alanındayken
atılır, `guard.py`); bu yüzden aynı seed yalnızca **başlangıcı** aynı yapar.

| # | Karar |
|---|---|
| 4.1 | **Trained agent:** seçili eğitimin `q_final.npz`'si, açgözlü (ε = 0). Bölümler yeni seed'lerle arka arkaya otomatik gelir; panelde sayaç ("12 escaped · 1 detected") ve *Next episode*. |
| 4.2 | **Ajan seçici:** Q-learning / Shortest path / Random. |
| 4.3 | **Seed kutusu:** her bölümün seed'i gösterilir, elle seed girilebilir; farklı ajanlar aynı başlangıçla karşılaştırılır (sonrası ayrışabilir). |
| 4.4 | **Human:** ok tuşları / WASD ile hareket, Space = WAIT. Sıra tabanlı, ajanla aynı kurallar (kayma dahil; kaymada HUD'da "SLIPPED"). |
| 4.5 | **"Show agent's advice" anahtarı:** insan oynarken eğitilmiş ajanın o durumdaki Q-değerleri ve seçeceği hamle. Varsayılan kapalı. |
| 4.6 | **İnsan sonuç ekranı:** sonuç, adım, getiri; oturum boyunca insanın başarı oranı ajanın değerlendirme sonucunun yanında. |

**Varsayımlar:** Bu iki mod canlı eğitim sürerken de kullanılabilir, ama seçili ve bitmiş bir eğitimin dosyalarını
kullanır. İnsanın oynadığı bölümler diske kaydedilmez.

> **Doğrulama (Sprint 4a-2, 02.12.2026):** level_02, seed 42 sunum seed'i olarak seçildi: Q-learning 60 adımda kaçıyor,
> Shortest path 10. adımda **tespit ediliyor** (aşağıdaki örnekte "yakalanır" denmişti; gerçekte gardiyanla aynı hücreye
> düşmüyor, şüphe metresi dolup alarm veriliyor). Ayrıntılar: `sprint-4a-2.md`.

**Somut örnek** (temsili senaryo; seed 42'nin sonucu doğrulanmadı, sunum için uygun bir seed Sprint 4a'da seçilecek): Sunumda seed 42 girilir. *Shortest path* seçilince hırsız düz koridordan geçip görüş alanına
girer ve yakalanır; *Q-learning* seçilince aynı başlangıçtan gardiyanın arkasından dolaşıp kaçar. Ardından
*Human* sekmesinde seyirciden biri oynar, "Show agent's advice" açılınca her adımda ajanın önerdiği hamle görünür.

## Konu 5 — Analiz katmanı ✅

Dayanak (level_01, eğitilmiş ajan, ölçüldü 30.11.2026): hücre ortalamaları hazine öncesi −27 … +167,
hazine sonrası −8 … +195; tek tek durumlarda −188 … +199; 34 hücre boş (duvarlar + hiç ziyaret edilmeyenler).

| # | Karar |
|---|---|
| 5.1 | **Isı haritası ölçeği sabit:** −200 … +200, ortası 0, ayrışan (diverging) ölçek; açıklaması harita köşesinde. Sabit ölçek, değerin hedeften geriye yayılmasını görünür kılar (otomatik ölçek bunu gizlerdi). ±200 ödül yapısından gelir (kaçış +200, yakalanma −200). |
| 5.2 | **Faz seçimi:** Off / Before treasure / After treasure / **Auto** (varsayılan; oynatılan bölümün `has_item` durumunu takip eder). |
| 5.3 | **Ziyaret edilmemiş hücreler** taralı dokuyla çizilir; "değer 0" ile "bilinmiyor" karışmaz. |
| 5.4 | **Hücre ipucu:** `V`, ziyaret sayısı, hücreye düşen durum sayısı. |
| 5.5 | **Politika okları 4a'da** (aç/kapa): hücredeki ziyaret ağırlıklı ortalama Q'nun en büyük olduğu eylem. Animasyonlu hali 4b'de. |
| 5.6 | **Keşif işareti (4a):** HUD'da `EXPLORE` / `EXPLOIT` etiketi + hırsızın etrafında düz halka. Parlama efekti 4b'de. |
| 5.7 | **Q paneli:** 5 yatay çubuk + sayısal değer; seçilen eylem dolu, açgözlü en iyi eylem ★. Gardiyan modu (PATROL / INVESTIGATE) ve şüphe metresi (0–2) aynı panelde. |

**Varsayımlar:** Paneldeki Q-değerleri şu an verilecek kararınkilerdir (son karede panel boş). Isı haritası
eğitilmiş ajan ve insan modunda son Q-tablosundan, bölüm izlemede bölüm N'in başındaki tablodan gelir (3.6).

**Somut örnek:** Canlı eğitimin başında harita tamamen taralıdır (hiç bilgi yok). Birkaç bin bölüm sonra
*After treasure* fazında çıkışın yanındaki hücreler +190 civarında koyu "iyi" renge döner ve bu renk bölümler
ilerledikçe hazineye doğru yayılır. Bir `EXPLORE` hamlesinde Q panelinde ★ RIGHT'ta, dolu çubuk ise UP'tadır.

## Konu 6 — Renksiz tel kafes taslakları ✅

Taslaklar: [sprint-4a-wireframes.html](sprint-4a-wireframes.html) (tarayıcıda açılır, internet gerekmez).
Ekranlar: (1) Live training: setup · (2) running · (3) finished · (4) Episode viewer · (5) loading ·
(6) Trained agent · (7) Human + sonuç penceresi · (8) boş durum, bağlantı kopması, üzerine yazma onayı, yeniden oynatma hatası.
Taslaklardaki sayıların bir kısmı temsilidir (Sprint 3a sonuçları dışındakiler).

| # | Karar |
|---|---|
| 6.1 | **Genel yerleşim** taslaklardaki gibi; durum kutusu ve Q paneli her modda sağ panelin aynı bölgesinde. |
| 6.2 | **Episode viewer sağ paneli:** grafik, hızlı atlama, liste ve Q paneli aynı anda görünür (çekmece yok). |
| 6.3 | **Human modunda alt oynatma çubuğu yok** (sıra tabanlı). |
| 6.4 | **Bağlantı koparsa:** üstte uyarı şeridi, kontroller devre dışı, 2 sn'de bir yeniden bağlanma; sunucudaki eğitim etkilenmez. |
| 6.5 | **Shortest path / Random** seçiliyken Q paneli yerine "this agent has no Q-values". |

**Beklenti notu (Enes'in sorusu üzerine):** Son görüntü taslaktan belirgin biçimde farklı olacak: gerçek izometrik
3D sahne (4a: basit geometriler), palet ve yazı tipi (konu 7), ışık/gölge/efekt cilası (4b). Hedef "minimal 3D"
low-poly görünüm; karakter modeli ve animasyonlu figür yok.

## Konu 7 — Renk ve yazı tipi seçenekleri ✅

Önizleme: [sprint-4a-palettes.html](sprint-4a-palettes.html). Aynı level_01 sahnesi gerçek Three.js ile
(4a seviyesi: basit geometri) ve aynı HUD örneği; palet (A Night Museum · B Blueprint · C Gallery), yazı tipi
(1 Inter + JetBrains Mono · 2 IBM Plex Sans + Mono · 3 Barlow Condensed + Barlow), ısı haritası ve gardiyan modu
değiştirilebilir. Önizleme Three.js'i ve yazı tiplerini internetten yükler (yalnızca önizleme; uygulamada yerel kopya).
Üç palet de tarayıcıda çizilip ekran görüntüsüyle kontrol edildi (02.12.2026).

| # | Karar |
|---|---|
| 7.1 | **Palet: A · Night Museum** (planlanan "Gece Müzesi"). Gerekçe: gizlilik teması ve 4b'deki fener ışığı yalnızca koyu sahnede etkili. Projeksiyon riski sunumdan önce gerçek projeksiyonla denenip gerekirse kontrast artırılarak yönetilecek. |
| 7.2 | **Yazı tipi: IBM Plex Sans + IBM Plex Mono** (OFL). Sayılar (Q, ε, adım) aynı ailenin mono yazı tipiyle. |
| 7.3 | **Isı haritası:** terracotta `#C8463D` (tehlike) → koyu nötr `#2A313B` → camgöbeği `#4FA3A5` (iyi). Kırmızı-yeşil ölçek yok. |
| 7.4 | **EXPLORE** orkide `#C98BD9`, **EXPLOIT** adaçayı `#7FB7A4`; görüş alanının kehribarından (`#E8A33D`) ayrı. |
| 7.5 | **Rapor grafikleri (Matplotlib):** beyaz arka plan, seri renkleri uygulama paletinden. |

**A paletinin tamamı** (önizlemedeki değerler): arka plan `#14181F`, panel `#1A2029`, çizgi `#2A323E`, zemin `#1F2630`,
duvar `#3B4452`, gölge hücre `#0D1015`, metin `#E6E9EE`, ikincil metin `#8C95A3`, hırsız `#7FB7A4`, gardiyan `#D9DEE5`,
hazine `#D4AF37`, çıkış `#2F6B4F`, görüş alanı `#E8A33D`, alarm / INVESTIGATE `#C8463D`.

**Varsayımlar:** Yazı tipleri (`.woff2`) ve Three.js `web/vendor/` altına yerel kopya olarak eklenecek; tema geçişi
(açık/koyu) yok.

**Somut örnek:** Sunumda koyu antrasit bir sahnede kehribar renkli görüş alanı, gardiyan INVESTIGATE'e geçince
terracotta'ya döner; HUD'daki `EXPLORE` etiketi orkide, Q-değerleri IBM Plex Mono ile hizalı sütunlarda yazar.
Rapordaki öğrenme eğrisi beyaz zeminde camgöbeği (kaçış) ve terracotta (tespit) çizgilerle çizilir.

## Konu 8 — Teknik kararlar ve kapsam ✅

Dayanak (02.12.2026): `.venv`'de FastAPI 0.148, Uvicorn 0.54, httpx 0.28, Pydantic 2.14 kurulu (yeni Python
bağımlılığı gerekmiyor). Three.js son sürüm 0.187.0 (30.10.2026). Node 24 kurulu; `node --test` paket gerektirmiyor.

| # | Karar |
|---|---|
| 8.1 | **İletişim:** REST (istek–cevap: eğitim listesi, bölüm özetleri, bölüm N, ısı haritası, eğitilmiş ajan bölümü, insan hamlesi) + **yalnızca canlı eğitim için tek WebSocket** (sunucu itmeli akış). Mesaj şemaları `protocol.py`'de Pydantic modelleri. |
| 8.2 | **Canlı eğitim:** arka plan iş parçacığı + olay kuyruğu; eğitim tarayıcıyı beklemez (Watch modu hariç). GIL nedeniyle eğitim hızındaki düşüş ölçülüp raporlanacak. |
| 8.3 | **Three.js 0.187.0:** yalnızca `three.module.min.js` + MIT lisansı, `web/vendor/three/`. *Düzeltme (02.12.2026, 4a-1): 0.187.0 paketinde küçültülmüş (min) dosya yok ve `three.module.js` ortak kodu `three.core.js`'ten içe aktarıyor; resmi `three.module.js` + `three.core.js` (toplam ~2.1 MB) konuldu.* |
| 8.4 | **Yazı tipleri:** IBM Plex Sans (400/500/600/700) + Plex Mono (400/600), `.woff2` + OFL lisansı, `web/vendor/fonts/`. |
| 8.5 | **Tarayıcı:** derleme adımı ve framework yok; düz ES modülleri. |
| 8.6 | **Testler:** Python pytest + `TestClient`; çizim yapmayan JS mantığı ayrı modüllerde, `node --test` ile (paket kurmadan); ekran elle, kontrol listesiyle doğrulanır ve sprint günlüğüne yazılır. |
| 8.7 | **Sprint 4a üçe bölünür:** 4a-1 Temel + Episode viewer · 4a-2 Trained agent + Human · 4a-3 Live training. |
| 8.8 | **`plots.py` (Matplotlib rapor grafikleri) Sprint 5'e taşınır.** |

**Varsayımlar:** `serve` → `http://127.0.0.1:8000` (yalnızca yerel), `--open` ile tarayıcıyı açar. 4a-1 başında
level_02 kontrol noktalı yeni formatta bir kez yeniden eğitilir (~2 dk).
