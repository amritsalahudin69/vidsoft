"""Strict, renderer-neutral contract for the independent native provider."""
from __future__ import annotations

import math
import json
import re
from pathlib import Path
from typing import Any


def _registered_native_capabilities() -> frozenset[str]:
    registry_path = Path(__file__).resolve().parents[1] / "providers.json"
    registry = json.loads(registry_path.read_text(encoding="utf-8"))
    providers = [
        item
        for item in registry.get("providers", [])
        if item.get("id") == "vidsoft-native"
    ]
    if len(providers) != 1:
        raise ValueError("providers.json must register vidsoft-native exactly once")
    capabilities = providers[0].get("capabilities")
    if (
        not isinstance(capabilities, list)
        or not capabilities
        or any(not isinstance(item, str) or not item for item in capabilities)
        or len(set(capabilities)) != len(capabilities)
    ):
        raise ValueError("native provider capabilities in providers.json are invalid")
    return frozenset(capabilities)


SUPPORTED_CAPABILITIES = _registered_native_capabilities()

class BlockedRequest(ValueError):
    """A validly reported request that exceeds this provider's declared scope."""

    def __init__(self, reason: str, *, rebuild_required: bool = False):
        super().__init__(reason)
        self.reason = reason
        self.rebuild_required = rebuild_required


def _number(value: Any, minimum: float, maximum: float) -> bool:
    return (
        type(value) in (int, float)
        and math.isfinite(value)
        and minimum <= value <= maximum
    )


def _color(value: Any, field: str) -> None:
    if (
        not isinstance(value, list)
        or len(value) not in (3, 4)
        or any(type(channel) is not int or not 0 <= channel <= 255 for channel in value)
    ):
        raise ValueError(f"{field} must be an RGB or RGBA byte array")


def _normalized_point(value: Any, field: str) -> None:
    if (
        not isinstance(value, list)
        or len(value) != 2
        or any(not _number(axis, 0.0, 1.0) for axis in value)
    ):
        raise ValueError(f"{field} must contain normalized [x, y] coordinates")


def _asset_path(value: Any, field: str, *, optional: bool = False) -> None:
    if optional and value is None:
        return
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty local asset path")


def _validate_lighting(value: Any, field: str) -> None:
    required = {"exposure", "tint"}
    allowed = required | {"key_light", "beam", "illumination"}
    if not isinstance(value, dict) or not required.issubset(value) or set(value) - allowed:
        raise ValueError(f"{field} requires exposure and tint with optional lighting effects")
    if not _number(value["exposure"], 0.1, 3.0):
        raise ValueError(f"{field}.exposure must be within 0.1..3")
    _color(value["tint"], f"{field}.tint")

    key = value.get("key_light")
    if key is not None:
        if not isinstance(key, dict) or set(key) != {
            "position",
            "color",
            "intensity",
            "radius",
        }:
            raise ValueError(f"{field}.key_light has missing or unexpected fields")
        _normalized_point(key["position"], f"{field}.key_light.position")
        _color(key["color"], f"{field}.key_light.color")
        if not _number(key["intensity"], 0.0, 1.0) or not _number(
            key["radius"], 0.01, 2.0
        ):
            raise ValueError(f"{field}.key_light intensity or radius is outside bounds")

    beam = value.get("beam")
    if beam is not None:
        if not isinstance(beam, dict) or set(beam) != {
            "source",
            "target",
            "width",
            "color",
            "intensity",
            "falloff",
            "pulse_hz",
        }:
            raise ValueError(f"{field}.beam has missing or unexpected fields")
        _normalized_point(beam["source"], f"{field}.beam.source")
        _normalized_point(beam["target"], f"{field}.beam.target")
        if beam["source"] == beam["target"]:
            raise ValueError(f"{field}.beam source and target must differ")
        _color(beam["color"], f"{field}.beam.color")
        if not _number(beam["width"], 0.001, 0.25):
            raise ValueError(f"{field}.beam.width must be within 0.001..0.25")
        if not _number(beam["intensity"], 0.0, 1.0):
            raise ValueError(f"{field}.beam.intensity must be within 0..1")
        if not _number(beam["falloff"], 0.0, 12.0):
            raise ValueError(f"{field}.beam.falloff must be within 0..12")
        if not _number(beam["pulse_hz"], 0.0, 5.0):
            raise ValueError(f"{field}.beam.pulse_hz must be within 0..5")

    illumination = value.get("illumination")
    if illumination is not None:
        if not isinstance(illumination, dict) or set(illumination) != {
            "center",
            "radius",
            "intensity",
            "pulse_rate",
            "spatial_frequency",
        }:
            raise ValueError(f"{field}.illumination has missing or unexpected fields")
        _normalized_point(illumination["center"], f"{field}.illumination.center")
        radius = illumination["radius"]
        if (
            not isinstance(radius, list)
            or len(radius) != 2
            or any(not _number(item, 0.01, 2.0) for item in radius)
        ):
            raise ValueError(f"{field}.illumination.radius must contain values in 0.01..2")
        if not _number(illumination["intensity"], 0.0, 0.2):
            raise ValueError(f"{field}.illumination.intensity must be within 0..0.2")
        if not _number(illumination["pulse_rate"], 0.0, 10.0):
            raise ValueError(f"{field}.illumination.pulse_rate must be within 0..10")
        if not _number(illumination["spatial_frequency"], 0.0, 200.0):
            raise ValueError(f"{field}.illumination.spatial_frequency must be within 0..200")


