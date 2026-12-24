from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps


HERE = Path(__file__).resolve().parent
ASSETS = HERE / "assets"
SIZE = (1296, 1368)


def _cover(image: Image.Image, size: tuple[int, int]) -> Image.Image:
    return ImageOps.fit(
        image.convert("RGB"),
        size,
        method=Image.Resampling.LANCZOS,
        centering=(0.5, 0.5),
    )


def _write_lake_mask() -> None:
    mask = Image.new("L", SIZE, 0)
    draw = ImageDraw.Draw(mask)
    width, height = SIZE
    shore = [
        (0.0, 0.635),
        (0.18, 0.64),
        (0.33, 0.65),
        (0.43, 0.665),
        (0.53, 0.70),
        (0.62, 0.735),
        (0.72, 0.77),
        (0.83, 0.80),
        (1.0, 0.825),
        (1.0, 1.0),
        (0.0, 1.0),
    ]
    draw.polygon(
        [(round(x * (width - 1)), round(y * (height - 1))) for x, y in shore],
        fill=255,
    )
    mask.filter(ImageFilter.GaussianBlur(5.5)).save(ASSETS / "lake-mask.png")


def _cloud_noise(rng: np.random.Generator, size: tuple[int, int]) -> np.ndarray:
    width, height = size
    scales = ((22, 7, 0.50), (48, 13, 0.32), (96, 24, 0.18))
    field = np.zeros((height, width), dtype=np.float32)
    for nx, ny, weight in scales:
        small = rng.random((ny, nx), dtype=np.float32)
        layer = Image.fromarray(np.uint8(small * 255)).resize(
            size,
            Image.Resampling.BICUBIC,
        )
        field += np.asarray(layer, dtype=np.float32) / 255.0 * weight
    low, high = float(field.min()), float(field.max())
    return (field - low) / max(1e-6, high - low)


def _write_mist() -> None:
    width, height = SIZE
    rng = np.random.default_rng(3419)
    noise = _cloud_noise(rng, SIZE)
    y = np.linspace(0.0, 1.0, height, dtype=np.float32)[:, None]
    x = np.linspace(0.0, 1.0, width, dtype=np.float32)[None, :]
    center_a = 0.405 + 0.028 * np.sin(x * 8.0)
    center_b = 0.495 + 0.032 * np.sin(x * 5.0 + 1.3)
    band_a = np.exp(-0.5 * ((y - center_a) / 0.024) ** 2)
    band_b = np.exp(-0.5 * ((y - center_b) / 0.021) ** 2)
    density = np.maximum(band_a * 0.68, band_b * 0.52)
    alpha = np.clip((noise - 0.25) / 0.7, 0.0, 1.0) * density
    alpha = np.asarray(alpha * 138.0, dtype=np.uint8)
    rgba = np.zeros((height, width, 4), dtype=np.uint8)
    rgba[:, :, :3] = (220, 222, 216)
    rgba[:, :, 3] = alpha
    Image.fromarray(rgba, "RGBA").filter(ImageFilter.GaussianBlur(8)).save(
        ASSETS / "mist-field.png"
    )

    wisp_size = (560, 184)
    wisp_noise = _cloud_noise(rng, wisp_size)
    wx = np.linspace(0.0, 1.0, wisp_size[0], dtype=np.float32)[None, :]
    wy = np.linspace(0.0, 1.0, wisp_size[1], dtype=np.float32)[:, None]
    envelope = np.exp(
        -0.5 * ((wy - (0.50 + 0.11 * np.sin(wx * 7.0))) / 0.27) ** 2
    )
    wisp_alpha = np.clip((wisp_noise - 0.26) / 0.66, 0.0, 1.0) * envelope
    wisp_alpha = np.asarray(wisp_alpha * 220.0, dtype=np.uint8)
    wisp = np.zeros((wisp_size[1], wisp_size[0], 4), dtype=np.uint8)
    wisp[:, :, :3] = (225, 228, 221)
    wisp[:, :, 3] = wisp_alpha
    Image.fromarray(wisp, "RGBA").filter(ImageFilter.GaussianBlur(3)).save(
        ASSETS / "fog-wisp.png"
    )


def _write_leaf() -> None:
    image = Image.new("RGBA", (96, 48), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    draw.polygon(
        [(4, 25), (22, 11), (47, 5), (72, 13), (91, 24), (71, 37), (47, 43), (22, 37)],
        fill=(191, 157, 73, 224),
    )
    draw.line((7, 25, 87, 24), fill=(113, 101, 57, 224), width=2)
    for end in ((28, 13), (42, 9), (57, 10), (72, 15), (28, 35), (43, 39), (58, 38), (72, 33)):
        draw.line((48, 24, *end), fill=(133, 119, 68, 160), width=1)
    image.filter(ImageFilter.GaussianBlur(0.35)).save(ASSETS / "leaf-sprite.png")


def _write_boat_cutout() -> None:
    source = Image.open(ASSETS / "shikara-source.jpg").convert("RGB")
    mask = Image.new("L", source.size, 0)
    draw = ImageDraw.Draw(mask)
    outline = [
        (158, 430), (218, 430), (297, 435), (331, 427), (338, 401),
        (341, 374), (356, 369), (377, 377), (389, 402), (432, 409),
        (462, 400), (473, 379), (487, 360), (510, 349), (536, 350),
        (560, 365), (577, 392), (609, 409), (662, 413), (709, 413),
        (738, 406), (750, 382), (763, 367), (784, 366), (800, 380),
        (807, 396), (828, 402), (868, 398), (913, 390), (950, 390),
        (965, 402), (937, 418), (899, 431), (854, 443), (806, 451),
        (748, 458), (685, 463), (615, 462), (541, 459), (475, 455),
        (409, 450), (347, 447), (280, 443), (216, 438),
    ]
    draw.polygon(outline, fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(1.0))
    box = (145, 330, 976, 475)
    sprite = source.crop(box).convert("RGBA")
    sprite.putalpha(mask.crop(box))
    sprite.save(ASSETS / "boat-cutout.png")


def main() -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    photo = _cover(Image.open(ASSETS / "hallstatt.jpg"), SIZE)
    photo.save(ASSETS / "lake-background.png", optimize=False)
    _write_lake_mask()
    _write_mist()
    _write_leaf()
    _write_boat_cutout()
    print("prepared", len(list(ASSETS.glob("*.png"))), "PNG assets at", SIZE)


if __name__ == "__main__":
    main()
