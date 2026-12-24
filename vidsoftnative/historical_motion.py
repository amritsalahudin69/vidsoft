"""Scene-neutral adaptations of verified R1.19 and R2.3 motion algorithms."""
from __future__ import annotations

import math
from typing import Any

import numpy as np
from PIL import Image


def bilinear_sample(
    image: np.ndarray,
    x_map: np.ndarray,
    y_map: np.ndarray,
) -> np.ndarray:
    height, width = image.shape[:2]
    x = np.clip(x_map, 0.0, width - 1.0)
    y = np.clip(y_map, 0.0, height - 1.0)
    x0 = np.floor(x).astype(np.int32)
    y0 = np.floor(y).astype(np.int32)
    x1 = np.minimum(x0 + 1, width - 1)
    y1 = np.minimum(y0 + 1, height - 1)
    wx = (x - x0)[..., None]
    wy = (y - y0)[..., None]
    top = image[y0, x0] * (1.0 - wx) + image[y0, x1] * wx
    bottom = image[y1, x0] * (1.0 - wx) + image[y1, x1] * wx
    return top * (1.0 - wy) + bottom * wy


def deform_water_r119(
    image: Image.Image,
    mask: np.ndarray,
    x_grid: np.ndarray,
    y_grid: np.ndarray,
    time_seconds: float,
    amplitude_px: float,
    frequency_hz: float,
) -> Image.Image:
    source = np.asarray(image.convert("RGBA"), dtype=np.float32) / 255.0
    height, width = source.shape[:2]
    x = x_grid / max(1, width - 1) * 610.0
    y = y_grid / max(1, height - 1) * 610.0
    scaled_time = time_seconds * frequency_hz
    scale = amplitude_px / 2.4
    dx = scale * (
        1.5 * np.sin(0.085 * y + 1.6 * scaled_time + 0.008 * x)
        + 0.9 * np.sin(0.13 * y - 2.0 * scaled_time - 0.015 * x)
    )
    dy = scale * 0.65 * np.sin(0.045 * x + 0.17 * y - 1.5 * scaled_time)
    sample_x = x_grid + dx
    sample_y = y_grid + dy
    warped = bilinear_sample(source, sample_x, sample_y)
    sampled_mask = bilinear_sample(
        mask[..., None],
        sample_x,
        sample_y,
    )[..., 0]
    weight = (mask * sampled_mask)[..., None]
    brightness = 1.0 + 0.045 * np.sin(
        0.05 * x + 0.21 * y - 2.0 * scaled_time
    )
    warped[:, :, :3] *= brightness[:, :, None]
    result = source * (1.0 - weight) + warped * weight
    return Image.fromarray(
        np.uint8(np.clip(result, 0.0, 1.0) * 255.0 + 0.5),
        mode="RGBA",
    )


def organic_deform_r23(
    image: Image.Image,
    time_seconds: float,
    parameters: dict[str, Any],
) -> Image.Image:
    rgba = np.asarray(image.convert("RGBA"), dtype=np.float32) / 255.0
    alpha = rgba[:, :, 3:4]
    premultiplied = rgba.copy()
    premultiplied[:, :, :3] *= alpha
    padding_y = max(2, round(image.height * 0.025))
    padding_x = max(2, round(image.width * 0.025))
    padded = np.pad(
        premultiplied,
        ((padding_y, padding_y), (padding_x, padding_x), (0, 0)),
    )
    height, width = padded.shape[:2]
    y, x = np.mgrid[:height, :width].astype(np.float32)
    body_height = image.height
    body_width = image.width
    vertical = np.clip((y - padding_y) / max(1, body_height), 0.0, 1.0)
    phase = math.tau * time_seconds / parameters["period_seconds"] + parameters["phase"]
    strength = parameters["strength"]
    bell = np.exp(-((vertical - 0.19) / 0.23) ** 2)
    center_x = (width - 1) / 2.0
    sample_x = center_x + (x - center_x) / (
        1.0 + 0.075 * strength * math.sin(phase) * bell
    )
    sample_x -= body_width * 0.065 * strength * vertical**1.6 * np.sin(
        math.tau * vertical * 1.4 - phase
    )
    sample_y = y + body_height * 0.025 * strength * math.sin(phase) * np.sin(
        math.pi * vertical
    )
    warped = bilinear_sample(padded, sample_x, sample_y)
    warped_alpha = warped[:, :, 3:4]
    rgb = np.divide(
        warped[:, :, :3],
        warped_alpha,
        out=np.zeros_like(warped[:, :, :3]),
        where=warped_alpha > 1e-6,
    )
    rgb *= 1.0 + 0.055 * math.sin(phase - 0.5)
    output = np.concatenate((rgb, warped_alpha), axis=2)
    return Image.fromarray(
        np.uint8(np.clip(output, 0.0, 1.0) * 255.0 + 0.5),
        mode="RGBA",
    )
