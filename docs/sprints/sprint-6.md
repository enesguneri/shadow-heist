# Sprint 6 — Görmediği Haritada Oynayan Ajan (DQN)

> **Başlangıç:** 10.12.2026
> **Durum:** ✅ Tamamlandı (11.12.2026)
> **Çıkış noktası:** level_02'de eğitilen Q-learning ajanı, görmediği üç 12×12 haritada hiç kaçamadı (%0, harita başına 100 bölüm).
> Gizlenmeyi değil, o haritayı öğreniyor: durum, hırsızın mutlak hücresini içeriyor.
> **Rapordaki yeri:** Sonuçlar, Tartışma (genelleme), Sınırlılıklar

## Kararlar (10.12.2026, Enes onayladı)

| # | Karar |
|---|---|
| 6.1 | **Sinir ağı NumPy ile elle yazılır;** PyTorch eklenmez. Ağ küçük, deneme NumPy ile çalıştı; türev hesabı sayısal türevle test edilir. |
| 6.2 | **Ajan müzenin planını ve gardiyanın görüş alanını bilir** (oyuncunun ekranda gördüğü bilgiler). Raporda açıkça yazılır. |
| 6.3 | **Potansiyel tabanlı ödül şekillendirme** (hedefe yaklaşma). Teoride en iyi politikayı değiştirmez (Ng, Harada & Russell, 1999). |
| 6.4 | **Deney:** 100 eğitim haritası, 20 görülmemiş test haritası (12×12), 5 seed; ezberci tablo, yeni bakış + tablo, DQN. |
| 6.5 | **Süre sınırı 11.12.2026 akşamı.** 6b yetişmezse DQN yalnızca deneylerde ve raporda kalır. |

Q-learning ana algoritma olarak kalır; DQN onun yerine değil, yanına eklenir.

- **6a:** DQN ajanı, çok haritalı eğitim, deney.
- **6b:** Trained agent sekmesinde DQN ve "Random museum" düğmesi.

## Ön deneme (scratch, projeye alınmadan)

Görülmemiş 20 haritada kaçış: DQN 300.000 adımda %62 ve %34 (iki seed; şekillendirmesiz %44); 1.000.000 adımlık ikinci
denemede 400.000. adımda %66 / %72 / %62 (üç seed), tablo 1.600.000. adımda %30. İkinci deneme uygulama yeniden
başlayınca yarıda kaldı.

## 6a — DQN ajanı ve genelleme deneyi ✅ (11.12.2026)

| Dosya | Sorumluluk |
|---|---|
| `env/map_knowledge.py` (yeni) | Haritadan bağımsız bakış. Ağ için 49 sayı (`features`), tablo için ayrık anahtar (`relative_key`) |
| `agents/network.py` (yeni) | Elle yazılmış MLP (ileri geçiş, geri yayılım) ve Adam |
| `agents/dqn_agent.py` (yeni) | DQN: tekrar belleği, hedef ağ, Double DQN, Huber kırpması |
| `training/generalization.py` (yeni) | Her bölümde başka bir rastgele müzede eğitim; potansiyel tabanlı ödül şekillendirme |
| `experiments/generalization.py` (yeni) | Deney: `python -m shadow_heist.cli.experiments run generalization` |
| `config.py` → `DQNConfig` | Hiperparametreler |

**Ajan neyi görüyor?** Her hamle (4 yön + bekleme) için: yürünebilir mi, hedefe yaklaştırıyor mu, gardiyan şu an / bir adım
ilerlerse orayı hangi olasılıkla fark eder, gardiyana uzaklık, gölge mi, duyulur mu. Ayrıca gardiyanın göreli konumu, yönü, modu,
şüphesi; hazine ve kalan yol. Mutlak hücre **yok**: aynı durumun ötelenmiş hali birebir aynı sayıları verir (testle denetleniyor).

**Ağ:** 49 → 128 → 128 → 5, yaklaşık 23.600 ağırlık. 1.000.000 adım, 100 eğitim haritası (numara 1000–1099).

### Sonuç

Kaçış oranı, keşif kapalı, 5 seed'in ortalaması ± standart sapması (`results/generalization/`):

