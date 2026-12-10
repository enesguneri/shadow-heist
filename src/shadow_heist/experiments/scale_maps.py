"""Ölçeklenme deneyinin rastgele haritaları (Sprint 5c).

Üç boyutta da aynı kurallar geçerlidir: giriş sol üst, hazine sağ alt köşede; gardiyan ortadan
başlar ve iç alanın çeyrek noktalarındaki dört köşeyi dolaşır; iç alanın %18'i duvar, zeminin
%18'i gölgedir. Haritalar zorluğuna bakılarak seçilmez: her boyutta 0–4 numaralı
üretimler kullanılır.

Yeniden üretmek için:  python -m shadow_heist.experiments.scale_maps
"""

import numpy as np

from shadow_heist.env.grid_map import MAPS_DIR

SIZES = (8, 12, 16)
MAP_NUMBERS = (0, 1, 2, 3, 4)
DENSITY = 0.18
MAX_TRIES = 5000


def level_name(size: int, number: int) -> str:
    # Alt klasörde durur: Live training formundaki harita listesine karışmaz.
    return f"scale/scale_{size:02d}_{number}"


def _connected(tiles: np.ndarray) -> bool:
    """Tüm zemin hücrelerine girişten ulaşılabiliyor mu?"""
    seen, stack = {(1, 1)}, [(1, 1)]
    while stack:
        r, c = stack.pop()
        for cell in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
            if tiles[cell] != "#" and cell not in seen:
                seen.add(cell)
                stack.append(cell)
    return len(seen) == int((tiles != "#").sum())


def generate(size: int, number: int) -> str:
    """Harita metni. Aynı (boyut, numara) her zaman aynı haritayı verir."""
    rng = np.random.default_rng(number)
    n = size - 2
    near, far, middle = 1 + round((n - 1) * 0.25), 1 + round((n - 1) * 0.75), size // 2
    tiles = np.full((size, size), "#")
    tiles[1:-1, 1:-1] = "."
    objects = {
        (1, 1): "E",
        (n, n): "T",
        (middle, middle): "G",
        (near, near): "1",
        (near, far): "2",
        (far, far): "3",
        (far, near): "4",
    }
    reserved = set(objects) | {(1, 2), (2, 1), (n, n - 1), (n - 1, n)}

    def random_pair() -> list[tuple[int, int]]:
        """Yan yana iki hücre (yatay ya da dikey)."""
        r, c = (int(v) for v in rng.integers(1, n + 1, 2))
        dr, dc = ((0, 1), (1, 0))[rng.integers(2)]
        return [(r, c), (r + dr, c + dc)]

    walls = round(DENSITY * n * n)
    for _ in range(MAX_TRIES):
        if int((tiles[1:-1, 1:-1] == "#").sum()) >= walls:
            break
        pair = random_pair()
        if any(cell in reserved or max(cell) > n or tiles[cell] != "." for cell in pair):
            continue
        for cell in pair:
            tiles[cell] = "#"
        if not _connected(tiles):
            for cell in pair:
                tiles[cell] = "."

    shadows = round(DENSITY * int((tiles != "#").sum()))
    placed = 0
    for _ in range(MAX_TRIES):
        if placed >= shadows:
            break
        for cell in random_pair():
            if placed < shadows and cell not in objects and tiles[cell] == ".":
                tiles[cell] = "~"
                placed += 1

    for cell, symbol in objects.items():
        tiles[cell] = symbol
    return "\n".join("".join(row) for row in tiles) + "\n"


def main() -> None:
    (MAPS_DIR / "scale").mkdir(exist_ok=True)
    for size in SIZES:
        for number in MAP_NUMBERS:
            path = MAPS_DIR / f"{level_name(size, number)}.txt"
            path.write_text(generate(size, number), encoding="utf-8")


if __name__ == "__main__":
    main()
