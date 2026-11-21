# Sprint 3b — Öğrenmeyi İzleme Altyapısı

> **Tarih:** 21.11.2026
> **Durum:** ✅ Tamamlandı
> **Rapordaki yeri:** Uygulama → Sistem Mimarisi (tekrarlanabilirlik, bölüm yeniden oynatma)

## Hedef

Web arayüzünün (Phase 5) ihtiyaç duyacağı verileri arayüz olmadan üretebilmek:
eğitimdeki herhangi bir bölümü adım adım yeniden oluşturmak ve öğrenilen değerleri hücre başına bir haritaya dönüştürmek.
**Tamamlanma ölçütü:** Eğitimden sonra istenen herhangi bir bölüm, eğitimdeki özetiyle birebir aynı olacak şekilde yeniden üretilebiliyor; testler yeşil.

## Yapılanlar

| Dosya | Sorumluluk |
|---|---|
| `training/checkpoints.py` | Her N bölümde bir Q-tablosu, ziyaret sayıları ve iki rastgele üretecin durumunu saklar (`.npz`, üreteç durumları JSON) |
| `training/episode_log.py` | Bölüm özetlerini CSV'ye yazar/okur; "ilk başarılı kaçış" gibi sorgular |
| `training/recorder.py` | Bir bölümü adım adım `Frame` listesine kaydeder: konumlar, gardiyanın görüş alanı, eylem, keşif/sömürü bayrağı, Q-değerleri, ödüller |
| `training/replay.py` | En yakın kontrol noktasını yükler, aradaki bölümleri sessizce oynatır, istenen bölümü kaydeder |
| `training/value_map.py` | Q-tablosundan hücre başına değer haritası (iki faz: hazine öncesi / sonrası) |
| `training/run_files.py` | Eğitim klasörü düzeni: `run.json`, `q_final.npz`, `history.csv`, `checkpoints/` |
| `training/trainer.py` | Bölüm döngüsü `run_training_episode` olarak ayrıldı; isteğe bağlı adım geri çağrısı (`on_step`); `make_run` |
| `agents/q_learning_agent.py` | Durum başına ziyaret sayısı (`visits`), kaydetme formatına eklendi |
| `cli/replay.py` | Bölümü terminalde adım adım gösterir ve eğitimdeki özetle karşılaştırır |

## Nasıl Çalışıyor?

```
Eğitim:   ep 0 ─ ep 1 ─ … ─ ep 999 ─ [KN] ─ ep 1000 ─ … ─ ep 1233 ─ ep 1234 ─ …
                                       │
Yeniden:                               └─ yükle → 1000..1233 sessizce oynat → 1234'ü kaydet
```

Bir kontrol noktası, bölüm başlamadan hemen önceki eğitim durumunun tam kopyasıdır. Sözde-rastgele
üreteçler aynı iç durumdan hep aynı sayıları ürettiği için, kontrol noktasından sonraki her şey
(kaymalar, gardiyanın kararları, ajanın keşif hamleleri, Q-güncellemeleri) orijinal eğitimle birebir aynı tekrar eder.

Bunun çalışması için iki şart var ve ikisi de koda yerleşik:
1. **Tüm rastgelelik iki üreteçten gelir** (ortam ve ajan). Python'un `random` modülü hiçbir yerde kullanılmıyor.
2. **Eğitim ve yeniden oynatma aynı fonksiyonları kullanır** (`make_run`, `run_training_episode`).
   Kayıt yapmak için ayrı bir döngü yazılmadı; aynı döngüye bir geri çağrı fonksiyonu takılıyor.

### Değer haritası neden ağırlıklı ortalama?

Bir hücreye düşen pek çok durum var (gardiyanın her konumu ve yönü için ayrı). Hücrenin değeri bu
durumların `V(s) = max Q(s, ·)` değerlerinin ortalaması; ama nadiren yaşanmış bir durum, sık yaşanan
bir durumla aynı ağırlığı almasın diye ortalama **ziyaret sayısıyla** ağırlıklandırılıyor.
Hiç öğrenilmemiş durumlar (yalnızca eylem seçilirken tabloda açılmış satırlar) haritaya katılmıyor.

## Doğrulama

| Kontrol | Sonuç |
|---|---|
| `pytest` | ✅ 132/132 test geçti (Sprint 3a: 110 → +22 yeni) |
| `ruff check .` / `ruff format --check .` | ✅ Temiz |
| Kontrol noktalı eğitim, level_01 | Greedy başarı yine %94.4: yeniden düzenleme eğitimi değiştirmedi |
| Gerçek eğitimden yeniden oynatma | Bölüm 914, 999, 12345, 19999: dördü de eğitimdeki özetle **birebir aynı** |
| Yeniden oynatma süresi | Bölüm başına ≈ 2–2.6 sn (Python'un açılışı dahil) |
| Kontrol noktası boyutu | level_01, 20 kontrol noktası: 756 KB |

Öne çıkan testler (`tests/test_learning_monitor.py`):
- `test_replay_matches_original_episode`: 5 farklı bölüm (kontrol noktasının tam üzerindeki ve aradaki bölümler dahil) birebir yeniden üretilir.
- `test_recording_does_not_change_training`: kayıt yapmak eğitimin sonucunu değiştirmez.
- `test_value_map_is_visit_weighted_average`: elle hesaplanmış ağırlıklı ortalama, (1·10 + 3·4) / 4 = 5.5.
- `test_history_csv_roundtrip`: CSV'ye yazılıp okunan özetler birebir aynı (kayan nokta sayılar `repr` ile yazılıyor).

## Karşılaşılan Sorunlar

- **Boş Q-tablosu kaydedilemiyordu (test yakaladı):** Bölüm 0'daki kontrol noktasında tablo henüz boş.
  `np.array([]).reshape(0, -1)` hata veriyor, çünkü 0 elemanlı bir dizide `-1` ile ikinci boyut
  çıkarılamaz (0 = 0 · k her k için doğru). Aynı hata ajanın `save` metodunda da vardı. Durum uzunluğu
  `STATE_SIZE = 7` sabiti olarak tanımlanıp açıkça verildi.

## Gözlem (rapor için)

level_01'de ilk başarılı kaçış **914. bölümde** gerçekleşti. Yeniden oynatılan bölümde son hamlelerin
hepsinin `KEŞİF` olduğu görülüyor: ε ≈ 0.85 iken ilk başarı neredeyse tamamen şansla geliyor.
Ajanın asıl öğrenmesi bu ilk başarılardan sonra, değer bilgisinin geriye doğru yayılmasıyla başlıyor.
