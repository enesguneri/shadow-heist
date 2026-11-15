# Part 1 Raporu — Yapı Planı

> **Teslim:** 26.10.2026 23:55 · **Dil:** İngilizce · **Atıf stili:** APA 7 (hoca başka bir stil istemediyse)
> **Hedef uzunluk:** Kapak + kaynakça hariç **9–11 sayfa** (tek sütun, 11–12 punto, 1.15 satır aralığı)
> **Kaynaklar:** [part1-literature-notes.md](part1-literature-notes.md)

Ödev iki şey istiyor: **(1) literatür taraması** ve **(2) proje hakkında genel bilgi** (amaç, akış
şeması, araçlar). Başlığı "Progress Report" olduğu için **(3) şu ana kadarki ilerleme** de olmalı.
Sayfaların yaklaşık yarısı literatüre, yarısı projeye ayrılıyor.

---

## Önerilen Başlık

**Shadow Heist: Learning to Steal an Object Undetected from a Reactive Security Guard with Q-Learning**
*Project Part 1 — Literature Review and Project Progress Report*

Kapakta: ders adı, öğrenci adı ve numarası, dersin hocası, tarih.

---

## Bölüm Planı

| # | Başlık (İngilizce) | Uzunluk | Ödevdeki karşılığı |
|---|---|---|---|
| — | Abstract | ~150 kelime | — |
| 1 | Introduction | ~0.75 sayfa | Projenin amacı |
| 2 | Overall Description | ~1 sayfa | Sistemin genel tanıtımı ve kapsamı |
| 3 | Literature Review | **~3.5 sayfa** | ⭐ Literatür taraması |
| 4 | Proposed Approach | ~2.5 sayfa | Amaç, akış şeması, araçlar |
| 5 | Progress to Date | ~1 sayfa | İlerleme raporu |
| 6 | Work Plan | ~0.5 sayfa | Part 2'ye kadar plan |
| 7 | Conclusion | ~0.25 sayfa | — |
| — | References | ~1 sayfa | — |

---

## Abstract (~150 kelime)

Raporun tamamı bittikten sonra en son yazılır. Dört cümlelik bir iskelet yeterli:
1. Problem: Gizlilik oyunlarında fark edilmeden hedefe ulaşmak.
2. Yöntem: Reaktif ve stokastik bir gardiyana karşı tablo tabanlı Q-Learning (ve SARSA karşılaştırması).
3. Bu raporun içeriği: Son 5 yılın literatür taraması + proje tasarımı + ilerleme.
4. Ana bulgu: Literatürdeki boşluk ve şu ana kadarki sonuçlar (ortam ve gardiyan hazır, rastgele ajan %0 kaçış).

---

## 1. Introduction (~0.75 sayfa)

| Alt başlık | Ne yazılacak? | Kaynak |
|---|---|---|
| 1.1 Motivation | Oyunlar RL için yaygın bir test ortamı; gizlilik türünün kendine özgü zorluğu: hedefe ulaşmak ile görünmemek arasındaki denge. | Souchleris et al. (2023), Silva (2024) |
| 1.2 Problem Statement | Izgara tabanlı bir müzede hırsız ajan, devriye gezen, gören ve duyan bir gardiyana yakalanmadan hazineyi alıp çıkışa dönmeli. Davranış elle kodlanmıyor, deneyimle öğreniliyor. | `PROJECT_PLAN.md` §1 |
| 1.3 Objectives | 3–5 maddelik liste: stokastik ortam, reaktif gardiyan, Q-Learning ajanı, SARSA ile karşılaştırma, öğrenme sürecini görselleştiren arayüz. | `PROJECT_PLAN.md` |
| 1.4 Report Organization | Bölümlerin tek cümlelik listesi. | — |

---

## 2. Overall Description (~1 sayfa) ✅ yazıldı

> 25.10.2026: Önceki "Background" bölümünün yerini aldı. Taslak: `drafts/02-overall-description.md`.
> Eski Background metni `drafts/02-background.md`'de saklanıyor; parçaları aşağıdaki yerlerde kullanılacak.

