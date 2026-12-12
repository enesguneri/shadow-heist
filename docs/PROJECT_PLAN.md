# 🕵️ Shadow Heist — Proje Planı

> **Konu:** Stealth Game with Q-Learning: Stealing an Object Undetected from a Reactive Security Guard
> **Ders:** Introduction to Artificial Intelligence
> **Geliştirici:** Enes Arda Güneri
> **Proje klasörü / Python paketi:** `shadow-heist/` · `shadow_heist`
> **Durum:** 🚧 Deneyler tamamlandı (Sprint 5) — kalan: rapor ve sunum
> **Tarih:** 18.10.2026 (son güncelleme: 19.10.2026)

---

## 1. Problem Tanımı

Izgara (grid) tabanlı bir müze haritasında bir **hırsız ajan**, girişten başlayıp bir **hazineyi** alacak ve
**fark edilmeden** çıkışa geri dönecek. Haritada devriye gezen, gördüğüne ve duyduğuna **tepki veren**
(reactive) bir **güvenlik görevlisi** var.

Hırsızın nasıl hareket edeceği **hiçbir şekilde elle kodlanmaz**. Yol bulma, saklanma, bekleme, gardiyanın
arkasından geçme gibi tüm davranışlar **Q-Learning** ile deneme-yanılma yoluyla **öğrenilir**.

### "Deterministik olmama" nereden geliyor?

Proje iki katmanda stokastiktir (rastlantısal):

| Katman | Rastlantısallık kaynağı |
|---|---|
| **Ortam (Environment)** | Gardiyanın devriyesi olasılıksal (bazen durur, etrafına bakar, rotadan sapar); görme ve duyma **olasılıkla** gerçekleşir; hırsızın adımı küçük bir olasılıkla kayabilir (*slip*); başlangıç koşulları rastgeledir. |
| **Ajan (Agent)** | Eğitimde ε-greedy keşif; öğrenilen politika stokastik bir ortamda çalıştığı için **her bölüm farklı sonuçlanır**. |

> 💡 **Öğretici not:** Deneylerde `seed` (tohum) kullanacağız. Bu, sistemi deterministik yapmaz; sadece
> bir deneyi **tekrarlanabilir** kılar (bilimsel raporlama için şart). Farklı seed'lerle koşarak
> sonuçların ortalamasını ve sapmasını raporlayacağız.

### Bu problem neden Q-Learning'e uygun?

- Durum ve eylem uzayı **ayrık** (discrete) → tablo tabanlı (tabular) Q-Learning doğrudan uygulanabilir.
- Ödül **gecikmeli** (hazine ve kaçış sonda gelir) → zamansal fark (TD) öğrenmesinin gücünü gösterir.
- Risk/ödül dengesi var (kısa ama riskli yol vs. uzun ama güvenli yol) → keşif–sömürü (*exploration–exploitation*)
  ikilemini somut olarak gözlemleriz.

---

## 2. Ortam Tasarımı (MDP Formülasyonu)

Problemi bir **Markov Karar Süreci** (MDP) olarak tanımlıyoruz: `(S, A, P, R, γ)`.

### 2.1 Harita

ASCII dosyalardan okunur (`maps/*.txt`). Böylece yeni seviye eklemek kod değişikliği gerektirmez.

```
Lejant:  #  duvar        .  zemin       ~  gölge (görünme olasılığı düşük)
         E  giriş/çıkış  T  hazine      G  gardiyan başlangıcı
         1-9 devriye noktaları (waypoints)
```

Planlanan seviyeler:
- **level_01** — 8×8, kısa devriye. Hata ayıklama ve hızlı deneyler için.
- **level_02** — 12×12 müze, gölgeli koridorlar, uzun devriye. Ana deney seviyesi.
- *(opsiyonel)* **level_03** — 2 gardiyanlı zor seviye (durum uzayı büyümesini tartışmak için).
- **Ölçeklenme haritaları** — `scale_08`, `scale_12`, `scale_16`: **aynı yerleşim düzeninin** (giriş ve
  hazine karşılıklı köşelerde, tek gardiyan, haritayla orantılı devriye ve gölge oranı) üç boyutu.
  Yalnızca Sprint 5'teki ölçeklenme deneyi için kullanılır. Düzen sabit tutulur ki farkı sadece boyut yaratsın.

> 💡 **Neden 12×12 ana harita?** Tablo tabanlı Q-Learning'de durum sayısı yürünebilir hücre sayısıyla
> doğru orantılı büyür (hücre başına ~400 durum), ödül de uzaklaşır (*seyrek ödül*). 12×12, gizlilik
> oyununu ilginç kılacak kadar büyük (alternatif rotalar, gölgeli koridorlar), birkaç dakikalık
> eğitimle öğrenilecek kadar küçüktür — canlı eğitim demosu için kritik.

### 2.2 Eylemler (A)

| Kod | Eylem | Not |
|---|---|---|
| 0–3 | `UP`, `DOWN`, `LEFT`, `RIGHT` | Hareket gürültü üretir. `slip_prob` (≈0.05) olasılıkla yan hücreye kayar. |
| 4 | `WAIT` | Gürültüsüz bekleme — gardiyanın geçmesini beklemek için kritik. |

Hazine, hırsız hazine hücresine girdiğinde otomatik alınır.

### 2.3 Reaktif Gardiyan (Sonlu Durum Makinesi — FSM)

Gardiyan **öğrenmez**; ortamın bir parçasıdır. Ancak davranışı olasılıksal ve tepkiseldir:

