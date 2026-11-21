# 04 — Q-Learning: Güncelleme Kuralı, Keşif ve Durum Kodlaması

> **Rapordaki yeri:** Yöntem → Öğrenme Algoritmaları
> **İlgili sprint:** Sprint 3a
> **Kod:** `src/shadow_heist/agents/q_learning_agent.py`, `src/shadow_heist/env/state_encoder.py`, `src/shadow_heist/training/trainer.py`

---

## 1. Tek Cümleyle Q-Learning

Ajan her adımdan sonra, az önce yaptığı hamlenin değeri hakkındaki tahminini, **gördüğü ödül + bir
sonraki durumdaki en iyi hamlenin tahmini değeri** toplamına doğru biraz kaydırır.

## 2. Güncelleme Kuralı

```
Q(s, a) ← Q(s, a) + α · [ r + γ · maxₐ′ Q(s′, a′) − Q(s, a) ]
                         └──────── hedef ────────┘
                        └──────────── TD hatası ─────────────┘
```

| Sembol | Anlamı | Projedeki değeri |
|---|---|---|
| `s`, `a` | Az önceki durum ve yapılan eylem | — |
| `r` | Alınan ödül | −1 adım, +50 hazine, −20 görülme … |
| `s′` | Varılan yeni durum | — |
| `α` | Öğrenme oranı: tahmin hedefe ne kadar yaklaşsın? | 0.1 |
| `γ` | İndirim faktörü: gelecek ne kadar önemli? | 0.98 |
| **TD hatası** | "Beklediğim ile gördüğüm arasındaki fark" | — |

Koddaki karşılığı (`QLearningAgent.learn`):

```python
future = 0.0 if terminated else max(Q[s′])
td_error = reward + gamma * future - Q[s][a]
Q[s][a] += alpha * td_error
```

### Elle çözülmüş örnek (testte de var)

`Q(s, RIGHT) = 2`, sonraki durumun en iyi değeri `max Q(s′) = 10`, ödül `r = −1`, `α = 0.5`, `γ = 0.9`:

1. Hedef = −1 + 0.9 · 10 = **8**
2. TD hatası = 8 − 2 = **6** (ajan beklediğinden daha iyi bir sonuçla karşılaştı)
3. Yeni Q = 2 + 0.5 · 6 = **5** (tahmin hedefe doğru yarı yol kaydı)

`test_td_update_matches_hand_computation` bu hesabı birebir doğrular.

## 3. Bölüm Sonu: `terminated` ve `truncated`

| Durum | Gelecek değer | Neden? |
|---|---|---|
| **Terminated** (kaçış, alarm, yakalanma) | **0** | Oyun gerçekten bitti, sonrasında ödül yok. |
| **Truncated** (300 adım doldu) | **max Q(s′)** | Oyun bitmedi, biz kestik. O durumun geleceği hâlâ değerli. |

Eğitim döngüsü `agent.learn(..., terminated)` çağrısına yalnızca `terminated` bayrağını verir;
zaman aşımında bu bayrak `False` olduğu için gelecek değer korunur.
`test_terminal_update_ignores_next_state` ve `test_truncated_update_still_bootstraps` iki durumu ayrı ayrı test eder.

## 4. Keşif: ε-greedy ve Üstel Azalma

```
ε(k) = ε_baş · (ε_son / ε_baş)^(k / K)      k ≤ K
ε(k) = ε_son                                 k > K
```

- `ε_baş = 1.0`: başta tamamen rastgele.
- `ε_son = 0.05`: sonunda %5 keşif.
- `K` = eğitimin %80'i: kalan %20'de ajan öğrendiğini "cilalar".

Üstel azalmanın doğrusal azalmaya göre avantajı: ε ilk başta hızlı düşer, sona doğru yavaşlar.
Ajan erkenden bildiklerini kullanmaya başlar ama küçük bir keşif oranı uzun süre devam eder.

### Eşitlik bozma (tie-breaking): küçük ama kritik bir ayrıntı

Q-tablosu sıfırlarla başlar. `argmax` her zaman ilk eşit değeri, yani `UP`'ı seçer. Rastgele
eşitlik bozma olmasaydı, hiç görülmemiş her durumda ajan sürekli yukarı gitmeye çalışırdı. Bu yüzden
eşit değerler arasından rastgele seçim yapılır (`test_ties_are_broken_randomly`).

## 5. Durum Kodlaması: Genelleme ile Bilgi Arasındaki Denge

```
durum = (satır, sütun, hazine_var_mı, gardiyan_dsatır, gardiyan_dsütun, gardiyan_yönü, araştırıyor_mu)
```

Gardiyanın göreli konumu her eksende beş kovaya indirgenir:

| Fark (gardiyan − hırsız) | ≤ −3 | −2..−1 | 0 | 1..2 | ≥ 3 |
|---|---|---|---|---|---|
| Kova | −2 (uzak) | −1 (yakın) | 0 | 1 (yakın) | 2 (uzak) |

**Örnek:** Hırsız (5, 3)'te, gardiyan (5, 4)'te ise fark (0, +1) → kova (0, 1): "aynı satırda, hemen sağımda".
Gardiyan (5, 9)'da ise fark (0, +6) → kova (0, 2): "aynı satırda, sağda ve uzakta". Gardiyan (5, 5)'te
olsaydı da kova (0, 1) olurdu; ajan bu iki durumu ayırt edemez ama birinde öğrendiğini diğerinde de kullanır.

Şüphe metresi durumda **yok**. Ajan şüphenin 0 mı 1 mi olduğunu bilmeden karar verir. Bu, durumu
küçük tutmak için verilen bilinçli bir karardır; etkisi Sprint 5'te iki kodlamanın karşılaştırmasında ölçülecek.

## 6. Karşılaştırma Ajanları

| Ajan | Ne yapar? | Neyi ölçer? |
|---|---|---|
| Rastgele | Her adımda rastgele eylem | Alt sınır |
| En kısa yol | Haritayı bilerek BFS ile hazineye ve geri gider, gardiyanı yok sayar | Yol bulmanın tek başına ne kadar başarı getirdiği |
| **Q-Learning** | Deneyerek öğrenir | Gizliliğin katkısı = Q-Learning − en kısa yol farkı |

---

## Kaynaklar

- Watkins, C. J. C. H., & Dayan, P. (1992). Q-learning. *Machine Learning, 8*(3–4), 279–292.
- Sutton, R. S., & Barto, A. G. (2018). *Reinforcement Learning: An Introduction* (2nd ed.). MIT Press. — Bölüm 6.5 (Q-learning), 2.2 (ε-greedy).
