"""Typed, bounded extension contract for normal native scene loading."""
from __future__ import annotations

import math
from typing import Any, Mapping, Protocol

from PIL import Image

from .environment_dynamics import (
    WindField,
    advect_rgba_layer,
    deform_masked_water,
    validate_environment_dynamics,
)
from .scene import LoadedScene


class SceneExtension(Protocol):
    """Attach motion behavior after the Shared Core has loaded a scene."""

    def attach(
        self,
        scene: LoadedScene,
        configuration: Mapping[str, Any],
    ) -> LoadedScene: ...


class EnvironmentalScene(LoadedScene):
    """SR-07B motion adapter; compiled scene assets remain resident and immutable."""

    @classmethod
    def adopt(
        cls,
        scene: LoadedScene,
        configuration: Mapping[str, Any],
    ) -> "EnvironmentalScene":
        config = validate_environment_dynamics(
            dict(configuration),
            environment=scene.environment,
        )
        adapted = cls.__new__(cls)
        adapted.__dict__.update(scene.__dict__)
        adapted.dynamics = config
        adapted.wind = WindField.from_mapping(config["wind"])
        adapted._fog_layer = adapted._layer_by_id.get(config["fog"]["layer_id"])
        adapted._fog_source = (
            adapted._fog_layer["image"].copy()
            if adapted._fog_layer is not None
            else None
        )
        adapted._particle_by_id = {
            item["id"]: item for item in adapted.particle_definitions
        }
        return adapted

    def _deform_water(self, image: Image.Image, time_seconds: float) -> Image.Image:
        result = super()._deform_water(image, time_seconds)
        water = self.dynamics["water"]
        if not water["enabled"]:
            return result
        depth_map = self.water_mask * float(water["depth"])
        return deform_masked_water(
            result,
            self.water_mask,
            self.x_grid,
            self.y_grid,
            time_seconds,
            water["wave"],
            depth=depth_map,
        )

    def evaluate(self, time_seconds: float) -> dict[str, Any]:
        state = super().evaluate(time_seconds)
        fog_responses = self.dynamics["fog"]["object_responses"]
        object_motion = {
            item["id"]: item for item in self.motion["objects"]
        }
        for object_id, response in fog_responses.items():
            spec = object_motion[object_id]
            depth = min(1.0, max(0.0, float(spec["position"][1])))
            origin = (
                float(spec["position"][0]) * self.width,
                float(spec["position"][1]) * self.height,
            )
            wind_x, wind_y = self.wind.displacement(
                time_seconds,
                origin,
                response=float(response),
                depth=depth,
            )
            velocity_x, velocity_y = spec["velocity_px_s"]
            state["objects"][object_id]["x_px"] += (
                wind_x - velocity_x * time_seconds
            )
            state["objects"][object_id]["y_px"] += (
                wind_y - velocity_y * time_seconds
            )

        particle_motion = self.motion["particles"]
        response = float(self.dynamics["particle_response"])
        sway_scale = float(self.dynamics["particle_sway_scale"])
        for particle in state["particles"]:
            definition = self._particle_by_id[particle["id"]]
            start = float(definition["start_seconds"])
            elapsed = time_seconds - start
            origin = (
                float(definition["x"]) * self.width,
                float(definition["y"]) * self.height,
            )
            depth = min(1.0, max(0.0, float(definition["y"])))
            wind_x, wind_y = self.wind.displacement_between(
                start,
                time_seconds,
                origin,
                response=response,
                depth=depth,
            )
            base_sway = particle_motion["sway_px"] * (
                math.sin(2.1 * elapsed + definition["phase"])
                - math.sin(definition["phase"])
            )
            particle["x_px"] = origin[0] + wind_x + base_sway * sway_scale
            particle["y_px"] += wind_y

        state["environmental_dynamics"] = {
            "wind_direction": list(self.wind.direction),
            "wind_speed_px_s": self.wind.speed_px_s,
            "water_enabled": self.dynamics["water"]["enabled"],
            "fog_enabled": self.dynamics["fog"]["enabled"],
        }
        return state

    def render_at(self, time_seconds: float) -> tuple[Image.Image, dict[str, Any]]:
        fog = self.dynamics["fog"]
        if not fog["enabled"]:
            return super().render_at(time_seconds)
        fog_layer = self._fog_layer
        fog_source = self._fog_source
        if fog_layer is None or fog_source is None:
            raise RuntimeError("validated fog layer was not loaded")
        center = (self.width * 0.5, self.height * 0.42)
        displacement = self.wind.displacement(
            time_seconds,
            center,
            response=float(fog["layer_response"]),
            depth=0.42,
        )
        fog_layer["image"] = advect_rgba_layer(fog_source, displacement)
        try:
            return super().render_at(time_seconds)
        finally:
            fog_layer["image"] = fog_source


class EnvironmentalDynamicsAdapter:
    """Single first-party extension; no dynamic module loading or second registry."""

    def attach(
        self,
        scene: LoadedScene,
        configuration: Mapping[str, Any],
    ) -> EnvironmentalScene:
        return EnvironmentalScene.adopt(scene, configuration)