```
          duydu / şüphelendi                gördü (şüphe ≥ eşik)
 PATROL ───────────────────► INVESTIGATE ───────────────────► ALARM (bölüm biter: tespit)
   ▲                              │
   └──── N adım bir şey yok ──────┘
```

- **PATROL:** Devriye noktaları arasında BFS ile en kısa yoldan gider. Her adımda ~%10 durup etrafa bakar,
  ~%5 rastgele komşuya sapar.
- **Görme:** Baktığı yöne göre ~90° görüş konisi, menzil ≈ 4–5 hücre, duvarlar görüşü keser
  (**Bresenham line-of-sight**). Koni içindeki hırsızı görme olasılığı mesafeyle azalır; gölgede ×0.3.
- **Şüphe metresi:** Her başarılı görme şüpheyi artırır, görmediği adımlarda yavaşça azalır.
  Şüphe 1 → `INVESTIGATE` (son görülen/duyulan yere gider), şüphe ≥ eşik → **ALARM**.
- **Duyma:** Hareket eden hırsız, yakın mesafede olasılıksal olarak duyulur → gardiyan o yöne döner ve araştırır.
- **Yakalama:** Gardiyan hırsızla aynı hücreye girerse → anında başarısızlık.

### 2.4 Durum Kodlaması (S) — en kritik tasarım kararı

Ham ortam durumunu, Q-tablosunun anahtarı olacak **ayrık bir demete** (tuple) dönüştürürüz:

```
state = (thief_x, thief_y, has_item,
         guard_dx_bucket, guard_dy_bucket,   # gardiyanın göreli konumu: {uzak-, yakın-, 0, yakın+, uzak+}
         guard_facing,                       # {N, E, S, W}
         guard_alert)                        # {PATROL, INVESTIGATE}
```

Kaba boyut (level_02): ~144 × 2 × 5 × 5 × 4 × 2 ≈ **57.600 durum** × 5 eylem.

> ⚖️ **Trade-off (boyutluluğun laneti):** Gardiyanın tam konumunu koymak daha bilgili ama durum sayısını
> ~10 kat büyütür → öğrenme çok yavaşlar. Göreli + kovalanmış (bucketed) konum, genelleme sağlar
> ama bilgi kaybeder. Sprint 5'te **iki kodlamayı deneysel olarak karşılaştıracağız** — raporda
> çok değerli bir tartışma maddesi olur.

Q-tablosu `dict` tabanlı tutulur (yalnızca ziyaret edilen durumlar bellekte yer kaplar).

### 2.5 Ödül Fonksiyonu (R) — başlangıç değerleri, Sprint 3'te ayarlanacak

| Olay | Ödül | Amaç |
|---|---|---|
| Her adım | −1 | Gereksiz oyalanmayı cezalandır |
| Duvara çarpma | −3 | Anlamsız eylemleri caydır |
| Hazineyi alma | +50 | Ara hedef |
| Hazineyle çıkışa ulaşma | +200 | Asıl hedef (terminal) |
| Şüphe artışı (görüldü) | −20 | Riskli davranışa erken sinyal |
| ALARM / yakalanma | −200 | Başarısızlık (terminal) |
| Zaman aşımı (`max_steps`) | — | *Truncation* (aşağıdaki nota bakın) |

> 💡 **Öğretici not — `terminated` vs `truncated`:** Zaman aşımı gerçek bir "son durum" değildir.
> Q-Learning güncellemesinde terminal durumda gelecek değer 0 alınır; zaman aşımında ise
> `max Q(s′)` kullanılmaya devam edilmelidir. Bu ayrımı yanlış yapmak, ajanın yanlış şeyler
> öğrenmesine yol açan klasik bir hatadır. Gymnasium'daki aynı ayrımı uygulayacağız.

---

## 3. Öğrenme Algoritması

### 3.1 Q-Learning (off-policy TD kontrol)

```
Q(s,a) ← Q(s,a) + α · [ r + γ · max_a′ Q(s′,a′) − Q(s,a) ]
```

| Hiperparametre | Başlangıç | Açıklama |
|---|---|---|
| α (öğrenme oranı) | 0.1 | Yeni bilginin eskisini ne kadar ezdiği |
| γ (indirim faktörü) | 0.98 | Uzak ödüllerin önemi (hazine uzakta → yüksek γ) |
| ε (keşif) | 1.0 → 0.05 | Üstel azalma (decay) |
| Bölüm sayısı | 20k–50k | Seviyeye göre |
| `max_steps` | 300 | Bölüm başına adım sınırı |

Tüm parametreler tek bir `config` dataclass'ında tutulur, CLI'dan ezilebilir.

### 3.2 Karşılaştırma Ajanları (Baselines)

| Ajan | Rolü |
|---|---|
| **RandomAgent** | Alt sınır — "öğrenme olmasa ne olurdu?" |
| **NaiveShortestPathAgent** | Gardiyanı umursamadan BFS ile en kısa yolu izler. Yalnızca **karşılaştırma** içindir; "gizlilik davranışı gerçekten öğrenildi mi?" sorusunu cevaplar. |
| *(Sprint 5)* **SARSA** | On-policy kardeş algoritma. Riskli ortamlarda daha "temkinli" politika öğrenmesi beklenir (Cliff Walking etkisi) — Q-Learning ile kıyaslamak dersin konusuyla birebir örtüşür. |

### 3.3 Değerlendirme Metrikleri

Eğitim sonrası ε = 0 (greedy) ile farklı seed'lerde **1000 bölüm**:
- ✅ Başarı oranı (hazineyle kaçış) · 🚨 Tespit oranı · ⏱️ Zaman aşımı oranı
- Ortalama bölüm getirisi (return) ve adım sayısı
- Öğrenme eğrileri (hareketli ortalama), ε eğrisi, ziyaret edilen durum sayısı

