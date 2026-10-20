# Sprint 1 — Ortam Çekirdeği (gardiyansız)

> **Tarih:** 20.10.2026
> **Durum:** ✅ Tamamlandı
> **Rapordaki yeri:** Yöntem → Ortam ve MDP Formülasyonu; Uygulama → Sistem Mimarisi
> **Kavram notu:** [02 — Ortam Tasarımı](../concepts/02-environment-and-rewards.md)

## Hedef

Hırsızın hareket edebildiği, hazineyi alıp kaçabildiği, stokastik ve tekrarlanabilir bir ortam
kurmak. Gardiyan bu sprintte yok.

## Yapılanlar

| Dosya | Sorumluluk |
|---|---|
| `src/shadow_heist/config.py` | `EnvConfig` (adım sınırı, kayma olasılığı) ve `RewardConfig` (ödül katsayıları) |
| `src/shadow_heist/env/actions.py` | `Action` (5 eylem), `Position`, yön ve dik yön tabloları |
| `src/shadow_heist/env/grid_map.py` | ASCII harita okuma, doğrulama, BFS ile ulaşılabilirlik |
| `src/shadow_heist/env/rewards.py` | Adım olaylarını (`StepEvents`) ödüle çeviren saf fonksiyon |
| `src/shadow_heist/env/stealth_env.py` | `reset`/`step` API'si, kayma, hazine, kaçış, zaman aşımı, ASCII görünüm |
| `src/shadow_heist/agents/base_agent.py` | Tüm ajanların ortak arayüzü (`act`) |
| `src/shadow_heist/agents/random_agent.py` | Rastgele ajan (alt sınır) |
| `src/shadow_heist/training/rollout.py` | Bir bölümü baştan sona oynatıp özet (`EpisodeResult`) döndürme |
| `src/shadow_heist/cli/random_demo.py` | Rastgele ajan istatistikleri ve adım adım izleme |
| `maps/level_01.txt`, `maps/level_02.txt` | 8×8 ve 12×12 seviyeler (gardiyan ve devriye noktaları şimdiden işaretli) |

### Haritalar

```
level_01 (8×8)        level_02 (12×12)
########              ############
#E..#..#              #E...#.....#
#.~.#.T#              #.~~.#.~~..#
#.#...~#              #....#..##.#
#...##.#              ##.###..#T.#
#~1..2.#              #......1#..#
#..G...#              #.~~##.....#
########              #.~~#..2.~~#
                      #...#.##.~~#
                      #3....G..#.#
                      #..~~...4..#
                      ############
```

`level_02`'de hazine sağ üstte, giriş sol üstte. Aralarındaki duvar, hırsızı haritanın ortasından,
yani gardiyanın devriye bölgesinden dolaşmaya zorlar. Gölgeli (`~`) bölgeler saklanma alanları olacak.

## Teknik Kararlar ve Gerekçeleri

**1. Ödül mantığı ayrı bir modülde (`rewards.py`):** Ortam yalnızca **ne olduğunu** (duvara çarptı,
hazineyi aldı, kaçtı) belirler. Bu olayları sayıya çevirmek ayrı bir saf fonksiyonun işidir.
Sprint 5'teki ödül ablasyon deneylerinde ortam koduna dokunmadan ödüller değiştirilebilir (SoC).

**2. Değişmez (immutable) veri tipleri:** `GridMap`, `Observation`, `EnvConfig` dondurulmuş
(`frozen=True`) dataclass'lardır. Gözlem değişmez ve hash'lenebilir olduğu için Sprint 3'te
doğrudan sözlük anahtarı olarak kullanılabilir. Ayrıca bir ajanın gözlemi yanlışlıkla
değiştirip ortamı bozması imkânsızdır.

**3. `StepResult` bir NamedTuple:** Hem Gymnasium tarzı açılabilir
(`obs, r, term, trunc, info = env.step(a)`) hem de alan adıyla okunabilir (`result.reward`).

**4. Harita dış kenarı zorunlu olarak duvar:** Doğrulama aşamasında kontrol edildiği için hareket
kodunda "harita dışına çıktı mı?" kontrolüne gerek kalmaz. Kontrol tek yerde, yükleme anında yapılır.

**5. Haritalar yüklenirken doğrulanır:** Bozuk bir harita (iki hazine, ulaşılamayan hazine,
bilinmeyen sembol...) eğitim ortasında değil, yükleme anında anlaşılır bir hata mesajıyla reddedilir.
*Fail fast* (erken başarısız ol) ilkesi.

**6. Ayrı rastgele üreteçler:** Ortamın ve ajanın üreteçleri ayrıdır. Ajanın kaç rastgele sayı
çektiği ortamın zar dizisini kaydırmaz. Tekrarlanabilirlik ve Sprint 3'teki yeniden simülasyon için şart.

**7. Bölüm bitince `step()` hata fırlatır:** Bitmiş bir bölümde yanlışlıkla adım atmak, eğitim
döngüsünde fark edilmesi zor hatalara yol açar. Sessizce devam etmek yerine erken hata verilir.

## Doğrulama

| Kontrol | Sonuç |
|---|---|
| `pytest` | ✅ 47/47 test geçti |
| `ruff check .` / `ruff format --check .` | ✅ Temiz |
| Rastgele ajan, level_01, 1000 bölüm | Kaçış %22.4, hazine %68.3 |
| Rastgele ajan, level_02, 1000 bölüm | Kaçış %0.1, hazine %10.6 |

Öne çıkan testler:
- `test_timeout_is_truncation_not_termination`: Zaman aşımı `truncated=True`, `terminated=False`.
- `test_same_seed_reproduces_trajectory`: Aynı seed aynı bölümü, farklı seed farklı bölümü üretir.
- `test_slip_rate_matches_probability`: 5000 adımda gözlenen kayma oranı %17–23 aralığında (`slip_prob = 0.2`).
- `test_episode_result_matches_scripted_escape`: level_01'de en kısa rotanın getirisi elle hesaplanan 234'e eşit.
- `test_invalid_maps_are_rejected`: 9 farklı bozuk harita türü doğru hata mesajıyla reddedilir.

## Karşılaşılan Sorunlar

- **Kayma testi bölümü bitirdi:** İlk versiyonda yatay koridorda sürekli `UP` deneniyordu. Kaymalar
  hırsızı sağa-sola taşıyınca hazineyi alıp girişe döndü ve bölüm "kaçış" ile bitti, sonraki
  `step()` hata verdi. Test, yan kaymaların duvara çarptığı **dikey** bir koridora taşındı.
  Ders: Stokastik bir ortamda test senaryosu, rastgele sonuçların hepsine karşı sağlam olmalı.
- **Windows konsolunda Türkçe karakterler:** Komut satırı çıktısında `ş`, `ı` gibi harfler bozuk
  görünüyordu (konsol varsayılan olarak UTF-8 değil). CLI başında `sys.stdout.reconfigure(encoding="utf-8")` ile çözüldü.
