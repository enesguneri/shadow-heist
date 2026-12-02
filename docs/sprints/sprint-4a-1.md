# Sprint 4a-1 — Sunucu Temeli ve Episode Viewer

> **Tarih:** 02.12.2026
> **Durum:** ✅ Tamamlandı
> **Dayandığı kararlar:** `sprint-4a-design.md` (1.1–8.8), ekranlar `sprint-4a-wireframes.html` (4, 5, 8a, 8b, 8d)
> **Rapordaki yeri:** Uygulama → Sistem Mimarisi (sunucu–tarayıcı ayrımı, dürüst görselleştirme)

## Hedef

Tüm modların paylaşacağı sunucu, sayfa, 3D sahne ve HUD'u kurmak; bunların üzerinde bölüm izleme modunu bitirmek.
**Tamamlanma ölçütü:** `serve` ile açılan sayfada eğitimler seçilebiliyor; level_01'de *First escape* bölüm 914'ü açıyor;
oynatma, olay işaretleri, ısı haritası ve oklar çalışıyor; testler ve ruff yeşil.

## Yapılanlar

### Python

| Dosya | Sorumluluk |
|---|---|
| `server/protocol.py` | Pydantic şemaları: eğitim, harita, bölüm özetleri (sütun sütun), kare, faz haritası |
| `server/runs.py` | `models/` klasörünü okur; HTTP bilmez (testi kolay). Geçersiz klasör adları (`..` gibi) baştan reddedilir |
| `server/app.py` | FastAPI: 6 REST uç noktası + `web/` statik sunumu; `create_app(models_dir)` fabrikası |
| `cli/serve.py` | `python -m shadow_heist.cli.serve [--open] [--port]`, yalnızca `127.0.0.1` |
| `training/value_map.py` | `policy_map` (hücre başına ziyaret ağırlıklı ortalama Q'nun en iyi eylemi), `cell_counts` (ipucu için) |
| `training/replay.py` | `before_record` geri çağrısı: bölüm N başlamadan hemen önceki ajan (ısı haritası "as of episode N") |

| Uç nokta | Ne döner |
|---|---|
| `GET /api/health` | Bağlantı yoklaması (tarayıcı 2 sn'de bir sorar) |
| `GET /api/runs` | Eğitim listesi; yarım kalanlar `complete: false` |
| `GET /api/runs/{run}` | Eğitim bilgisi + harita + alarm eşiği |
| `GET /api/runs/{run}/history` | Tüm bölüm özetleri (level_02: 50.000 bölüm, ~2 MB JSON, ~0.08 sn) |
| `GET /api/runs/{run}/value-map` | Son Q-tablosundan iki fazın ısı/politika haritası |
| `GET /api/runs/{run}/episodes/{n}` | Bölüm N'in kareleri + o anki ısı/politika haritası |

### Tarayıcı (`web/`, derleme adımı yok)

| Dosya | Sorumluluk |
|---|---|
| `styles/theme.css` | Palet A · Night Museum ve IBM Plex (tek kaynak; sahne de renklerini buradan okur) |
| `js/scene/scene.js` | Three.js: izometrik ortografik kamera, duvar/zemin/gölge karoları, hırsız, gardiyan + yön, görüş alanı, hazine, çıkış, ısı haritası, taralı "bilinmiyor" dokusu, politika okları, keşif halkası, fareyle hücre seçimi |
| `js/hud/hud.js`, `chart.js` | Q paneli (sıfır çizgili çubuklar, ★, seçilen dolu), EXPLORE/EXPLOIT etiketi, gardiyan + şüphe metresi; tıklanabilir sonuç oranı grafiği |
| `js/player.js` | Oynat/duraklat, kare ileri/geri, 0.5×–4× (1× = saniyede 6 adım), zaman çubuğu, tıklanabilir olay işaretleri |
| `js/modes/viewer.js` | Hızlı atlama, filtreli/sayfalı liste, "Go to episode", yükleniyor ve hata durumları |
| `js/main.js` | Sekmeler, eğitim seçici, bağlantı uyarısı, boş durum, ısı haritası denetimleri, klavye (Space, ← →) |
| `js/logic/*.js` | Çizim yapmayan mantık (ısı rengi, karar, olay işaretleri, filtre, sayfalama, kovalar) → `node --test` |
| `vendor/` | Three.js 0.187.0 (`three.module.js` + `three.core.js`, MIT) ve IBM Plex Sans/Mono `.woff2` (OFL), lisanslarıyla |

Henüz yapılmayan sekmeler (Live training, Trained agent, Human) hangi alt sprintte geleceğini söyleyen bir yer tutucu gösterir.

## Nasıl Çalışıyor?

```
Tarayıcı                         Sunucu (FastAPI)                     Dosyalar
"First escape" → GET /episodes/914 → runs.episode() → replay_episode ← checkpoints/ep_0000000.npz
                                       │  0..913 sessizce oynat
                                       │  before_record → ısı/politika haritası (bölüm 914'ün başı)
                                       └─ 914'ü kaydet → kareler (JSON)
Three.js kareleri çizer; Q paneli k. karede "şimdi verilecek kararı" (k+1. karedeki Q-değerlerini) gösterir.
```

- **Dürüst görselleştirme:** Tarayıcı hiçbir kural hesaplamaz. Görüş alanı bile Python'un hesapladığı hücre listesidir.
- **Uç noktalar `def`, `async def` değil:** Yeniden simülasyon CPU'yu saniyelerce meşgul eder. FastAPI düz `def` fonksiyonlarını
  ayrı bir iş parçacığında çalıştırır; böylece bir bölüm yüklenirken liste ve bağlantı yoklaması cevap vermeye devam eder.
- **Yeni istek eskisini iptal eder:** Tarayıcı `AbortController` kullanır; kullanıcı yükleme sırasında başka bölüm seçerse eski
  cevap çizilmez. (Sunucudaki hesap yine biter; yalnızca sonucu atılır.)

## Doğrulama

| Kontrol | Sonuç |
|---|---|
| `pytest` | ✅ 153/153 (Sprint 3b: 132 → +21: `tests/test_server.py`) |
| `node --test "web/tests/*.test.js"` | ✅ 16/16 (paket kurmadan) |
| `ruff check .` / `ruff format --check .` | ✅ Temiz |
| level_02 yeniden eğitimi (yeni klasör düzeni) | Greedy başarı %99.0, en kısa yol %21.0, rastgele %0.0: Sprint 3a ile aynı |

Öne çıkan testler:
- `test_episode_matches_training_summary`: sunucunun yeniden ürettiği bölüm, eğitimdeki özetle birebir aynı (3 bölüm).
- `test_episode_maps_are_from_before_the_episode`: bölüm 0'ın ısı haritası tamamen boş (tablo henüz boş), bölüm 40'ınki değil.
- `test_missing_checkpoint_gives_readable_error`: silinmiş kontrol noktası → okunur hata; diğer bölümler çalışmaya devam eder.
- `test_policy_map_is_visit_weighted`: tek başına UP diyen (1 ziyaret) ve RIGHT diyen (3 ziyaret) iki durum → ortalama RIGHT.
- `test_unknown_or_invalid_run_is_404`: `..` ve `;` içeren klasör adları reddedilir.

### Tarayıcı kontrol listesi (elle, yerleşik tarayıcıda)

| Kontrol | Sonuç |
|---|---|
| 1366×768 ve 1920×1080'de yerleşim | ✅ Yatay kaydırma yok, sağ panel taşmıyor |
| level_01 *First escape* | ✅ Bölüm 914; "as of episode 914", ε 0.843, EXPLORE kareleri (seçilen ≠ ★) |
| level_02 *First escape* | ✅ Bölüm 8.262 |
| Isı haritası Before / After / Auto, oklar, renk açıklaması | ✅ Hazine sonrası fazda değer çıkıştan yayılıyor, oklar çıkışa yöneliyor |
| Hücre ipucu | ✅ ör. "(5, 5) · V 152.3 · visits 66,421 · states 58" |
| Filtre, sayfalama, "Go to episode" (`5 500` gibi gruplu sayı) | ✅ |
| Yükleniyor durumu (ekran 5) | ✅ "Replaying from checkpoint 8,000… re-running 262 episodes" |
| Sunucu kapatılınca (ekran 8b) | ✅ Uyarı şeridi, kontroller soluk; sunucu açılınca kendiliğinden düzeliyor |
| Eksik kontrol noktası (ekran 8d) | ✅ Geçici kopya klasörde bir dosya silinerek denendi; hata penceresi çıktı. Kopya sonra silindi |
| Hiç eğitim yokken (ekran 8a) | ✅ Boş `models` klasörüyle ayrı bir sunucuda denendi |
| Tarayıcı konsolu | ✅ Hata yok |

## Ölçümler ve Dürüst Notlar

**Yeniden simülasyon tasarımda varsaydığımdan yavaş.** Ölçümler (dizüstü bilgisayar pilde, "Dengeli" güç planında):

| İstek | Yeniden koşulan bölüm | Süre |
|---|---|---|
| level_01, bölüm 914 | 914 (erken, uzun bölümler) | 2.6 sn |
| level_02, bölüm 49.000 | 0 | 0.3 sn |
| level_02, bölüm 49.999 | 999 (geç, kısa bölümler) | 7.6–8.2 sn |
| level_02, bölüm 914 | 914 (erken, çoğu 300 adımlık zaman aşımı) | 13.8 sn |

Tasarım görüşmesinde level_02 için "≤ ~2.5 sn" demiştim (konu 3); bu, level_01 ölçümünden yapılmış bir tahmindi ve yanlış çıktı.
Kök neden basit: yeniden simülasyon süresi, kontrol noktasından sonra koşulan **adım** sayısıyla orantılı. level_02'nin bölümleri
level_01'dekilerden uzun ve eğitimin başında çoğu 300 adımlık zaman aşımıyla bitiyor. Profil: saf Python'da saniyede ~6.000 adım
(en pahalı kısımlar açgözlü eylem seçimi, ortamın `step`'i ve gardiyanın devriye yol bulma).

Ayrıca level_02 eğitimi bu sefer ~6.4 dk sürdü (Sprint 3a'da ~2 dk). Bilgisayar ölçüm sırasında pildeydi ve aynı anda başka işler
çalışıyordu; yavaşlamanın nedeni **doğrulanmadı**.

**Karar (02.12.2026): kontrol noktası aralığı 1000'den 250'ye indirildi.** `train` komutunun `--checkpoint-every` varsayılanı
ve `CheckpointStore`'un varsayılanı 250 oldu; level_01 ve level_02 yeniden eğitildi. Yeni eğitimlerin `history.csv` ve
`q_final.npz` dosyaları eskileriyle **bit bit aynı** çıktı. Bu beklenen bir sonuç: kontrol noktası almak yalnızca durumu okur,
ajanın kararlarını ve rastgele sayı dizisini değiştirmez.

Eski (1000) ve yeni (250) kontrol noktalarıyla aynı bölümler, aynı oturumda arka arkaya ölçüldü (bilgisayar bu sefer daha hızlıydı;
level_02 eğitimi 384 sn yerine 130 sn sürdü):

| İstek | Aralık 1000 | Aralık 250 |
|---|---|---|
| level_01, bölüm 914 | 0.90 sn | 0.19 sn |
| level_02, bölüm 914 | 4.63 sn | 0.76 sn |
| level_02, bölüm 999 (1000'lik aralıkta en kötü durum) | 4.93 sn | 1.12 sn |
| level_02, bölüm 49.999 | 2.70 sn | 0.83 sn |
| level_02, bölüm 249 (250'lik aralıkta en kötü durum) | 1.37 sn | 1.33 sn |

Yani en kötü durum ~4.9 sn'den ~1.3 sn'ye indi. Yukarıdaki 13.8 sn'lik ölçümle buradaki 4.63 sn arasındaki fark aralıktan değil,
bilgisayarın o anki durumundan (pil, arka plan yükü); bu yüzden karşılaştırma yalnızca aynı oturumdaki sayılarla yapılmalı.
Bedeli disk: level_02'nin kontrol noktaları 50 dosya / 8.1 MB yerine 200 dosya / 33 MB, level_01'inkiler 756 KB yerine 3.1 MB
(`models/` depoya girmez).

## Karşılaşılan Sorunlar

- **Three.js 0.187.0'da küçültülmüş dosya yok (karar 8.3 düzeltildi):** Paket artık `three.module.min.js` içermiyor ve
  `three.module.js` ortak kodu `three.core.js`'ten içe aktarıyor. İkisi birlikte konuldu (~2.1 MB).
- **Hata sonrası eski bölüm görünüyordu:** Bir bölüm yüklenemeyince panelde ve sahnede bir önceki bölüm (914) kalıyor, rozet
  "as of episode 914" diyordu. Yükleme başlarken sahne ve panel temizleniyor; hata olursa panel bunu söylüyor.
- **Hazine hücresi "hazine öncesi" haritada hep taralı:** Hata değil. Hırsız hazine hücresine bastığı an `has_item = 1` olur;
  bu yüzden o hücrede `has_item = 0` olan bir durum hiç öğrenilmez. Aynı nedenle çıkış hücresi "hazine sonrası" haritada taralıdır
  (oraya varınca bölüm biter). Taralı doku tam da bunu dürüstçe gösteriyor.
- **Test aracındaki uyarı:** `fastapi.testclient`, Starlette'in "httpx yerine httpx2 kurun" kullanımdan kaldırma uyarısını veriyor.
  Testleri etkilemiyor; bağımlılık değiştirmek ayrı bir karar olduğu için dokunulmadı.

## Gözlem (rapor için)

level_02'de ilk başarılı kaçış **8.262. bölümde** (level_01'de 914). Harita büyüyünce ilk başarıya kadar gereken deneyim yaklaşık
9 kat arttı; bu, Sprint 5'teki ölçeklenme deneyinin ("boyutluluğun laneti") ilk ipucu.
