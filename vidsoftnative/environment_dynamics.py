"""Deterministic, scene-neutral environmental motion primitives for VIDSOFT."""
from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Any

import numpy as np
from PIL import Image

from vidsoftnative.historical_motion import bilinear_sample


def _finite(value: Any, name: str) -> float:
    if type(value) not in (int, float) or not math.isfinite(value):
        raise ValueError(f"{name} must be a finite number")
    return float(value)


def _unit_vector(value: Any, name: str) -> tuple[float, float]:
    if not isinstance(value, (list, tuple)) or len(value) != 2:
        raise ValueError(f"{name} must contain two components")
    x = _finite(value[0], f"{name}[0]")
    y = _finite(value[1], f"{name}[1]")
    length = math.hypot(x, y)
    if length <= 1e-8:
        raise ValueError(f"{name} must not be zero")
    return x / length, y / length


def validate_environment_dynamics(
    config: Any,
    *,
    environment: dict[str, Any],
) -> dict[str, Any]:
    required = {
        "schema_version",
        "wind",
        "water",
        "fog",
        "particle_kind",
        "particle_response",
        "particle_sway_scale",
    }
    if not isinstance(config, dict) or set(config) != required:
        raise ValueError(
            "environmental_dynamics has missing or unexpected fields"
        )
    if type(config["schema_version"]) is not int or config["schema_version"] != 1:
        raise ValueError("unsupported environmental_dynamics schema_version")
    WindField.from_mapping(config["wind"])

    water = config["water"]
    if not isinstance(water, dict) or set(water) != {"enabled", "depth", "wave"}:
        raise ValueError("environmental_dynamics.water is invalid")
    if type(water["enabled"]) is not bool:
        raise ValueError("environmental_dynamics.water.enabled must be boolean")
    depth = _finite(water["depth"], "water.depth")
    if not 0.0 <= depth <= 1.0:
        raise ValueError("water.depth must be within 0..1")
    wave = water["wave"]
    wave_fields = {
        "direction",
        "amplitude_px",
        "wavelength_px",
        "frequency_hz",
        "phase_rad",
        "secondary_ratio",
    }
    if not isinstance(wave, dict) or set(wave) != wave_fields:
        raise ValueError("environmental_dynamics.water.wave is invalid")
    _unit_vector(wave["direction"], "water.wave.direction")
    amplitude = _finite(wave["amplitude_px"], "water.wave.amplitude_px")
    wavelength = _finite(wave["wavelength_px"], "water.wave.wavelength_px")
    frequency = _finite(wave["frequency_hz"], "water.wave.frequency_hz")
    _finite(wave["phase_rad"], "water.wave.phase_rad")
    secondary = _finite(wave["secondary_ratio"], "water.wave.secondary_ratio")
    if amplitude < 0 or wavelength <= 0 or frequency <= 0 or not 0 <= secondary <= 0.8:
        raise ValueError("water wave parameters are outside their valid ranges")

    fog = config["fog"]
    fog_fields = {
        "enabled",
        "layer_id",
        "layer_response",
        "object_responses",
    }
    if not isinstance(fog, dict) or set(fog) != fog_fields:
        raise ValueError("environmental_dynamics.fog is invalid")
    if type(fog["enabled"]) is not bool or not isinstance(fog["layer_id"], str):
        raise ValueError("environmental_dynamics.fog identity or enabled flag is invalid")
    layer_ids = {item["id"] for item in environment["layers"]}
    if fog["enabled"] and fog["layer_id"] not in layer_ids:
        raise ValueError("configured fog layer does not exist in the scene")
    layer_response = _finite(fog["layer_response"], "fog.layer_response")
    object_responses = fog["object_responses"]
    if not 0 <= layer_response <= 5 or not isinstance(object_responses, dict):
        raise ValueError("fog response configuration is outside its valid range")
    object_ids = {item["id"] for item in environment["objects"]}
    if set(object_responses) - object_ids:
        raise ValueError("fog response references an unknown scene object")
    for object_id, response in object_responses.items():
        value = _finite(response, f"fog.object_responses.{object_id}")
        if not 0 <= value <= 5:
            raise ValueError("fog object response must be within 0..5")

    if config["particle_kind"] != "falling_leaves":
        if config["particle_kind"] in {"snowfall", "rainfall"}:
            raise ValueError(
                f"{config['particle_kind']} is fixture-only and unsupported in normal routing"
            )
        raise ValueError("environmental_dynamics.particle_kind is unsupported")
    particle_response = _finite(
        config["particle_response"], "particle_response"
    )
    sway_scale = _finite(config["particle_sway_scale"], "particle_sway_scale")
    if not 0 <= particle_response <= 5 or not 0 <= sway_scale <= 2:
        raise ValueError("environmental particle response is outside its valid range")
    return config