def _validate_atmosphere(value: Any, field: str) -> None:
    if not isinstance(value, dict) or set(value) != {"color", "density", "falloff"}:
        raise ValueError(f"{field} requires color, density and falloff")
    _color(value["color"], f"{field}.color")
    if not _number(value["density"], 0.0, 1.0):
        raise ValueError(f"{field}.density must be within 0..1")
    falloff = value["falloff"]
    if (
        not isinstance(falloff, list)
        or len(falloff) != 2
        or any(not _number(item, 0.0, 1.0) for item in falloff)
        or falloff[0] >= falloff[1]
    ):
        raise ValueError(f"{field}.falloff must be increasing normalized y coordinates")


def _validate_layer_mask(value: Any, field: str) -> None:
    if not isinstance(value, dict) or "asset_path" not in value:
        raise ValueError(f"{field} requires an asset_path")
    if set(value) - {"asset_path", "fit"}:
        raise ValueError(f"{field} has unexpected fields")
    _asset_path(value["asset_path"], f"{field}.asset_path")
    if value.get("fit", "cover") not in {"cover", "contain", "stretch"}:
        raise ValueError(f"{field}.fit must be cover, contain or stretch")


def _shape(shape: Any, field: str) -> None:
    if not isinstance(shape, dict):
        raise ValueError(f"{field} must be an object")
    kind = shape.get("kind")
    if kind == "rect" or kind == "ellipse":
        if set(shape) != {"kind", "box", "fill"}:
            raise ValueError(f"{field} requires kind, box and fill")
        box = shape["box"]
        if (
            not isinstance(box, list)
            or len(box) != 4
            or any(not _number(value, 0.0, 1.0) for value in box)
            or box[0] > box[2]
            or box[1] > box[3]
        ):
            raise ValueError(f"{field}.box must be normalized [x0, y0, x1, y1]")
        _color(shape["fill"], f"{field}.fill")
    elif kind == "polygon" or kind == "line":
        expected = {"kind", "points", "fill"}
        if kind == "line":
            expected.add("width_px")
        if set(shape) != expected:
            raise ValueError(f"{field} fields do not match {kind} shape")
        points = shape["points"]
        minimum_points = 3 if kind == "polygon" else 2
        if not isinstance(points, list) or len(points) < minimum_points:
            raise ValueError(f"{field}.points has too few vertices")
        for index, point in enumerate(points):
            _normalized_point(point, f"{field}.points[{index}]")
        _color(shape["fill"], f"{field}.fill")
        if kind == "line" and (
            type(shape["width_px"]) is not int or not 1 <= shape["width_px"] <= 128
        ):
            raise ValueError(f"{field}.width_px must be an integer in 1..128")
    else:
        raise ValueError(f"{field}.kind is unsupported")


