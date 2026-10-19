# Sprint 0 — Proje İskeleti

> **Tarih:** 19.10.2026
> **Durum:** ✅ Tamamlandı
> **Rapordaki yeri:** Uygulama → Geliştirme Ortamı ve Araçlar

## Hedef

Kod yazmaya başlamadan önce tekrarlanabilir bir geliştirme ortamı, test ve kod kalitesi altyapısı
ve sürüm kontrolü kurmak.

## Yapılanlar

| Bileşen | Açıklama |
|---|---|
| Sanal ortam (`.venv`) | Python 3.12.10 ile projeye özel, izole paket ortamı |
| `pyproject.toml` | Bağımlılıklar, paket tanımı, pytest ve ruff ayarları — **tek yapılandırma kaynağı** |
| Paket iskeleti | `src/shadow_heist/` altında `env`, `agents`, `training`, `viz`, `server`, `cli` alt paketleri |
| Duman testi | `tests/test_package.py`: paket ve tüm alt paketlerin içe aktarılabildiğini doğrular |
| `.gitignore` | Sanal ortam, önbellekler, eğitim çıktıları (`models/`, `results/`) hariç tutulur |
| Git | Depo başlatıldı, ilk commit: `chore: initialize project structure` |
| Dokümantasyon | `README.md`, `docs/` klasörü (plan, kavram notları, sprint günlükleri) |

### Bağımlılıklar

| Paket | Kullanım amacı |
|---|---|
| `numpy` | Q-tablosu hesapları ve **merkezi rastgele sayı üretimi** (`np.random.Generator`) |
| `matplotlib` | Rapor ve sunum grafikleri |
| `fastapi`, `uvicorn` | Web arayüzünü besleyen sunucu ve WebSocket |
| `pytest`, `httpx` *(dev)* | Birim testleri ve sunucu testleri |
| `ruff` *(dev)* | Lint ve kod biçimlendirme |

## Teknik Kararlar ve Gerekçeleri

**1. Sanal ortam:** Projenin bağımlılıkları sistem Python'undan ayrılır. Başka bir projenin farklı
NumPy sürümü bu projeyi bozamaz, proje de başka bir bilgisayarda aynı şekilde kurulabilir.

**2. `requirements.txt` yerine yalnızca `pyproject.toml`:** Bağımlılıkları iki dosyada tutmak,
zamanla birbirinden kopmalarına yol açar. Modern Python standardı (PEP 621) olan `pyproject.toml`,
bağımlılıkları ve araç ayarlarını tek yerde toplar. Kurulum tek komuttur: `pip install -e ".[dev]"`.

**3. `src/` düzeni ve düzenlenebilir (editable) kurulum:** Kod `src/shadow_heist/` altında durur
ve `-e` bayrağıyla kurulur. Testler, kodu klasör yolundan değil **kurulu paket** olarak içe aktarır.
Bu, "bende çalışıyor ama kurulunca çalışmıyor" türü hataları erken yakalar. `-e` sayesinde kodda
yapılan değişiklikler yeniden kurulum gerekmeden anında geçerli olur.

**4. Ruff kural setleri:** `E`/`F` (temel hatalar, kullanılmayan importlar), `I` (import sırası),
`B` (bugbear: değiştirilebilir varsayılan argüman gibi sık hatalar), `UP` (modern sözdizimi),
`SIM` (gereksiz karmaşıklık). Satır uzunluğu sınırı 100.

**5. Eğitim çıktıları git dışında:** `models/` ve `results/` içerikleri **yeniden üretilebilir**
çıktılardır (aynı seed ve komutla tekrar oluşur) ve büyük olabilirler. Depoda kaynak kod tutulur,
üretilen dosyalar tutulmaz. Klasörlerin kendisi `.gitkeep` ile korunur.

**6. Duman testi (smoke test):** İçi boş bir projede bile test altyapısının gerçekten çalıştığını
kanıtlar. Ayrıca her alt paketin sorumluluğunu anlatan bir açıklaması (docstring) olmasını zorunlu
tutar.

## Doğrulama

| Kontrol | Sonuç |
|---|---|
| `pytest` | ✅ 7/7 test geçti |
| `ruff check .` | ✅ Hata yok |
| `ruff format --check .` | ✅ Tüm dosyalar biçimli |

## Karşılaşılan Sorunlar

- **Ruff E501:** Paket açıklamasının ilk satırı 101 karakterdi (sınır 100). Açıklama, özet satırı
  ve gövde olarak ikiye bölündü. Bu ayrım PEP 257 docstring geleneğine de uygundur.
- **Git CRLF uyarıları:** Windows'ta git, satır sonlarını (LF ↔ CRLF) otomatik dönüştürdüğünü
  bildiriyor. Bu bir hata değil, bilgilendirme. Kodun davranışını etkilemiyor.