@dataclass(frozen=True)
class WindField:
    speed_px_s: float
    direction: tuple[float, float]
    gust_fraction: float
    gust_hz: float
    phase_rad: float
    spatial_wavelength_px: float

    @classmethod
    def from_mapping(cls, value: Any) -> "WindField":
        required = {
            "speed_px_s",
            "direction",
            "gust_fraction",
            "gust_hz",
            "phase_rad",
            "spatial_wavelength_px",
        }
        if not isinstance(value, dict) or set(value) != required:
            raise ValueError("wind field has missing or unexpected fields")
        speed = _finite(value["speed_px_s"], "wind.speed_px_s")
        gust_fraction = _finite(value["gust_fraction"], "wind.gust_fraction")
        gust_hz = _finite(value["gust_hz"], "wind.gust_hz")
        wavelength = _finite(
            value["spatial_wavelength_px"], "wind.spatial_wavelength_px"
        )
        if speed < 0 or not 0 <= gust_fraction <= 0.8 or gust_hz <= 0 or wavelength <= 0:
            raise ValueError("wind speed, gust or wavelength is outside its valid range")
        return cls(
            speed_px_s=speed,
            direction=_unit_vector(value["direction"], "wind.direction"),
            gust_fraction=gust_fraction,
            gust_hz=gust_hz,
            phase_rad=_finite(value["phase_rad"], "wind.phase_rad"),
            spatial_wavelength_px=wavelength,
        )

    def displacement(
        self,
        time_seconds: float,
        origin_px: tuple[float, float],
        *,
        response: float = 1.0,
        depth: float = 1.0,
        mask_weight: float = 1.0,
    ) -> tuple[float, float]:
        time = _finite(time_seconds, "time_seconds")
        response = _finite(response, "wind response")
        depth = _finite(depth, "depth")
        mask_weight = _finite(mask_weight, "mask_weight")
        if time < 0 or response < 0:
            raise ValueError("time and wind response must be non-negative")
        if not 0 <= depth <= 1 or not 0 <= mask_weight <= 1:
            raise ValueError("depth and mask_weight must be within 0..1")
        if time == 0 or response == 0 or depth == 0 or mask_weight == 0:
            return 0.0, 0.0
        x = _finite(origin_px[0], "origin_px[0]")
        y = _finite(origin_px[1], "origin_px[1]")
        dx, dy = self.direction
        spatial_phase = self.phase_rad + math.tau * (
            x * dx + y * dy
        ) / self.spatial_wavelength_px
        angular_frequency = math.tau * self.gust_hz
        gust_integral = self.gust_fraction * (
            math.cos(spatial_phase)
            - math.cos(spatial_phase + angular_frequency * time)
        ) / angular_frequency
        distance = (
            self.speed_px_s
            * response
            * depth
            * mask_weight
            * (time + gust_integral)
        )
        return dx * distance, dy * distance

    def displacement_between(
        self,
        start_seconds: float,
        end_seconds: float,
        origin_px: tuple[float, float],
        *,
        response: float = 1.0,
        depth: float = 1.0,
        mask_weight: float = 1.0,
    ) -> tuple[float, float]:
        start = _finite(start_seconds, "start_seconds")
        end = _finite(end_seconds, "end_seconds")
        if start < 0 or end < start:
            raise ValueError("wind interval must be ordered and non-negative")
        end_dx, end_dy = self.displacement(
            end,
            origin_px,
            response=response,
            depth=depth,
            mask_weight=mask_weight,
        )
        start_dx, start_dy = self.displacement(
            start,
            origin_px,
            response=response,
            depth=depth,
            mask_weight=mask_weight,
        )
        return end_dx - start_dx, end_dy - start_dy


