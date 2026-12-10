# Sprint 5 — Deneyler ve Analiz

> **Başlangıç:** 10.12.2026
> **Durum:** ✅ Deneyler tamamlandı (10.12.2026)
> **Kapsam:** Deneyler, grafikler ve README sonuçları. Rapor ve sunum bu sprintin dışında (Enes'in kararı, 08.12.2026).
> **Rapordaki yeri:** Deney Düzeni, Sonuçlar, Tartışma, Sınırlılıklar

## Kararlar (10.12.2026, Enes onayladı)

| # | Karar |
|---|---|
| 5.1 | **SARSA yalnızca terminalde ve deneylerde.** Web arayüzüne eklenmez (Episode viewer'ın yeniden simülasyonu ve canlı eğitim değişmesin). |
| 5.2 | **Her deney 5 seed ile;** sonuçlar ortalama ± standart sapma. |
| 5.3 | **%80'e ulaşma ölçütü:** eğitim sırasında son 500 bölümün kaçış oranının ilk kez %80'e ulaştığı bölüm. |
| 5.4 | **Her eğitimden sonra 1.000 bölümlük, keşfi kapalı değerlendirme.** |
| 5.5 | **Hiperparametre taraması yalnızca level_01'de.** |
| 5.6 | **Ölçeklenme haritaları (8/12/16)** aynı kurallarla tasarlanır; 5c'nin başında ASCII halleri Enes'e gösterilir. *Değişti (10.12.2026, Enes onayladı): pilot bulgusu üzerine iki koşul (gardiyansız, gardiyanlı) ve boyut başına seçilmeden kullanılan 5 rastgele harita.* |
| 5.7 | **16×16'nın bölüm sayısı pilot eğitimden sonra** belirlenir; %80'e ulaşılamazsa "ulaşılamadı" yazılır. *Değişti (10.12.2026, Enes onayladı): tüm boyutlara aynı bölüm sayısı (gardiyansız 5.000, gardiyanlı 50.000).* |
| 5.8 | **Özet tablolar (CSV) ve grafikler (PNG) `results/` altında depoya girer;** ham kayıtlar (`results/raw/`) girmez. |
| 5.9 | **Demo GIF'i** sunum işine bırakıldı. |

Sıra: 5a (SARSA, deney altyapısı, grafikler) → 5b (hiperparametre, durum kodlaması) → 5c (ölçeklenme).

## 5a — SARSA, deney altyapısı ve grafikler ✅ (10.12.2026)

| Dosya | Sorumluluk |
|---|---|
| `agents/sarsa_agent.py`, `training/sarsa.py` (yeni) | SARSA güncellemesi ve bölümü. Sonraki eylem güncellemeden **önce** seçildiği için Q-learning döngüsünden ayrı; o döngü hiç değişmedi |
| `agents/q_learning_agent.py`, `env/state_encoder.py` | Durum kodlaması ajana parametre olarak verilebiliyor; kovasız kodlama `encode_exact` |
| `experiments/definitions.py` (yeni) | Deney tanımları (hangi ayarlar, hangi seed'ler) |
| `experiments/runner.py` (yeni) | Paralel çalıştırma, ham kayıt. Biten eğitim yeniden koşulmaz (kod değiştiyse `--force`) |
| `experiments/summary.py` (yeni) | `runs.csv`, `summary.csv`, `curves.csv` |
| `viz/plots.py` (yeni) | Öğrenme eğrileri, değerlendirme, politika haritası (PNG) |
| `cli/experiments.py` (yeni) | `python -m shadow_heist.cli.experiments run all` / `plot all`; `--quick` altyapı denemesi |

**Denetim:** Deney altyapısının seed 0 eğitimleri, `train` komutunun mevcut `models/` çıktılarıyla birebir aynı
(iki haritada da Q-tablosu, ziyaret sayıları ve tüm bölüm sonuçları).

### Sonuç: Q-learning ve SARSA arasında belirgin bir fark yok

| Harita | Algoritma | Başarı (keşif kapalı) | Eğitim sonu kaçış (son 2.000) | Ort. adım | %80'e ulaşma |
|---|---|---|---|---|---|
| level_01 | Q-learning | %94,8 ± 0,9 | %88,3 ± 0,8 | 28,7 ± 1,1 | 11.335 ± 1.011 |
| level_01 | SARSA | %92,1 ± 3,1 | %87,4 ± 1,4 | 29,4 ± 1,5 | 11.642 ± 585 |
| level_02 | Q-learning | %96,7 ± 1,6 | %94,0 ± 1,0 | 48,6 ± 5,9 | 21.819 ± 564 |
| level_02 | SARSA | %96,4 ± 1,6 | %93,8 ± 0,4 | 45,1 ± 2,6 | 19.827 ± 1.270 |

(5 seed, ortalama ± örneklem standart sapması; adım sayısı başarısız bölümleri de içerir.)

- **Beklenti doğrulanmadı.** SARSA'nın eğitim sırasında daha iyi ve daha temkinli (daha uzun yollu) olması bekleniyordu;
  ikisi de görülmedi. Sapmalar örtüşüyor.
- Tek ayrışan ölçüm: level_02'de SARSA %80'e ~2.000 bölüm önce ulaştı (seed aralıkları: SARSA 18.597–21.489,
  Q-learning 21.042–22.528). 5 seed ile bu kesin bir sonuç sayılmaz; level_01'de görülmedi.
- **Olası neden (ayrıca sınanmadı):** ε eğitim sonunda 0,05'e iniyor; belirli bir yanlış hamlenin keşifle seçilme olasılığı
  yalnızca %1. İki algoritmanın hedefleri bu yüzden birbirine çok yakın.
- **Dikkat:** Önceki sprintlerde level_02 için yazılan %99,0, seed 0'ın sonucudur ve beş seed'in en iyisidir.
  Raporda ortalama (%96,7 ± 1,6) kullanılmalıdır.

## 5b — Hiperparametre ve durum kodlaması ✅ (10.12.2026)

### Hiperparametreler (level_01)

| Ayar | Değer | Başarı (keşif kapalı) | Eğitim sonu kaçış | %80'e ulaşma |
|---|---|---|---|---|
| α | 0,05 | %94,1 ± 1,3 | %89,3 ± 0,9 | 11.350 ± 270 |
| **α** | **0,1** (varsayılan) | %94,8 ± 0,9 | %88,3 ± 0,8 | 11.335 ± 1.011 |
| α | 0,3 | %94,2 ± 1,1 | %85,4 ± 1,8 | 13.590 ± 470 |
| γ | 0,9 | %94,3 ± 2,4 | %89,7 ± 0,7 | 11.530 ± 440 |
| γ | 0,95 | %94,8 ± 2,2 | %88,2 ± 1,2 | 11.660 ± 880 |
| **γ** | **0,98** (varsayılan) | %94,8 ± 0,9 | %88,3 ± 0,8 | 11.335 ± 1.011 |
| γ | 0,99 | %93,5 ± 3,3 | %88,0 ± 1,1 | 12.160 ± 590 |
| ε azalması | %50 | %94,7 ± 0,7 | %88,4 ± 1,4 | 8.009 ± 640 |
| **ε azalması** | **%80** (varsayılan) | %94,8 ± 0,9 | %88,3 ± 0,8 | 11.335 ± 1.011 |
| ε azalması | %100 | %95,5 ± 1,0 | %87,0 ± 1,4 | 14.520 ± 440 |

- **Son başarı bu ayarlara duyarlı değil:** tüm ortalamalar %93,5–95,5 arasında, sapmalar örtüşüyor.
- **α = 0,3 eğitimi yavaşlatıyor ve oynaklaştırıyor:** tek bir şanslı/şanssız deneyim tahmini fazla oynatıyor.
- **γ = 0,99 riskli:** bir seed'de ajan zaman aşımına düşen bölümler oynadı (ortalama adım 48 ± 39).
- **%80'e ulaşma ölçütü (5.3) büyük ölçüde ε takvimini ölçüyor:** ε'nin azalma süresi uzadıkça orantılı uzuyor
  (8.009 → 11.335 → 14.520) ama son başarı değişmiyor. Üçünde de %80'e ε ≈ 0,1 olduğunda ulaşılıyor. Ölçüt yalnızca
  **aynı ε takvimini** kullanan eğitimleri karşılaştırmakta anlamlıdır (algoritma ve kodlama karşılaştırmaları öyle).

### Durum kodlaması: kovalı mı, tam konum mu?

| Harita | Kodlama | Başarı (keşif kapalı) | Eğitim sonu kaçış | %80'e ulaşma | Öğrenilen durum / olası durum |
|---|---|---|---|---|---|
| level_01 | Kovalı | %94,8 ± 0,9 | %88,3 ± 0,8 | 11.335 ± 1.011 | 2.072 / 5.816 (%36) |
| level_01 | Tam konum | **%96,3 ± 0,9** | **%91,0 ± 0,7** | 10.670 ± 610 | 3.273 / 14.400 (%23) |
| level_02 | Kovalı | **%96,7 ± 1,6** | **%94,0 ± 1,0** | **21.819 ± 564** | 7.798 / 20.630 (%38) |
| level_02 | Tam konum | %95,5 ± 0,5 | %89,9 ± 2,0 | 28.210 ± 2.600 | 23.370 / 105.000 (%22) |

- **Küçük haritada tam bilgi, büyük haritada kovalama daha iyi** (eğitim sonu kaçış oranında net; level_02'nin keşif
  kapalı başarısında sapmalar örtüşüyor). Tam konum daha bilgili, ama durum sayısı level_01'de
  2,5 kat, level_02'de 5 kat artıyor ve aynı bölüm sayısı bu kadar durumu öğrenmeye yetmiyor. Tasarımdaki
  (`PROJECT_PLAN.md` §2.4) "bilgi ile genelleme" ödünleşiminin deneysel kanıtı.
- Planda "~10 kat" denen artış ölçümde ~5 kat çıktı.

## 5c — Ölçeklenme ✅ (10.12.2026)

### Pilot: ilk tasarım neden değişti?

**Pilot (gardiyan açık, boyut başına tek harita, tek seed; duvar ve gölge oranı %17–18, kısa yol ajanının kaçışı %19–22):**

| Harita | Bölüm | Başarı (keşif kapalı) | Eğitim sonu kaçış | İlk kaçış | %80'e ulaşma |
|---|---|---|---|---|---|
| 8×8 | 20.000 | %5,7 | %6,7 | 11.518 | ulaşılamadı |
| 8×8 | 50.000 | %42,0 | %28,9 | 18.345 | ulaşılamadı |
| 8×8 | 100.000 | %39,9 | %30,9 | 26.472 | ulaşılamadı |
| 12×12 | 50.000 | %87,4 | %74,1 | 14.370 | 39.105 |
| 12×12 | 100.000 | %90,4 | %84,0 | 24.197 | 69.678 |
| 16×16 | 50.000 | %92,3 | %89,9 | 17.901 | 29.356 |

(16×16'nın 100.000 ve 200.000 bölümlük pilotları yarıda durduruldu.)

- **Küçük harita daha zor çıktı.** Gardiyanın görüşü (4 hücre) ve duyması (2 hücre) sabit; harita küçüldükçe gardiyan alanın
  daha büyük bölümünü denetliyor ve saklanacak yer kalmıyor. Onaylanan tasarım (5.6) bu yüzden boyutun değil, gardiyan
  yoğunluğunun etkisini ölçerdi.
- **%80 ölçütü bütçeye bağlı:** 12×12'de bütçe iki katına çıkınca %80'e ulaşma da ~iki katına çıktı (39.105 → 69.678);
  5b'deki ε takvimi bulgusuyla aynı neden. Boyutlara farklı bütçe vermek (5.7) sonucu kendiliğinden üretirdi.
- **Haritanın kendisi boyut kadar etkili:** rastgele üretilmiş 101 adet 12×12 haritada kısa yol ajanının kaçışı %0–51 arasında.

**Gardiyansız pilot (5.000 bölüm, boyut başına 3 rastgele harita):**

| Boyut | İlk kaçış (bölüm) | %80'e kadar atılan adım |
|---|---|---|
| 8×8 | 0 – 8 | 70.000 – 76.000 |
| 12×12 | 33 – 83 | 126.000 – 134.000 |
| 16×16 | 158 – 290 | 194.000 – 206.000 |

Gardiyan çıkarılınca boyutun etkisi temiz ve haritadan haritaya tutarlı.

### Deney

- **Haritalar** (`maps/scale/`, üreteç `experiments/scale_maps.py`): her boyutta 5 rastgele harita; giriş sol üst, hazine sağ alt
  köşede, gardiyan ortada ve çeyrek noktalar arasında devriyede, duvar ve gölge oranı %18. Zorluğuna bakılarak seçilmediler.
- **Her harita bir eğitim** (harita numarası = seed). Gardiyansız 5.000, gardiyanlı 50.000 bölüm; diğer ayarlar varsayılan.

**Gardiyansız — boyutun saf etkisi** (5 haritanın ortalaması ± sapması):

| Boyut | Durum sayısı | İlk kaçış (bölüm) | İlk kaçışa kadar adım | %80'e ulaşma (son 100) | Sonuç |
|---|---|---|---|---|---|
| 8×8 | 58 | 5 ± 4 | 1.589 ± 1.181 | 168 ± 20 | %100 |
| 12×12 | 162 | 55 ± 26 | 16.750 ± 7.868 | 324 ± 16 | %100 |
| 16×16 | 318 | 272 ± 26 | 82.000 ± 7.762 | 550 ± 35 | %100 |

**Gardiyanlı — gerçek oyun:**

| Boyut | Olası durum | Öğrenilen durum | Başarı (keşif kapalı) | Eğitim sonu kaçış | %80'e ulaşma (son 500) |
|---|---|---|---|---|---|
| 8×8 | 5.507 | 3.556 (%65) | %56,4 ± 23,8 | %40,9 ± 22,7 | 5 haritanın hiçbirinde ulaşılamadı |
| 12×12 | 20.880 | 10.540 (%50) | %86,8 ± 5,3 | %76,7 ± 3,8 | 43.450 ± 6.677 (5 haritanın 4'ünde) |
| 16×16 | 46.000 | 18.980 (%41) | %93,6 ± 2,3 | %90,7 ± 2,8 | 30.210 ± 2.911 |

### Yorum: iki zıt etki

1. **Boyutluluğun laneti (gardiyansız):** durum sayısı 8×8'den 16×16'ya 5,5 kat artarken, hedefi rastgele keşifle **ilk kez**
   bulmak için gereken adım ~52 kat artıyor. Seyrek ödülün bedeli boyuttan çok daha hızlı büyüyor. Bir kez bulunduktan sonra
   öğrenmek daha ucuz: %80'e ulaşma yalnızca ~3,3 kat uzuyor.
2. **Saklanma alanı (gardiyanlı):** tek gardiyanın görüşü (4 hücre) sabit olduğu için harita büyüdükçe saklanacak yer artıyor;
   oyun kolaylaşıyor ve bu etki ilkini bastırıyor. 8×8'de haritadan haritaya fark da çok büyük (%25–80).

Yine de Q-tablosu hızla şişiyor: gardiyanlı oyunda olası durum 5.500'den 46.000'e çıkıyor ve aynı eğitimle bunun giderek
daha küçük bir bölümü (%65 → %41) öğrenilebiliyor. Daha büyük haritalar ya da ikinci bir gardiyan için tablo yerine fonksiyon
yaklaşımı (ör. DQN) gerekmesinin gerekçesi budur; DQN bu projede denenmedi.

**Sınırlılıklar:** tek gardiyan ve sabit görüş menzili; boyut başına 5 harita, harita başına tek seed. Gardiyanlı
%80 ölçütü eğitim bütçesine bağlıdır (5b) ve yalnızca bu bütçede karşılaştırılabilir.

## Yeniden üretme

```
python -m shadow_heist.cli.experiments run all     # eksik eğitimleri koşar, özetler, çizer
python -m shadow_heist.cli.experiments plot all    # yalnızca grafikler
```

Toplam 95 eğitim. Bu bilgisayarda (10 paralel süreç, pilde) sıfırdan kabaca 50 dakika; biten eğitimler `results/raw/` altında
saklanır ve yeniden koşulmaz (denendi: `run all` 0 eğitim koştu, 13 saniye).
