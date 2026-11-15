# Part 1 — Literatür Araştırma Notları

> **Ödev:** Project Part 1 — Literature Review and Project Progress Report
> **Son teslim:** 26.10.2026 23:55 (geç teslim kabul edilmiyor) · **Rapor dili:** İngilizce
> **İstenen:** Son 3–5 yılda yayımlanmış çalışmaların özetlendiği bir literatür taraması + proje hakkında
> genel bilgi (amaç, genel akış şeması, kullanılacak araçlar). **Kendi cümlelerinle yazılmalı.**
> **Part 2 (15.12.2026):** Final rapor + sunum + kod.

---

## ⚠️ Bu dosya nasıl kullanılmalı?

Bu dosya bir **araştırma defteridir**, rapor metni değildir. Ödev, yayınları senin okuyup
özetlemeni ve raporu kendi cümlelerinle yazmanı istiyor.

1. Her kaynağın bağlantısını aç, en azından **özetini (abstract)** ve varsa sonuç bölümünü kendin oku.
2. Aşağıdaki Türkçe özetleri yalnızca "ne anlatıyor, bizimle ilgisi ne?" sorusu için rehber olarak kullan.
3. Raporu İngilizce ve kendi anlayışınla yaz; buradaki cümleleri çevirip yapıştırma.

**Zaman penceresi:** Ekim 2021 – Ekim 2026 (son 5 yıl). Her kaynağın yanında yayın yılı ve
**"Doğrulama"** satırı var: künye bilginin nereden kontrol edildiğini gösterir.

---

## 1. Yapı: Genelden Özele Üç Katman

```
  ┌───────────────────────────────────────────────┐
  │ KATMAN 1 — Genel bağlam (~%20)                 │  RL oyunlarda neden önemli?
  │   Oyunlarda RL, oyun testinde RL ajanları       │
  └───────────────────────┬───────────────────────┘
          ┌───────────────┴───────────────┐
          │ KATMAN 2 — Probleme yakın (~%45)│  Gizlilik oyunları, gardiyan YZ'si,
          │   2a Gizlilik oyunları          │  tespit edilmeden hedefe ulaşma
          │   2b Gizli seyir / kaçış        │
          └───────────────┬───────────────┘
                ┌─────────┴─────────┐
                │ KATMAN 3 — Yöntem │  Q-Learning vs SARSA, keşif,
                │   (~%35)          │  ödül tasarımı, güvenlik
                └───────────────────┘
```

### Önerilen çekirdek liste (11 kaynak, hepsi 2021–2026)

| # | Kaynak | Yıl | Katman |
|---|---|---|---|
| 1 | Souchleris, Sidiropoulos & Papakostas — RL in Game Industry | 2023 | 1 |
| 2 | Sestini et al. — CCPT (oyun testi) | 2022 | 1 |
| 3 | Gutiérrez-Sánchez et al. — RL to evaluate AI changes (gizlilik oyunu) | 2021 | 2a |
| 4 | Al Enezi & Verbrugge — Player experience, guard patrol | 2023 | 2a |
| 5 | Silva — DRL & neuroevolution in stealth games ✅ | 2024 | 2a |
| 6 | Xu & Verbrugge — Generic Guard AI | 2025 | 2a |
| 7 | Hossain et al. — EnCoMP (gizli manevra, Q-tabanlı offline RL) | 2024 | 2b |
| 8 | Wu et al. — Diffusion-RL, adversarial games | 2024 | 2b |
| 9 | Zhong — Q-learning vs SARSA (cliff walking) | 2024 | 3 |
| 10 | Ladosz et al. — Exploration in deep RL survey | 2022 | 3 |
| 11 | Ibrahim et al. — Reward engineering & shaping | 2024 | 3 |

**Yedek / kısa atıf için:** Murphy 2024, Gillberg et al. 2023, Hossain et al. 2023 (CoverNav),
Chauhan et al. 2025 (HAVEN), Yang et al. 2026, Wachi et al. 2024, Sharma et al. 2022.

---

## 2. KATMAN 1 — Genel Bağlam: Oyunlarda Pekiştirmeli Öğrenme

