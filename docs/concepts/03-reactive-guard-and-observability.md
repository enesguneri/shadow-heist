# 03 — Reaktif Gardiyan, Algı Modeli ve Gözlemlenebilirlik

> **Rapordaki yeri:** Yöntem → Ortam ve MDP Formülasyonu (rakip modeli); Tartışma
> **İlgili sprint:** Sprint 2

---

## 1. İki Tür Yapay Zeka Ajanı: Reaktif ve Öğrenen

Projede iki "zeki" varlık var, ama tamamen farklı türden:

| | **Gardiyan** | **Hırsız** |
|---|---|---|
| Ajan türü | **Reaktif ajan** (kural tabanlı) | **Öğrenen ajan** (pekiştirmeli öğrenme) |
| Davranışın kaynağı | Bizim yazdığımız kurallar | Deneyimden öğrenilen Q-tablosu |
| Zamanla değişir mi? | Hayır, her bölümde aynı kurallar | Evet, her bölümde daha iyi oynar |
| Russell & Norvig karşılığı | *Simple/model-based reflex agent* | *Learning agent* |

Russell & Norvig'in ajan sınıflandırmasında **refleks ajanı**, algıladığı duruma doğrudan bir
kuralla tepki verir: "Hırsızı görürsen → peşine düş." Gardiyanımız bunun biraz gelişmiş bir türü:
iç durumu (şüphe metresi, son görülen konum) olduğu için **model tabanlı refleks ajanı** sayılır.

Hırsızın gözünden bakınca gardiyan **ortamın bir parçasıdır**. Q-Learning, gardiyanın kurallarını
bilmez. Gardiyanın davranışı, ortamın geçiş olasılıklarının (`P(s′|s,a)`) içine gömülüdür.
Tıpkı kayma gibi, gardiyanın rastgele davranışlarını da hırsız deneyimden "ortalama" olarak öğrenir.

## 2. Sonlu Durum Makinesi (Finite State Machine, FSM)

Oyun yapay zekasında rakip davranışlarını modellemenin en yaygın yolu FSM'dir. Gardiyan her an
**tek bir durumdadır** ve belirli olaylar onu başka bir duruma geçirir:

```mermaid
stateDiagram-v2
    [*] --> PATROL
    PATROL --> INVESTIGATE: gördü (şüphe +1) / duydu
    INVESTIGATE --> INVESTIGATE: tekrar gördü / duydu (hedef güncellenir)
    INVESTIGATE --> PATROL: hedefe vardı, etrafa baktı, bir şey yok
    INVESTIGATE --> ALARM: şüphe ≥ eşik
    PATROL --> ALARM: şüphe ≥ eşik
    ALARM --> [*]: bölüm biter (tespit)
```

| Durum | Davranış |
|---|---|
| **PATROL** | Devriye noktaları arasında en kısa yoldan dolaşır. Her adımda %10 durup rastgele bir yöne bakar, %5 rastgele bir komşuya sapar. |
| **INVESTIGATE** | Hırsızı son gördüğü/duyduğu hücreye gider. Orada 3 adım etrafa bakar. Bir şey bulamazsa devriyeye döner. |
| **ALARM** | Bölüm biter. Hırsız tespit edilmiştir. |

**Neden FSM?** Davranış anlaşılır, test edilebilir ve raporda bir diyagramla açıklanabilir.
Gardiyanın da öğrendiği çok ajanlı bir sistem (multi-agent RL) kapsam dışında bırakıldı.
İki öğrenen ajan birbirine sürekli uyum sağladığı için ortam **durağan olmaktan çıkar**
(*non-stationary*) ve tablo tabanlı Q-Learning'in yakınsama garantileri geçerliliğini yitirir.

## 3. Algı Modeli

### 3.1 Görme: üç aşamalı test

Bir hücrenin **görülebilir** olması için üç koşulun hepsi gerekir:

1. **Menzil:** Öklid mesafesi ≤ 4 hücre.
2. **Görüş konisi:** Bakış yönüyle hedef arasındaki açı ≤ 45° (toplam 90° koni).
   Açı, iki birim vektörün **iç çarpımı** ile hesaplanır: `cos θ = (d · f) / |d|`.
3. **Görüş hattı (line of sight):** Gardiyandan hedefe çizilen doğru üzerinde duvar olmamalı.
   Doğrunun geçtiği hücreler **Bresenham algoritması** ile bulunur.

