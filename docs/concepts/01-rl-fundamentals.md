# 01 — Pekiştirmeli Öğrenmenin Temelleri

> **Rapordaki yeri:** Arka Plan / Literatür
> **İlgili sprint:** Tüm proje (temel kavramlar)

---

## 1. Sezgi: Köpeğe Oyun Öğretmek

Bir köpeğe "otur" komutunu öğretirken ona kuralları anlatamazsınız. Köpek bir şey dener; doğru
davranışta ödül maması alır, yanlışta almaz. Yeterince tekrarla hangi durumda hangi davranışın
ödül getirdiğini kendisi keşfeder.

**Pekiştirmeli öğrenme (Reinforcement Learning, RL)** tam olarak budur: Bir **ajan**, bir **ortamla**
etkileşime girerek, aldığı **ödül** sinyallerinden yola çıkıp hangi durumda hangi eylemi yapması
gerektiğini **deneme-yanılma** ile öğrenir. Kimse ona doğru cevabı göstermez.

## 2. Diğer Makine Öğrenmesi Türlerinden Farkı

| | Gözetimli (Supervised) | Gözetimsiz (Unsupervised) | **Pekiştirmeli (RL)** |
|---|---|---|---|
| Veri | Etiketli örnekler (girdi → doğru cevap) | Etiketsiz veri | Ortamla etkileşimden **kendi ürettiği** deneyim |
| Geri bildirim | Her örnek için doğru cevap | Yok | Sadece **ödül** — ve çoğu zaman **gecikmeli** |
| Amaç | Tahmin / sınıflandırma | Yapı keşfi (kümeleme vb.) | Uzun vadede toplam ödülü **en büyüklemek** |
| Örnek | Spam filtresi | Müşteri segmentasyonu | Satranç oynayan ajan, robot kontrolü, **Shadow Heist** |

RL'nin ayırt edici zorluğu **gecikmeli ödüldür**: Hırsız, hazineye ulaşmadan 40 adım önce attığı
doğru bir adımın ödülünü 40 adım sonra alır. Hangi adımın başarıya katkı yaptığını bulmak
(**credit assignment problem — katkı atama problemi**) RL'nin çözmeye çalıştığı temel sorundur.

## 3. Ajan–Ortam Etkileşim Döngüsü

```mermaid
flowchart LR
    A["🕵️ Ajan<br/>(hırsız)"] -- "eylem aₜ" --> E["🏛️ Ortam<br/>(müze + gardiyan)"]
    E -- "yeni durum sₜ₊₁" --> A
    E -- "ödül rₜ₊₁" --> A
```

Her zaman adımı `t`'de:
1. Ajan mevcut **durumu** `sₜ` gözlemler.
2. Bir **eylem** `aₜ` seçer.
3. Ortam bu eyleme tepki verir: yeni durum `sₜ₊₁` ve bir **ödül** `rₜ₊₁` üretir.
4. Ajan bu deneyimden öğrenir ve döngü tekrarlanır.

Bu döngü projede ortamın `step(action) → (state, reward, terminated, truncated, info)` fonksiyonuna
karşılık gelir.

## 4. Temel Kavramlar ve Shadow Heist'teki Karşılıkları

| Kavram | Tanım | Shadow Heist'te |
|---|---|---|
| **Ajan** (agent) | Karar veren ve öğrenen varlık | Hırsız |
| **Ortam** (environment) | Ajanın dışındaki her şey; kuralları ajan bilmez | Müze haritası + reaktif gardiyan |
| **Durum** (state) `s` | Karar vermek için gereken bilgi | Hırsızın konumu, hazineyi alıp almadığı, gardiyanın göreli konumu, baktığı yön, alarm durumu |
| **Eylem** (action) `a` | Ajanın yapabildiği hamleler | `UP`, `DOWN`, `LEFT`, `RIGHT`, `WAIT` |
| **Ödül** (reward) `r` | Eylemin anlık iyiliğini bildiren sayı | Hazine +50, kaçış +200, tespit −200, her adım −1 |
| **Bölüm** (episode) | Başlangıçtan bitişe kadar bir oyun | Girişten başla → kaç / yakalan / süre dolsun |
| **Politika** (policy) `π` | Durumdan eyleme kural: "bu durumda ne yaparım?" | Öğrenilecek olan şey |

