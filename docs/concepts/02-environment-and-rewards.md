# 02 — Ortam Tasarımı: Geçişler, Bölümler ve Ödüller

> **Rapordaki yeri:** Yöntem → Ortam ve MDP Formülasyonu
> **İlgili sprint:** Sprint 1

---

## 1. Ortam Arayüzü: `reset` ve `step`

RL'de ortam ile ajan arasındaki sözleşme iki fonksiyondan oluşur. Bu sözleşme, Gymnasium
kütüphanesinin (eski adıyla OpenAI Gym) yerleştirdiği standarttır:

```python
observation, info = env.reset(seed=42)                              # yeni bölüm
observation, reward, terminated, truncated, info = env.step(action)  # bir adım
```

| Dönüş değeri | Anlamı |
|---|---|
| `observation` | Ajanın gördüğü yeni durum `sₜ₊₁` |
| `reward` | Bu adımın ödülü `rₜ₊₁` |
| `terminated` | Bölüm oyunun **kendi kuralıyla** bitti mi? (kaçış, yakalanma) |
| `truncated` | Bölüm **dışarıdan konan bir sınırla** kesildi mi? (adım sınırı) |
| `info` | Öğrenmede kullanılmayan, hata ayıklama/analiz için ek bilgi |

Bu ayrım sayesinde ajan ortamın iç işleyişini bilmez: Q-Learning, ortamı yalnızca bu arayüz üzerinden tanır.
Bu, `StealthEnv` sınıfının (`src/shadow_heist/env/stealth_env.py`) tasarım ilkesidir.

## 2. Bölüm (Episode) ve Bitiş Türleri

Bir **bölüm**, `reset` ile başlayıp `terminated` veya `truncated` ile biten bir oyundur.
Bu projede bir bölüm üç şekilde bitebilir:

| Bitiş | Tür | Sprint |
|---|---|---|
| Hazineyle çıkışa ulaşmak | `terminated` | 1 |
| Gardiyana yakalanmak / alarm | `terminated` | 2 |
| `max_steps` (300) adıma ulaşmak | `truncated` | 1 |

### Neden `terminated` ve `truncated` ayrı?

Bu ayrım Sprint 3'te Q-Learning güncellemesini doğrudan etkileyecek:

- **Terminated:** Gerçek bir son durum. Sonrasında hiçbir ödül gelmeyecek, bu yüzden
  "gelecekteki değer" **sıfırdır**.
- **Truncated:** Oyun aslında bitmedi; biz süreyi kestik. Hırsız 300. adımda hazinenin bir adım
  yanında olabilir. O durumun gelecek değeri **sıfır değildir**.

Zaman aşımını terminal sayan bir ajan yanlış bir şey öğrenir: "300. adımda nerede olursam olayım
değerim sıfır." Gerçekte ise süre sınırı, ajanın göremediği bir dış kuraldır (adım sayısı durumda
yer almaz). Bu, RL uygulamalarında sık yapılan ve fark edilmesi zor bir hatadır.

## 3. Stokastik Geçişler: Kayma (Slip)

MDP'deki **P(s′ | s, a)** (geçiş olasılığı), bir durumda bir eylem yapıldığında hangi duruma
geçileceğinin olasılığıdır. Ortam deterministik olsaydı her (s, a) çifti tek bir s′ verirdi.

Bizim ortamımız stokastiktir. Hırsız bir hareket eylemi seçtiğinde:

| Sonuç | Olasılık (`slip_prob = 0.05`) |
|---|---|
| İstenen yöne gider | 0.95 |
| Sola dik yöne kayar | 0.025 |
| Sağa dik yöne kayar | 0.025 |

`WAIT` eylemi asla kaymaz. Örnek: Hırsız `UP` seçer; %95 yukarı, %2.5 sola, %2.5 sağa gider.

**Neden kayma ekledik?**
1. **Proje şartı:** Sistem deterministik olmamalı. Gardiyan eklenmeden önce bile ortam stokastik.
2. **Gerçekçilik:** Gizlilik oyununda "tam planlandığı gibi gitmeyen" hareketler, ajanı duvar
   ve gardiyan kenarlarında güvenlik payı bırakmaya zorlar.
3. **Q-Learning'in gücünü göstermek:** Q-Learning geçiş olasılıklarını **bilmeden**, deneyimden
   ortalama sonucu öğrenir (*model-free*).

## 4. Ödül Fonksiyonu Tasarımı

Ödül fonksiyonu, ajana **ne istediğimizi** söylemenin tek yoludur. Ajana **nasıl** yapacağını
söylemez. Sprint 1 ödülleri (`src/shadow_heist/config.py` → `RewardConfig`):

