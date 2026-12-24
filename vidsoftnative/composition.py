"""Reusable raster preparation and compositing for native scene layers."""
from __future__ import annotations

import math
from typing import Any

import numpy as np
from PIL import Image, ImageFilter


def fit_image(
    image: Image.Image,
    size: tuple[int, int],
    fit: str,
    mode: str,
) -> Image.Image:
    image = image.convert(mode)
    if image.size == size:
        return image.copy()
    if fit == "stretch":
        return image.resize(size, Image.Resampling.LANCZOS)
    if fit not in {"cover", "contain"}:
        raise ValueError(f"unsupported raster fit mode: {fit}")

    scale = (
        max(size[0] / image.width, size[1] / image.height)
        if fit == "cover"
        else min(size[0] / image.width, size[1] / image.height)
    )
    resized_size = (
        max(1, round(image.width * scale)),
        max(1, round(image.height * scale)),
    )
    resized = image.resize(resized_size, Image.Resampling.LANCZOS)
    if fit == "cover":
        left = max(0, (resized.width - size[0]) // 2)
        top = max(0, (resized.height - size[1]) // 2)
        return resized.crop((left, top, left + size[0], top + size[1]))

    fill: Any = 0 if mode == "L" else (0, 0, 0, 0) if mode == "RGBA" else (0, 0, 0)
    canvas = Image.new(mode, size, fill)
    canvas.paste(resized, ((size[0] - resized.width) // 2, (size[1] - resized.height) // 2))
    return canvas


def apply_mask(image: Image.Image, mask: Image.Image) -> Image.Image:
    rgba = image.convert("RGBA")
    alpha = np.asarray(rgba.getchannel("A"), dtype=np.uint16)
    coverage = np.asarray(mask.convert("L"), dtype=np.uint16)
    if coverage.shape != alpha.shape:
        raise ValueError("layer mask dimensions do not match its raster")
    output = np.asarray(rgba).copy()
    output[:, :, 3] = ((alpha * coverage + 127) // 255).astype(np.uint8)
    return Image.fromarray(output, mode="RGBA")


def prepare_sprite(
    image: Image.Image,
    maximum_dimension: float,
    pivot: list[float],
) -> Image.Image:
    sprite = image.convert("RGBA")
    if sprite.getchannel("A").getbbox() is None:
        raise ValueError("external object asset is fully transparent")
    scale = maximum_dimension / max(sprite.size)
    if not math.isclose(scale, 1.0):
        size = (
            max(1, round(sprite.width * scale)),
            max(1, round(sprite.height * scale)),
        )
        sprite = sprite.resize(size, Image.Resampling.LANCZOS)

    pivot_x = pivot[0] * max(0, sprite.width - 1)
    pivot_y = pivot[1] * max(0, sprite.height - 1)
    corners = (
        (0.0, 0.0),
        (float(sprite.width - 1), 0.0),
        (0.0, float(sprite.height - 1)),
        (float(sprite.width - 1), float(sprite.height - 1)),
    )
    radius = max(math.hypot(x - pivot_x, y - pivot_y) for x, y in corners)
    side = max(3, math.ceil(radius * 2.0) + 3)
    center = side // 2
    canvas = Image.new("RGBA", (side, side))
    canvas.alpha_composite(
        sprite,
        (round(center - pivot_x), round(center - pivot_y)),
    )
    return canvas


def make_glow(
    sprite: Image.Image,
    color: list[int],
    radius_px: int,
    strength: float,
) -> Image.Image:
    alpha = sprite.getchannel("A").filter(ImageFilter.GaussianBlur(radius_px))
    alpha = alpha.point(lambda value: round(value * strength))
    glow = Image.new("RGBA", sprite.size, (*color, 0))
    glow.putalpha(alpha)
    return glow


def style_layer(
    image: Image.Image,
    lighting: dict[str, Any] | None,
    atmosphere: dict[str, Any] | None,
) -> Image.Image:
    if lighting is None and atmosphere is None:
        return image.convert("RGBA")

    rgba = np.asarray(image.convert("RGBA"), dtype=np.float32)
    rgb = rgba[:, :, :3] / 255.0
    height, width = rgb.shape[:2]
    if lighting is not None:
        tint = np.asarray(lighting["tint"], dtype=np.float32) / 255.0
        rgb *= float(lighting["exposure"]) * tint[None, None, :]
        key = lighting.get("key_light")
        if key is not None:
            y, x = np.ogrid[:height, :width]
            nx = x / max(1, width - 1) - key["position"][0]
            ny = y / max(1, height - 1) - key["position"][1]
            radius = key["radius"]
            influence = np.exp(-0.5 * (nx * nx + ny * ny) / (radius * radius))
            influence = (influence * key["intensity"])[..., None]
            color = np.asarray(key["color"], dtype=np.float32)[None, None, :] / 255.0
            rgb += (1.0 - rgb) * color * influence

    if atmosphere is not None:
        start, end = atmosphere["falloff"]
        y = np.linspace(0.0, 1.0, height, dtype=np.float32)
        ramp = np.clip((y - start) / max(1e-6, end - start), 0.0, 1.0)
        density = (ramp * atmosphere["density"])[:, None, None]
        fog = np.asarray(atmosphere["color"], dtype=np.float32)[None, None, :] / 255.0
        rgb = rgb * (1.0 - density) + fog * density

    rgba[:, :, :3] = np.clip(rgb, 0.0, 1.0) * 255.0
    return Image.fromarray(np.uint8(rgba + 0.5), mode="RGBA")


def make_beam_overlay(
    size: tuple[int, int],
    beam: dict[str, Any],
) -> Image.Image:
    width, height = size
    x = np.linspace(0.0, 1.0, width, dtype=np.float32)[None, :]
    y = np.linspace(0.0, 1.0, height, dtype=np.float32)[:, None]
    start = np.asarray(beam["source"], dtype=np.float32)
    end = np.asarray(beam["target"], dtype=np.float32)
    vector = end - start
    length_squared = float(np.dot(vector, vector))
    if length_squared <= 1e-8:
        raise ValueError("beam source and target must differ")
    dx = x - start[0]
    dy = y - start[1]
    along = (dx * vector[0] + dy * vector[1]) / length_squared
    perpendicular = np.abs(dx * vector[1] - dy * vector[0]) / math.sqrt(length_squared)
    width_at_distance = beam["width"] * (0.35 + 0.65 * np.clip(along, 0.0, 1.0))
    edge = np.exp(-0.5 * (perpendicular / np.maximum(width_at_distance, 1e-5)) ** 2)
    falloff = np.exp(-beam["falloff"] * np.clip(along, 0.0, 1.0))
    alpha = (
        edge
        * falloff
        * np.clip(along * 12.0, 0.0, 1.0)
        * np.clip((1.0 - along) * 12.0, 0.0, 1.0)
        * beam["intensity"]
    )
    valid = (along >= 0.0) & (along <= 1.0)
    alpha = np.where(valid, alpha, 0.0)
    rgba = np.empty((height, width, 4), dtype=np.uint8)
    rgba[:, :, :3] = np.asarray(beam["color"], dtype=np.uint8)
    rgba[:, :, 3] = np.uint8(np.clip(alpha, 0.0, 1.0) * 255.0 + 0.5)
    return Image.fromarray(rgba, mode="RGBA")


def apply_illumination(
    image: Image.Image,
    time_seconds: float,
    illumination: dict[str, Any],
) -> Image.Image:
    rgba = np.asarray(image.convert("RGBA"), dtype=np.float32)
    height, width = rgba.shape[:2]
    y, x = np.mgrid[:height, :width].astype(np.float32)
    nx = x / max(1, width - 1) - illumination["center"][0]
    ny = y / max(1, height - 1) - illumination["center"][1]
    radius_x, radius_y = illumination["radius"]
    mask = np.exp(-0.5 * ((nx / radius_x) ** 2 + (ny / radius_y) ** 2))
    phase = (
        nx * illumination["spatial_frequency"]
        + ny * illumination["spatial_frequency"] * 0.33
    )
    pulse = (
        0.65 * np.sin(phase - time_seconds * illumination["pulse_rate"])
        + 0.35
        * np.sin(
            phase * 0.6
            + time_seconds * illumination["pulse_rate"] * 0.73
        )
    )
    gain = 1.0 + mask * illumination["intensity"] * pulse
    rgba[:, :, :3] = np.clip(rgba[:, :, :3] * gain[:, :, None], 0.0, 255.0)
    return Image.fromarray(np.uint8(rgba + 0.5), mode="RGBA")


def composite(
    destination: Image.Image,
    source: Image.Image,
    blend_mode: str = "normal",
) -> None:
    if blend_mode == "normal":
        destination.alpha_composite(source)
        return
    if blend_mode not in {"screen", "add"}:
        raise ValueError(f"unsupported blend mode: {blend_mode}")

    dst = np.asarray(destination.convert("RGBA"), dtype=np.float32) / 255.0
    src = np.asarray(source.convert("RGBA"), dtype=np.float32) / 255.0
    da = dst[:, :, 3:4]
    sa = src[:, :, 3:4]
    dc = dst[:, :, :3]
    sc = src[:, :, :3]
    blend = (
        dc + sc - dc * sc
        if blend_mode == "screen"
        else np.minimum(1.0, dc + sc)
    )
    out_alpha = sa + da * (1.0 - sa)
    premultiplied = (
        (1.0 - sa) * da * dc
        + (1.0 - da) * sa * sc
        + da * sa * blend
    )
    out_rgb = np.divide(
        premultiplied,
        out_alpha,
        out=np.zeros_like(premultiplied),
        where=out_alpha > 1e-8,
    )
    output = np.concatenate((out_rgb, out_alpha), axis=2)
    destination.paste(
        Image.fromarray(np.uint8(np.clip(output, 0.0, 1.0) * 255.0 + 0.5), "RGBA")
    )
