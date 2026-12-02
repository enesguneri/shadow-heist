# Sprint 4a-2 — Trained Agent ve Human Modları

> **Tarih:** 02.12.2026
> **Durum:** ✅ Tamamlandı
> **Dayandığı kararlar:** `sprint-4a-design.md` (4.1–4.6, 6.3, 6.5), ekranlar `sprint-4a-wireframes.html` (6, 7)
> **Rapordaki yeri:** Uygulama → Arayüz (ajanı karşılaştırma, insan vs ajan); Sonuçlar → sunum senaryosu

## Hedef

Eğitilmiş ajanı ve insanı aynı sahnede oynatmak.
**Tamamlanma ölçütü:** İki mod oynanabiliyor; aynı seed ile Q-learning ve Shortest path karşılaştırılabiliyor; sunumda
kullanılacak bir seed seçilip günlüğe yazılmış; testler yeşil.

## Yapılanlar

### Python

| Dosya | Sorumluluk |
|---|---|
| `server/sessions.py` (yeni) | Ajan oynatma (durumsuz), bellekteki insan oyunları (en fazla 32; en eskisi silinir), ajanın tavsiyesi |
| `server/protocol.py` | `PlayRequest/PlayView`, `HumanNewRequest/HumanStepRequest/HumanView`, `AdviceView`, `EvaluationView` |
| `server/runs.py` | `evaluation()`; tamamlanmış eğitimi döndüren yardımcı herkese açık oldu (`_complete` → `require_complete`) |
| `server/app.py` | 4 yeni uç nokta (aşağıda) |
| `training/recorder.py` | `FrameRecorder` (adım adım kare kaydı; ajan da insan da kullanır), `record_play`, `known_q_values` |
| `training/run_files.py` | `evaluation.json`: `save_evaluation` / `load_evaluation` |
| `training/evaluator.py` | `EVAL_SEED = 10_000` sabiti (önce iki yerde ayrı ayrı yazılıydı) |
| `cli/train.py` | Eğitim sonundaki değerlendirmeyi `evaluation.json`'a da yazar |
| `cli/evaluate.py` | `--run <klasör>`: seviye ve gardiyan ayarını `run.json`'dan okur, sonucu `evaluation.json`'a kaydeder |

| Uç nokta | Ne yapar |
|---|---|
| `GET /api/runs/{run}/evaluation` | Kayıtlı değerlendirme; yoksa 404 ve oluşturma komutu |
| `POST /api/play` | `{run, agent, seed}` → keşifsiz bir bölümün kareleri (aynı istek = aynı kareler) |
| `POST /api/human` | `{run, seed}` → yeni oyun, başlangıç karesi |
| `POST /api/human/{id}/step` | `{action}` → yeni kare; geçersiz eylem 422, bitmiş oyun 409, bilinmeyen oyun 404 |

### Tarayıcı

| Dosya | Sorumluluk |
|---|---|
| `js/modes/trained.js` (yeni) | Ajan seçici, seed kutusu (*Replay this seed*, *Random seed*), ajan başına oturum sayacı, değerlendirme oranı, *Next episode*, *auto-play next* |
| `js/modes/human.js` (yeni) | Oklar / WASD / Space, SLIPPED etiketi, *Show agent's advice*, *You vs agent*, sonuç penceresi, *Restart* / *New seed* |
| `js/logic/play.js` (yeni) | Tuş → eylem, seed ayrıştırma, sayaç, oranlar, sonuç özeti → `node --test` |
| `js/player.js` | `onEnd`: oynatma son kareye kendiliğinden gelince haber verir (*auto-play next* için) |
| `js/main.js` | İki modun bağlanması; son Q-tablosu haritası ve değerlendirme eğitim başına bir kez istenir; klavye modlara dağıtılır |
| `index.html`, `styles/app.css` | Sonuç penceresi; Human modunda alt çubuk yok (karar 6.3); ızgara satırı düzeltmesi (aşağıda) |

## Nasıl Çalışıyor?

```
Trained agent:  POST /api/play {agent, seed} → ortam ve ajan aynı seed'le kurulur → keşifsiz oynanır → kareler
                (durumsuz: aynı istek her zaman aynı bölümü verir; tarayıcı kareleri oynatıcıyla oynatır)

Human:          POST /api/human {seed}          → ortam sunucuda kurulur, oyun id'si döner
                POST /api/human/{id}/step {UP}  → kayma + gardiyanın sırası Python'da → yeni kare (+ tavsiye)
```