| Olay | Ödül | Gerekçe |
|---|---|---|
| Her adım | −1 | Zaman bedeli. Ajan oyalanmak yerine verimli rota arar. |
| Duvara çarpma | −3 (adım cezasına ek) | Anlamsız eylemleri hızlı elemek için |
| Hazineyi alma | +50 | Ara hedef: uzun yolda yönlendirici sinyal |
| Hazineyle kaçış | +200 | Asıl hedef |

Ödüller **toplanır**: Duvara çarpan bir adım −1 + (−3) = −4 alır.

### Ödül şekillendirme (reward shaping) ve riskleri

Hazine ödülü (+50) bir **ara ödüldür**. Asıl hedef kaçıştır, ama sadece kaçışı ödüllendirseydik
ajanın ilk başarısını tesadüfen yaşaması çok uzun sürerdi (seyrek ödül problemi).

Ara ödüller ajanı hızlandırır ama dikkatli seçilmelidir. Ajan ödülü **en büyüklemeye** çalışır,
bizim niyetimizi değil. Klasik örnek: Hazineyi her alışta ödül verseydik ve hazine geri
konabilseydi, ajan hazineyi alıp bırakarak sonsuz puan toplamayı öğrenirdi. Bu yüzden ödül
yalnızca **ilk** alışta verilir (`test_picking_up_treasure_rewards_once` testi bunu güvenceye alır).
Bu davranış literatürde **reward hacking** (ödül istismarı) olarak bilinir.

### Getiri hesabı (elle örnek)

`level_01`'de en kısa rota 8 adım gidiş + 8 adım dönüştür. Kayma olmazsa toplam ödül:

```
16 adım × (−1) + 50 (hazine) + 200 (kaçış) = 234
```

Bu, `test_episode_result_matches_scripted_escape` testinde doğrulanan değerdir.

## 5. Tekrarlanabilirlik: Merkezi Rastgele Sayı Üreteci

Ortamdaki tüm rastgelelik tek bir `numpy.random.Generator` nesnesinden gelir:

```python
self.rng = np.random.default_rng(seed)
```

- Aynı `seed` → aynı zar atışları → aynı bölüm (`test_same_seed_reproduces_trajectory`).
- Ajanın da **kendi** üreteci vardır. Böylece ajanın seçimleri ortamın zarlarını kaydırmaz.
  Bu ayrım, Sprint 3–4'teki "Bölüm N'i yeniden üret" özelliğinin temelidir.

> 💡 Rastgelelik yine vardır. Seed, sadece "hangi rastgele dizinin" kullanılacağını sabitler.
> Bilimsel bir deneyde farklı seed'lerle koşup ortalama ± standart sapma raporlamak bu sayede mümkün olur.

## 6. Rastgele Ajan ile İlk Ölçüm (Baseline)

Gardiyan olmadan bile rastgele ajanın performansı (1000 bölüm, seed 0, `max_steps = 300`):

| Seviye | Kaçış | Hazineyi alma | Ortalama getiri | Ortalama adım |
|---|---|---|---|---|
| level_01 (8×8) | %22.4 | %68.3 | −408.5 | 278.5 |
| level_02 (12×12) | **%0.1** | %10.6 | −485.2 | 300.0 |

**Gözlem:** Harita 8×8'den 12×12'ye büyüyünce rastgele ajanın hazineyi tesadüfen bulma oranı
%68'den %11'e, kaçış oranı %22'den %0.1'e düşüyor. Q-Learning ajanı başlangıçta tam olarak bu
rastgele ajan gibi davranacak (ε = 1). Büyük haritada ilk başarılı deneyim çok nadir
gelecek, bu da öğrenmeyi yavaşlatacak. Bu, **seyrek ödül** problemini ve Sprint 5'teki ölçeklenme
deneyinin neden anlamlı olduğunu somut olarak gösteren ilk veridir.

Komut: `python -m shadow_heist.cli.random_demo --level level_02 --episodes 1000 --seed 0`

---

## Kaynaklar

- Sutton, R. S., & Barto, A. G. (2018). *Reinforcement Learning: An Introduction* (2nd ed.). MIT Press. — Bölüm 3 (MDP, bölümlü görevler, getiri).
- Towers, M. et al. (2024). Gymnasium: A Standard Interface for Reinforcement Learning Environments. *arXiv:2407.17032*.
- Pardo, F., Tavakoli, A., Levdik, V., & Kormushev, P. (2018). Time Limits in Reinforcement Learning. *ICML 2018*. — `terminated`/`truncated` ayrımının önemi.
- Ng, A. Y., Harada, D., & Russell, S. (1999). Policy invariance under reward transformations: Theory and application to reward shaping. *ICML 1999*.
