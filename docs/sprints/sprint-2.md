# Sprint 2 — Reaktif Gardiyan

> **Tarih:** 21.10.2026
> **Durum:** ✅ Tamamlandı
> **Rapordaki yeri:** Yöntem → Ortam ve MDP Formülasyonu (rakip modeli); Uygulama
> **Kavram notu:** [03 — Reaktif Gardiyan, Algı Modeli ve Gözlemlenebilirlik](../concepts/03-reactive-guard-and-observability.md)

## Hedef

Ortama; gören, duyan, şüphelenen ve devriye gezen, olasılıksal davranışlı bir güvenlik görevlisi
eklemek ve hırsızın yakalanabileceği / tespit edilebileceği bölüm sonlarını tanımlamak.

## Yapılanlar

| Dosya | Sorumluluk |
|---|---|
| `src/shadow_heist/env/actions.py` | `Direction` (K/D/G/B), `Direction.toward`, `Position.manhattan` eklendi |
| `src/shadow_heist/env/pathfinding.py` | Hedef başına önbellekli BFS ile en kısa yolda bir sonraki adım |
| `src/shadow_heist/env/vision.py` | Bresenham doğrusu, görüş hattı, görüş konisi, görülme olasılığı, görünür hücreler |
| `src/shadow_heist/env/guard.py` | Gardiyan FSM'i (PATROL / INVESTIGATE), şüphe metresi, duyma, rastgele başlangıç |
| `src/shadow_heist/env/stealth_env.py` | Gardiyanın adım döngüsüne entegrasyonu; `DETECTED` ve `CAUGHT` sonuçları; gözleme `GuardView` eklendi |
| `src/shadow_heist/env/rewards.py` | `spotted` (−20) ve `caught` (−200) olayları |
| `src/shadow_heist/config.py` | `GuardConfig` (15 parametre) ve `EnvConfig.guard_enabled` |
| `src/shadow_heist/cli/random_demo.py` | Alarm/yakalanma oranları, `--no-guard`, adım adım izlemede gardiyan durumu |

### Bir adımın sırası

```
1. Hırsız hareket eder (kayma olasılığıyla)
2. Hazine / kaçış / gardiyanın hücresine girme kontrolü
3. Gardiyan algılar: görme → (görmediyse) duyma → şüphe metresi
4. Alarm yoksa gardiyan hareket eder; hırsızın hücresine girerse yakalar
5. Ödül hesaplanır, terminated / truncated belirlenir
```

### ASCII görünüm

```
########      @     hırsız
#E..#.:#      ^>v<  gardiyan ve baktığı yön
#.~.#::#      :     gardiyanın şu an görebildiği hücreler
#.#.>@:#      ~     gölge
#...##:#
#~.....#
#......#
########
```

## Teknik Kararlar ve Gerekçeleri

**1. Gardiyan bir sınıf, ortam onun orkestratörü:** `Guard` yalnızca kendi algısını ve hareketini
bilir. Ödülü, bölüm sonunu ve sıralamayı ortam belirler (SoC). Gardiyan ortamın tek rastgele
üretecini kullanır; böylece tek seed ile tüm bölüm (kayma + gardiyan) tekrar üretilebilir.

**2. Görülebilirlik ve görülme ayrı:** `Perception.visible` (görüş alanındaydı) ile `spotted`
(fark edildi) ayrı tutuldu. Analizde "kaç kez görüş alanına girip şansla kurtuldu?" sorusu
cevaplanabilir; arayüzde de iki durum farklı gösterilebilir.

**3. Önbellekli BFS:** Eğitim milyonlarca adım sürecek. Her hedef için mesafe haritası bir kez
hesaplanıp saklanıyor (hafızalama).

**4. `guard_enabled` bayrağı:** Haritalar değiştirilmeden gardiyan kapatılabilir. Sprint 1 testleri
ve "gardiyanın etkisi" karşılaştırması (bkz. kavram notu §6) bu sayede yapılabildi. Sprint 5'te
ablasyon deneyleri için de kullanılacak.

**5. Tam gözlemlenebilirlik:** Gözlem gardiyanın konumunu, yönünü, modunu ve şüphesini içerir
(`GuardView`). Gerekçe ve sınırlılık kavram notunun 4. bölümünde.

**6. Testlerde olasılıkları 0/1 yapmak:** Gardiyanın her kuralı (görme, duyma, şüphe, araştırma,
yakalanma) olasılıkları 0 veya 1 olan yapılandırmalarla tek başına ve öngörülebilir biçimde
sınandı. Olasılıksal davranışın kendisi ise istatistiksel ve seed tabanlı testlerle doğrulandı.

## Doğrulama

| Kontrol | Sonuç |
|---|---|
| `pytest` | ✅ 85/85 test geçti (Sprint 1: 47 → +38 yeni) |
| `ruff check .` / `ruff format --check .` | ✅ Temiz |
| Rastgele ajan, level_01, gardiyanlı | Kaçış %0.0, alarm %56.7, yakalanma %43.2 |
| Rastgele ajan, level_02, gardiyanlı | Kaçış %0.0, alarm %34.6, yakalanma %35.3, zaman aşımı %30.1 |

Yeni test dosyaları: `test_vision.py` (15), `test_guard.py` (15), `test_guard_env.py` (8).

## Karşılaşılan Sorunlar

- **Gardiyan kuzeye dönemiyordu (gerçek hata, test yakaladı):** Yön hesabı
  `Direction.toward(...) or self.facing` şeklinde yazılmıştı. Amaç "yön yoksa (None) eski yönü
  koru" idi. Ancak `Direction.NORTH` değeri 0 olan bir `IntEnum`; Python'da 0 "yanlış" (falsy)
  sayıldığı için `NORTH or EAST` ifadesi `EAST` döndürüyordu. Sonuç olarak gardiyan kuzeyden gelen
  sesleri duysa bile o yöne hiç dönmüyordu. `test_noise_nearby_makes_guard_turn_and_investigate`
  testi bunu yakaladı. Çözüm: açık bir `is not None` kontrolü (`_turn_toward`).
  **Ders:** Sayısal Enum'larda `or` ile varsayılan değer vermek tehlikelidir.
- **Ruff biçimlendirici Markdown dosyalarını da değiştirdi:** Ruff'ın yeni sürümleri `.md`
  içindeki Python kod bloklarını da biçimlendiriyor ve dokümanlardaki elle yapılmış hizalamayı
  bozdu. `pyproject.toml`'a `[tool.ruff.format] exclude = ["*.md"]` eklendi.
- **Sprint 1 testi gardiyanla bozuldu:** level_01'deki "elle yazılmış kaçış rotası" testi artık
  gardiyana yakalanıyordu. Test, `guard_enabled=False` ile hareket mekaniğini izole edecek şekilde
  güncellendi. Rastgele ajan testi de artık alarm/yakalanma sonuçlarının oluştuğunu doğruluyor.

## Sprint 3'e Devreden Risk

Rastgele ajan gardiyanlı haritalarda hazineye neredeyse hiç ulaşamıyor (level_01'de %2.3).
Q-Learning'in ilk olumlu ödülü görmesi uzun sürebilir. Sprint 3'te öğrenme eğrisi izlenecek;
gerekirse gardiyan parametreleri yumuşatılacak ya da müfredatlı öğrenme (önce gardiyansız
veya daha kör bir gardiyanla eğitim) uygulanacak.