---

## 4. Teknoloji Seçimleri

| Alan | Seçim | Neden |
|---|---|---|
| Dil | **Python 3.12** (sistemde kurulu) | RL ekosisteminin standardı |
| Sayısal | **NumPy** | Rastgelelik (`np.random.Generator`) ve hızlı hesap |
| Sunucu | **FastAPI + Uvicorn** (WebSocket) | Python'daki ortamı/ajanı tarayıcıya adım adım akıtmak |
| Web arayüz | **Three.js** + sade HTML/CSS/JS (ES modules, derleme adımı yok) | İzometrik 3D müze sahnesi, canlı izleme, insan modu |
| Grafikler (rapor) | **Matplotlib** | Öğrenme eğrileri, ısı haritaları, politika okları |
| Test | **pytest** | Birim testleri (%100 yeşil kuralı) |
| Lint/format | **ruff** | Hızlı, tek araç |

> ⚖️ **Neden Gymnasium kütüphanesi değil?** Ortamı Gymnasium'a **benzer bir API** ile
> (`reset(seed) → obs`, `step(a) → obs, r, terminated, truncated, info`) kendimiz yazacağız.
> Böylece bağımlılık eklemeden standardı öğreniyoruz; Q-Learning'i de hazır kütüphane
> (Stable-Baselines vb.) olmadan **sıfırdan** yazıyoruz — dersin amacı algoritmayı anlamak.

---

## 5. Mimari ve Dizin Yapısı

Sorumluluklar net ayrılır (SoC): **ortam** ödülü/kuralları bilir, **ajan** sadece durum–eylem–ödül görür,
**eğitici** döngüyü yönetir, **görselleştirici** hiçbir oyun mantığı içermez.

```
shadow-heist/
├── README.md
├── docs/                       # Rapor için kaynak: plan, kavram notları, sprint günlükleri
│   ├── README.md               # Dokümanların dizini ve rapora eşlemesi
│   ├── PROJECT_PLAN.md
│   ├── AI_DEVELOPER_INSTRUCTIONS.md
│   ├── concepts/               # RL kavram notları (her sprintte büyür)
│   └── sprints/                # Sprint günlükleri: ne yapıldı, neden, nasıl doğrulandı
├── pyproject.toml              # Bağımlılıklar + pytest + ruff ayarları (tek kaynak)
├── maps/
│   ├── level_01.txt
│   ├── level_02.txt
│   └── scaling/                # scale_08.txt, scale_12.txt, scale_16.txt (Sprint 5)
├── src/shadow_heist/
│   ├── config.py               # EnvConfig, AgentConfig, TrainConfig (dataclass)
│   ├── env/
│   │   ├── grid_map.py         # Harita okuma, duvar/gölge/hazine/çıkış
│   │   ├── vision.py           # Görüş konisi + Bresenham line-of-sight
│   │   ├── guard.py            # Reaktif, stokastik gardiyan FSM'i
│   │   ├── pathfinding.py      # Gardiyan için önbellekli BFS (hırsız kullanmaz)
│   │   ├── rewards.py          # Ödül hesaplama (tek yerde, ayarlanabilir)
│   │   ├── state_encoder.py    # Ham durum → ayrık Q-tablosu anahtarı
│   │   └── stealth_env.py      # reset / step API
│   ├── agents/
│   │   ├── base_agent.py       # Ortak arayüz (act, update, save, load)
│   │   ├── q_learning_agent.py
│   │   ├── sarsa_agent.py      # Sprint 5
│   │   ├── random_agent.py     # Alt sınır (baseline)
│   │   └── naive_agent.py
│   ├── training/
│   │   ├── rollout.py          # Bir bölümü oynatıp özet döndürme
│   │   ├── trainer.py          # Eğitim döngüsü + olay yayını (callback/observer)
│   │   ├── checkpoints.py      # Q-tablosu + ε + RNG durumlarının periyodik kaydı
│   │   ├── episode_log.py      # Her bölümün özeti (sonuç, getiri, adım, ε)
│   │   ├── recorder.py         # Bir bölümün adım adım kaydı (pozisyonlar, eylem, keşif bayrağı, Q-değerleri)
│   │   ├── replay.py           # Kontrol noktasından yeniden simülasyonla bölüm N'i üretme
│   │   ├── value_map.py        # V(s) → karo başına değer (iki faz) — ısı haritası verisi
│   │   ├── evaluator.py        # Greedy değerlendirme
│   │   └── metrics.py          # Bölüm istatistikleri
│   ├── viz/
│   │   └── plots.py            # Matplotlib grafikleri (rapor/sunum figürleri)
│   ├── server/
│   │   ├── app.py              # FastAPI uygulaması, statik web dosyalarını sunar
│   │   ├── runs.py             # models/ altındaki eğitimler: liste, özetler, yeniden simülasyon (4a-1)
│   │   ├── sessions.py         # Eğitilmiş ajan / insan oturumu: ortam + ajan + seed (4a-2)
│   │   ├── live_training.py    # Arka planda eğitim, hız kontrolü, örnekleme, duraklat/devam
│   │   └── protocol.py         # WebSocket mesaj şemaları (sunucu ↔ tarayıcı kontratı)
│   └── cli/
│       ├── train.py            # python -m shadow_heist.cli.train --level level_02 --episodes 30000
│       ├── evaluate.py         # python -m shadow_heist.cli.evaluate --model models/...
│       ├── random_demo.py      # Rastgele ajan istatistikleri / ASCII izleme (Sprint 1)
│       └── serve.py            # python -m shadow_heist.cli.serve → http://localhost:8000
├── web/
│   ├── index.html
│   ├── styles/                 # Tema değişkenleri (palet tek kaynak), HUD stilleri
│   ├── js/
│   │   ├── main.js             # Uygulama girişi, mod seçimi (izle / oyna / replay)
│   │   ├── socket.js           # WebSocket istemcisi
│   │   ├── scene/              # Three.js: harita, karakterler, görüş konisi, kamera, ışık
│   │   └── hud/                # HTML katmanı: durum paneli, şüphe metresi, Q-değerleri
│   └── vendor/three/           # Three.js yerel kopyası (sunumda internet gerekmesin)
├── tests/                      # Her modül için birim testleri (sunucu dahil)
├── models/                     # Kaydedilmiş Q-tabloları (.pkl)
└── results/                    # Grafikler, CSV metrikleri
```