def travelling_wave_phase(
    x_px: Any,
    y_px: Any,
    time_seconds: float,
    *,
    direction: tuple[float, float],
    wavelength_px: float,
    frequency_hz: float,
    phase_rad: float = 0.0,
) -> Any:
    time = _finite(time_seconds, "time_seconds")
    wavelength = _finite(wavelength_px, "wavelength_px")
    frequency = _finite(frequency_hz, "frequency_hz")
    phase = _finite(phase_rad, "phase_rad")
    if time < 0 or wavelength <= 0 or frequency <= 0:
        raise ValueError("wave time must be non-negative and wavelength/frequency positive")
    dx, dy = _unit_vector(direction, "wave.direction")
    return math.tau * (
        frequency * time - (x_px * dx + y_px * dy) / wavelength
    ) + phase


def deform_masked_water(
    image: Image.Image,
    mask: np.ndarray,
    x_grid: np.ndarray,
    y_grid: np.ndarray,
    time_seconds: float,
    spec: dict[str, Any],
    *,
    depth: float | np.ndarray = 1.0,
    enabled: bool = True,
) -> Image.Image:
    if not enabled:
        return image.copy()
    required = {
        "direction",
        "amplitude_px",
        "wavelength_px",
        "frequency_hz",
        "phase_rad",
        "secondary_ratio",
    }
    if not isinstance(spec, dict) or set(spec) != required:
        raise ValueError("water wave has missing or unexpected fields")
    amplitude = _finite(spec["amplitude_px"], "water.amplitude_px")
    wavelength = _finite(spec["wavelength_px"], "water.wavelength_px")
    frequency = _finite(spec["frequency_hz"], "water.frequency_hz")
    phase = _finite(spec["phase_rad"], "water.phase_rad")
    secondary_ratio = _finite(spec["secondary_ratio"], "water.secondary_ratio")
    if amplitude < 0 or wavelength <= 0 or frequency <= 0 or not 0 <= secondary_ratio <= 0.8:
        raise ValueError("water amplitude, wave speed or secondary ratio is invalid")
    direction = _unit_vector(spec["direction"], "water.direction")
    mask_array = np.clip(np.asarray(mask, dtype=np.float32), 0.0, 1.0)
    if mask_array.shape != image.size[::-1]:
        raise ValueError("water mask dimensions must match the source image")
    depth_array = np.asarray(depth, dtype=np.float32)
    if depth_array.ndim == 0:
        depth_array = np.full(mask_array.shape, float(depth_array), dtype=np.float32)
    if depth_array.shape != mask_array.shape or not np.isfinite(depth_array).all():
        raise ValueError("water depth must be finite and match the mask dimensions")
    depth_array = np.clip(depth_array, 0.0, 1.0)

    phase_map = travelling_wave_phase(
        x_grid,
        y_grid,
        time_seconds,
        direction=direction,
        wavelength_px=wavelength,
        frequency_hz=frequency,
        phase_rad=phase,
    )
    secondary_phase = travelling_wave_phase(
        x_grid,
        y_grid,
        time_seconds,
        direction=(-direction[1], direction[0]),
        wavelength_px=wavelength * 0.73,
        frequency_hz=frequency * 0.81,
        phase_rad=phase * 0.61 + 0.9,
    )
    displacement = amplitude * (
        np.sin(phase_map) + secondary_ratio * np.sin(secondary_phase)
    )
    weighted_displacement = displacement * depth_array * mask_array
    normal_x, normal_y = -direction[1], direction[0]
    sample_x = x_grid + normal_x * weighted_displacement
    sample_y = y_grid + normal_y * weighted_displacement

    source = np.asarray(image.convert("RGBA"), dtype=np.float32) / 255.0
    warped = bilinear_sample(source, sample_x, sample_y)
    sampled_mask = bilinear_sample(mask_array[..., None], sample_x, sample_y)[..., 0]
    weight = (mask_array * sampled_mask)[..., None]
    result = source * (1.0 - weight) + warped * weight
    return Image.fromarray(
        np.uint8(np.clip(result, 0.0, 1.0) * 255.0 + 0.5),
        mode="RGBA",
    )


