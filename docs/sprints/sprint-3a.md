# Sprint 3a — Q-Learning Ajanı ve Eğitim

> **Tarih:** 15.11.2026
> **Durum:** ✅ Tamamlandı
> **Rapordaki yeri:** Yöntem → Öğrenme Algoritmaları; Sonuçlar (ilk eğitim sonuçları)
> **Kavram notu:** [04 — Q-Learning](../concepts/04-q-learning.md)

## Hedef

Hırsızın gardiyana karşı öğrenebildiğini göstermek: tablo tabanlı Q-Learning ajanı, eğitim döngüsü,
değerlendirme ve karşılaştırma ajanları.
**Tamamlanma ölçütü:** keşif kapalıyken level_01'de başarı ≥ %80, level_02'de ≥ %60.

## Alınan kararlar (Enes'in onayıyla, 15.11.2026)

| # | Karar |
|---|---|
| 1 | Plandaki Sprint 3 ikiye bölündü: **3a** öğrenen ajan, **3b** öğrenmeyi izleme altyapısı (kontrol noktaları, bölüm kaydı, yeniden simülasyon, ısı haritası verisi). |
| 2 | Q-tablosu **sözlük** olarak tutulur; yalnızca ziyaret edilen durumlar için satır açılır. |
| 3 | Model dosyası **`.npz`**: `pickle` gibi dosya açılırken kod çalıştırma riski yok. |
| 4 | Başlangıç hiperparametreleri: α = 0.1, γ = 0.98, ε 1.0 → 0.05 (eğitimin ilk %80'inde üstel). |
| 5 | Öğrenme başarısız olursa ilk çare **müfredatlı öğrenme** (gardiyanı kolaylaştırmak değil). |
| 6 | Q-değerleri **sıfırla** başlar; iyimser başlangıç Sprint 5'te deney olarak denenecek. |

## Yapılanlar

| Dosya | Sorumluluk |
|---|---|
| `src/shadow_heist/env/state_encoder.py` | Gözlem → 7 elemanlı ayrık durum; gardiyan konumu 5 kovaya indirgenir |
| `src/shadow_heist/agents/q_learning_agent.py` | ε-greedy seçim, rastgele eşitlik bozma, TD güncellemesi, keşif bayrağı, `.npz` kaydet/yükle |
| `src/shadow_heist/agents/shortest_path_agent.py` | Gardiyanı yok sayan BFS karşılaştırma ajanı |
| `src/shadow_heist/agents/base_agent.py` | `evaluation()` bağlamı: değerlendirmede keşfi geçici olarak kapatır |
| `src/shadow_heist/training/trainer.py` | Eğitim döngüsü, üstel ε azalması, bölüm özetleri |
| `src/shadow_heist/training/evaluator.py` | Keşif kapalı, tohumları sabit 1000 bölümlük değerlendirme raporu |
| `src/shadow_heist/cli/train.py`, `cli/evaluate.py` | Eğitim ve değerlendirme komutları |
| `src/shadow_heist/config.py` | `TrainConfig` |

## Sonuçlar

### level_01 (8 × 8), 20.000 bölüm, seed 0 — eğitim süresi ≈ 27 sn

Eğitim sırasındaki son 2000 bölümün hareketli ortalaması:

| Bölüm | ε | Kaçış | Tespit | Ort. getiri | Q-tablosundaki durum |
|---|---|---|---|---|---|
| 2.000 | 0.688 | %0.4 | %99.7 | −263.8 | 780 |
| 6.000 | 0.325 | %32.2 | %67.8 | −98.2 | 1.496 |
| 10.000 | 0.154 | %68.5 | %31.6 | 66.5 | 1.766 |
| 14.000 | 0.073 | %82.7 | %17.3 | 134.6 | 1.883 |
| 20.000 | 0.050 | %88.7 | %11.2 | 165.1 | 1.971 |

Değerlendirme (1000 bölüm, keşif kapalı):

| Ajan | Başarı | Tespit | Hazineyi alma | Ort. getiri | Ort. adım |
|---|---|---|---|---|---|
| **Q-Learning** | **%94.4** | %5.6 | %97.1 | 193.1 | 27.5 |
| En kısa yol | %19.9 | %80.1 | %47.2 | −133.0 | 8.8 |
| Rastgele | %0.1 | %99.9 | %1.7 | −287.2 | 32.0 |

**Yorum:**
- Hedef (≥ %80) aşıldı.
- En kısa yol ajanı yalnızca %19.9 başarılı. Yani başarının asıl kaynağı yol bulmak değil, **gizlilik**.
- Q-Learning ajanı ortalama 27.5 adım atıyor, en kısa yol ise 8.8 adım. Fark, ajanın beklemeyi,
  dolanmayı ve gardiyanın geçmesini kollamayı öğrendiğini gösteriyor.
- Q-tablosu yalnızca 1.971 duruma uğradı (teorik üst sınır çok daha büyük). Sözlük kararı doğrulandı.
- Seyrek ödül riski level_01'de gerçekleşmedi: −20'lik görülme cezası ve +50'lik hazine ödülü, ilk
  birkaç bin bölümde bile ajana yön verdi.

### level_02 (12 × 12), 50.000 bölüm, seed 0 — eğitim süresi ≈ 2 dk

Eğitim sırasındaki son 5000 bölümün hareketli ortalaması:

| Bölüm | ε | Kaçış | Tespit | Ort. getiri | Q-tablosundaki durum |
|---|---|---|---|---|---|
| 5.000 | 0.688 | %0.0 | %96.3 | −356.3 | 2.852 |
| 10.000 | 0.473 | %0.2 | %99.8 | −287.1 | 5.046 |
| 15.000 | 0.325 | %15.3 | %84.7 | −207.5 | 6.593 |
| 20.000 | 0.224 | %66.9 | %33.1 | 30.6 | 7.023 |
| 30.000 | 0.106 | %86.3 | %13.7 | 129.0 | 7.519 |
| 50.000 | 0.050 | %94.3 | %5.7 | 171.0 | 7.834 |

Değerlendirme (1000 bölüm, keşif kapalı):

| Ajan | Başarı | Tespit | Zaman aşımı | Hazineyi alma | Ort. getiri | Ort. adım |
|---|---|---|---|---|---|---|
| **Q-Learning** | **%99.0** | %1.0 | %0.0 | %99.8 | 195.8 | 46.0 |
| En kısa yol | %21.0 | %79.0 | %0.0 | %42.1 | −131.8 | 17.2 |
| Rastgele | %0.0 | %69.1 | %30.9 | %0.1 | −475.0 | 190.8 |

**Yorum:**
- Hedef (≥ %60) büyük farkla aşıldı.
- **Seyrek ödülün izi öğrenme eğrisinde açıkça görülüyor:** İlk 10.000 bölümde kaçış oranı neredeyse
  sıfır. Ajan bu sürede önce gardiyandan kaçınmayı ve hazineye yaklaşmayı öğreniyor; ardından
  10.000 ile 20.000 arasında ani bir sıçrama oluyor (%0.2 → %66.9). Değer bilgisi hazineden girişe
  doğru yeterince geriye yayıldığında ajan tam rotayı birden "keşfediyor". Bu, Sprint 5'teki ölçeklenme
  deneyi ve raporun tartışma bölümü için önemli bir gözlem.
- Greedy başarı (%99.0), eğitimin son bölümlerindeki başarıdan (%94.3) yüksek. Fark, eğitimde hâlâ
  %5 olan keşiften (ε = 0.05) kaynaklanıyor: rastgele hamleler ajanı ara sıra gardiyanın önüne atıyor.
- Q-learning ajanı en kısa yoldan 2.7 kat uzun bir rota kullanıyor (46.0 / 17.2 adım).
- Müfredatlı öğrenmeye gerek kalmadı.

## Doğrulama

| Kontrol | Sonuç |
|---|---|
| `pytest` | ✅ 110/110 test geçti (Sprint 2: 85 → +25 yeni) |
| `ruff check .` / `ruff format --check .` | ✅ Temiz |
| level_01 greedy başarı | ✅ %94.4 (hedef ≥ %80) |
| level_02 greedy başarı | ✅ %99.0 (hedef ≥ %60) |

Öne çıkan yeni testler (`tests/test_q_learning.py`):
- `test_td_update_matches_hand_computation`: güncelleme kuralının elle hesaplanmış örnekle doğrulanması.
- `test_terminal_update_ignores_next_state` / `test_truncated_update_still_bootstraps`: iki bölüm sonu türü.
- `test_ties_are_broken_randomly`: sıfırla başlayan tabloda ajanın hep `UP` seçmemesi.
- `test_agent_learns_corridor_heist`: küçük bir koridorda ajanın en kısa rotayı (8 adım) öğrenmesi.
- `test_training_is_reproducible`: aynı tohum aynı eğitim geçmişini üretir.

## Sınırlılıklar ve Notlar

- Sonuçlar **tek tohumla** (seed 0) alındı. Tohumdan bağımsızlık Sprint 5'te birden çok tohumla ölçülecek.
- Değerlendirme tohumları (10.000–10.999) eğitimde kullanılan tohumdan farklı; yine de harita ve gardiyan
  kuralları aynı olduğu için bu sonuçlar **aynı seviyede** genellemeyi gösterir, yeni haritalara genellemeyi değil.

## Sprint 3b'ye Devreden İşler

Kontrol noktaları, bölüm özetlerinin kalıcı kaydı, bölüm N'in yeniden simülasyonu ve ısı haritası verisi.
Not: Eğitim geçmişi şimdilik CSV olarak `results/` klasörüne yazılıyor.