Sistemin kuşbakışı tanıtımı (3 paragraf): (1) ortam, eylemler, bölüm sonları, gardiyanın rolü;
(2) modüller (ortam hazır; ajan, eğitim ve web arayüzü planlı); (3) iki kapsam kararı
(tablo tabanlı öğrenme → küçük ayrık durum, 12×12 harita; tam gözlemlenebilirlik varsayımı) ve
eğitilmiş ajanın otomatik seviye testi için kullanımı.

**Eski Background içeriğinin yeni yerleri:**
- Q-Learning ve SARSA denklemleri (Eq. 1, Eq. 2), off-/on-policy farkı, ε-greedy → **4.3 Learning Algorithms**
- Uçurum yürüyüşü örneği → **3.4**, Zhong (2024) paragrafı. Burada SARSA ile Q-Learning farkını
  bir cümleyle açıkla, çünkü Literatür bölümü artık algoritma tanımlarından önce geliyor.
- Seyrek ödül tartışması → **3.4**, Ladosz et al. (2022) paragrafı

---

## 3. Literature Review (~3.5 sayfa) ⭐ ✅ yazıldı (drafts/03-literature-review.md)

Raporun ana bölümü. **Genelden özele** ilerler. Her çalışma için 3–5 cümle: ne yaptı, nasıl yaptı,
ne buldu, **bizim projeyle bağlantısı ne**. Son cümle her zaman "bizimle ilgisi" olsun; taramayı
basit bir özet listesinden çıkarıp bir **argümana** dönüştüren şey bu.

### 3.1 Reinforcement Learning in Games and Automated Game Testing (~0.5 sayfa)
- **Souchleris et al. (2023):** RL'nin oyun endüstrisindeki yeri (genel çerçeve).
- **Sestini et al. (2022):** RL ajanlarıyla otomatik oyun testi; keşfin önemi.
- *(isteğe bağlı tek cümle)* Gillberg et al. (2023): AAA oyunlarda endüstriyel kullanım.

### 3.2 Artificial Intelligence in Stealth Games (~1.25 sayfa)
- **Gutiérrez-Sánchez et al. (2021):** Gizlilik oyununda kural tabanlı düşman + RL ajanı ile test.
- **Silva (2024):** 4 seviye, 16 algoritma; Rainbow DQN ve GA en iyiler; CMA-ES'in hedefi bırakıp sadece düşmandan kaçınması.
- **Al Enezi & Verbrugge (2023):** Gardiyan davranışının oyuncu deneyimine etkisi.
- **Xu & Verbrugge (2025):** Eğitimsiz, açıklanabilir gardiyan YZ'si; öğrenen yöntemlerin yorumlanabilirlik sorunu.

> Bu alt bölümün mesajı: Gardiyan tarafı **kural tabanlı ve açıklanabilir** kalıyor; oyuncu/ajan tarafı ise RL ile **derin modellere** yöneliyor.

### 3.3 Covert Navigation and Detection Avoidance (~0.75 sayfa)
- **Hossain et al. (2024), EnCoMP:** Tehditlere görünmeden seyir; olasılıksal görüş modeli; Q-tabanlı offline RL (CQL).
- **Wu et al. (2024):** Takip–kaçış oyununda tespitten kaçınan ajan; kısmi gözlemlenebilirlik.
- *(isteğe bağlı tek cümle)* Yang et al. (2026): Problemin ait olduğu takip–kaçış literatürü.

> Mesaj: "Görünmeden hedefe ulaşma" oyunların ötesinde, robotikte de güncel bir araştırma problemi.

### 3.4 Methodological Considerations (~0.5 sayfa)
- **Zhong (2024):** Q-Learning vs SARSA; SARSA güvenli ama uzun, Q-Learning riskli ama kısa yol. Yazarın belirttiği sınırlılık: statik ızgara.
- **Ladosz et al. (2022):** Seyrek ödül ve keşif.
- **Ibrahim et al. (2024):** Ödül mühendisliği ve şekillendirme.

