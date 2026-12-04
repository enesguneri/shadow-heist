# Sprint 4a-3 — Live Training

> **Tarih:** 04.12.2026
> **Durum:** ✅ Tamamlandı
> **Dayandığı kararlar:** `sprint-4a-design.md` (2.1–2.6, 6.4, 8.1, 8.2), ekranlar `sprint-4a-wireframes.html` (1, 2, 3, 8c)
> **Rapordaki yeri:** Uygulama → Sistem Mimarisi (arka plan eğitimi, WebSocket, GIL ölçümü); öğrenmenin canlı gösterimi

## Hedef

Eğitimi tarayıcıdan başlatıp öğrenirken izlemek.
**Tamamlanma ölçütü:** level_02'de 50.000 bölümlük eğitim tarayıcıdan başlatılıp Sample modunda izlenebiliyor; grafikler ve ısı
haritası güncelleniyor; eğitim bitince bölümleri Episode viewer'da açılabiliyor; testler yeşil.

## Yapılanlar

### Python

| Dosya | Sorumluluk |
|---|---|
| `server/live_training.py` (yeni) | `LiveTraining`: arka plan iş parçacığında eğitim, hız modları, Pause / Resume / Stop, Watch modunda bekleme, grafik noktaları, ısı haritası (saniyede en fazla bir), bitince değerlendirme. `LiveManager`: aynı anda tek eğitim, üzerine yazma kuralı |
| `server/protocol.py` | `LiveRequest`, `LiveTarget`, `LiveStatus`, `LiveWindow`, `LivePoint`, `LiveSample`, `LevelView`, `SpeedRequest`; WebSocket mesajları `LiveSnapshotMessage`, `LiveProgressMessage`, `LiveMapsMessage` |
| `server/app.py` | 10 yeni uç nokta + WebSocket; `create_app(..., checkpoint_every, eval_episodes)` (testler küçük değerler verir) |
| `server/runs.py` | Durdurulmuş eğitimde yalnızca kaydedilen bölümler açılır (`episodes_done`); listede `stopped_at` |
| `training/run_files.py` | `RunInfo.stopped_at` (`run.json`'da yalnızca durdurulmuşsa yazılır), `run_id_for` |
| `training/checkpoints.py` | `DEFAULT_EVERY = 250` sabiti (önce `train` ve sınıfta ayrı ayrı yazılıydı; artık sunucu da kullanıyor) |

| Uç nokta | Ne yapar |
|---|---|
| `GET /api/levels` | Haritalar ve önerilen bölüm sayıları (level_01: 20.000, level_02: 50.000) |
| `GET /api/training/target` | Eğitim hangi klasöre yazılacak, orada eğitim var mı (onay penceresi için) |
| `GET /api/training` | Canlı eğitimin durumu (hiç başlatılmadıysa `null`) |
| `POST /api/training` | Başlat. Başka eğitim sürüyorsa 409; klasör varsa ve `overwrite` yoksa 409; bilinmeyen harita 404 |
| `POST /api/training/pause`, `resume`, `stop` | Kontroller; yanlış durumda 409 (ör. bitmiş eğitimi durdurmak) |
| `PUT /api/training/speed` | Hız modu eğitim sürerken değişebilir |
| `POST /api/training/advance?episode=N` | Watch modu: tarayıcı bölüm N'i oynatmayı bitirdi |
| `GET /api/training/sample` | En yeni örnek bölümün kareleri |
| `WS /ws/training` | Bağlanınca anlık durum + tüm grafik noktaları; sonra 0.25 sn'de bir ilerleme ve yalnızca yeni noktalar; ısı haritası değiştikçe |

### Tarayıcı

| Dosya | Sorumluluk |
|---|---|
| `js/modes/live.js` (yeni) | Başlatma formu (ekran 1), eğitim sürerken (ekran 2), sonuç (ekran 3), üzerine yazma onayı (ekran 8c); WebSocket ve 2 sn'de bir yeniden bağlanma |
| `js/logic/live.js` (yeni) | Bölüm sayısı ayrıştırma, süre metni, "örnek istenmeli mi?" kararı, grafik ölçekleri, durum metni → `node --test` |
| `js/main.js` | Live sekmesi hiç eğitim yokken de açılır; `confirm`, `openRun` ("Open in Episode viewer"), `reloadRuns` (eğitim başlayınca / bitince seçici yenilenir); seçicide "(stopped at N)" |
| `js/modes/viewer.js` | Sonuç ekranındaki grafikten tıklanan bölümle açılabilir |
| `js/player.js` | Temizlenince zaman çubuğu başa döner |
| `index.html`, `styles/app.css` | Onay penceresi (varsayılan odak *Cancel*'da), form alanları, ε çubuğu, canlı grafikler, değerlendirme tablosu |

## Nasıl Çalışıyor?

```
Tarayıcı                               Sunucu
POST /api/training ──────────────────► LiveManager.start → LiveTraining (ayrı thread)
                                         her bölüm: kontrol noktası → bölüm → özet   (train ile aynı sıra)
                                         kilit altında güncellenir: ilerleme, son 200 bölüm, grafik noktası,
                                         örnek bölüm (Watch: hepsi, Sample: her K'da bir), ısı haritası (≤ 1/sn)
WS /ws/training ◄──── 0.25 sn'de bir ─── durumu okur, yalnızca yeni noktaları ve yeni haritayı gönderir
GET /api/training/sample ◄────────────── oynatma bitince en yeni örnek (aradakiler atlanır, eğitim beklemez)
POST /advance (yalnızca Watch) ───────► eğitim bir sonraki bölüme geçer
```

- **Eğitim tarayıcıyı beklemez (karar 8.2):** Eğitim iş parçacığı yalnızca kendi durumunu günceller; WebSocket bu durumu
  kendi hızında okur. Tarayıcı yavaşsa ya da sekme kapalıysa eğitim etkilenmez. Tek istisna Watch modudur (karar 2.1).
- **Örnek bölümler "en yenisi" kuralıyla:** Sample modunda bir bölümü izlemek ~5–10 sn sürer; bu sırada eğitim binlerce bölüm
  ilerler. Tarayıcı oynatmayı bitirince sunucudan *o anki en yeni* örneği ister; aradaki örnekler atlanır (tasarım görüşmesindeki
  somut örnek). Kareler WebSocket'ten değil REST'ten gelir: büyük veri yalnızca gerçekten oynatılacaksa gönderilir.
- **Isı haritası eğitim iş parçacığında hesaplanır:** Q-tablosu bir sözlük ve eğitim sürerken büyüyor. Başka bir iş parçacığından
  okumak "sözlük okunurken boyut değişti" hatası verebilirdi. Hesap bölümler arasında yapılır; o anda tablo değişmez.
- **Aynı seed = aynı sonuç:** Canlı eğitim `train` komutuyla aynı adımları aynı sırayla yapar; örnek kaydetmek ve harita hesaplamak
  rastgele sayı çekmez, Q-tablosunu değiştirmez. Bunu hem bir test hem de gerçek level_02 eğitimi doğruladı (aşağıda).
- **Durdurma (karar 2.3):** Stop bölüm aralarında uygulanır. O ana kadarki Q-tablosu ve özetler kaydedilir, `run.json`'a
  `"stopped_at": N` yazılır. Episode viewer yalnızca bu N bölümü açar; değerlendirme yapılmaz (panel komutunu gösterir).
- **Üzerine yazma (karar 2.4):** Klasör varsa tarayıcı önce onay ister; sunucu da onaysız isteği 409 ile reddeder (yalnızca
  arayüze güvenilmez). Onaylanınca yalnızca o eğitimin klasörü (`models/<harita>_seed<N>/`) silinir.
- **WebSocket kapanışı:** Döngü, beklerken tarayıcının "bağlantı kapandı" mesajını da dinler; böylece sekme kapanınca bir
  sonraki gönderimi beklemeden biter.

## Doğrulama

| Kontrol | Sonuç |
|---|---|
| pytest | ✅ 201 geçti (19'u yeni, `tests/test_live_training.py`); 1 uyarı (Starlette'in httpx uyarısı, 4a-1'den beri) |
| `tests/test_live_training.py` 10 kez arka arkaya | ✅ 10 / 10 (iş parçacığı zamanlamasına bağlı dalgalanma görülmedi) |
| `node --test "web/tests/*.test.js"` | ✅ 28 geçti (6'sı yeni, `web/tests/live.test.js`) |
| ruff check + format | ✅ Temiz |

Yeni testlerin kapsadığı: harita listesi; hedef klasör (var / yok / gardiyansız adı / bilinmeyen harita); geçersiz istek → 422;
kontrol edilecek eğitim yokken 404; **canlı eğitimin `train` ile aynı Q-tablosunu, özetleri ve kontrol noktalarını üretmesi**;
bitince değerlendirme ve listede görünme; Sample modunun her K. bölümü kaydetmesi; Full speed'in hiç kaydetmemesi; Watch modunda
duraklat → devam → ilerlet → durdur akışı, geç gelen eski `advance` isteğinin bölüm atlatmaması, durdurulmuş eğitimin `stopped_at`
ile kaydedilip yalnızca kaydedilen bölümlerin açılması; Watch'tan çıkınca eğitimin serbest kalması; ikinci eğitimin reddi;
onaysız üzerine yazmanın reddi ve onaylıyken eski dosyaların tamamen silinmesi; WebSocket mesajlarının şemaya uyması ve hiçbir
grafik noktasının iki kez gönderilmemesi.

### Tarayıcı kontrol listesi (elle, yerleşik tarayıcıda, 1366×768)

| Kontrol | Sonuç |
|---|---|
| Başlatma formu (ekran 1) | ✅ Harita, gardiyan, bölüm, seed, hız; "Saves to models/…/" ve klasör varsa uyarı |
| level_01, 3.000 bölüm, Sample 100 (ekran 2) | ✅ İki grafik, ε çubuğu, ~790 ep/s, canlı ısı haritası, örnek bölüm 200 EXPLORE etiketiyle oynadı |
| Sonuç (ekran 3) | ✅ "3,000 episodes · 4 s", değerlendirme tablosu, tıklanabilir grafik, *Open in Episode viewer* yeni eğitimi açtı (ilk kaçış: bölüm 327) |
| Onay penceresi (ekran 8c) | ✅ Varsayılan odak *Cancel*; Cancel eski eğitimi korudu; *Overwrite and start* başlattı; seçicide "(incomplete)" |
| Watch modu | ✅ Eğitim her bölümden sonra bekliyor ("Waiting for this episode to finish playing"); *Continue training* ilerletti |
| Pause / Resume / Stop | ✅ "Stopped at episode 7 · saved as incomplete", değerlendirme yok + komut; seçicide "(stopped at 7)" |
| **DoD: level_02, 50.000 bölüm, Sample 1000** | ✅ Tarayıcıdan başlatıldı; grafikler ve ısı haritası canlı güncellendi; 2 dk 26 sn; değerlendirme Q-learning 99.0% · Shortest path 21.0% · Random 0.0%; Episode viewer'da bölüm 8.262 açıldı |
| Sayfa boyutu | ✅ 1366×768'de yatay / dikey taşma yok |
| İlk bölümden sonraki ısı haritası neredeyse tamamen taralı | ✅ Doğru: level_01 seed 1'in ilk bölümü 4 adımda tespitle bitiyor, ajan yalnızca 3 hücreyi tanıyor (Python'da yeniden hesaplanarak doğrulandı) |

**Tekrarlanabilirlik (gerçek eğitimde):** level_02 seed 0'ın tarayıcıdan eğitilen `history.csv` ve `q_final.npz` dosyaları,
önceki (terminalden) eğitimin yedeğiyle **bit bit aynı** çıktı.

## Ölçüm: Eğitim Hızı, Terminal ve Sunucu (GIL etkisi, karar 8.2)

Aynı oturumda, aynı seed ile arka arkaya ölçüldü (04.12.2026). Süreler yalnızca eğitimdir (değerlendirme hariç).

| Eğitim | Terminal (`train`) | Sunucu (tarayıcıdan) | Fark |
|---|---|---|---|
| level_01, seed 5, 20.000 bölüm | 28.0 sn | 30.2 sn (Full speed) | +8% |
| level_02, seed 0, 50.000 bölüm | 127.2 sn | 146.0 sn (Sample, her 1000'de bir) | +15% |

**Yorum:** Python'da GIL (Global Interpreter Lock) yüzünden aynı anda yalnızca bir iş parçacığı Python kodu çalıştırır. Sunucu
WebSocket mesajı hazırlarken ya da bir isteği cevaplarken eğitim o süre boyunca bekler. Buna ek olarak sunucu içinde saniyede bir
ısı haritası hesaplanır ve Sample modunda bölümler kaydedilir. Bu iki ek iş eğitim iş parçacığının kendisinde yapılır.
**Bu kalemlerin her birinin payı ayrı ayrı ölçülmedi.** level_02 için Full speed ölçümü de yapılmadı; level_02'deki farkın bir
kısmı Sample modunun ek işinden geliyor olabilir. Pratik sonuç: canlı izlemenin bedeli %10–15 civarında; eğitim tarayıcıda
izlenirken de makul hızda kalıyor.

## Tasarımdan Küçük Sapmalar ve Eklemeler

- **`run.json`'da `stopped_at`:** Karar 2.3'teki "yarım kaldığı işaretlenir" böyle uygulandı. Durdurulmuş eğitimin dosyaları
  tam (Q-tablosu, özetler), bu yüzden seçicide açılabilir; yalnızca kaydedilen bölümler izlenebilir.
- **Watch modunda *Continue training* düğmesi:** Bölümü sonuna kadar izlemeden eğitimi ilerletmek için. Bölüm oynatma
  kendiliğinden bitince de eğitim devam eder.
- **Sonuç ekranındaki grafik tıklanabilir:** Episode viewer'daki grafiğin aynısı; tıklanan bölüm doğrudan viewer'da açılır.
- **Durdurulmuş eğitim değerlendirilmez:** Değerlendirme (3 ajan × 1.000 bölüm) level_02'de birkaç on saniye sürebilir
  (ayrıca ölçülmedi); Stop'un hemen sonuç vermesi için atlandı. Panel, değerlendirmeyi oluşturacak komutu gösteriyor.
- **Değerlendirmede kullanılan ajan:** Canlı eğitim, `train` komutu gibi eğitimin sonundaki ajan nesnesini değerlendirir. Bu
  yüzden sonuçlar `train` ile aynıdır; `evaluate --run` ile yeniden üretilen dosyadan eşitlik bozma tohumu kadar farklı olabilir
  (level_01'de 94.4% / 94.5%, bkz. `sprint-4a-2.md`).

## Karşılaşılan Sorunlar

- **WebSocket testinde harita mesajı kaçıyordu:** Isı haritası her turda ilerleme mesajından *sonra* gönderiliyordu. Küçük test
  eğitimi ilk turda bittiği için test "finished" mesajını görüp çıktı ve harita hiç okunmadı. Gerçek kullanımda da yeni bağlanan
  tarayıcı haritayı bir tur geç alıyordu. Harita artık ilk durum mesajıyla birlikte ve her turda ilerlemeden önce gönderiliyor.
- **Seçili düğmeler vurgulanmıyordu:** `el()` yardımcısı `true` değerini boş öznitelik olarak yazıyor (`aria-pressed=""`), CSS ise
  `aria-pressed="true"` arıyor. Değer metin olarak verildi.
- **Sabit alarm eşiği:** Örnek bölümün gardiyan panelinde alarm eşiğini önce `2` diye sabit yazmıştım. Sunucunun gönderdiği
  değere (`alarm_threshold`) bağlandı.
- **Ölçüm sırasında yaptığım bir hata:** Terminal ölçümünü kısaltmak için `level_01_seed0`'ı `--eval-episodes 10` ile yeniden
  eğittim. Bu, o klasördeki 1.000 bölümlük `evaluation.json`'ı 10 bölümlük bir değerlendirmeyle değiştirdi. Q-tablosu ve özetler
  aynı seed'den birebir aynı çıktığı için sorun yalnızca bu dosyadaydı. Dosya `evaluate --run level_01_seed0` ile yeniden
  üretildi (94.5% · 19.9% · 0.1%, 4a-2'dekiyle aynı). Sonraki ölçümler ayrı bir deneme seed'iyle (5) yapıldı. Deneme klasörleri
  (`level_01_seed1`, `level_01_seed5`) silindi.
