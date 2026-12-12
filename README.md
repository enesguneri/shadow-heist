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

## Sonuçlar

Keşif kapalıyken kaçış oranı (1.000 bölüm; öğrenen ajanlarda 5 seed'in ortalaması ± standart sapması):

| Ajan | level_01 (8×8) | level_02 (12×12) |
|---|---|---|
| **Q-learning** | **%94,8 ± 0,9** | **%96,7 ± 1,6** |
| SARSA | %92,1 ± 3,1 | %96,4 ± 1,6 |
| En kısa yol (gardiyanı yok sayar) | %19,9 | %21,0 |
| Rastgele | %0,1 | %0,0 |

![Öğrenme eğrileri](results/algorithms/learning_curves.png)

- Q-learning ile SARSA arasında belirgin bir fark görülmedi.
- **Durum kodlaması:** gardiyanın tam konumunu tutmak küçük haritada, kovalanmış göreli konum büyük haritada daha iyi.
- **Harita boyutu:** gardiyansız oyunda harita büyüdükçe ilk kaçış için gereken deneyim hızla artıyor. Gardiyanlı oyunda ise
  büyük harita saklanacak yer bıraktığı için daha kolay.

### Görmediği haritada

Q-tablosu yalnızca eğitildiği haritayı bilir. Haritadan bağımsız bir bakış ve sinir ağı (DQN, NumPy ile elle yazıldı) ile ajan,
eğitimde hiç görmediği 20 müzede **%71,4 ± 1,9** oranında kaçıyor (ezberleyen tablo %0, aynı bakışla tablo %41,3).

![Görülmemiş haritalar](results/generalization/unseen_maps.png)

Deneylerin tamamı, grafikler ve yorumlar: [sprint-5.md](docs/sprints/sprint-5.md), [sprint-6.md](docs/sprints/sprint-6.md). Yeniden üretmek için:

```bash
python -m shadow_heist.cli.experiments run all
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
| 4c | Oyun görünümü (karakterler, müze) | ✅ |
| 5 | Deneyler ve grafikler | ✅ |
| 6 | Görmediği haritada oynayan ajan (DQN) | ✅ |
| 4d | Sade arayüz ve açık mod | ✅ |
| 4e | Eğitim aşamalarını karşılaştırma, gerçekçi dokular | ✅ |
| – | Rapor ve sunum | ⏳ |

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

Tarayıcıda `http://127.0.0.1:8000` açılır (yalnızca bu bilgisayardan erişilebilir). *Train* sekmesinde eğitim
tarayıcıdan başlatılıp öğrenirken izlenir (Watch / Sample / Full speed); sonuç `train` komutuyla aynı klasöre yazılır. *Episodes* sekmesinde
`models/` altındaki bitmiş eğitimlerin herhangi bir bölümü kontrol noktasından yeniden üretilip 3D sahnede oynatılır;
*Compare training stages* düğmesi eğitimin dört anındaki ajanı (başlangıç, %10, %30, son) aynı bölümde yan yana oynatır.
*Watch* sekmesinde Q-learning, DQN, Shortest path ve Random ajanları aynı seed ile, istenirse hiç görülmemiş bir müzede
karşılaştırılır; *Play* sekmesinde hırsız klavyeyle (oklar / WASD, Space = bekle) oynanır ve istenirse eğitilmiş ajanın
tavsiyesi görülür. Üst çubuktaki ☀ / ☾ düğmesi açık ve koyu tema arasında geçer (seçim hatırlanır).
İnternet gerekmez: Three.js 0.187.0 (MIT) ve IBM Plex yazı tipleri (OFL) `web/vendor/` altında, lisanslarıyla birlikte.
`web/assets/textures/` altındaki zemin, duvar ve kumaş dokuları ile tablolar Antigravity CLI ile üretilmiş özgün görsellerdir.
