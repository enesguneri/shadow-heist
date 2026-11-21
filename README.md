# 🕵️ Shadow Heist

**Stealth Game with Q-Learning: Stealing an Object Undetected from a Reactive Security Guard**

*Introduction to Artificial Intelligence* dersi projesi. Izgara tabanlı bir müzede hırsız ajan,
reaktif ve stokastik bir güvenlik görevlisine yakalanmadan hazineyi çalıp kaçmayı
**Q-Learning** ile deneme-yanılma yoluyla öğrenir.

> 🚧 Proje geliştirme aşamasındadır. Ayrıntılı tasarım ve sprint planı için: [docs/PROJECT_PLAN.md](docs/PROJECT_PLAN.md)
>
> Kavram notları ve sprint günlükleri: [docs/](docs/README.md)

## Kurulum

Python 3.12 gerektirir.

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows (macOS/Linux: source .venv/bin/activate)
pip install -e ".[dev]"
```

## Testler ve Kod Kalitesi

```bash
pytest
ruff check .
```

## Proje Durumu

| Sprint | İçerik | Durum |
|---|---|---|
| 0 | Proje iskeleti | ✅ |
| 1 | Ortam çekirdeği | ✅ |
| 2 | Reaktif gardiyan | ✅ |
| 3a | Q-Learning ajanı ve eğitim | ✅ |
| 3b | Öğrenmeyi izleme altyapısı | ✅ |
| 4a | Sunucu ve işlevsel web arayüzü | ⏳ |
| 4b | Görsel cila | ⏳ |
| 5 | Deneyler, rapor ve sunum | ⏳ |

## Eğitim ve Değerlendirme

```bash
python -m shadow_heist.cli.train --level level_01 --episodes 20000 --seed 0
python -m shadow_heist.cli.evaluate --model models/level_01_seed0/q_final.npz --level level_01
python -m shadow_heist.cli.replay --run models/level_01_seed0 --first escaped
```