```
Gardiyan (>) doğuya bakıyor, menzil 4, koni 90°:

  . . . . : .        :  görüş alanı
  . . . : : .        #  duvar (arkası görünmez)
  . . > : : # .
  . . . : : .
  . . . . : .
```

### 3.2 Görülebilir olmak ≠ görülmek

Görülebilir bir hırsız, her adımda **olasılıkla** fark edilir:

| Durum | Fark edilme olasılığı |
|---|---|
| Bitişik hücrede (mesafe 1) | 1.0 |
| Menzil sınırında (mesafe 4) | 0.4 |
| Arada | Doğrusal azalır |
| Gölgede (`~`) | Yukarıdaki × 0.3 |

Bu tasarım hırsıza **anlamlı bir risk yönetimi** problemi verir: Uzaktan, gölgeden geçmek
riskli ama çoğu zaman güvenlidir; gardiyanın dibinden geçmek neredeyse kesin tespittir.
Ajanın bu dengeyi öğrenmesi, öğrenilmiş davranışın en ilginç kısmı olacak.

### 3.3 Duyma

Hareket eden hırsız (duvara çarpsa bile) ses çıkarır; `WAIT` sessizdir. Manhattan mesafesi ≤ 2
olan bir ses %50 olasılıkla duyulur. Duymak **şüpheyi artırmaz**, sadece gardiyanı o yöne
döndürüp araştırmaya gönderir. Bu, `WAIT` eylemine stratejik bir anlam kazandırır:
Gardiyan yakındayken kıpırdamamak bir saklanma taktiğidir.

### 3.4 Şüphe metresi

Tek bir görülme hemen alarm demek değildir:
- Her fark edilme şüpheyi **1 artırır** ve −20 ödül verir.
- Şüphe **2'ye** ulaşınca alarm verilir (−200, bölüm biter).
- 10 adım boyunca hiçbir şey görmezse şüphe 1 azalır.

**Neden kademeli?** Anında alarm olsaydı hırsız için tek bir hata ölümcül olurdu ve ödül sinyali
çok seyrek kalırdı. −20'lik "uyarı" cezası, ajana **"bu tehlikeliydi"** bilgisini bölüm bitmeden verir.
Ajan bu sayede riskli davranışın bedelini, ölümcül hatayı yaşamadan öğrenebilir.
Bu bir **ödül şekillendirme** (reward shaping) örneğidir.

### 3.5 Yakalanma

Hırsız gardiyanın hücresine girerse ya da gardiyan hırsızın hücresine girerse bölüm biter
(−200). Hırsız önce hareket ettiği için iki karakterin birbirinin içinden geçmesi de yakalanma sayılır.

## 4. Gözlemlenebilirlik: Hırsız Ne Biliyor?

Bu sprintin en önemli tasarım kararı budur ve raporda mutlaka tartışılmalıdır.

**Tam gözlemlenebilirlik (MDP):** Hırsız, duvarların arkasında bile olsa gardiyanın konumunu,
baktığı yönü ve şüphe düzeyini her an bilir.

**Kısmi gözlemlenebilirlik (POMDP):** Hırsız gardiyanı yalnızca kendisi görebildiğinde bilir.
Daha gerçekçi ama çok daha zor bir problemdir. Ajanın geçmiş gözlemlerden bir **inanç durumu**
(*belief state*: "gardiyan muhtemelen şurada") tutması gerekir. Tablo tabanlı Q-Learning bunu
doğrudan yapamaz.

**Kararımız:** Tam gözlemlenebilirlik. Gerekçeler:

1. Q-Learning'in teorik garantileri **Markov** durumlar için geçerlidir (bkz. not 01, §8).
2. Ders kapsamı, POMDP çözüm yöntemlerini (belief-state planlama, tekrarlayan sinir ağları) aşar.
3. Oyunlardaki "gardiyanın görüş alanını gösteren radar" mekaniğine benzer. Birçok gizlilik
   oyunu (ör. *Metal Gear Solid* radarı) oyuncuya bu bilgiyi verir.

> 🗒️ **Rapor için not (Sınırlılıklar):** Hırsızın gardiyanı duvar arkasından "bilmesi" gerçekçi
> değildir. Kısmi gözlemlenebilir bir versiyon (yalnızca görüş alanındaki gardiyanı bilen hırsız)
> gelecek çalışma olarak önerilebilir.