> 💡 **Önemli:** Ajan ortamın kurallarını **bilmez**. Gardiyanın görüş açısını, duvarların yerini,
> ödül tablosunu hiç görmez. Sadece durumu gözlemler, eylem yapar ve ödülü alır. Bu yüzden
> Q-Learning **model-free** (modelden bağımsız) bir yöntem olarak adlandırılır.

## 5. Getiri ve İndirim Faktörü (γ)

Ajan anlık ödülü değil, **gelecekteki toplam ödülü** en büyüklemeye çalışır. Buna **getiri**
(return) denir:

```
Gₜ = rₜ₊₁ + γ·rₜ₊₂ + γ²·rₜ₊₃ + γ³·rₜ₊₄ + ...
```

**γ (gamma, indirim faktörü)**, 0 ile 1 arasında bir sayıdır ve gelecekteki ödüllerin bugünkü değerini belirler.

- `γ = 0` → Ajan **miyop**: yalnızca bir sonraki ödülü önemser.
- `γ → 1` → Ajan **ileri görüşlü**: uzak ödülleri neredeyse bugünkü kadar önemser.

**Bu projede neden önemli?** Kaçış ödülü (+200) bölümün en sonunda gelir. 50 adım uzaktaki
bu ödülün bugünkü değeri:

| γ | Hesap | Bugünkü değer |
|---|---|---|
| 0.90 | 200 × 0.90⁵⁰ | ≈ **1.0** — neredeyse görünmez 😕 |
| 0.98 | 200 × 0.98⁵⁰ | ≈ **72.8** — hâlâ güçlü bir sinyal ✅ |

Düşük γ ile ajan hazineyi "önemsemez" ve adım cezalarından kaçmak için hiçbir şey yapmamayı
öğrenebilir. Bu yüzden planımızda başlangıç değeri `γ = 0.98`.

## 6. Değer Fonksiyonları ve Q-Değeri

Bir politikanın ne kadar iyi olduğunu ölçmek için iki fonksiyon kullanılır:

- **Durum değeri** `V(s)`: "Bu durumdan itibaren iyi oynarsam ortalama ne kadar getiri elde ederim?"
- **Eylem değeri** `Q(s, a)`: "Bu durumda **şu eylemi** yaparsam, sonra da iyi oynarsam, ortalama ne kadar getiri elde ederim?"

**Q** harfi *quality* (kalite) kelimesinden gelir. Q-Learning'in adı buradan gelir.

### Q-Tablosu: Ajanın "hafızası"

Durum ve eylem sayısı sınırlıysa, Q-değerleri basit bir tabloda tutulabilir:

| Durum (örnek) | UP | DOWN | LEFT | RIGHT | WAIT |
|---|---|---|---|---|---|
| Koridorda, gardiyan 2 hücre sağda **ve bize bakıyor** | −12.0 | 3.5 | **8.1** | −45.0 | 5.2 |
| Koridorda, gardiyan 2 hücre sağda **ve sırtı dönük** | 4.0 | 2.1 | 1.3 | **15.7** | 6.0 |

Ajan bir durumda en yüksek Q-değerine sahip eylemi seçerse **açgözlü** (greedy) davranmış olur.
Yukarıdaki iki satır aynı konumu gösteriyor. Tek fark gardiyanın baktığı yön, ve öğrenilmiş
davranış tamamen değişiyor: gardiyan bakıyorsa uzaklaş, sırtı dönükse yanından geç.
Durum kodlamasına gardiyanın yönünü koymamızın sebebi budur.

Başlangıçta tablo sıfırlarla doludur; ajan hiçbir şey bilmez. Q-Learning, bu tabloyu deneyimle
adım adım doğru değerlere yaklaştıran algoritmadır.

Değer fonksiyonları arasındaki ilişki: `V(s) = maxₐ Q(s, a)`. Yani bir durumun değeri, oradaki en iyi
eylemin değeridir. Sprint 4'teki **ısı haritası** tam olarak bu `V(s)` değerlerini zemin karolarına boyar.