### 3.5 Comparative Summary and Research Gap (~0.5 sayfa)
- **Tablo 1:** Karşılaştırma tablosu (notlardaki §7, İngilizceye çevrilmiş).
- **Boşluk paragrafı** (notlardaki §8'in 4 maddesi, kendi cümlelerinle):
  1. Gardiyan tarafı öğrenmiyor, ajan tarafı derin ve yorumlanması zor.
  2. Tablo tabanlı yöntemler yorumlanabilir (Q-tablosu → ısı haritası).
  3. Q-Learning vs SARSA karşılaştırmaları statik riskle sınırlı; bizde risk hareket ediyor ve olasılıksal.
  4. Seyrek ödül problemi bu tür ortamlarda gerçek bir zorluk (Silva'daki CMA-ES gözlemi).
- Son cümle: "Bu proje bu boşluğu şu şekilde ele alıyor…" → 4. bölüme geçiş.

---

## 4. Proposed Approach (~2.5 sayfa) ✅ yazıldı (drafts/04-proposed-approach.md, Figure 1: report/figures/fig1_workflow.png)

Ödevin istediği "objective, general flowchart, tools" bu bölümde.

| Alt başlık | İçerik | Görsel/Tablo | Kaynak dosya |
|---|---|---|---|
| 4.1 Environment and MDP Formulation | Izgara harita, 5 eylem, kayma (%5), durum içeriği, bölüm sonları (kaçış, alarm, yakalanma, zaman aşımı). | **Fig. 1:** level_02 haritası · **Tablo 2:** ödül tablosu | `concepts/02` |
| 4.2 The Reactive Guard | FSM (PATROL → INVESTIGATE → ALARM), görüş konisi + Bresenham, mesafe/gölgeye bağlı görülme olasılığı, duyma, şüphe metresi. | **Fig. 2:** FSM diyagramı | `concepts/03` |
| 4.3 Learning Algorithms and Baselines | Tablo tabanlı Q-Learning, SARSA, rastgele ajan ve en kısa yol ajanı; ε-greedy. Durum kodlaması kararı (göreli/kovalanmış gardiyan konumu) ve gerekçesi. | — | `PROJECT_PLAN.md` §2.4, §3 |
| 4.4 System Architecture and Workflow | Modüller (ortam, ajan, eğitici, sunucu, web arayüzü) ve eğitim döngüsü. | **Fig. 3:** genel akış şeması ⭐ | Notlar §9 |
| 4.5 Tools and Technologies | Python 3.12, NumPy, pytest/ruff, FastAPI + WebSocket, Three.js, Matplotlib, Git. Her biri için "neden". | **Tablo 3:** araçlar | `PROJECT_PLAN.md` §4 |
| 4.6 Evaluation Plan | Metrikler (başarı/tespit/zaman aşımı oranı, getiri, adım), deneyler (Q vs SARSA, hiperparametre, ölçeklenme 8/12/16). | — | `PROJECT_PLAN.md` §3.3, Sprint 5 |

---

## 5. Progress to Date (~1 sayfa) ✅ yazıldı (drafts/05-progress.md; aşamalar raporda "Phase 1–3" olarak adlandırıldı)

| İçerik | Görsel/Tablo | Kaynak dosya |
|---|---|---|
| Tamamlanan sprintler: iskelet, ortam, reaktif gardiyan. 85 birim testi, hepsi geçiyor. | **Tablo 4:** sprint durumu | `docs/sprints/` |
| İlk ölçüm: rastgele ajan, gardiyanlı ve gardiyansız, iki harita. | **Tablo 5:** rastgele ajan sonuçları | `concepts/03` §6 |
| Yorum: Gardiyan güçlü bir rakip; rastgele davranış görevi çözemiyor → öğrenme gerekli. Seyrek ödül riski (Silva 2024'teki CMA-ES gözlemiyle bağlantı). | — | `sprints/sprint-2.md` |
| *(isteğe bağlı)* Terminal çıktısından bir ASCII ekran görüntüsü: gardiyan ve görüş alanı. | **Fig. 4** | `random_demo --show` |

---

## 6. Work Plan (~0.5 sayfa) ✅ yazıldı (drafts/06-work-plan.md; Phase 4–7, aşama tarihleri yok)

Part 2 teslimine (15.12.2026) kadar kalan sprintler. Önerilen takvim:

| Sprint | İçerik | Tarih aralığı |
|---|---|---|
| 3 | Q-Learning ajanı, eğitim döngüsü, değerlendirme | 27.10 – 09.11 |
| 4a | Sunucu ve web arayüzü (canlı eğitim, ısı haritası) | 10.11 – 23.11 |
| 4b | Görsel cila | 24.11 – 30.11 |
| 5 | Deneyler (SARSA, ölçeklenme), final rapor, sunum | 01.12 – 14.12 |

Bu tarihleri kendi programına göre değiştirebilirsin.

---

## 7. Conclusion (~0.25 sayfa) ✅ yazıldı (drafts/07-conclusion-references.md)

3–4 cümle: Literatürden ne öğrenildi (boşluk), proje bu boşluğa nasıl katkı sağlıyor, şu an nerede, sırada ne var.

---

## References (APA 7) ✅ 15 kaynak, metindeki tüm atıflarla eşleşiyor

- Metin içinde: *(Silva, 2024)*, *(Xu & Verbrugge, 2025)*, 3+ yazarlı çalışmalarda *(Hossain et al., 2024)*.
- Liste alfabetik. Künyeler notlarda APA formatında hazır.
- Pencere dışı klasik kaynaklar (Watkins & Dayan 1992, Sutton & Barto 2018) da listeye girer. Metinde "foundational" olarak anıldıkları için sorun olmaz.

---

## Görsel ve Tablo Listesi

| # | İçerik | Bölüm | Nasıl üretilecek? |
|---|---|---|---|
| Fig. 1 | level_02 haritası (gardiyan, devriye noktaları, gölgeler) | 4.1 | Python ile çizilebilir |
| Fig. 2 | Gardiyan FSM diyagramı | 4.2 | Diyagram aracı |
| Fig. 3 | Genel akış şeması | 4.4 | Diyagram aracı ⭐ ödevin açıkça istediği |
| Fig. 4 | *(isteğe bağlı)* ASCII oyun görüntüsü | 5 | Terminal çıktısı |
| ~~Tablo 1~~ | ~~Literatür karşılaştırma tablosu~~ (Enes'in isteğiyle kaldırıldı, 25.10) | — | — |
| Tablo 2 | Ödül tablosu | 4.1 | `config.py` |
| Tablo 3 | Araçlar ve kullanım amaçları | 4.5 | `PROJECT_PLAN.md` §4 |
| Tablo 4 | Sprint durumu | 5 | README |
| Tablo 5 | Rastgele ajan sonuçları | 5 | `concepts/03` §6 |

---

## Yazım Önerileri

1. **Yazma sırası:** 4 → 5 → 3 → 2 → 1 → 6 → 7 → Abstract. En kolay ve en iyi bildiğin kısımdan
   (kendi projen) başla; literatür bölümünü kaynakları okuduktan sonra yaz; giriş ve özeti en sona bırak.
2. **Her literatür paragrafının son cümlesi** projeyle bağlantı kursun ("Similar to our setting…",
   "Unlike this work, our approach…").
3. **Kendi cümlelerin:** Kaynakların özetlerini okurken kısa İngilizce notlar al, sonra **kaynağa
   bakmadan** paragrafı yaz. Bu, intihal riskini en aza indiren en basit yöntem.
4. **Zaman planı (25–26 Ekim):** Bugün 4 ve 5. bölümler (malzeme hazır), yarın sabah literatür,
   yarın öğleden sonra giriş, özet, kaynakça ve son okuma. Teslimi son saate bırakma; sistemde
   2 kez yeniden teslim hakkın var, erken bir sürüm yükleyip sonra güncelleyebilirsin.
5. **Kalın yazı kuralı (Enes'in isteği, 25.10):** Her bölümde yalnızca okuyucunun aklında kalması
   gereken 2–3 temel terim, metindeki **ilk** geçtiği yerde kalın yapılır. Kaynak adları, başlıklar
   dışındaki etiketler ve sıradan kelimeler kalın yapılmaz. Şu ana kadar: Shadow Heist, reactive,
   tabular Q-learning (Bölüm 1); lookup table, fully observable (Bölüm 2); covert navigation, research gap (Bölüm 3); suspicion meter, ε-greedy (Bölüm 4); unit tests, sparse reward (Bölüm 5).