def validate_job(job: Any) -> dict[str, Any]:
    required = {
        "schema_version",
        "scene_id",
        "requires",
        "environment",
        "motion",
        "timeline",
        "output",
    }
    if not isinstance(job, dict) or set(job) != required:
        raise ValueError("job has missing or unexpected fields")
    if job["schema_version"] != 1:
        raise ValueError("unsupported job schema_version")
    if not isinstance(job["scene_id"], str) or not re.fullmatch(
        r"[a-z0-9][a-z0-9._-]{0,63}", job["scene_id"]
    ):
        raise ValueError("scene_id must be a lowercase portable identifier")

    requires = job["requires"]
    if (
        not isinstance(requires, list)
        or not requires
        or any(not isinstance(item, str) or not item for item in requires)
        or len(set(requires)) != len(requires)
    ):
        raise ValueError("requires must be a non-empty unique string list")
    unsupported = sorted(set(requires) - SUPPORTED_CAPABILITIES)
    if unsupported:
        raise BlockedRequest("unsupported capabilities: " + ", ".join(unsupported))

    environment = job["environment"]
    environment_fields = {
        "environment_kind",
        "size",
        "seed",
        "background",
        "layers",
        "water",
        "particles",
        "objects",
    }
    if not isinstance(environment, dict) or set(environment) != environment_fields:
        raise ValueError("environment has missing or unexpected fields")
    if not isinstance(environment["environment_kind"], str) or not re.fullmatch(
        r"[a-z0-9][a-z0-9_-]{0,47}", environment["environment_kind"]
    ):
        raise ValueError("environment.environment_kind must be a portable identifier")
    size = environment["size"]
    if (
        not isinstance(size, list)
        or len(size) != 2
        or any(type(value) is not int or not 64 <= value <= 4096 for value in size)
    ):
        raise ValueError("environment.size must contain integer dimensions in 64..4096")
    width, height = size
    if type(environment["seed"]) is not int:
        raise ValueError("environment.seed must be an integer")

    background = environment["background"]
    if (
        not isinstance(background, dict)
        or not {"rgb", "asset_path"}.issubset(background)
        or set(background) - {"rgb", "asset_path", "asset_fit"}
    ):
        raise ValueError("background requires rgb and asset_path with optional asset_fit")
    _color(background["rgb"], "background.rgb")
    _asset_path(background["asset_path"], "background.asset_path", optional=True)
    if background.get("asset_fit", "cover") not in {"cover", "contain", "stretch"}:
        raise ValueError("background.asset_fit must be cover, contain or stretch")

    layers = environment["layers"]
    if not isinstance(layers, list) or not layers:
        raise ValueError("environment.layers must contain at least one layer")
    layer_ids: set[str] = set()
    layer_orders: set[int] = set()
    required_layer_fields = {"id", "order", "parallax", "asset_path", "shapes"}
    optional_layer_fields = {
        "asset_fit",
        "mask",
        "blend_mode",
        "lighting",
        "atmosphere",
    }
    for index, layer in enumerate(layers):
        field = f"environment.layers[{index}]"
        if (
            not isinstance(layer, dict)
            or not required_layer_fields.issubset(layer)
            or set(layer) - required_layer_fields - optional_layer_fields
        ):
            raise ValueError(f"{field} has missing or unexpected fields")
        if (
            not isinstance(layer["id"], str)
            or not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,31}", layer["id"])
            or layer["id"] in layer_ids
        ):
            raise ValueError(f"{field}.id is invalid or duplicated")
        if type(layer["order"]) is not int or layer["order"] in layer_orders:
            raise ValueError(f"{field}.order must be a unique integer")
        if not _number(layer["parallax"], 0.0, 2.0):
            raise ValueError(f"{field}.parallax must be within 0..2")
        _asset_path(layer["asset_path"], f"{field}.asset_path", optional=True)
        if layer.get("asset_fit", "cover") not in {"cover", "contain", "stretch"}:
            raise ValueError(f"{field}.asset_fit must be cover, contain or stretch")
        if "mask" in layer:
            _validate_layer_mask(layer["mask"], f"{field}.mask")
        if layer.get("blend_mode", "normal") not in {"normal", "screen", "add"}:
            raise ValueError(f"{field}.blend_mode is unsupported")
        if "lighting" in layer:
            _validate_lighting(layer["lighting"], f"{field}.lighting")
        if "atmosphere" in layer:
            _validate_atmosphere(layer["atmosphere"], f"{field}.atmosphere")
        if not isinstance(layer["shapes"], list):
            raise ValueError(f"{field}.shapes must be a list")
        for shape_index, item in enumerate(layer["shapes"]):
            _shape(item, f"{field}.shapes[{shape_index}]")
        layer_ids.add(layer["id"])
        layer_orders.add(layer["order"])

    water = environment["water"]
    if (
        not isinstance(water, dict)
        or not {"layer_id", "mask"}.issubset(water)
        or set(water) - {"layer_id", "mask", "algorithm"}
    ):
        raise ValueError("environment.water requires layer_id and mask")
    if water["layer_id"] not in layer_ids:
        raise ValueError("environment.water.layer_id must identify an existing layer")
    if water.get("algorithm", "native") not in {"native", "r119"}:
        raise ValueError("environment.water.algorithm is unsupported")
    mask = water["mask"]
    if not isinstance(mask, dict):
        raise ValueError("water.mask must contain polygon or asset_path")
    if "asset_path" in mask:
        _validate_layer_mask(mask, "water.mask")
    elif "polygon" in mask:
        if set(mask) != {"polygon"}:
            raise ValueError("water.mask polygon has unexpected fields")
        if not isinstance(mask["polygon"], list) or len(mask["polygon"]) < 3:
            raise ValueError("water.mask.polygon requires at least three points")
        for index, point in enumerate(mask["polygon"]):
            _normalized_point(point, f"water.mask.polygon[{index}]")
    else:
        raise ValueError("water.mask requires polygon or asset_path")

    particles = environment["particles"]
    if not isinstance(particles, dict) or set(particles) != {
        "count",
        "seed",
        "spawn_region",
        "size_px",
        "sprite_asset_path",
        "color",
    }:
        raise ValueError("environment.particles has missing or unexpected fields")
    if type(particles["count"]) is not int or not 0 <= particles["count"] <= 400:
        raise ValueError("particle count must be an integer in 0..400")
    if type(particles["seed"]) is not int:
        raise ValueError("particle seed must be an integer")
    region = particles["spawn_region"]
    if (
        not isinstance(region, list)
        or len(region) != 4
        or any(not _number(value, 0.0, 1.0) for value in region)
        or region[0] > region[2]
        or region[1] > region[3]
    ):
        raise ValueError("particles.spawn_region must be normalized [x0, y0, x1, y1]")
    if not _number(particles["size_px"], 2.0, 64.0):
        raise ValueError("particles.size_px must be within 2..64")
    _asset_path(
        particles["sprite_asset_path"],
        "particles.sprite_asset_path",
        optional=True,
    )
    _color(particles["color"], "particles.color")

    objects = environment["objects"]
    if not isinstance(objects, list) or len(objects) > 32:
        raise ValueError("environment.objects must contain at most 32 objects")
    object_ids: set[str] = set()
    for index, item in enumerate(objects):
        field = f"environment.objects[{index}]"
        required_object_fields = {"id", "kind", "layer_id", "size_px"}
        optional_object_fields = {
            "color",
            "asset_path",
            "pivot",
            "depth_order",
            "rotation_degrees",
            "deformation",
            "glow",
        }
        if (
            not isinstance(item, dict)
            or not required_object_fields.issubset(item)
            or set(item) - required_object_fields - optional_object_fields
        ):
            raise ValueError(f"{field} has missing or unexpected fields")
        if (
            not isinstance(item["id"], str)
            or not item["id"]
            or item["id"] in object_ids
            or item["kind"] not in {"lantern", "buoy", "firefly", "sprite"}
            or item["layer_id"] not in layer_ids
        ):
            raise ValueError(f"{field} identity, kind or layer is invalid")
        if not _number(item["size_px"], 2.0, min(width, height) * 0.25):
            raise ValueError(f"{field}.size_px is outside the scene bounds")
        _asset_path(item.get("asset_path"), f"{field}.asset_path", optional=True)
        if item.get("asset_path") and item["kind"] != "sprite":
            raise ValueError(f"{field}.asset_path requires kind=sprite")
        if item["kind"] == "sprite" and not item.get("asset_path"):
            raise ValueError(f"{field}.kind=sprite requires asset_path")
        if "color" in item:
            _color(item["color"], f"{field}.color")
        elif not item.get("asset_path"):
            raise ValueError(f"{field}.color is required for generated objects")
        if "pivot" in item:
            _normalized_point(item["pivot"], f"{field}.pivot")
        if "depth_order" in item and (
            type(item["depth_order"]) is not int
            or not -10000 <= item["depth_order"] <= 10000
        ):
            raise ValueError(f"{field}.depth_order must be an integer in -10000..10000")
        if "rotation_degrees" in item and not _number(
            item["rotation_degrees"], -360.0, 360.0
        ):
            raise ValueError(f"{field}.rotation_degrees must be within -360..360")
        deformation = item.get("deformation")
        if deformation is not None:
            if not isinstance(deformation, dict) or set(deformation) != {
                "algorithm",
                "period_seconds",
                "phase",
                "strength",
            }:
                raise ValueError(f"{field}.deformation has missing or unexpected fields")
            if deformation["algorithm"] != "r23_organic":
                raise ValueError(f"{field}.deformation.algorithm is unsupported")
            if not _number(deformation["period_seconds"], 0.1, 60.0):
                raise ValueError(f"{field}.deformation.period_seconds must be within 0.1..60")
            if not _number(deformation["phase"], -100.0, 100.0):
                raise ValueError(f"{field}.deformation.phase must be within -100..100")
            if not _number(deformation["strength"], 0.0, 1.0):
                raise ValueError(f"{field}.deformation.strength must be within 0..1")
        glow = item.get("glow")
        if glow is not None:
            if not isinstance(glow, dict) or set(glow) != {
                "color",
                "radius_px",
                "strength",
            }:
                raise ValueError(f"{field}.glow has missing or unexpected fields")
            _color(glow["color"], f"{field}.glow.color")
            if type(glow["radius_px"]) is not int or not 1 <= glow["radius_px"] <= 96:
                raise ValueError(f"{field}.glow.radius_px must be an integer in 1..96")
            if not _number(glow["strength"], 0.0, 1.0):
                raise ValueError(f"{field}.glow.strength must be within 0..1")
        object_ids.add(item["id"])

    motion = job["motion"]
    required_motion = {"water", "particles", "camera", "objects"}
    optional_motion = {"environmental_dynamics"}
    if (
        not isinstance(motion, dict)
        or not required_motion.issubset(motion)
        or set(motion) - required_motion - optional_motion
    ):
        raise ValueError("motion requires water, particles, camera and objects")
    if "environmental_dynamics" in motion:
        if not isinstance(motion["environmental_dynamics"], dict):
            raise ValueError("motion.environmental_dynamics must be an object")
    environmental_dynamics = motion.get("environmental_dynamics")
    if environmental_dynamics is not None:
        from .environment_dynamics import validate_environment_dynamics

        validate_environment_dynamics(
            environmental_dynamics,
            environment=environment,
        )
    if not isinstance(motion["water"], dict) or set(motion["water"]) != {
        "amplitude_px",
        "frequency_hz",
    }:
        raise ValueError("motion.water requires amplitude_px and frequency_hz")
    if not _number(motion["water"]["amplitude_px"], 0.0, min(width, height) * 0.12):
        raise ValueError("water amplitude is outside the scene bounds")
    if not _number(motion["water"]["frequency_hz"], 0.0, 4.0):
        raise ValueError("water frequency is outside 0..4 Hz")

    particle_motion = motion["particles"]
    if not isinstance(particle_motion, dict) or set(particle_motion) != {
        "terminal_velocity_px_s",
        "tau_seconds",
        "wind_px_s",
        "sway_px",
    }:
        raise ValueError("motion.particles has missing or unexpected fields")
    if not _number(particle_motion["terminal_velocity_px_s"], 0.0, 500.0):
        raise ValueError("particle terminal velocity must be within 0..500 px/s")
    if not _number(particle_motion["tau_seconds"], 0.05, 10.0):
        raise ValueError("particle tau_seconds must be within 0.05..10")
    if not _number(particle_motion["wind_px_s"], -200.0, 200.0):
        raise ValueError("particle wind_px_s must be within -200..200")
    if not _number(particle_motion["sway_px"], 0.0, min(width, height) * 0.5):
        raise ValueError("particle sway_px is outside the scene bounds")

    camera = motion["camera"]
    if not isinstance(camera, dict) or set(camera) != {
        "amplitude_px",
        "period_seconds",
    }:
        raise ValueError("motion.camera has missing or unexpected fields")
    if not _number(camera["amplitude_px"], 0.0, width * 0.2):
        raise ValueError("camera amplitude is outside the scene bounds")
    if not _number(camera["period_seconds"], 0.1, 120.0):
        raise ValueError("camera period_seconds must be within 0.1..120")

    moving_objects = motion["objects"]
    if not isinstance(moving_objects, list) or len(moving_objects) != len(objects):
        raise ValueError("motion.objects must match environment.objects exactly")
    moving_ids: set[str] = set()
    for index, item in enumerate(moving_objects):
        field = f"motion.objects[{index}]"
        required_motion_fields = {
            "id",
            "position",
            "velocity_px_s",
            "amplitude_px",
            "frequency_hz",
            "phase",
        }
        optional_motion_fields = {"rotation_amplitude_degrees", "scale_amplitude"}
        if (
            not isinstance(item, dict)
            or not required_motion_fields.issubset(item)
            or set(item) - required_motion_fields - optional_motion_fields
        ):
            raise ValueError(f"{field} has missing or unexpected fields")
        if item["id"] not in object_ids or item["id"] in moving_ids:
            raise ValueError(f"{field}.id is unknown or duplicated")
        _normalized_point(item["position"], f"{field}.position")
        velocity = item["velocity_px_s"]
        if (
            not isinstance(velocity, list)
            or len(velocity) != 2
            or any(not _number(value, -500.0, 500.0) for value in velocity)
        ):
            raise ValueError(f"{field}.velocity_px_s must be a two-axis px/s vector")
        if not _number(item["amplitude_px"], 0.0, min(width, height) * 0.25):
            raise ValueError(f"{field}.amplitude_px is outside the scene bounds")
        if not _number(item["frequency_hz"], 0.0, 4.0):
            raise ValueError(f"{field}.frequency_hz is outside 0..4 Hz")
        if not _number(item["phase"], -100.0, 100.0):
            raise ValueError(f"{field}.phase is outside -100..100")
        if "rotation_amplitude_degrees" in item and not _number(
            item["rotation_amplitude_degrees"], 0.0, 360.0
        ):
            raise ValueError(f"{field}.rotation_amplitude_degrees must be within 0..360")
        if "scale_amplitude" in item and not _number(
            item["scale_amplitude"], 0.0, 0.9
        ):
            raise ValueError(f"{field}.scale_amplitude must be within 0..0.9")
        moving_ids.add(item["id"])

    timeline = job["timeline"]
    if not isinstance(timeline, dict) or set(timeline) != {"fps", "frames"}:
        raise ValueError("timeline requires fps and frames")
    if type(timeline["fps"]) is not int or not 12 <= timeline["fps"] <= 60:
        raise ValueError("timeline.fps must be an integer in 12..60")
    if type(timeline["frames"]) is not int or not 2 <= timeline["frames"] <= 1800:
        raise ValueError("timeline.frames must be an integer in 2..1800")

    output = job["output"]
    if not isinstance(output, dict) or set(output) != {"optical_mode", "pitch"}:
        raise ValueError("output requires optical_mode and pitch")
    if output["optical_mode"] not in {"trademark", "smooth"}:
        raise ValueError("unsupported optical_mode")
    if type(output["pitch"]) is not int or not 2 <= output["pitch"] <= 64:
        raise ValueError("output.pitch must be an integer in 2..64")

    configured_features = {
        "high_resolution_raster_layers": any(
            bool(layer["asset_path"]) for layer in layers
        ),
        "external_rgba_objects": any(bool(item.get("asset_path")) for item in objects),
        "layer_lighting": any("lighting" in layer for layer in layers),
        "atmospheric_depth": any(
            "atmosphere" in layer
            or any(
                key in layer.get("lighting", {})
                for key in ("beam", "illumination")
            )
            for layer in layers
        ),
        "organic_deformation": any(item.get("deformation") for item in objects),
        "historical_water_dynamics": water.get("algorithm", "native") == "r119",
        "shared_wind_field": (
            environmental_dynamics is not None
            and environmental_dynamics["wind"]["speed_px_s"] > 0
        ),
        "water_travelling_waves": (
            environmental_dynamics is not None
            and environmental_dynamics["water"]["enabled"]
            and environmental_dynamics["water"]["wave"]["amplitude_px"] > 0
        ),
        "fog_advection": (
            environmental_dynamics is not None
            and environmental_dynamics["fog"]["enabled"]
            and (
                environmental_dynamics["fog"]["layer_response"] > 0
                or any(
                    response > 0
                    for response in environmental_dynamics["fog"]["object_responses"].values()
                )
            )
        ),
    }
    undeclared = sorted(
        capability
        for capability, configured in configured_features.items()
        if configured and capability not in requires
    )
    if undeclared:
        raise BlockedRequest(
            "configured capabilities must be explicitly declared: "
            + ", ".join(undeclared)
        )

    required_features = {
        "mask_driven_water": True,
        "seeded_falling_particles": particles["count"] > 0,
        "camera_parallax": camera["amplitude_px"] > 0,
        "independent_object_motion": bool(moving_objects),
        "layered_compositing": len(layers) > 1,
        "high_resolution_raster_layers": configured_features[
            "high_resolution_raster_layers"
        ],
        "external_rgba_objects": configured_features["external_rgba_objects"],
        "layer_lighting": configured_features["layer_lighting"],
        "atmospheric_depth": configured_features["atmospheric_depth"],
        "organic_deformation": configured_features["organic_deformation"],
        "historical_water_dynamics": configured_features[
            "historical_water_dynamics"
        ],
        "shared_wind_field": configured_features["shared_wind_field"],
        "water_travelling_waves": configured_features["water_travelling_waves"],
        "fog_advection": configured_features["fog_advection"],
    }
    absent = sorted(
        capability
        for capability in requires
        if capability in required_features and not required_features[capability]
    )
    if absent:
        raise BlockedRequest(
            "required capability has no corresponding scene input: "
            + ", ".join(absent)
        )
    return job


def plan_job(job: Any) -> dict[str, Any]:
    try:
        validated = validate_job(job)
    except BlockedRequest as exc:
        return {
            "status": "BLOCKED",
            "provider": "vidsoft-native",
            "reason": exc.reason,
            "rebuild_required": exc.rebuild_required,
        }
    except (TypeError, ValueError) as exc:
        return {
            "status": "BLOCKED",
            "provider": "vidsoft-native",
            "reason": str(exc),
            "rebuild_required": False,
        }
    return {
        "status": "PLANNED",
        "provider": "vidsoft-native",
        "scene_id": validated["scene_id"],
        "size": validated["environment"]["size"],
        "fps": validated["timeline"]["fps"],
        "frames": validated["timeline"]["frames"],
        "capabilities": sorted(validated["requires"]),
    }
