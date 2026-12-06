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
node --test "web/tests/*.test.js"
```

## Proje Durumu

| Sprint | İçerik | Durum |
|---|---|---|
| 0 | Proje iskeleti | ✅ |
| 1 | Ortam çekirdeği | ✅ |
| 2 | Reaktif gardiyan | ✅ |
| 3a | Q-Learning ajanı ve eğitim | ✅ |
| 3b | Öğrenmeyi izleme altyapısı | ✅ |
| 4a-1 | Sunucu temeli + Episode viewer | ✅ |
| 4a-2 | Trained agent + Human modları | ✅ |
| 4a-3 | Live training | ✅ |
| 4b | Görsel cila | ✅ |
| 5 | Deneyler, rapor ve sunum | ⏳ |

## Eğitim ve Değerlendirme

```bash
python -m shadow_heist.cli.train --level level_01 --episodes 20000 --seed 0
python -m shadow_heist.cli.evaluate --run level_01_seed0
python -m shadow_heist.cli.replay --run models/level_01_seed0 --first escaped
```

## Web Arayüzü

```bash
python -m shadow_heist.cli.serve --open
```

Tarayıcıda `http://127.0.0.1:8000` açılır (yalnızca bu bilgisayardan erişilebilir). *Live training* sekmesinde eğitim
tarayıcıdan başlatılıp öğrenirken izlenir (Watch / Sample / Full speed); sonuç `train` komutuyla aynı klasöre yazılır. *Episode viewer* sekmesinde
`models/` altındaki bitmiş eğitimlerin herhangi bir bölümü kontrol noktasından yeniden üretilip 3D sahnede oynatılır.
*Trained agent* sekmesinde Q-learning, Shortest path ve Random ajanları aynı seed ile karşılaştırılır; *Human* sekmesinde
hırsız klavyeyle (oklar / WASD, Space = bekle) oynanır ve istenirse eğitilmiş ajanın tavsiyesi görülür.
İnternet gerekmez: Three.js 0.187.0 (MIT) ve IBM Plex yazı tipleri (OFL) `web/vendor/` altında, lisanslarıyla birlikte.