## 7. Keşif–Sömürü İkilemi (Exploration vs. Exploitation)

Ajan her zaman bildiği en iyi eylemi seçerse (**sömürü**), daha iyi bir yolu asla keşfedemez.
Her zaman rastgele davranırsa (**keşif**), öğrendiğini hiç kullanmaz.

Günlük hayattan örnek: Her akşam aynı lokantaya gitmek (sömürü) güvenlidir, ama yeni bir yer
denemezseniz (keşif) daha iyisini asla bulamazsınız.

**ε-greedy (epsilon-açgözlü)** stratejisi bu ikilemi basitçe çözer:
- `ε` olasılıkla **rastgele** bir eylem seç (keşif),
- `1 − ε` olasılıkla **en yüksek Q-değerli** eylemi seç (sömürü).

Eğitimin başında `ε = 1.0` (ajan hiçbir şey bilmiyor, tamamen keşif). Eğitim ilerledikçe `ε`
azaltılır (**decay**) ve `0.05`'e iner (ajan öğrendiğine güvenir, ama ara sıra keşfetmeye devam eder).
Arayüzdeki **KEŞİF / SÖMÜRÜ** işareti, her hamlenin bu iki daldan hangisinden geldiğini gösterecek.

## 8. Markov Özelliği ve MDP

RL problemleri genellikle bir **Markov Karar Süreci** (Markov Decision Process, MDP) olarak formüle edilir:
`(S, A, P, R, γ)`. Bunlar sırasıyla durumlar, eylemler, geçiş olasılıkları, ödül fonksiyonu ve indirim faktörüdür.

**Markov özelliği:** Gelecek, yalnızca **şimdiki duruma** bağlıdır; geçmişe değil.
"Buraya nasıl geldiğim önemli değil, şu an neredeysem oradan devam ederim."

**Bu projede neden kritik?** Durumda gardiyanın baktığı yön olmasaydı, hırsız aynı "durumda"
bazen görülür bazen görülmezdi. Bu fark ajanın göremediği bir bilgiden kaynaklanırdı. O zaman
durum Markov olmaz ve Q-Learning tutarlı değerler öğrenemezdi. **Durum kodlamasını tasarlamak,
"ajanın doğru karar vermesi için neyi bilmesi gerekir?" sorusuna cevap vermektir.** Bu soru
Sprint 3'ün ve raporun en önemli tartışma noktalarından biri.

Ortamımızdaki **P** (geçiş olasılıkları) stokastiktir: Aynı durumda aynı eylem, gardiyanın rastgele
davranışı ve kayma (slip) olasılığı yüzünden farklı sonuçlar doğurabilir. Q-Learning bu
olasılıkları **bilmeden**, deneyimden ortalamasını öğrenir.

## 9. Bir Sonraki Adım: Q-Learning Formülü (önizleme)

Q-Learning'in kalbi tek bir güncelleme kuralıdır:

```
Q(s,a) ← Q(s,a) + α · [ r + γ · maxₐ′ Q(s′,a′) − Q(s,a) ]
                         └──────── hedef ────────┘
                        └──────────── TD hatası ─────────────┘
```

Sözel karşılığı: "Bu eylemin değeri hakkındaki tahminimi, aldığım ödül ile bir sonraki durumun
tahmini değerinin toplamına doğru **biraz** (α kadar) kaydır."

Ayrıntılı açıklama, elle çözülmüş bir örnek ve SARSA ile farkı, algoritmayı kodladığımız
Sprint 3'teki Q-Learning kavram notunda yer alacak.

---

## Kaynaklar

- Sutton, R. S., & Barto, A. G. (2018). *Reinforcement Learning: An Introduction* (2nd ed.). MIT Press.
  — Bölüm 1 (giriş), 3 (MDP), 6 (TD öğrenme, Q-Learning ve SARSA).
- Watkins, C. J. C. H., & Dayan, P. (1992). Q-learning. *Machine Learning*, 8(3–4), 279–292.
- Russell, S., & Norvig, P. (2021). *Artificial Intelligence: A Modern Approach* (4th ed.). Pearson. — Bölüm 22 (Reinforcement Learning).