- **Kurallar yalnızca Python'da:** İnsan oyununda tarayıcı yalnızca basılan tuşu gönderir. Kayma, gardiyanın algısı ve
  hareketi sunucuda, ajanınkiyle aynı `StealthEnv.step` ile hesaplanır. Bir test bunu doğrudan ölçer: Shortest path ajanının
  eylemleri aynı seed ile "insan" olarak girildiğinde kareler birebir aynı çıkıyor.
- **Aynı seed = aynı başlangıç:** Ortamın üreteci her adımda aynı sayıda sayı çekmez (ör. "görüldü mü?" zarı yalnızca hırsız
  görüş alanındayken atılır). Bu yüzden farklı ajanlar aynı seed'de aynı başlangıçtan çıkar ama sonrası ayrışır (karar 4.3).
- **Tavsiye tabloyu değiştirmez:** `agent.q_values(s)` görülmemiş durum için tabloya sıfır satırı ekliyordu. Tavsiye bunun yerine
  `known_q_values` ile yalnızca okur; ajanın bu durumu hiç görmediği durumda panel bunu açıkça söyler.
- **Tavsiye her hamlede gelir, gösterim tarayıcıda açılıp kapanır:** Böylece anahtar oyunun ortasında açıldığında yeni bir istek
  gerekmez. Hesap ucuz (tek tablo okuması).