### 1. Souchleris et al. (2023) — Reinforcement Learning in Game Industry ⭐
- **Künye (APA):** Souchleris, K., Sidiropoulos, G. K., & Papakostas, G. A. (2023). Reinforcement learning in game industry—Review, prospects and challenges. *Applied Sciences, 13*(4), 2443. https://doi.org/10.3390/app13042443
- **Ne yapıyor?** RL'nin oyunlardaki güncel uygulamalarını derliyor; literatür üzerinde anahtar kelime analizi yaparak RL araştırmalarının ne kadarının oyunlara (Atari, satranç, Go) dayandığını ölçüyor ve eğilimleri bir çerçevede topluyor.
- **Bizimle ilgisi:** Girişte "oyunlar RL için neden önemli bir test ortamı?" sorusunun dayanağı.
- **Doğrulama:** MDPI kaydı (arama sonucu; doğrudan sayfa erişimi engellendi). DOI'yi kendin aç.

### 2. Sestini et al. (2022) — CCPT: Automatic Gameplay Testing
- **Künye:** Sestini, A., Gisslén, L., Bergdahl, J., Tollmar, K., & Bagdanov, A. D. (2022). CCPT: Automatic gameplay testing and validation with curiosity-conditioned proximal trajectories. *arXiv:2202.10057*. https://arxiv.org/abs/2202.10057
- **Ne yapıyor?** Merak tabanlı keşfi uzman gösterimlerinden taklit öğrenmesiyle birleştirerek 3D oyun ortamlarında oynanış hatalarını otomatik buluyor; temel yöntemlerden daha geniş kapsam ve daha fazla hata tespiti raporluyor.
- **Bizimle ilgisi:** RL ajanlarının oyun geliştirmede pratik bir araç olarak kullanımı; ayrıca **keşif** probleminin oyunlardaki önemi.
- **Doğrulama:** arXiv özet sayfası.

### (Yedek) Gillberg et al. (2023) — RL agents for game testing in AAA games
- **Künye:** Gillberg, J., Bergdahl, J., Sestini, A., Eakins, A., & Gisslén, L. (2023). Technical challenges of deploying reinforcement learning agents for game testing in AAA games. *arXiv:2307.11105*. https://arxiv.org/abs/2307.11105
- **Özet:** Battlefield 2042 ve Dead Space (2023) gibi büyük yapımlarda test araçlarına RL eklemenin pratik zorluklarını anlatıyor. Motivasyon cümlesi için tek atıf yeter.
- **Doğrulama:** arXiv özet sayfası.

### (Yedek) Murphy (2024) — Reinforcement Learning: An Overview
- **Künye:** Murphy, K. (2024). Reinforcement learning: An overview. *arXiv:2412.05265*. https://arxiv.org/abs/2412.05265
- **Özet:** Değer tabanlı, politika tabanlı ve model tabanlı yöntemleri kapsayan güncel, kapsamlı bir derleme. Arka planda Q-Learning'i anlatırken Sutton & Barto'nun yanında güncel genel kaynak olarak kullanılabilir.
- **Doğrulama:** arXiv özet sayfası.

---

## 3. KATMAN 2a — Gizlilik Oyunları ve Gardiyan Yapay Zekası

### 3. Gutiérrez-Sánchez et al. (2021) — RL to Evaluate the Impact of AI Changes ⭐
- **Künye:** Gutiérrez-Sánchez, P., Gómez-Martín, M. A., González-Calero, P. A., & Gómez-Martín, P. P. (2021). Reinforcement learning methods to evaluate the impact of AI changes in game design. *Proceedings of the AAAI Conference on Artificial Intelligence and Interactive Digital Entertainment, 17*(1), 10–17. https://doi.org/10.1609/aiide.v17i1.18885
- **Ne yapıyor?** Bir **gizlilik oyununda** düşman karakterlerin (davranış ağaçlarıyla yazılmış) yapay zekası değiştirildiğinde, daha önce test edilmiş seviyelerin oynanışının bozulup bozulmadığını RL ajanlarıyla otomatik olarak kontrol ediyor. Ajanların tespit ettiği değişiklikler insan test uzmanlarının gözlemleriyle örtüşüyor.
- **Bizimle ilgisi:** Yapısı bizimkine çok yakın: **kural tabanlı düşman + RL ile öğrenen oyuncu ajanı**. RL ajanının bir gizlilik seviyesini "çözebilmesi", seviye tasarımını değerlendirmenin bir aracı olarak kullanılıyor.
- **Doğrulama:** AAAI OJS sayfası. ⚠️ Ekim 2021 yayını; 5 yıllık pencerenin tam sınırında.