| Ajan | **20 görülmemiş harita** | Eğitim haritaları | level_02 | 8×8 (10 harita) | 16×16 (10 harita) |
|---|---|---|---|---|---|
| Ezberci: level_02'nin Q-tablosu | %0 | – | %98,0 ± 2,0 | %0 | %0 |
| Yeni bakış + Q-tablosu | %41,3 ± 4,3 | %48,3 ± 0,8 | %6,0 ± 5,1 | %6,6 ± 2,2 | %63,0 ± 5,8 |
| **Yeni bakış + DQN** | **%71,4 ± 1,9** | %73,1 ± 3,6 | %54,0 ± 8,9 | %28,0 ± 3,2 | %62,4 ± 8,5 |
| En kısa yol | %10,1 | – | %16 | %1,4 | %17,6 |
| Rastgele | %0 | – | %0 | %0 | %0 |

(level_02 sütunu 50 bölümle ölçüldüğü için önceki 1.000 bölümlük değerlerden biraz farklıdır.)

- **Genelleme gerçek:** DQN'in görmediği haritalardaki başarısı (%71,4) eğitim haritalarındakine (%73,1) çok yakın; ezberlemiyor.
- **İki adımın payı ayrı ayrı görülüyor:** ezberci → yeni bakış +41 puan, tablo → sinir ağı +30 puan. Yani genellemenin bir
  bölümü elle tasarlanmış girdilerden, bir bölümü ağın benzer durumları birleştirmesinden geliyor.
- **Bedeli:** bir haritada uzmanlaşmak hâlâ daha iyi. Aynı beş 12×12 haritada, o haritaya 50.000 bölüm eğitilmiş Q-tablosu %86,8
  (5c), bu haritaları hiç görmemiş DQN %73,6.
- **Eğitildiği boyutun dışında düşüyor,** özellikle 8×8'de (%28): orada gardiyandan kaçacak yer zaten az (5c).
- Eğri ~600.000 adımdan sonra yükselmiyor; daha uzun eğitimin tek başına yetmeyeceğini düşündürüyor.

**Sınırlılıklar:** ajan müzenin planını ve gardiyanın görüş alanını biliyor (6.2); girdiler elle tasarlandı; yalnızca 12×12'de
eğitildi. Şekillendirmenin katkısı yalnızca ön denemede ve tek seed ile ölçüldü (300.000 adımda %44 → %62).

## 6b — Random museum ✅ (11.12.2026)

- Trained agent sekmesinde **DQN** ajanı ve **Museum** bölümü: *This run's map* / *Random 8×8, 12×12, 16×16*.
- Her basışta yepyeni bir müze üretilir; hiçbir ajan onu eğitimde görmemiştir (DQN'in eğitim numaraları 1000–1099 atlanır).
  Ajan değiştirilince **aynı müze ve aynı seed** yeniden oynanır: karşılaştırma için.
- *auto-play next* açıkken müze modunda her bölüm yeni bir müzedir.
- `POST /api/play`'e isteğe bağlı `museum: {size, number}`; `GET /api/dqn` kayıtlı DQN'in başarısını verir.
- Arayüzün kullandığı DQN `models/dqn.npz`: her zaman seed 0 (test sonucuna göre en iyisi seçilmedi). `models/` depoya girmediği
  için başka bir bilgisayarda deney komutu bir kez koşulmalıdır; yoksa arayüz bu komutu söyler.

## Karşılaşılan sorunlar

- **Geri yayılım testi ilk başta kırıldı.** Kök neden testin kurulumuydu: eşikler 0 ile başlayınca bazı nöronlar ReLU'nun kırılma
  noktasında (tam 0) kalıyor, orada türev tanımsız. Eşikler rastgele yapılınca 30 rastgele ağda en büyük fark 5·10⁻⁹.

## Doğrulama

| Kontrol | Sonuç |
|---|---|
| `pytest` | 280 test geçti |
| `node --test` | 44 test geçti |
| `ruff` | temiz |
| Tarayıcı | DQN üç boyutta ve eğitimin haritasında oynuyor; ajan değişince müze aynı kalıyor; sekme değişince eğitimin haritasına dönülüyor; 1366×768'de taşma yok |
| Eski davranış | Q-learning eğitimi ve önbellekteki 95 eğitim aynen kullanılıyor (`run all` hiçbirini yeniden koşmadı) |