- **Sayaç:** Trained agent sayacı ajan başına tutulur ve aynı (ajan, seed) bölümü bir kez sayılır. Sayaç ve insanın skoru tarayıcı
  belleğindedir; sayfa yenilenince sıfırlanır (karar 4.6'daki "oturum").

## Doğrulama

| Kontrol | Sonuç |
|---|---|
| pytest | ✅ 182 geçti (29'u yeni, `tests/test_sessions.py`); 1 uyarı (Starlette'in httpx uyarısı, 4a-1'den beri) |
| `node --test "web/tests/*.test.js"` | ✅ 22 geçti (6'sı yeni, `web/tests/play.test.js`) |
| ruff check + format | ✅ Temiz |
| `train` → `evaluation.json` | ✅ 50 bölümlük deneme eğitimiyle denendi; deneme klasörü sonra silindi |

Yeni testlerin kapsadığı: aynı seed → birebir aynı kareler (üç ajan); aynı seed → üç ajanın aynı başlangıcı; yalnızca
Q-learning karelerinde Q-değeri; kayıtlı oynatmanın `run_episode` ile aynı sonucu vermesi; geçersiz ajan/seed → 422; bilinmeyen
veya yarım eğitim → 404; insan oyununun ajanla aynı kurallarla ilerlemesi; bitmiş oyunda hamle → 409; geçersiz eylem → 422;
bilinmeyen oyun → 404; oyun sayısı sınırı; tavsiyenin açgözlü eylemi içermesi; görülmemiş durumda "bilinmiyor" ve tablonun
değişmemesi; bitmiş oyunda tavsiye olmaması; değerlendirme dosyası yokken 404 + komut, varken doğru değerler.

### Tarayıcı kontrol listesi (elle, yerleşik tarayıcıda)

| Kontrol | Sonuç |
|---|---|
| 1366×768 ve 1920×1080 | ✅ Taşma yok; oynatma çubuğu sayfanın en altında |
| Trained agent: Q-learning, seed 42 | ✅ EXPLOIT etiketi, Q paneli, "Evaluation for this run: 99.0% escape" |
| *auto-play next* | ✅ Bölüm bitince sayaç 1 escaped oldu, ~1.2 sn sonra seed 43 kendiliğinden geldi |
| Shortest path'e geçiş | ✅ Aynı seed yeniden oynandı; "This agent has no Q-values. It moves RIGHT."; EXPLOIT etiketi yok; %21.0 |
| Human: ok tuşları ve Space | ✅ Hamle başına bir adım; Off/On düğmesi odaktayken Space düğmeye tıklamadı |
| Human: tavsiye | ✅ Çubuklar, ★ ve "Agent would move DOWN" |
| Human: tam bölüm (tuş olaylarıyla tavsiye izlenerek) | ✅ 63 adımda kaçış, yolda SLIPPED etiketi göründü; sonuç penceresi: "Escaped in 63 steps · Return +187.0 · treasure taken · spotted 0 times", "This session: 1 / 1 escaped (100%) … 99.0%" |
| Sonuç penceresinde Enter | ✅ Pencere kapandı, seed 43 ile tek bir yeni oyun açıldı (çift başlatma yok), skor korundu |
| Human modunda alt çubuk yok | ✅ Sahne sayfanın altına kadar uzanıyor |
| Değerlendirme kaydı yokken | ✅ level_01'in `evaluation.json`'ı geçici olarak taşındı: panel durumu ve oluşturma komutunu gösterdi; dosya geri konuldu |
| Episode viewer (gerileme) | ✅ Bölüm 8.262 açıldı, yerleşim bozulmadı |
| Tarayıcı konsolu | ✅ Bu sayfa yüklemesinde hata yok (önceki yüklemelerdeki bağlantı hataları sunucunun yeniden başlatılmasından) |

## Sunum Senaryosu (DoD)

**Seçilen seed: level_02, seed 42.** Ölçüldü (02.12.2026):

| Ajan | Sonuç | Adım | Not |
|---|---|---|---|
| Q-learning | Kaçış | 60 | Yolda 4 kez kayıyor, yine de kaçıyor (stokastiklik görünür) |
| Shortest path | Tespit (alarm) | 10 | Düz yoldan görüş alanına giriyor, iki kez görülüyor, alarm |

Tasarım görüşmesindeki temsili senaryo (konu 4) bu seed için doğrulandı. **Küçük bir düzeltme:** Orada Shortest path
"yakalanır" denmişti; gerçekte gardiyanla aynı hücreye düşmüyor, şüphe metresi dolduğu için **tespit edilip** alarm veriliyor.

Seed 42 istisna değil: ilk 200 seed'de (level_02) Q-learning'in kaçıp Shortest path'in tespit edildiği ya da yakalandığı
bölüm oranı **%79** (158/200). Q-learning'in kaçamadığı 6 seed var (%3); sunumda seed 42 kullanılırsa sonuç her seferinde aynıdır.

| level_02, seed 0–199 | Bölüm |
|---|---|
| Q kaçar, Shortest path tespit / yakalanır | 58 + 100 = 158 |
| İkisi de kaçar | 36 |
| Q tespit edilir | 6 |

## Karşılaşılan Sorunlar

- **4a-1'den kalan yerleşim hatası:** Sayfanın altında ~56 px boş bir şerit vardı. Kök neden: `body` ızgarasında 4 satır var
  (üst çubuk, uyarı şeridi, ana alan, oynatma çubuğu); uyarı şeridi gizliyken `display: none` olduğu için ızgara öğesi sayılmıyor,
  ana alan ve oynatma çubuğu bir satır yukarı kayıyor ve son satır boş kalıyordu. 4a-1 kontrol listesinde "taşma yok" diye
  işaretlemiştim; taşma yoktu ama bu boşluğu gözden kaçırmışım. Her öğeye satırı açıkça atandı (`grid-row`).
- **Değerlendirme sonuçları kaydedilmiyordu:** `train` sonuçları yalnızca terminale yazıyordu. Bu yüzden `evaluation.json`
  eklendi ve mevcut iki eğitim için `evaluate --run` ile üretildi. Sunucu değerlendirmeyi kendisi hesaplamaz: level_02'de üç
  ajan için ~250.000 adım (onlarca saniye) olurdu ve bir `GET` isteğinin bu kadar sürmesi uygun değil.
- **level_01'de %94.4 ile %94.5 farkı:** Eğitim sonunda %94.4 basılmıştı, `evaluate --run` %94.5 verdi. Kök neden: eşit
  Q-değerlerinde ajan rastgele seçim yapar; eğitimdeki ajanın üreteci eğitimden kalan durumdayken, dosyadan yüklenen ajanın
  üreteci `seed=0` ile başlar. Bölümlerin tohumları aynı; fark yalnızca eşitlik bozmada. level_02'de fark yok (%99.0).
