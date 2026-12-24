"""Compile immutable scene layers once, then evaluate them at caller-owned times."""
from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw, ImageOps

from .composition import (
    apply_illumination,
    apply_mask,
    composite,
    fit_image,
    make_beam_overlay,
    make_glow,
    prepare_sprite,
    style_layer,
)
from .historical_motion import (
    bilinear_sample,
    deform_water_r119,
    organic_deform_r23,
)
from vidsoft.core.dynamics import wave_weights


def _rgba(color: list[int]) -> tuple[int, int, int, int]:
    if len(color) == 3:
        return color[0], color[1], color[2], 255
    return color[0], color[1], color[2], color[3]


def _asset_source(source_root: Path, value: str, field: str) -> Path:
    path = Path(value)
    if not path.is_absolute():
        path = source_root / path
    path = path.resolve()
    if not path.is_file():
        raise FileNotFoundError(f"{field} asset does not exist: {path}")
    return path


def _xy(point: list[float], size: tuple[int, int]) -> tuple[int, int]:
    width, height = size
    return round(point[0] * (width - 1)), round(point[1] * (height - 1))


def _draw_shapes(
    image: Image.Image,
    shapes: list[dict[str, Any]],
    size: tuple[int, int],
) -> None:
    draw = ImageDraw.Draw(image)
    width, height = size
    for shape in shapes:
        if shape["kind"] in {"rect", "ellipse"}:
            x0, y0, x1, y1 = shape["box"]
            box = (
                round(x0 * (width - 1)),
                round(y0 * (height - 1)),
                round(x1 * (width - 1)),
                round(y1 * (height - 1)),
            )
            operation = draw.rectangle if shape["kind"] == "rect" else draw.ellipse
            operation(box, fill=_rgba(shape["fill"]))
        elif shape["kind"] == "polygon":
            draw.polygon(
                [_xy(point, size) for point in shape["points"]],
                fill=_rgba(shape["fill"]),
            )
        else:
            draw.line(
                [_xy(point, size) for point in shape["points"]],
                fill=_rgba(shape["fill"]),
                width=shape["width_px"],
                joint="curve",
            )


def _save_png(image: Image.Image, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path, format="PNG", optimize=False, compress_level=1)


def _alpha_composite_clipped(
    destination: Image.Image,
    source: Image.Image,
    x: int,
    y: int,
) -> None:
    left = max(0, x)
    top = max(0, y)
    right = min(destination.width, x + source.width)
    bottom = min(destination.height, y + source.height)
    if right <= left or bottom <= top:
        return
    crop = source.crop((left - x, top - y, right - x, bottom - y))
    destination.alpha_composite(crop, (left, top))