---

## 6. Görsel Tasarım Dili — "Gece Müzesi"

Yönergedeki klişe mor-mavi neon yerine, temaya özgü sıcak–soğuk kontrast:

| Rol | Renk | Hex |
|---|---|---|
| Arka plan | Derin antrasit | `#14181F` |
| Zemin | Gece arduvazı | `#1F2630` |
| Duvar | Taş grisi | `#3B4452` |
| Gölge hücre | Kömür | `#0D1015` |
| Gardiyan görüş konisi | Fener kehribarı (yarı saydam) | `#E8A33D` |
| Hırsız | Adaçayı yeşili | `#7FB7A4` |
| Hazine | Antik altın | `#D4AF37` |
| Çıkış | Orman yeşili | `#2F6B4F` |
| Alarm | Terracotta kırmızısı | `#C8463D` |

- **Sahne:** Three.js ile izometrik (ortografik kamera) low-poly müze. Duvarlar, karakterler ve hazine
  basit geometrilerden (kutu, kapsül, silindir) üretilir — harici 3D model gerekmez.
- **Gardiyanın feneri:** Gerçek bir `SpotLight` ile ışık hüzmesi. Ancak **mantıksal görüş alanı**
  (Python'daki grid hücreleri) zemin karolarında ayrıca vurgulanır.
  > ⚠️ **Dürüst görselleştirme ilkesi:** Ekrandaki ışık sadece estetiktir; "görüldü mü?" kararını
  > daima Python'daki model verir. Tarayıcı hiçbir oyun kuralı hesaplamaz, sadece gelen durumu çizer.
- Görüş alanı gardiyan **INVESTIGATE**'e geçince kehribardan terracotta'ya **yumuşak geçiş** yapar.
- Karakter hareketleri hücreden hücreye **ara değerlemeyle (tween)** akıcı ilerler.
- **HUD (HTML katmanı):** bölüm no, adım, toplam ödül, gardiyan durumu, şüphe metresi, 5 eylemin
  Q-değerleri (seçilen vurgulu), hız kontrolü (duraklat / adım adım / hızlandır).
- **Analiz katmanı (aç/kapa):** Zemin karolarında durum değeri ısı haritası ve politika okları
  — ajan "ne düşünüyor?" sorusunu sunumda görsel olarak cevaplar.
- **Modlar:** 🔴 Canlı eğitim · 🔎 Belirli bölümü izle · 🎬 Eğitilmiş ajanı izle · 🎮 İnsan modu (klavyeyle hırsızı sen oynarsın).
- Matplotlib grafikleri de aynı paleti kullanır (rapor bütünlüğü).

### 6.1 Öğrenme Sürecini İzleme (projenin vitrin özelliği)

Amaç: Ajanın sadece **öğrenmiş halini** değil, **öğrenirken** nasıl değiştiğini göstermek.

**🔴 Canlı eğitim modu**
- Eğitim, sunucuda **arka plan iş parçacığında** (background thread) koşar; tarayıcı akışı izler.
- **Hız kaydırıcısı** iki uç arasında çalışır:
  - *İzleme hızı:* Her bölüm gösterilir, eğitim gösterimi bekler (ilk yüzlerce bölümün "aptal" halini görmek için).
  - *Tam hız:* Eğitim saniyede binlerce bölüm koşar; tarayıcı her **K** bölümde bir **örneklenmiş** bölümü oynatır.
  > 💡 Saniyede binlerce bölümün hepsini izlemek mümkün değildir; tam hızda örnekleme bir zorunluluktur.
- **Canlı grafikler** (HUD'da hafif SVG/Canvas çizgiler): hareketli ortalama başarı/tespit oranı, toplam ödül, ε.
- Duraklat / devam / adım adım kontrolü.

**🌡️ Değer ısı haritası (TD geri yayılımının görselleştirilmesi)**
- Her zemin karosu, o konumdaki durum değerine `V(s) = max_a Q(s,a)` göre renklenir.
- Durum gardiyan bilgisini de içerdiği için aynı karoya düşen durumların değerleri **birleştirilir**
  (ziyaret sayısına göre ağırlıklı ortalama).
- **İki faz** ayrı gösterilir: *hazine öncesi* (hedef: hazine) ve *hazine sonrası* (hedef: çıkış).
  Hedef değiştiği için iki harita birbirinden çok farklıdır — bu da raporda anlatılacak güzel bir nokta.
- Eğitim boyunca değerin hazineden girişe doğru **adım adım yayıldığı** gözlenir: bu,
  `γ · max Q(s′)` teriminin gözle görülür hali. Politika okları isteğe bağlı açılır.

**✨ Keşif (exploration) hamlesi işareti**
- Eylem ε-dalından (rastgele) seçildiyse hırsızın etrafında kısa bir parlama + HUD'da `KEŞİF` etiketi;
  açgözlü (greedy) seçildiyse `SÖMÜRÜ`. İzleyici "neden saçma bir hamle yaptı?" sorusunun cevabını görür.

**🔎 Belirli bir bölümü izleme ("Bölüm 1234'ü göster")**
- Eğitim her bölümün **özetini** kaydeder (no, sonuç, getiri, adım, ε) → küçük bir dosya.
  Arayüzde filtrelenebilir bölüm listesi: *"ilk başarılı kaçış"*, *"tespit edilenler"* vb.
- Bölümün tam kaydı **yeniden simülasyonla** üretilir (her bölümü diske yazmak yüzlerce MB tutardı):
  1. Eğitim her **250** bölümde bir *kontrol noktası* kaydeder: Q-tablosu + ε + tüm rastgele sayı üreteçlerinin (RNG) durumu.
     (Önce 1000'di; Sprint 4a-1'deki ölçümlerden sonra 250'ye indirildi, bkz. `sprints/sprint-4a-1.md`.)
  2. Bölüm N istenince en yakın önceki kontrol noktası yüklenir, araya kalan bölümler render'sız
     yeniden koşulur (birkaç saniye), N. bölüm adım adım kaydedilip oynatılır.
  > 💡 **Öğretici not:** Bu, sözde-rastgele (pseudo-random) üreteçlerin bir özelliğidir: aynı başlangıç
  > durumu → aynı sayı dizisi. Ortam yine stokastiktir; biz sadece "zarların geçmişteki atışlarını"
  > tekrar üretebiliyoruz. Bunun için tüm rastgelelik tek merkezden yönetilen `np.random.Generator`'lardan gelmek zorunda.
- Bölüm, **o andaki** Q-tablosuyla izlenir: HUD'daki Q-değerleri ve ısı haritası da o bölümün zamanına aittir.

---

## 7. Sprint Planı

Her sprint bağımsız test edilebilir; bir sprint **onaylanmadan** diğerine geçilmez.

> 📚 **Her sprintin ortak DoD maddesi (dokümantasyon):** `docs/sprints/sprint-N.md` günlüğü yazılır
> (ne yapıldı, neden, nasıl doğrulandı) ve sprintte geçen RL kavramları `docs/concepts/` altına eklenir.
> Bu dosyalar raporun doğrudan ham maddesidir.
>
> 🌿 **Git:** Commit ve push'u yalnızca Enes yapar. Sprint (veya anlamlı bir iş parçası) bitince
> yapay zeka, çalıştırılacak `git add` / `git commit` / `git push` komutlarını sohbette yazılı olarak verir.

### 🧱 Sprint 0 — Proje İskeleti
- Sanal ortam (`.venv`), `pyproject.toml` (bağımlılıklar + pytest + ruff; `pip install -e ".[dev]"`), dizin yapısı.
- `git init`, `.gitignore` (`.venv`, `models/*.pkl`, `__pycache__`, `results/`).
- **DoD:** `pytest` ve `ruff check` hatasız çalışıyor; ilk commit `chore: initialize project structure`.

### 🗺️ Sprint 1 — Ortam Çekirdeği (gardiyansız)
- `grid_map.py` (ASCII harita okuma + doğrulama), `rewards.py`, `stealth_env.py` (reset/step, slip, hazine, çıkış, zaman aşımı).
- `RandomAgent` ile uçtan uca bölüm oynatma; basit metin (ASCII) render.
- **Testler:** harita parse, duvar çarpması, hazine alma, başarılı kaçış, truncation, seed ile tekrarlanabilirlik.
- **DoD:** Tüm testler yeşil; rastgele ajan bölümleri hatasız tamamlıyor.

### 👮 Sprint 2 — Reaktif Gardiyan
- `vision.py` (koni + Bresenham LoS), `guard.py` (FSM, stokastik devriye, duyma, şüphe metresi), ortama entegrasyon.
- **Testler:** duvar arkasındaki hırsız görülmez, koni dışı görülmez, gölge olasılığı düşürür,
  FSM geçişleri (PATROL→INVESTIGATE→ALARM→geri dönüş), yakalama.
- **DoD:** Tüm testler yeşil; ASCII render'da gardiyan devriye/tepki davranışı gözlenebiliyor.

### 🧠 Sprint 3a — Q-Learning Ajanı ve Eğitim ✅ (15.11.2026)
> 15.11.2026: Sprint 3, Enes'in onayıyla 3a ve 3b olarak ikiye bölündü. Ayrıntılar: `docs/sprints/sprint-3a.md`.
- `state_encoder.py`, `q_learning_agent.py` (ε-greedy, decay, save/load, eylemin keşif mi sömürü mü olduğunu bildirme), `trainer.py`, `evaluator.py`, `ShortestPathAgent`, CLI `train`/`evaluate`.
- **Testler:** TD güncelleme formülü (elle hesaplanmış örnek), terminal vs truncated güncellemesi, ε azalması, kaydet/yükle.
- **DoD:** level_01'de greedy başarı oranı **≥ %80**, level_02'de **≥ %60**; Random ≈ %0 ve en kısa yol ajanından anlamlı derecede iyi.
- **Sonuç:** level_01 %94.4, level_02 %99.0 (en kısa yol ajanı %19.9 / %21.0).

### 📼 Sprint 3b — Öğrenmeyi İzleme Altyapısı (arayüzsüz) ✅ (21.11.2026)
- `checkpoints.py`, `episode_log.py`, `recorder.py`, `replay.py`, `value_map.py`.
- **Testler:** **yeniden simülasyon doğruluğu** (replay ile üretilen bölüm N'in özeti, eğitimdeki özetle birebir aynı), ısı haritası birleştirme.
- **DoD:** Eğitimden sonra istenen herhangi bir bölüm adım adım yeniden üretilebiliyor; testler yeşil.

### 🌐 Sprint 4a — Sunucu ve İşlevsel Web Arayüzü
> 02.12.2026: Tasarım görüşmesi sonucunda (`docs/sprints/sprint-4a-design.md`, kararlar 1.1–8.8) üç alt sprinte bölündü.
> Ekranlar: `docs/sprints/sprint-4a-wireframes.html`; palet ve yazı tipi: `docs/sprints/sprint-4a-palettes.html`.
> Arayüz dili İngilizce; palet A · Night Museum; yazı tipi IBM Plex Sans + Mono.

#### 🔎 Sprint 4a-1 — Temel + Episode viewer ✅ (02.12.2026)
> Ayrıntılar ve ölçümler: `docs/sprints/sprint-4a-1.md`.
- **Hedef:** Sunucu iskeleti ve tüm modların paylaşacağı sayfa, sahne ve HUD; bunların üzerinde bölüm izleme modunun tamamı.
- **Python:**
  - `server/app.py`: FastAPI uygulaması; `web/` statik dosyalarını sunar; yalnızca `127.0.0.1`.
  - `server/protocol.py`: Pydantic şemaları (harita, `Frame`, bölüm özeti, ısı/politika haritası, hata).
  - `server/runs.py`: `models/` altındaki eğitimleri listeler, `history.csv` okur, yeniden simülasyonu çağırır.
  - REST: `GET /api/runs`, `GET /api/runs/{run}` (bilgi + harita), `GET /api/runs/{run}/history`,
    `GET /api/runs/{run}/episodes/{n}` (kareler + o anki ısı/politika haritası), `GET /api/runs/{run}/value-map`.
  - `training/value_map.py`'ye `policy_map` (hücre başına ziyaret ağırlıklı ortalama Q'nun en iyi eylemi).
  - `cli/serve.py`: `python -m shadow_heist.cli.serve [--open] [--port 8000]`.
  - Başlangıçta level_02 kontrol noktalı yeni formatta yeniden eğitilir.
- **Web:** `index.html`; `styles/` (palet tek kaynak, Plex yazı tipleri); `vendor/three` 0.187.0 ve `vendor/fonts` (lisanslarıyla);
  `js/api.js`; `js/scene/` (izometrik ortografik kamera, zemin/duvar/gölge karoları, hırsız, gardiyan + yön, görüş alanı,
  hazine, çıkış, ısı haritası ve oklar, keşif halkası); `js/hud/` (durum, Q paneli, gardiyan modu + şüphe metresi);
  `js/modes/viewer.js` (tıklanabilir grafik, hızlı atlama, filtreli/sayfalı liste, "Go to episode", oynatma çubuğu + olay işaretleri);
  mod sekmeleri ve eğitim seçici; boş / yükleniyor / hata durumları (ekran 5, 8a, 8b, 8d).
- **Testler:** pytest + `TestClient`: uç noktaların şemaları, var olmayan eğitim/bölüm için 404, aralık dışı bölüm,
  yeniden simülasyonla gelen bölümün `history.csv` özetiyle aynı olması, `policy_map` (elle hesaplanmış örnek).
  `node --test`: ısı rengi hesabı (−200 / 0 / +200 ve sınır dışı), en iyi eylem seçimi, olay işaretlerinin kareden çıkarılması.
- **DoD:** `serve` ile açılan sayfada level_01 ve level_02 eğitimleri seçilebiliyor; *First escape* level_01'de
  bölüm 914'ü açıyor; oynatma, kare ileri/geri, hız, olay işaretleri, ısı haritası (4 faz seçeneği) ve oklar çalışıyor;
  testler ve ruff yeşil.
- **Doğrulama:** pytest, ruff, `node --test`; tarayıcıda kontrol listesi (sprint günlüğüne yazılır): 1366×768 ve 1920×1080'de
  taşma yok, bölüm yüklenirken yükleniyor durumu, sunucu kapatılınca bağlantı uyarısı, eksik kontrol noktasında hata penceresi.

#### 🎬 Sprint 4a-2 — Trained agent + Human ✅ (02.12.2026)
> Ayrıntılar, sunum seed'i ve ölçümler: `docs/sprints/sprint-4a-2.md`.
- **Hedef:** Eğitilmiş ajanı ve insanı aynı sahnede oynatmak.
- **Python:** `server/sessions.py` (oturum: ortam + ajan, seed). REST: `POST /api/play` (ajan: q-learning / shortest-path /
  random, seed → bölümün kareleri), `POST /api/human` (yeni oyun), `POST /api/human/{id}/step` (eylem → yeni kare,
  istenirse ajanın tavsiyesi), `GET /api/runs/{run}/evaluation`.
- **Web:** `js/modes/trained.js` (ajan seçici, seed kutusu, sayaç, *Next episode*, otomatik sonraki);
  `js/modes/human.js` (ok tuşları / WASD / Space, SLIPPED etiketi, "Show agent's advice", sonuç penceresi, insan vs ajan oranı).
- **Testler:** aynı seed ile `POST /api/play` iki kez → birebir aynı kareler; insan oturumunda geçersiz eylem → 422;
  bitmiş oturumda hamle → hata; tavsiyenin greedy eylemle aynı olması; bilinmeyen oturum → 404.
- **DoD:** İki mod oynanabiliyor; aynı seed ile Q-learning ve shortest path karşılaştırılabiliyor; sunumda kullanılacak
  bir seed seçilip günlüğe yazılmış; testler yeşil.
- **Doğrulama:** pytest, ruff, `node --test`; tarayıcıda klavyeyle tam bir bölüm oynanır, kayma ve sonuç penceresi gözlenir.

#### 🔴 Sprint 4a-3 — Live training ✅ (04.12.2026)
> Ayrıntılar, GIL ölçümü ve sapmalar: `docs/sprints/sprint-4a-3.md`.
- **Hedef:** Eğitimi tarayıcıdan başlatıp öğrenirken izlemek.
- **Python:** `server/live_training.py`: arka plan iş parçacığı, olay kuyruğu, üç hız modu (Watch / Sample K = 100, 1000 /
  Full speed), Pause / Resume / Stop, Watch modunda adım adım; `train` ile aynı klasör düzenine kayıt (kontrol noktaları dahil),
  Stop'ta `run.json`'da yarım kaldı işareti; bitince otomatik 1000 bölümlük değerlendirme.
  `WS /ws/training` (ilerleme, son 200 bölümün sonuç oranları ve ortalama getirisi, örneklenen bölüm kareleri, saniyede en fazla
  bir ısı haritası). Aynı anda tek eğitim; klasör varsa `POST /api/training` önce onay ister.
- **Web:** `js/modes/live.js`: başlatma formu, hız modları, iki canlı grafik, ε çubuğu, bitiş tablosu,
  *Open in Episode viewer*, üzerine yazma onay penceresi (ekran 1–3, 8c).
- **Testler:** başlat → duraklat → devam → durdur akışı; Stop sonrası klasörün yarım işaretli ve yeniden simülasyonla açılabilir
  olması; canlı eğitimle `train` komutunun aynı seed'de aynı Q-tablosunu üretmesi; ikinci eğitim isteğinin reddi;
  var olan klasörde onaysız başlatmanın reddi; WebSocket mesajlarının şemaya uyması.
- **DoD:** level_02'de 50.000 bölümlük eğitim tarayıcıdan başlatılıp Sample modunda izlenebiliyor; grafikler ve ısı haritası
  güncelleniyor; eğitim bitince bölümleri Episode viewer'da açılabiliyor; testler yeşil.
- **Doğrulama:** pytest, ruff, `node --test`; eğitim hızının sunucu içindeki ve terminaldeki değeri ölçülüp günlüğe yazılır (GIL etkisi).

### ✨ Sprint 4b — Görsel Cila ✅ (06.12.2026)
> Kararlar (4b.1–4b.8), ölçümler ve ekran görüntüleri: `docs/sprints/sprint-4b.md`.
- **4b-1:** karakterlerin kayarak hareketi ve gardiyanın en kısa yönden dönüşü, görüş rengi geçişi, ısı haritası renk geçişi,
  okların dönerek/solarak değişmesi, EXPLORE parlaması (tween mantığı `js/logic/tween.js`, `node --test`). Animasyon yalnızca
  oynatırken; atlama ve kare ileri/geri anında. Isı haritası ışıksız (lejantla birebir).
- **4b-2:** duvar ve karakter gölgeleri, tek ve aydınlık ışık düzeyi. Planlanan fener ve Night / Bright düğmesi, projeksiyonda
  koyu sahnenin gölge hücrelerini zeminle karıştırması nedeniyle kaldırıldı (Enes'in kararı, 06.12.2026).
- **DoD:** Sunumda kullanılabilecek kalitede, internet bağlantısı olmadan çalışan demo.

> 💡 4a/4b ayrımının nedeni: Projenin notu yapay zeka kısmından gelir. Önce **çalışan** arayüzü
> garantileyip, görsel cilayı ayrı ve zamana göre esnetilebilir bir sprint olarak tutuyoruz.

### 🎨 Sprint 4c — Oyun Görünümü ✅ (10.12.2026)
> Kararlar (4c.1–4c.4) ve doğrulama: `docs/sprints/sprint-4c.md`.
- Plana sonradan eklendi (Enes'in isteği): kodla çizilmiş karakterler, müze, yürüyüş ve bölüm sonu efektleri. Kurallar değişmedi.

### 🎨 Sprint 4d — Sade Arayüz ve Açık Mod ✅ (11.12.2026)
> Kararlar (4d.1–4d.7) ve doğrulama: `docs/sprints/sprint-4d.md`.
- Plana sonradan eklendi (Enes'in isteği): sağ panel üç katmana indi, sekmeler Train · Episodes · Watch · Play oldu, açık tema
  (Gün Işığı) eklendi. Yalnızca `web/` değişti.

### 🎨 Sprint 4e — Aşamaları Karşılaştırma ve Gerçekçi Görünüm ✅ (12.12.2026)
> Kararlar (4e.1–4e.8) ve doğrulama: `docs/sprints/sprint-4e.md`.
- Plana sonradan eklendi (Enes'in isteği): Episodes'ta eğitimin dört anını yan yana oynatan *Compare training stages*
  görünümü (`POST /api/play` + `episode`, `GET /api/runs/{id}/stages`); Antigravity CLI ile üretilen zemin, duvar, kumaş
  dokuları ve tablolar; karakterlerde temas gölgesi ve daha gerçekçi baş oranı.

### 📊 Sprint 5 — Deneyler, Analiz ve Dokümantasyon 🚧
> Deneyler, grafikler ve README sonuçları ✅ (10.12.2026): `docs/sprints/sprint-5.md`. Kalan: rapor, sunum, demo GIF.
- Hiperparametre taraması (α, γ, ε-decay), çoklu seed ortalaması ± std.
- **Ölçeklenme deneyi (boyutluluğun laneti):** `scale_08` / `scale_12` / `scale_16` haritalarında aynı
  ayarlarla, birden çok seed ile eğitim. Ölçülenler:
  - %X başarı oranına ulaşmak için gereken bölüm sayısı ve eğitim süresi,
  - ziyaret edilen durum sayısı / teorik durum sayısı (Q-tablosu kapsaması),
  - ilk başarılı kaçışın gerçekleştiği bölüm (seyrek ödül etkisi),
  - nihai greedy başarı oranı.
  Çıktı: "harita boyutu → gereken deneyim" grafiği. Rapordaki "Sınırlılıklar ve Gelecek Çalışmalar"
  bölümünde DQN gibi fonksiyon yaklaşımı yöntemlerine geçişin gerekçesi olarak kullanılır.
- **Q-Learning vs SARSA** karşılaştırması; **iki durum kodlaması** karşılaştırması.
- `viz/plots.py` (Sprint 4a'dan taşındı): öğrenme eğrileri, ısı haritası, politika okları (Matplotlib; beyaz arka plan, seri renkleri uygulama paletinden).
- README (kurulum, kullanım, sonuçlar), demo GIF.
- **Rapor:** Problem tanımı, MDP formülasyonu, algoritmalar, deney düzeni, sonuçlar, tartışma, sınırlılıklar.
- **Sunum:** Raporun özeti + canlı demo (eğitilmiş ajan) + öğrenme eğrileri ve karşılaştırma grafikleri.
- **DoD:** Tüm deneyler tek komutla tekrar üretilebilir; README, rapor ve sunum tamam; testler %100 yeşil.

### 🧠 Sprint 6 — Görmediği Haritada Oynayan Ajan (DQN) ✅ (11.12.2026)
> Kararlar (6.1–6.5), sonuçlar ve doğrulama: `docs/sprints/sprint-6.md`.
- Plana sonradan eklendi (Enes'in isteği). Q-learning ana algoritma olarak kalır.
- **6a:** haritadan bağımsız bakış, NumPy ile DQN, genelleme deneyi. **6b:** Trained agent'ta DQN ve *Random museum*.

---

## 8. Riskler ve Önlemler

| Risk | Önlem |
|---|---|
| Durum uzayı çok büyük → öğrenme yavaş | Bucketed göreli konum, önce küçük harita (level_01), gerekirse müfredat (curriculum) |
| Ajan "hiç hareket etmeme" (WAIT) yerel optimumuna takılır | Adım cezası + zaman aşımı; ödül ayarı |
| Ödül şekillendirme ajanı yanlış hedefe yönlendirir | Ödüller tek dosyada; ablasyon deneyi |
| Eğitim süresi uzun | Render kapalı hızlı eğitim; profil çıkarıp sıcak noktaları optimize etmek |
| 3D görsel cila zamanı yutar | Sprint 4a/4b ayrımı; cila zamana göre kısılabilir |
| Sunumda internet/CDN sorunu | Three.js yerel olarak `web/vendor/` altında tutulur |
| Yeniden simülasyon orijinal bölümü tutturamaz (gizli bir rastgelelik kaynağı) | Tüm rastgelelik merkezi `np.random.Generator`'lardan; Python `random` ve `set`/`dict` sırası gibi kaynaklara bağımlılık yok; birebirlik testi |
| Arka plan eğitimi ile WebSocket yayını çakışır | Tek yönlü olay kuyruğu (queue); eğitim iş parçacığı arayüzü asla beklemez (tam hızda) |

---

## 9. Kararlar ve Açık Sorular

### ✅ Alınan kararlar (18.10.2026)

| Konu | Karar |
|---|---|
| Proje adı | **Shadow Heist** — klasör `IntroToAI/shadow-heist/`, Python paketi `shadow_heist`. |
| Teslim içeriği | Kod + **rapor** + **sunum**. Teslim tarihine zaman var. |
| Gardiyan | Reaktif + stokastik **FSM** (öğrenmeyen). Çok ajanlı versiyon kapsam dışı. |
| SARSA | **Kapsamda** — Q-Learning ile karşılaştırılacak. |
| Kod dili | İsimler (değişken/fonksiyon/sınıf) İngilizce; **yorumlar ve docstring'ler Türkçe**. |
| Arayüz | **Web — Seçenek A:** Python sunucu (FastAPI + WebSocket), tarayıcıda **Three.js** ile 3D sahne. Oyun mantığı yalnızca Python'da. |
| Harita boyutu | level_01 8×8 (hata ayıklama), **level_02 12×12 (ana)**; Sprint 5'te 8/12/16 **ölçeklenme deneyi**. |
| 3D kapsamı | **Minimal 3D:** basit geometriler, izometrik kamera; ışık/gölge cilası Sprint 4b'de. |
| Web arayüzü ayrıntıları (02.12.2026) | Tasarım görüşmesinde karara bağlandı: `docs/sprints/sprint-4a-design.md` (8 konu, 1.1–8.8). |
| Öğrenmeyi izleme | **Ana özellik:** canlı eğitim modu + değer ısı haritası + keşif/sömürü işareti; ayrıca istenen bölüm (ör. "Bölüm 1234") yeniden simülasyonla izlenebilir. |
| Kontrol noktası aralığı (02.12.2026) | **250 bölüm** (önce 1000). level_02'de bir bölümü açmak 8–14 sn sürüyordu; yeniden koşulan bölüm sayısı 4'te bire indi. Bedeli diskte ~4 kat daha fazla yer (`models/` depoya girmez). |

### ❓ Açık sorular

1. Enes'in ek soruları — geliştirmeye başlamadan önce yanıtlanacak.