### 4. Al Enezi & Verbrugge (2023) — Evaluating Player Experience in Stealth Games
- **Künye:** Al Enezi, W., & Verbrugge, C. (2023). Evaluating player experience in stealth games: Dynamic guard patrol behavior study. *Proceedings of the AAAI Conference on Artificial Intelligence and Interactive Digital Entertainment, 19*(1), 175–184. https://doi.org/10.1609/aiide.v19i1.27513
- **Ne yapıyor?** Gizlilik oyunlarındaki farklı dinamik gardiyan devriye davranışlarının oyuncu deneyimine etkisini kullanıcı çalışmasıyla ölçüyor. Oyuncular davranışları zorluk ve keyif açısından ayırt edebiliyor.
- **Bizimle ilgisi:** Gardiyan davranışının oyunun zorluğunu doğrudan belirlediğini gösteriyor. Bizim Sprint 2 ölçümümüz (gardiyanla rastgele ajanın kaçış oranının %22'den %0'a düşmesi) benzer bir gözlem.
- **Doğrulama:** AAAI OJS kaydı (arama sonucu). Bağlantıyı kendin aç.

### 5. Silva (2024) — DRL & Neuroevolution in Stealth Game Problems ⭐
- **Künye (APA):** Silva, P. M. F. da. (2024). *An evaluation of deep reinforcement learning & neuroevolution in stealth game problems* [Master's dissertation, IADE – Faculdade de Design, Tecnologia e Comunicação, Universidade Europeia]. Supervisor: E. S. de Lima. Kod: https://github.com/rorix14/Thesis-Project
- **Ne yapıyor?**
  - **Amaç:** Derin öğrenmenin oyun geliştirmede, özellikle gizlilik oyunlarında **otomatik test** aracı olarak kullanılıp kullanılamayacağını araştırıyor. Gerekçe: Gizlilik seviyelerinin testi insan test uzmanlarına bağlı ve zaman alıcı.
  - **Ortam (Böl. 3.1):** Unity'de yazılmış, yukarıdan bakışlı bir "saklambaç bulmacası". Oyuncu ajanı düşmanlara görünmeden çıkışa ulaşmalı. Düşmanlar **senaryolu (kural tabanlı)**, görüş konisi ve görüş hattı var; sabit duruyor ya da önceden belirlenmiş rotada devriye geziyor. Tespit edilmek veya süre dolması başarısızlık. 10 eylem: 8 yönde hareket, "suikast" (fark edilmeden düşmanı etkisiz bırakma) ve beklemek. Ortam, Gym tarzı `reset`/`step` arayüzüne sahip.
  - **Dört seviye:** (a) tek devriyeli düşman, (b) düşmansız karmaşık labirent, (c) başlangıç ve hedefi rastgele değişen seviye (ezber yerine genellemeyi ölçmek için), (d) iki devriyeli düşmanlı karmaşık labirent (en zor).
  - **Durum:** Hedef ve oyuncu konumu, oyuncudan duvarlara 30 ışın, düşman konumları ve görüş hatlarının uç noktaları (normalize edilmiş sürekli değerler).
  - **Ödül (Böl. 4.1):** hedefe ulaşma +50, suikast +15, tespit edilme −20, diğer her adım −0.01. Bölüm başına en fazla 700 adım.
  - **Algoritmalar:** 16 algoritma, iki aile: DQN ve uzantıları (Double, Dueling, N-step, PER, Noisy, Categorical, Rainbow) ile nöroevrim (Random Search, CMA-ES, GA, NEAT ve bunların Novelty Search'lü versiyonları). Hiperparametreler elle ayarlanmış.
- **Bulgular (Böl. 5–6):**
  - Algoritmaların çoğu ilk üç seviyeyi öğrenebildi. En zor seviye (d) çoğu derin RL algoritmasını zorladı; ortalamada pozitif sonuç veren yalnızca N-step DQN, Distributional DQN ve Rainbow DQN oldu.
  - En iyiler: derin RL'de **Rainbow DQN**, nöroevrimde **GA**. Hesaplama süresinde ise nöroevrim daha hızlı (en hızlı NEAT, en yavaş Rainbow DQN).
  - Dikkat çekici gözlem: CMA-ES zor seviyede hedefe ulaşmayı bırakıp **sadece düşmanlardan kaçınmayı** öğrendi. Yazar bunu ödül yapısının keşfe izin vermemesine bağlıyor.
  - Sınırlılıklar (yazarın kendisi belirtiyor): az sayıda seviye, eksik kalmış hiperparametre ayarı, politika tabanlı yöntemlerin ve tekrarlayan ağların denenmemesi.
- **Bizimle ilgisi (çok güçlü bağlantılar):**
  1. **Ortam tasarımı neredeyse aynı:** kural tabanlı devriye gezen düşman, görüş konisi + görüş hattı, tespit = başarısızlık, Gym tarzı arayüz. Tasarım kararlarımızın literatürde bir karşılığı var.
  2. **Ödül yapısı benzer:** Biz de hedef için pozitif, tespit için negatif, adım başına küçük negatif ödül kullanıyoruz. Yazar ödül yapısının Gutiérrez-Sánchez et al. (2021) ile benzer olduğunu belirtiyor; bu iki kaynak birbirini destekliyor.
  3. **CMA-ES gözlemi = bizim Sprint 2 riskimiz:** "Düşmandan kaçınmayı öğrenip hedefi bırakmak", bizim gardiyanlı ortamda rastgele ajanın hazineye neredeyse hiç ulaşamaması gözlemimizle aynı problem (seyrek ödül + güçlü ceza). Raporda Sprint 3 riskini anlatırken bu bulguya atıf yapılabilir.
  4. **Fark ve katkımız:** Silva derin RL ve sürekli durum kullanıyor; biz ayrık ızgarada **tablo tabanlı** Q-Learning ve SARSA kullanıyoruz (yorumlanabilir Q-tablosu, ısı haritası). Ayrıca bizim gardiyanımız **reaktif ve stokastik** (duyma, şüphe, araştırma); Silva'nın düşmanları sabit durur ya da önceden belirlenmiş rotada yürür; görüldüğü anda bölüm biter, duyma, şüphe ya da araştırma gibi tepkiler yok. Yazarın kendi önerdiği gelecek çalışmalardan biri de daha çeşitli gizlilik senaryoları.
- **Doğrulama:** ✅ Tezin tam metni (162 sayfa PDF) okundu: kapak, özet, içindekiler, Bölüm 3.1, 4.1, 5.1, 5.3 ve 6. Bilgiler doğrudan metinden alındı.
- **Not:** Aramada aynı çalışmanın 2026'da *IEEE Access*'te yayımlandığına dair bir kayıt görülmüştü; tezde buna dair bir bilgi yok ve doğrulanamadı. Tezi kaynak olarak göstermek yeterli.

### 6. Xu & Verbrugge (2025) — Generic Guard AI in Stealth Game ⭐
- **Künye:** Xu, K., & Verbrugge, C. (2025). Generic guard AI in stealth game with composite potential fields. *Proceedings of the AAAI Conference on Artificial Intelligence and Interactive Digital Entertainment, 21*(1), 153–162. https://doi.org/10.1609/aiide.v21i1.36819
- **Ne yapıyor?** Eğitim gerektirmeyen, açıklanabilir bir gardiyan yapay zekası öneriyor: Bilgi, güven ve bağlantı haritalarını birleştiren bir "potansiyel alan" sayesinde gardiyan alanı verimli devriye ediyor ve oyuncuyu takip ediyor. Beş haritada klasik yöntemlerden iyi sonuç veriyor. Öğrenme tabanlı gardiyanların yorumlanamamasının tasarımcılar için sorun olduğunu vurguluyor.
- **Bizimle ilgisi:** (1) Gardiyanı neden **kural tabanlı** (FSM) tuttuğumuzun güncel gerekçesi. (2) Yorumlanabilirlik vurgusu, tablo tabanlı Q-Learning tercihimizi destekliyor: Q-tablosu ısı haritası olarak doğrudan incelenebilir.
- **Doğrulama:** arXiv özet sayfası + AAAI OJS sayfası.

---

## 4. KATMAN 2b — Gizli Seyir, Tespitten Kaçınma ve Takip–Kaçış

### 7. Hossain et al. (2024) — EnCoMP: Covert Maneuver Planning ⭐
- **Künye:** Hossain, J., Faridee, A.-Z., Roy, N., Freeman, J., Gregory, T., & Trout, T. T. (2024). EnCoMP: Enhanced covert maneuver planning with adaptive threat-aware visibility estimation using offline reinforcement learning. *arXiv:2403.20016*. https://arxiv.org/abs/2403.20016
- **Ne yapıyor?** Bir robotun dış ortamda doğal siperleri kullanarak tehditlere görünmeden hedefe ulaşmasını öğreniyor. Tehditlerin görüş alanını olasılıksal olarak modelliyor ve **Conservative Q-Learning (CQL)** ile (Q-Learning ailesinden bir offline RL yöntemi) bir politika eğitiyor. Gerçek robotta %95 başarı ve %10.5 tehdit maruziyeti raporluyor.
- **Bizimle ilgisi:** Problemin özü **birebir aynı**: görüş alanına girmeden hedefe ulaşmak; olasılıksal görülme modeli (bizim mesafe ve gölgeye bağlı görülme olasılığımız) ve Q-tabanlı öğrenme. Gizlilik problemlerinin oyunların ötesinde, robotikte de gerçek bir uygulama alanı olduğunu gösteriyor.
- **Doğrulama:** arXiv özet sayfası ("under review", henüz yayımlanmamış ön baskı).

### 8. Wu et al. (2024) — Diffusion-RL in Multi-agent Adversarial Games
- **Künye:** Wu, Z., Ye, S., Natarajan, M., & Gombolay, M. C. (2024). Diffusion-reinforcement learning hierarchical motion planning in multi-agent adversarial games. *arXiv:2403.10794*. https://arxiv.org/abs/2403.10794
- **Ne yapıyor?** Kısmen gözlemlenebilir bir takip–kaçış oyununda kaçan ajan için iki seviyeli bir planlayıcı öneriyor: Difüzyon modeli genel rotayı planlıyor, RL politikası ne zaman kaçınma manevrası yapılacağına karar veriyor. Tespit edilmede %77, hedefe ulaşmada %47 iyileşme raporluyor.
- **Bizimle ilgisi:** Tespit edilmeden hedefe ulaşma problemi; ayrıca **kısmi gözlemlenebilirliği** ele alıyor. Bizim "tam gözlemlenebilirlik" kararımızın sınırlılığını tartışırken referans.
- **Doğrulama:** arXiv özet sayfası (IEEE RA-L'ye gönderilmiş).

### (Yedek) Hossain et al. (2023) — CoverNav
- **Künye:** Hossain, J., Faridee, A.-Z., Roy, N., Basak, A., & Asher, D. E. (2023). CoverNav: Cover following navigation planning in unstructured outdoor environment with deep reinforcement learning. *arXiv:2308.06594*. https://arxiv.org/abs/2308.06594
- **Özet:** İnsansız kara aracının gözlemcilere görünmeden hedefe gitmesi; gözlemci fark edilince kaya, ağaç gibi engellerin arkasına saklanmayı derin RL ile öğreniyor. EnCoMP'nin öncülü.
- **Doğrulama:** arXiv özet sayfası.

### (Yedek) Chauhan et al. (2025) — HAVEN
- **Künye:** Chauhan, M., Conover, D., & Bera, A. (2025). HAVEN: Hierarchical adversary-aware visibility-enabled navigation with cover utilization using deep transformer Q-networks. *arXiv:2512.00592*. https://arxiv.org/abs/2512.00592
- **Özet:** Kısmi gözlemlenebilir ortamda Transformer tabanlı bir **Q-ağı** ile alt hedef seçiyor; görünür olmayı cezalandırıp siper kullanmayı ödüllendiriyor. Hafızasız RL yöntemlerinin gizli tehditler karşısında başarısız olduğunu gösteriyor.
- **Bizimle ilgisi:** "Görünür olma cezası" bizim −20 şüphe cezamızla aynı fikir. Hafıza tartışması da bizim tam gözlemlenebilirlik kararımızla ilgili.
- **Doğrulama:** arXiv özet sayfası.

### (Yedek) Yang et al. (2026) — Review of RL for Pursuit-Evasion Games
- **Künye:** Yang, K., Shen, A., Xu, N., Deng, F., Lu, M., & Chen, C. (2026). A review of reinforcement learning approaches for pursuit-evasion games. *Chinese Journal of Aeronautics, 39*(6), 103940. https://doi.org/10.1016/j.cja.2025.103940
- **Özet:** Takip–kaçış oyunları için RL yöntemlerini sınıflandıran en güncel derleme. Problemimizin daha geniş bir araştırma ailesinin parçası olduğunu tek cümleyle göstermek için kullanılabilir.
- **Doğrulama:** BIT yayın kayıt sayfası.

---

## 5. KATMAN 3 — Yöntem Tercihlerimizin Gerekçeleri

### 9. Zhong (2024) — Q-learning vs SARSA on Cliff Walking ⭐
- **Künye:** Zhong, L. (2024). Comparison of Q-learning and SARSA reinforcement learning models on cliff walking problem. In *Proceedings of the 2023 International Conference on Data Science, Advanced Algorithm and Intelligent Computing (DAI 2023)* (pp. 207–213). Atlantis Press. https://doi.org/10.2991/978-94-6463-370-2_23
- **Ne yapıyor?** İki algoritmayı uçurum yürüyüşü ızgarasında karşılaştırıyor: SARSA uçurumdan uzak, güvenli ama uzun yolu seçiyor; Q-Learning uçuruma yakın, kısa ama dalgalı yolu seçiyor. Yazar sınırlılık olarak yalnızca basit bir ızgara ve ε-greedy kullanıldığını belirtiyor.
- **Bizimle ilgisi:** Sprint 5'teki **Q-Learning vs SARSA** deneyimizin doğrudan referansı. Bizim ortamımızda "uçurum" = gardiyanın görüş alanı, ve bu uçurum **hareket ediyor ve olasılıksal**. Yazarın belirttiği sınırlılığı bu şekilde genişletiyoruz.
- **Doğrulama:** Atlantis Press sayfası.

### 10. Ladosz et al. (2022) — Exploration in Deep RL: A Survey
- **Künye:** Ladosz, P., Weng, L., Kim, M., & Oh, H. (2022). Exploration in deep reinforcement learning: A survey. *Information Fusion, 85*, 1–22. https://doi.org/10.1016/j.inffus.2022.03.003
- **Ne yapıyor?** Özellikle **seyrek ödüllü** problemler için keşif yöntemlerini yedi kategoride (yenilik ödülü, davranış çeşitliliği, hedef tabanlı, olasılıksal, taklit tabanlı, güvenli, rastgele) sınıflandırıp karşılaştırıyor.
- **Bizimle ilgisi:** (1) ε-greedy'nin "rastgele tabanlı" keşif kategorisindeki yeri. (2) Sprint 1–2'de ölçtüğümüz **seyrek ödül** problemi (rastgele ajan hazineye neredeyse hiç ulaşamıyor) bu derlemenin ana konusu.
- **Doğrulama:** arXiv özet sayfası + DOI.

### 11. Ibrahim et al. (2024) — Reward Engineering and Shaping
- **Künye:** Ibrahim, S., Mostafa, M., Jnadi, A., Salloum, H., & Osinenko, P. (2024). Comprehensive overview of reward engineering and shaping in advancing reinforcement learning applications. *arXiv:2408.10215*. https://arxiv.org/abs/2408.10215
- **Ne yapıyor?** Ödül mühendisliği (doğru hedefi tanımlamak) ve ödül şekillendirme (öğrenmeyi hızlandıran ek geri bildirim) yöntemlerini derliyor; seyrek ve gecikmeli ödülleri temel zorluk olarak belirtiyor.
- **Bizimle ilgisi:** Ödül tablomuzun (adım cezası, hazine ara ödülü, −20 şüphe cezası) teorik dayanağı.
- **Doğrulama:** arXiv özet sayfası. IEEE Access'te yayımlandığı belirtiliyor; bulursan dergi künyesini kullan.

### (Yedek) Wachi, Shen & Sui (2024) — Constraint Formulations in Safe RL
- **Künye:** Wachi, A., Shen, X., & Sui, Y. (2024). A survey of constraint formulations in safe reinforcement learning. In *Proceedings of IJCAI-24* (pp. 8262–8271).
- **Özet:** Tespit edilmemek aslında bir güvenlik kısıtıdır. Biz bunu ödül cezasıyla modelliyoruz; kısıtlı MDP gibi resmi yollar "gelecek çalışma" cümlesinde anılabilir.
- **Doğrulama:** IJCAI bildiri sayfası.

### (Yedek) Sharma, Dickerson & Tokekar (2022) — Interpretable DRL for Green Security Games
- **Künye:** Sharma, V. D., Dickerson, J. P., & Tokekar, P. (2022). Interpretable deep reinforcement learning for green security games with real-time information. *arXiv:2211.04987*. https://arxiv.org/abs/2211.04987
- **Özet:** Güvenlik oyunlarında derin RL kararlarının yorumlanamamasının güveni zedelediğini belirtip açıklayıcı görselleştirmeler üreten bir yöntem öneriyor. Yorumlanabilirlik argümanını desteklemek için kullanılabilir.
- **Doğrulama:** arXiv özet sayfası.

---

## 6. Zaman Penceresi Dışındaki Temel Kaynaklar

Bunlar "son 5 yıl" listesine **sayılmaz**, ama yöntem bölümünde atıf vermek gerekir. Raporda
"foundational works" olarak ayrı anılmalı.

| Kaynak | Neden gerekli |
|---|---|
| Watkins, C. J. C. H., & Dayan, P. (1992). Q-learning. *Machine Learning, 8*(3–4), 279–292. | Q-Learning'in orijinal kaynağı |
| Sutton, R. S., & Barto, A. G. (2018). *Reinforcement learning: An introduction* (2nd ed.). MIT Press. | MDP, TD öğrenme, SARSA, cliff walking |
| Russell, S., & Norvig, P. (2021). *Artificial intelligence: A modern approach* (4th ed.). Pearson. | Ajan türleri, stokastik ızgara dünyası (ders kitabı) |

Önceki listeden pencere dışında kaldığı için **çıkarılanlar**: Al Enezi & Verbrugge (2020),
Mendonça et al. (2018), Narvekar et al. (2020), Dabney et al. (2020/2021), Amin et al. (2021, sınırda).

---

## 7. Karşılaştırma Tablosu (rapora uyarlanabilir)

| Çalışma | Yıl | Problem | Yöntem | Ortam | Öğrenen taraf |
|---|---|---|---|---|---|
| Gutiérrez-Sánchez et al. | 2021 | Gizlilik seviyesi testi | RL + davranış ağaçları | Gizlilik oyunu | Oyuncu ajanı |
| Al Enezi & Verbrugge | 2023 | Gardiyan devriyesinin oyuncuya etkisi | Kullanıcı çalışması | Gizlilik prototipi | Yok |
| Silva | 2024 | Gizlilik seviyesini çözen ajan (otomatik test) | 16 algoritma: DQN ailesi + nöroevrim | Unity, sürekli durum, senaryolu devriye | Oyuncu ajanı |
| Xu & Verbrugge | 2025 | Gardiyan YZ'si | Potansiyel alanlar (eğitimsiz) | 5 harita | Yok |
| Hossain et al. | 2024 | Tehditlere görünmeden seyir | Offline RL (CQL) | Gerçek robot | Robot |
| Wu et al. | 2024 | Tespitten kaçınan ajan | Difüzyon + RL | Sürekli, kısmi gözlem | Kaçan ajan |
| Zhong | 2024 | Riskli ızgarada yol bulma | Q-Learning vs SARSA | Cliff walking (statik) | Ajan |
| **Shadow Heist** | **2026** | **Reaktif gardiyandan tespit edilmeden hırsızlık** | **Tablo tabanlı Q-Learning vs SARSA** | **Stokastik ızgara + FSM gardiyan** | **Hırsız** |

## 8. Literatürdeki Boşluk ve Projenin Katkısı (taslak fikirler)

Kendi cümlelerinle yazılacak sonuç paragrafı için fikirler:

1. **İki ayrı eğilim:** Gardiyan tarafı (Xu & Verbrugge 2025; Al Enezi & Verbrugge 2023) çoğunlukla
   **öğrenmeyen**, açıklanabilir yöntemler kullanıyor. Ajan tarafındaki güncel çalışmalar (Silva 2024;
   Hossain et al. 2024; Wu et al. 2024) ise **derin** ve yorumlanması zor modellere yöneliyor.
2. **Yorumlanabilirlik:** Tablo tabanlı Q-tablosu doğrudan incelenebilir ve ısı haritası olarak
   gösterilebilir. Bu, Xu & Verbrugge'nin ve Sharma et al.'ın vurguladığı ihtiyaçla örtüşüyor.
3. **Dinamik risk altında Q-Learning vs SARSA:** Bu karşılaştırmalar genellikle statik ortamlarda
   yapılıyor (Zhong 2024 bunu sınırlılık olarak belirtiyor). Bizim ortamımızda risk kaynağı
   hareket eden, olasılıksal algılayan bir rakip.
4. **Seyrek ödül:** Ladosz et al. (2022) ve Ibrahim et al. (2024) seyrek ödülü temel zorluk olarak
   görüyor. Bizim ilk ölçümlerimiz (rastgele ajanın hazineye ulaşma oranı gardiyanla %2'ye düşüyor)
   bu zorluğun projemizde de var olduğunu somut olarak gösteriyor.

---

## 9. Raporun "Proje Hakkında" Kısmı İçin Hazır Malzeme

| Rapor ihtiyacı | Kaynak |
|---|---|
| Amaç / problem tanımı | `docs/PROJECT_PLAN.md` §1 |
| MDP formülasyonu (durum, eylem, ödül) | `docs/PROJECT_PLAN.md` §2, `concepts/02`, `concepts/03` |
| Algoritma | `docs/PROJECT_PLAN.md` §3, `concepts/01` |
| Araçlar | `docs/PROJECT_PLAN.md` §4 (Python, NumPy, FastAPI, Three.js, Matplotlib, pytest) |
| Mimari | `docs/PROJECT_PLAN.md` §5 |
| İlerleme durumu | Sprint günlükleri (Sprint 0–2 tamamlandı) + rastgele ajan ölçümleri |

### Genel akış şeması (taslak)

```mermaid
flowchart TD
    A[Load map: maps/*.txt] --> B[Reset environment]
    B --> C{Training episode}
    C --> D[Observe state: thief, treasure, guard]
    D --> E[Select action with ε-greedy]
    E --> F[Environment step: slip, movement]
    F --> G[Guard perceives: vision / hearing / suspicion]
    G --> H[Guard moves]
    H --> I[Compute reward]
    I --> J[Update Q-table]
    J --> K{Episode over?<br/>escape / alarm / caught / timeout}
    K -- No --> D
    K -- Yes --> L[Decay ε, log metrics]
    L --> M{All episodes done?}
    M -- No --> B
    M -- Yes --> N[Evaluate greedy policy: 1000 episodes]
    N --> O[Web UI: live training, value heatmap]
    N --> P[Experiments: Q-Learning vs SARSA, map scaling]
```