def _make_particle_sprite(particles: dict[str, Any]) -> Image.Image:
    width = max(24, round(particles["size_px"] * 2.5))
    height = max(16, round(particles["size_px"] * 1.5))
    image = Image.new("RGBA", (width, height))
    draw = ImageDraw.Draw(image)
    color = _rgba(particles["color"])
    points = (
        (0, height // 2),
        (width // 3, height // 3),
        (width - 1, height // 2),
        (width // 3, height * 2 // 3),
    )
    draw.polygon(points, fill=color)
    draw.line(
        (width // 3, height // 2, width - 2, height // 2),
        fill=(70, 55, 38, color[3]),
        width=1,
    )
    return image


def _make_object_sprite(item: dict[str, Any]) -> Image.Image:
    radius = max(2, round(item["size_px"]))
    margin = max(4, radius)
    size = radius * 2 + margin * 2 + 1
    image = Image.new("RGBA", (size, size))
    draw = ImageDraw.Draw(image)
    color = _rgba(item["color"])
    center = size // 2
    if item["kind"] == "lantern":
        draw.ellipse(
            (center - radius * 2, center - radius * 2, center + radius * 2, center + radius * 2),
            fill=(color[0], color[1], color[2], min(color[3], 70)),
        )
        draw.ellipse(
            (center - radius, center - radius, center + radius, center + radius),
            fill=color,
        )
    elif item["kind"] == "buoy":
        draw.ellipse(
            (center - radius, center - radius, center + radius, center + radius),
            fill=color,
            outline=(245, 242, 222, color[3]),
        )
        draw.line(
            (center, center - radius, center, center + radius),
            fill=(245, 242, 222, color[3]),
            width=max(1, radius // 4),
        )
    else:
        draw.ellipse(
            (center - radius, center - radius, center + radius, center + radius),
            fill=color,
        )
    return image


def compile_scene_assets(
    job: dict[str, Any],
    destination: Path,
    source_root: Path,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, Any]]:
    """Rasterize caller scene geometry and copy external assets once at CREATE."""
    environment = job["environment"]
    width, height = environment["size"]
    size = (width, height)
    assets_root = destination / "compiled"
    assets_root.mkdir(parents=True, exist_ok=True)
    source_records: list[dict[str, Any]] = []
    asset_records: list[dict[str, Any]] = []

    def record(path: Path, role: str, source: Path | None = None) -> None:
        from vidsoft.core.scene_identity import file_sha256

        relative = path.relative_to(destination).as_posix()
        item: dict[str, Any] = {
            "path": relative,
            "role": role,
            "sha256": file_sha256(path),
            "bytes": path.stat().st_size,
        }
        asset_records.append(item)
        if source is not None:
            with Image.open(source) as source_image:
                source_records.append(
                    {
                        "role": role,
                        "sha256": file_sha256(source),
                        "size": list(source_image.size),
                    }
                )

    background_spec = environment["background"]
    background_path = assets_root / "background.png"
    if background_spec["asset_path"]:
        source = _asset_source(
            source_root,
            background_spec["asset_path"],
            "environment.background",
        )
        with Image.open(source) as image:
            fitted = fit_image(
                image,
                size,
                background_spec.get("asset_fit", "cover"),
                "RGB",
            )
            _save_png(fitted, background_path)
        record(background_path, "background", source)
    else:
        _save_png(
            Image.new("RGB", size, tuple(background_spec["rgb"])),
            background_path,
        )
        record(background_path, "background")

    layer_records = []
    for layer in sorted(environment["layers"], key=lambda item: item["order"]):
        image = Image.new("RGBA", size)
        source = None
        if layer["asset_path"]:
            source = _asset_source(
                source_root,
                layer["asset_path"],
                f"layer {layer['id']}",
            )
            with Image.open(source) as source_image:
                image.alpha_composite(
                    fit_image(
                        source_image,
                        size,
                        layer.get("asset_fit", "cover"),
                        "RGBA",
                    )
                )
        _draw_shapes(image, layer["shapes"], size)
        if "mask" in layer:
            mask_source = _asset_source(
                source_root,
                layer["mask"]["asset_path"],
                f"layer {layer['id']} mask",
            )
            with Image.open(mask_source) as mask_image:
                mask = (
                    mask_image.getchannel("A")
                    if "A" in mask_image.getbands()
                    else mask_image.convert("L")
                )
                mask = fit_image(
                    mask,
                    size,
                    layer["mask"].get("fit", layer.get("asset_fit", "cover")),
                    "L",
                )
            image = apply_mask(image, mask)
            mask_path = assets_root / "layers" / f"{layer['id']}-mask.png"
            _save_png(mask, mask_path)
            record(mask_path, f"layer_mask:{layer['id']}", mask_source)
            compiled_mask_path = mask_path.relative_to(destination).as_posix()
        else:
            compiled_mask_path = None
        image = style_layer(
            image,
            layer.get("lighting"),
            layer.get("atmosphere"),
        )
        path = assets_root / "layers" / f"{layer['id']}.png"
        _save_png(image, path)
        record(path, f"layer:{layer['id']}", source)
        beam_path = None
        beam = layer.get("lighting", {}).get("beam")
        if beam is not None:
            beam_image = make_beam_overlay(size, beam)
            path_to_beam = assets_root / "layers" / f"{layer['id']}-beam.png"
            _save_png(beam_image, path_to_beam)
            record(path_to_beam, f"layer_beam:{layer['id']}")
            beam_path = path_to_beam.relative_to(destination).as_posix()
        layer_records.append(
            {
                "id": layer["id"],
                "order": layer["order"],
                "parallax": layer["parallax"],
                "path": path.relative_to(destination).as_posix(),
                "mask_path": compiled_mask_path,
                "beam_path": beam_path,
                "blend_mode": layer.get("blend_mode", "normal"),
            }
        )

    mask_spec = environment["water"]["mask"]
    mask_path = assets_root / "water-mask.png"
    if "asset_path" in mask_spec:
        source = _asset_source(
            source_root,
            mask_spec["asset_path"],
            "environment.water.mask",
        )
        with Image.open(source) as image:
            mask = (
                image.getchannel("A").copy()
                if "A" in image.getbands()
                else image.convert("L")
            )
            mask = fit_image(
                mask,
                size,
                mask_spec.get("fit", "cover"),
                "L",
            )
        if not np.any(np.asarray(mask)):
            raise ValueError("water mask is empty")
        _save_png(mask, mask_path)
        record(mask_path, "water_mask", source)
    else:
        mask = Image.new("L", size)
        ImageDraw.Draw(mask).polygon(
            [_xy(point, size) for point in mask_spec["polygon"]],
            fill=255,
        )
        if not np.any(np.asarray(mask)):
            raise ValueError("water mask polygon rasterized to an empty mask")
        _save_png(mask, mask_path)
        record(mask_path, "water_mask")

    particle_spec = environment["particles"]
    sprite_path = assets_root / "particle-sprite.png"
    if particle_spec["sprite_asset_path"]:
        source = _asset_source(
            source_root,
            particle_spec["sprite_asset_path"],
            "environment.particles.sprite",
        )
        with Image.open(source) as image:
            sprite = image.convert("RGBA")
            if sprite.getbbox() is None:
                raise ValueError("particle sprite is fully transparent")
            sprite = fit_image(
                sprite,
                (
                    max(24, round(particle_spec["size_px"] * 2.5)),
                    max(16, round(particle_spec["size_px"] * 1.5)),
                ),
                "contain",
                "RGBA",
            )
            _save_png(sprite, sprite_path)
        record(sprite_path, "particle_sprite", source)
    else:
        _save_png(_make_particle_sprite(particle_spec), sprite_path)
        record(sprite_path, "particle_sprite")

    object_records = []
    for item in environment["objects"]:
        object_path = assets_root / "objects" / f"{item['id']}.png"
        source = None
        if item.get("asset_path"):
            source = _asset_source(
                source_root,
                item["asset_path"],
                f"object {item['id']}",
            )
            with Image.open(source) as source_image:
                sprite = prepare_sprite(
                    source_image,
                    item["size_px"],
                    item.get("pivot", [0.5, 0.5]),
                )
        else:
            sprite = _make_object_sprite(item)
        if item.get("glow"):
            sprite = ImageOps.expand(
                sprite,
                border=item["glow"]["radius_px"] * 3,
                fill=(0, 0, 0, 0),
            )
        _save_png(sprite, object_path)
        record(object_path, f"object_sprite:{item['id']}", source)
        glow_relative = None
        if item.get("glow"):
            glow_path = assets_root / "objects" / f"{item['id']}-glow.png"
            glow = make_glow(
                sprite,
                item["glow"]["color"],
                item["glow"]["radius_px"],
                item["glow"]["strength"],
            )
            _save_png(glow, glow_path)
            record(glow_path, f"object_glow:{item['id']}")
            glow_relative = glow_path.relative_to(destination).as_posix()
        object_records.append(
            {
                "id": item["id"],
                "layer_id": item["layer_id"],
                "path": object_path.relative_to(destination).as_posix(),
                "glow_path": glow_relative,
            }
        )

    rng = np.random.default_rng(particle_spec["seed"])
    x0, y0, x1, y1 = particle_spec["spawn_region"]
    particle_definitions = []
    for index in range(particle_spec["count"]):
        particle_definitions.append(
            {
                "id": f"leaf-{index:04d}",
                "x": float(rng.uniform(x0, x1)),
                "y": float(rng.uniform(y0, y1)),
                "start_seconds": float(rng.uniform(0.0, 0.65)),
                "phase": float(rng.uniform(0.0, math.tau)),
                "scale": float(rng.uniform(0.7, 1.35)),
            }
        )
    particle_path = assets_root / "particles.json"
    particle_path.write_text(
        json.dumps(particle_definitions, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    record(particle_path, "particle_definitions")

    metadata = {
        "background": background_path.relative_to(destination).as_posix(),
        "layers": layer_records,
        "water_mask": mask_path.relative_to(destination).as_posix(),
        "particle_sprite": sprite_path.relative_to(destination).as_posix(),
        "particles": particle_path.relative_to(destination).as_posix(),
        "objects": object_records,
    }
    return asset_records, source_records, metadata


class LoadedScene:
    """One opened, validated scene with all immutable raster assets resident."""

    def __init__(
        self,
        scene_directory: Path,
        record: dict[str, Any],
    ):
        self.scene_directory = scene_directory
        self.record = record
        self.job = record["job"]
        self.environment = self.job["environment"]
        self.motion = self.job["motion"]
        self.timeline = self.job["timeline"]
        self.output = self.job["output"]
        self.width, self.height = self.environment["size"]
        self.size = (self.width, self.height)
        self.compiled_scene_builds = 0
        self.asset_loads = 0
        self.evaluation_count = 0
        self.render_count = 0

        def load_image(relative: str, mode: str) -> Image.Image:
            path = scene_directory / Path(*relative.split("/"))
            with Image.open(path) as source:
                result = source.convert(mode).copy()
            self.asset_loads += 1
            return result

        metadata = record["compiled_scene"]
        self.background = load_image(metadata["background"], "RGB")
        self.layers = [
            {
                "id": item["id"],
                "order": item["order"],
                "parallax": item["parallax"],
                "image": load_image(item["path"], "RGBA"),
                "mask_path": item.get("mask_path"),
                "beam": (
                    load_image(item["beam_path"], "RGBA")
                    if item.get("beam_path")
                    else None
                ),
                "blend_mode": item.get("blend_mode", "normal"),
            }
            for item in metadata["layers"]
        ]
        self.water_mask = (
            np.asarray(load_image(metadata["water_mask"], "L"), dtype=np.float32)
            / 255.0
        )
        self.particle_sprite = load_image(metadata["particle_sprite"], "RGBA")
        self.particle_definitions = json.loads(
            (scene_directory / Path(*metadata["particles"].split("/"))).read_text(
                encoding="utf-8"
            )
        )
        self.asset_loads += 1
        self.object_sprites = {
            item["id"]: load_image(item["path"], "RGBA")
            for item in metadata["objects"]
        }
        self.object_glows = {
            item["id"]: load_image(item["glow_path"], "RGBA")
            for item in metadata["objects"]
            if item.get("glow_path")
        }

        x = np.arange(self.width, dtype=np.float32)[None, :]
        y = np.arange(self.height, dtype=np.float32)[:, None]
        self.x_grid = np.broadcast_to(x, (self.height, self.width))
        self.y_grid = np.broadcast_to(y, (self.height, self.width))
        self.x_normalized = self.x_grid / max(1, self.width - 1)
        self.y_normalized = self.y_grid / max(1, self.height - 1)
        self._layer_by_id = {item["id"]: item for item in self.layers}

    def _deform_water(self, image: Image.Image, time_seconds: float) -> Image.Image:
        amplitude = self.motion["water"]["amplitude_px"]
        if amplitude == 0:
            return image
        frequency = self.motion["water"]["frequency_hz"]
        if self.environment["water"].get("algorithm", "native") == "r119":
            return deform_water_r119(
                image,
                self.water_mask,
                self.x_grid,
                self.y_grid,
                time_seconds,
                amplitude,
                frequency,
            )
        sin_t, cos_t, slow_sin, slow_cos = wave_weights(time_seconds, frequency)
        x = self.x_normalized
        y = self.y_normalized
        phase_a = 2.0 * math.pi * (1.6 * y + 0.35 * x)
        phase_b = 2.0 * math.pi * (2.35 * y - 0.55 * x)
        dx = amplitude * (
            0.62 * (np.sin(phase_a) * cos_t + np.cos(phase_a) * sin_t)
            + 0.38 * (np.sin(phase_b) * slow_cos + np.cos(phase_b) * slow_sin)
        )
        dy = amplitude * 0.18 * np.sin(
            2.0 * math.pi * (0.65 * x + 0.42 * y) - 0.7 * math.pi * frequency * time_seconds
        )
        source = np.asarray(image, dtype=np.float32) / 255.0
        warped = bilinear_sample(source, self.x_grid + dx, self.y_grid + dy)
        mask = self.water_mask
        sampled_mask = bilinear_sample(
            mask[..., None],
            self.x_grid + dx,
            self.y_grid + dy,
        )[..., 0]
        weight = (mask * sampled_mask)[..., None]
        result = source * (1.0 - weight) + warped * weight
        return Image.fromarray(
            np.uint8(np.clip(result, 0.0, 1.0) * 255.0 + 0.5),
            mode="RGBA",
        )

    def evaluate(self, time_seconds: float) -> dict[str, Any]:
        if (
            type(time_seconds) not in (int, float)
            or not math.isfinite(time_seconds)
            or time_seconds < 0.0
        ):
            raise ValueError("evaluation time must be a finite non-negative number")
        camera = self.motion["camera"]
        camera_x = camera["amplitude_px"] * math.sin(
            math.tau * time_seconds / camera["period_seconds"]
        )
        object_poses = {}
        motion_objects = {item["id"]: item for item in self.motion["objects"]}
        for item in self.environment["objects"]:
            state = motion_objects[item["id"]]
            vx, vy = state["velocity_px_s"]
            phase = math.tau * state["frequency_hz"] * time_seconds + state["phase"]
            x = state["position"][0] * self.width + vx * time_seconds
            y = state["position"][1] * self.height + vy * time_seconds
            x += state["amplitude_px"] * math.sin(phase)
            y += state["amplitude_px"] * 0.28 * math.cos(phase * 0.73)
            object_poses[item["id"]] = {
                "x_px": x,
                "y_px": y,
                "rotation_degrees": item.get("rotation_degrees", 0.0)
                + state.get("rotation_amplitude_degrees", 8.0) * math.sin(phase),
                "scale": 1.0
                + state.get("scale_amplitude", 0.0) * math.sin(phase),
            }

        particle_motion = self.motion["particles"]
        visible_particles = []
        tau = particle_motion["tau_seconds"]
        terminal_speed = particle_motion["terminal_velocity_px_s"]
        for item in self.particle_definitions:
            elapsed = time_seconds - item["start_seconds"]
            if elapsed < 0.0:
                continue
            fall = terminal_speed * (
                elapsed - tau * (1.0 - math.exp(-elapsed / tau))
            )
            x = item["x"] * self.width
            x += particle_motion["wind_px_s"] * elapsed
            x += particle_motion["sway_px"] * (
                math.sin(2.1 * elapsed + item["phase"])
                - math.sin(item["phase"])
            )
            y = item["y"] * self.height + fall
            if y > self.height + self.environment["particles"]["size_px"] * 2:
                continue
            visible_particles.append(
                {
                    "id": item["id"],
                    "x_px": x,
                    "y_px": y,
                    "rotation_degrees": (
                        35.0 * math.sin(2.2 * elapsed + item["phase"])
                        + 18.0 * elapsed
                    ),
                    "scale": item["scale"],
                }
            )
        self.evaluation_count += 1
        return {
            "time_seconds": float(time_seconds),
            "camera_x_px": camera_x,
            "water_phase": math.tau
            * self.motion["water"]["frequency_hz"]
            * time_seconds,
            "objects": object_poses,
            "particles": visible_particles,
        }

    def _shift(self, layer: Image.Image, offset_x: float) -> Image.Image:
        if abs(offset_x) < 0.5:
            return layer
        shifted = Image.new("RGBA", self.size)
        _alpha_composite_clipped(shifted, layer, round(offset_x), 0)
        return shifted

    def render_at(self, time_seconds: float) -> tuple[Image.Image, dict[str, Any]]:
        state = self.evaluate(time_seconds)
        output = self.background.convert("RGBA")
        water_layer = self.environment["water"]["layer_id"]
        object_by_layer: dict[str, list[dict[str, Any]]] = {}
        object_specs = {
            item["id"]: item for item in self.environment["objects"]
        }
        for object_id, object_spec in object_specs.items():
            object_by_layer.setdefault(object_spec["layer_id"], []).append(
                object_spec
            )

        for layer_spec in sorted(
            self.environment["layers"],
            key=lambda item: item["order"],
        ):
            loaded_layer = self._layer_by_id[layer_spec["id"]]
            layer = loaded_layer["image"]
            if layer_spec["id"] == water_layer:
                layer = self._deform_water(layer, time_seconds)
            lighting = layer_spec.get("lighting")
            if lighting and lighting.get("illumination"):
                layer = apply_illumination(
                    layer,
                    time_seconds,
                    lighting["illumination"],
                )
            beam = loaded_layer["beam"]
            if beam is not None:
                beam_frame = beam.copy()
                gain = 0.94 + 0.06 * math.sin(
                    math.tau * lighting["beam"]["pulse_hz"] * time_seconds
                )
                beam_frame.putalpha(
                    beam_frame.getchannel("A").point(
                        lambda value: round(value * gain)
                    )
                )
                layer = layer.copy()
                layer.alpha_composite(beam_frame)
            offset_x = -state["camera_x_px"] * layer_spec["parallax"]
            composite(
                output,
                self._shift(layer, offset_x),
                loaded_layer["blend_mode"],
            )
            for item in sorted(
                object_by_layer.get(layer_spec["id"], []),
                key=lambda value: value.get("depth_order", 0),
            ):
                pose = state["objects"][item["id"]]
                sprite = self.object_sprites[item["id"]]
                glow = self.object_glows.get(item["id"])
                deformation = item.get("deformation")
                if deformation is not None:
                    sprite = organic_deform_r23(
                        sprite,
                        time_seconds,
                        deformation,
                    )
                    if glow is not None:
                        glow = organic_deform_r23(glow, time_seconds, deformation)
                if not math.isclose(pose["scale"], 1.0):
                    size = (
                        max(1, round(sprite.width * pose["scale"])),
                        max(1, round(sprite.height * pose["scale"])),
                    )
                    sprite = sprite.resize(size, Image.Resampling.BICUBIC)
                    if glow is not None:
                        glow = glow.resize(size, Image.Resampling.BICUBIC)
                sprite = sprite.rotate(
                    pose["rotation_degrees"],
                    resample=Image.Resampling.BICUBIC,
                    expand=False,
                )
                if glow is not None:
                    glow = glow.rotate(
                        pose["rotation_degrees"],
                        resample=Image.Resampling.BICUBIC,
                        expand=False,
                    )
                x = round(pose["x_px"] + offset_x - sprite.width / 2)
                y = round(pose["y_px"] - sprite.height / 2)
                if glow is not None:
                    _alpha_composite_clipped(output, glow, x, y)
                _alpha_composite_clipped(output, sprite, x, y)

        for particle in state["particles"]:
            sprite = self.particle_sprite
            scale = particle["scale"]
            sprite = sprite.resize(
                (
                    max(1, round(sprite.width * scale)),
                    max(1, round(sprite.height * scale)),
                ),
                Image.Resampling.BICUBIC,
            )
            sprite = sprite.rotate(
                particle["rotation_degrees"],
                resample=Image.Resampling.BICUBIC,
                expand=True,
            )
            x = round(particle["x_px"] - sprite.width / 2)
            y = round(particle["y_px"] - sprite.height / 2)
            _alpha_composite_clipped(output, sprite, x, y)

        self.render_count += 1
        return output.convert("RGB"), state


def load_compiled_scene(
    scene_directory: Path,
    record: dict[str, Any],
) -> LoadedScene:
    return LoadedScene(scene_directory, record)