def advect_rgba_layer(
    image: Image.Image,
    displacement_px: tuple[float, float],
    *,
    enabled: bool = True,
) -> Image.Image:
    if not enabled:
        return image.copy()
    rgba = np.asarray(image.convert("RGBA"), dtype=np.float32) / 255.0
    height, width = rgba.shape[:2]
    dx = _finite(displacement_px[0], "layer displacement x")
    dy = _finite(displacement_px[1], "layer displacement y")
    y_grid, x_grid = np.mgrid[:height, :width].astype(np.float32)
    sample_x = x_grid - dx
    sample_y = y_grid - dy
    inside = (
        (sample_x >= 0)
        & (sample_x <= width - 1)
        & (sample_y >= 0)
        & (sample_y <= height - 1)
    )
    warped = bilinear_sample(rgba, sample_x, sample_y)
    warped *= inside[..., None]
    return Image.fromarray(
        np.uint8(np.clip(warped, 0.0, 1.0) * 255.0 + 0.5),
        mode="RGBA",
    )


def precipitation_position(
    time_seconds: float,
    origin_px: tuple[float, float],
    *,
    kind: str,
    fall_speed_px_s: float,
    drag_tau_seconds: float,
    phase_rad: float,
    sway_px: float,
    wind: WindField,
    wind_response: float,
    depth: float,
    start_seconds: float = 0.0,
) -> dict[str, float]:
    time = _finite(time_seconds, "time_seconds")
    start = _finite(start_seconds, "start_seconds")
    speed = _finite(fall_speed_px_s, "fall_speed_px_s")
    tau = _finite(drag_tau_seconds, "drag_tau_seconds")
    phase = _finite(phase_rad, "phase_rad")
    sway = _finite(sway_px, "sway_px")
    if kind not in {"snowfall", "rainfall"}:
        raise ValueError("precipitation kind must be snowfall or rainfall")
    if time < start or speed < 0 or tau <= 0 or sway < 0:
        raise ValueError("precipitation timing or motion parameters are invalid")
    elapsed = time - start
    wind_x, wind_y = wind.displacement_between(
        start,
        time,
        origin_px,
        response=wind_response,
        depth=depth,
    )
    terminal_fall = speed * (
        elapsed - tau * (1.0 - math.exp(-elapsed / tau))
    )
    flutter = (
        sway * (math.sin(1.7 * elapsed + phase) - math.sin(phase))
        if kind == "snowfall"
        else 0.12 * sway * (math.sin(2.4 * elapsed + phase) - math.sin(phase))
    )
    x = origin_px[0] + wind_x + flutter
    y = origin_px[1] + terminal_fall + wind_y
    rotation = (
        math.degrees(0.35 * math.sin(2.2 * elapsed + phase))
        if kind == "snowfall"
        else math.degrees(math.atan2(wind_y, max(1e-6, terminal_fall)))
    )
    return {"x_px": x, "y_px": y, "rotation_degrees": rotation}