**İnce bir nokta:** Gözlem tam olsa da durum kodlaması (Sprint 3) bu bilgiyi **sıkıştıracak**:
gardiyanın tam konumu yerine göreli ve kaba (bucketed) konumu kullanılacak. Sıkıştırma ne kadar
kaba olursa, aynı Q-tablosu satırına düşen farklı gerçek durumlar o kadar çoğalır ve durum o kadar
"Markov olmaktan uzaklaşır". Bu, Sprint 5'teki durum kodlaması karşılaştırmasının konusudur.

## 5. Gardiyanın Yol Bulması: BFS ve Önbellek

Gardiyan devriye noktalarına **genişlik öncelikli arama (BFS)** ile en kısa yoldan gider. Eğitim
milyonlarca adım süreceği için her adımda BFS yapmak yerine, her hedef için **bir kez hedeften
geriye** BFS yapılır ve mesafe haritası saklanır. Sonraki sorgular yalnızca komşulara bakar.
Bu bir **hafızalama** (*memoization*) örneğidir: Hesaplamayı hafızayla takas etmek.

> ⚠️ **Karıştırılmaması gereken nokta:** BFS yalnızca gardiyanın elle yazılmış davranışında
> kullanılır. Hırsız hiçbir arama algoritması kullanmaz. Hazineye giden yolu Q-Learning ile kendisi keşfeder.
> Klasik arama (BFS, A*) ile pekiştirmeli öğrenme arasındaki fark: Arama, ortamın kurallarını
> (haritayı) **bilerek** plan yapar; RL kuralları **bilmeden** deneyerek öğrenir.

## 6. Gardiyanın Etkisi: Rastgele Ajan ile Ölçüm

1000 bölüm, seed 0, `max_steps = 300`:

| Seviye | Gardiyan | Kaçış | Alarm | Yakalanma | Zaman aşımı | Hazineyi alma | Ort. adım |
|---|---|---|---|---|---|---|---|
| level_01 | yok | %22.4 | — | — | %77.6 | %68.3 | 278.5 |
| level_01 | **var** | **%0.0** | %56.7 | %43.2 | %0.1 | **%2.3** | 31.6 |
| level_02 | yok | %0.1 | — | — | %99.9 | %10.6 | 300.0 |
| level_02 | **var** | **%0.0** | %34.6 | %35.3 | %30.1 | **%0.0** | 189.0 |

**Yorum:**
- Rastgele dolaşan bir hırsız, ortalama 30 adım içinde gardiyana yakalanıyor ya da tespit ediliyor.
  Gardiyan "dişli" bir rakip. Görev rastgele davranışla çözülemiyor, bu da öğrenmenin
  gerekliliğini gösteriyor.
- **Uyarı (Sprint 3 için risk):** Rastgele ajan hazineye neredeyse hiç ulaşamıyor (%2.3 ve %0).
  Q-Learning eğitimin başında rastgele davranacağı için (ε = 1) ilk olumlu ödülü görmesi uzun
  sürebilir. Ajan önce gardiyandan kaçınmayı (negatif ödüllerden), sonra hazineye ulaşmayı
  öğrenecek. Gerekirse Sprint 3'te gardiyan zorluğu ayarlanacak ya da **müfredatlı öğrenme**
  (*curriculum learning*: önce kolay, sonra zor ortam) uygulanacak.

Komut: `python -m shadow_heist.cli.random_demo --level level_01 --episodes 1000` (`--no-guard` ile gardiyansız).

---

## Kaynaklar

- Russell, S., & Norvig, P. (2021). *Artificial Intelligence: A Modern Approach* (4th ed.). Pearson. — Bölüm 2 (ajan türleri), Bölüm 3 (BFS), Bölüm 17 (POMDP).
- Millington, I. (2019). *AI for Games* (3rd ed.). CRC Press. — Sonlu durum makineleri ve oyun yapay zekası.
- Bresenham, J. E. (1965). Algorithm for computer control of a digital plotter. *IBM Systems Journal*, 4(1), 25–30.
- Kaelbling, L. P., Littman, M. L., & Cassandra, A. R. (1998). Planning and acting in partially observable stochastic domains. *Artificial Intelligence*, 101(1–2), 99–134.
- Bengio, Y., Louradour, J., Collobert, R., & Weston, J. (2009). Curriculum learning. *ICML 2009*.
