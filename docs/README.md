# 📚 Shadow Heist — Dokümantasyon

Bu klasör, projenin **raporu ve sunumu için ham madde** niteliğindedir. Her sprintte büyür.

## Dizin

| Dosya / Klasör | İçerik |
|---|---|
| [PROJECT_PLAN.md](PROJECT_PLAN.md) | Problem tanımı, MDP tasarımı, mimari, sprint planı ve alınan kararlar |
| [AI_DEVELOPER_INSTRUCTIONS.md](AI_DEVELOPER_INSTRUCTIONS.md) | Geliştirme ve çalışma kuralları |
| [concepts/](concepts/) | Pekiştirmeli öğrenme kavram notları (sezgi + formül + projedeki karşılığı) |
| [sprints/](sprints/) | Sprint günlükleri: ne yapıldı, neden, nasıl doğrulandı |
| [literature/](literature/) | Part 1 raporu: literatür notları ve rapor yapı planı |

### Kavram notları

| # | Not | Rapordaki yeri |
|---|---|---|
| 01 | [Pekiştirmeli Öğrenmenin Temelleri](concepts/01-rl-fundamentals.md) | Arka Plan / Literatür |
| 02 | [Ortam Tasarımı: Geçişler, Bölümler ve Ödüller](concepts/02-environment-and-rewards.md) | Yöntem / Ortam ve MDP |
| 03 | [Reaktif Gardiyan, Algı Modeli ve Gözlemlenebilirlik](concepts/03-reactive-guard-and-observability.md) | Yöntem / Rakip Modeli; Tartışma |
| 04 | [Q-Learning: Güncelleme Kuralı, Keşif ve Durum Kodlaması](concepts/04-q-learning.md) | Yöntem / Öğrenme Algoritmaları |

### Sprint günlükleri

| Sprint | Günlük | Durum |
|---|---|---|
| 0 | [Proje İskeleti](sprints/sprint-0.md) | ✅ |
| 1 | [Ortam Çekirdeği](sprints/sprint-1.md) | ✅ |
| 2 | [Reaktif Gardiyan](sprints/sprint-2.md) | ✅ |
| 3a | [Q-Learning Ajanı ve Eğitim](sprints/sprint-3a.md) | ✅ |
| 3b | [Öğrenmeyi İzleme Altyapısı](sprints/sprint-3b.md) | ✅ |
| 4a | [Arayüz Tasarım Görüşmesi](sprints/sprint-4a-design.md) · [tel kafes](sprints/sprint-4a-wireframes.html) · [palet önizlemesi](sprints/sprint-4a-palettes.html) | ✅ |
| 4a-1 | [Sunucu Temeli ve Episode Viewer](sprints/sprint-4a-1.md) | ✅ |
| 4a-2 | [Trained Agent ve Human Modları](sprints/sprint-4a-2.md) | ✅ |
| 4a-3 | [Live Training](sprints/sprint-4a-3.md) | ✅ |
| 4b | [Görsel Cila](sprints/sprint-4b.md) | ✅ |
| 4c | [Oyun Görünümü](sprints/sprint-4c.md) | ✅ |
| 5 | [Deneyler ve Analiz](sprints/sprint-5.md) | ✅ |
| 6 | [Görmediği Haritada Oynayan Ajan (DQN)](sprints/sprint-6.md) | ✅ |
| 4d | [Sade Arayüz ve Açık Mod](sprints/sprint-4d.md) | ✅ |
| 4e | [Aşamaları Karşılaştırma ve Gerçekçi Görünüm](sprints/sprint-4e.md) | ✅ |

## Rapora Eşleme (taslak)

Akademik bir proje raporunun tipik bölümleri ve bu klasörde nereden besleneceği:

| Rapor bölümü | Kaynak |
|---|---|
| 1. Giriş ve Problem Tanımı | `PROJECT_PLAN.md` §1 |
| 2. Arka Plan (RL, MDP, Q-Learning, SARSA) | `concepts/` |
| 3. Yöntem: Ortam ve MDP Formülasyonu | `PROJECT_PLAN.md` §2, `sprints/sprint-1.md`, `sprint-2.md` |
| 4. Yöntem: Öğrenme Algoritmaları | `PROJECT_PLAN.md` §3, `sprints/sprint-3.md` |
| 5. Uygulama ve Sistem Mimarisi | `PROJECT_PLAN.md` §4–5, tüm sprint günlükleri |
| 6. Deneyler ve Sonuçlar | `sprints/sprint-5.md`, `results/` |
| 7. Tartışma ve Sınırlılıklar | Sprint günlüklerindeki "Karşılaşılan sorunlar" bölümleri |
| 8. Sonuç | — |
