from __future__ import annotations

import math
import sys
import unittest
from pathlib import Path

import numpy as np
from PIL import Image


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from vidsoftnative.environment_dynamics import (  # noqa: E402
    WindField,
    advect_rgba_layer,
    deform_masked_water,
    precipitation_position,
    travelling_wave_phase,
)


WIND = WindField.from_mapping(
    {
        "speed_px_s": 18.0,
        "direction": [-0.95, 0.31],
        "gust_fraction": 0.18,
        "gust_hz": 0.28,
        "phase_rad": 0.35,
        "spatial_wavelength_px": 900.0,
    }
)
WATER = {
    "direction": [0.93, 0.36],
    "amplitude_px": 4.8,
    "wavelength_px": 220.0,
    "frequency_hz": 0.46,
    "phase_rad": 0.2,
    "secondary_ratio": 0.24,
}


class EnvironmentalDynamicsTests(unittest.TestCase):
    def test_wind_is_absolute_time_shared_direction_and_response_scaled(self) -> None:
        origin = (80.0, 40.0)
        first = WIND.displacement(2.0, origin, response=1.0, depth=0.8)
        WIND.displacement(0.4, origin, response=0.4, depth=0.5)
        second = WIND.displacement(2.0, origin, response=1.0, depth=0.8)
        self.assertEqual(first, second)
        self.assertEqual(WIND.displacement(0.0, origin), (0.0, 0.0))
        low_response = WIND.displacement(2.0, origin, response=0.4, depth=0.8)
        self.assertAlmostEqual(low_response[0], first[0] * 0.4)
        self.assertAlmostEqual(low_response[1], first[1] * 0.4)
        self.assertEqual(
            WIND.displacement(2.0, origin, mask_weight=0.0),
            (0.0, 0.0),
        )
        cross = first[0] * WIND.direction[1] - first[1] * WIND.direction[0]
        self.assertAlmostEqual(cross, 0.0, places=10)

    def test_water_wave_propagates_at_frequency_times_wavelength(self) -> None:
        direction = np.asarray(WATER["direction"], dtype=float)
        direction /= np.linalg.norm(direction)
        travel_distance = WATER["frequency_hz"] * WATER["wavelength_px"] * 1.7
        start = np.asarray([120.0, 80.0])
        end = start + direction * travel_distance
        phase_start = travelling_wave_phase(
            *start,
            0.0,
            direction=tuple(WATER["direction"]),
            wavelength_px=WATER["wavelength_px"],
            frequency_hz=WATER["frequency_hz"],
            phase_rad=WATER["phase_rad"],
        )
        phase_end = travelling_wave_phase(
            *end,
            1.7,
            direction=tuple(WATER["direction"]),
            wavelength_px=WATER["wavelength_px"],
            frequency_hz=WATER["frequency_hz"],
            phase_rad=WATER["phase_rad"],
        )
        self.assertAlmostEqual(math.remainder(phase_end - phase_start, math.tau), 0.0, places=10)

    def test_water_motion_is_mask_confined_and_ablates_exactly(self) -> None:
        height, width = 64, 80
        yy, xx = np.mgrid[:height, :width].astype(np.float32)
        pixels = np.uint8(np.stack((xx * 3, yy * 3, (xx + yy) * 1.5, np.full_like(xx, 255)), axis=2))
        source = Image.fromarray(pixels, "RGBA")
        mask = np.zeros((height, width), dtype=np.float32)
        mask[18:48, 15:65] = 1.0
        changed = deform_masked_water(
            source, mask, xx, yy, 1.2, WATER, depth=0.75
        )
        disabled = deform_masked_water(
            source, mask, xx, yy, 1.2, WATER, depth=0.75, enabled=False
        )
        result = np.asarray(changed)
        original = np.asarray(source)
        self.assertTrue(np.array_equal(result[mask == 0], original[mask == 0]))
        self.assertGreater(
            np.abs(result[mask > 0].astype(np.int16) - original[mask > 0]).sum(),
            0,
        )
        self.assertTrue(np.array_equal(np.asarray(disabled), original))

    def test_fog_advection_is_deterministic_and_has_an_exact_off_state(self) -> None:
        image = Image.new("RGBA", (40, 30), (0, 0, 0, 0))
        image.putpixel((15, 12), (240, 240, 240, 255))
        disabled = advect_rgba_layer(image, (8.0, 2.0), enabled=False)
        moved = advect_rgba_layer(image, (8.0, 2.0))
        moved_again = advect_rgba_layer(image, (8.0, 2.0))
        self.assertEqual(disabled.tobytes(), image.tobytes())
        self.assertEqual(moved.tobytes(), moved_again.tobytes())
        self.assertNotEqual(moved.tobytes(), image.tobytes())

    def test_r4_precipitation_adaptation_is_seek_safe_and_rain_falls_faster(self) -> None:
        args = {
            "origin_px": (50.0, 10.0),
            "drag_tau_seconds": 0.72,
            "phase_rad": 0.8,
            "sway_px": 9.0,
            "wind": WIND,
            "wind_response": 0.7,
            "depth": 0.5,
            "start_seconds": 0.0,
        }
        snow = precipitation_position(
            1.5, kind="snowfall", fall_speed_px_s=30.0, **args
        )
        precipitation_position(
            0.4, kind="snowfall", fall_speed_px_s=30.0, **args
        )
        snow_again = precipitation_position(
            1.5, kind="snowfall", fall_speed_px_s=30.0, **args
        )
        rain = precipitation_position(
            1.5, kind="rainfall", fall_speed_px_s=190.0, **args
        )
        self.assertEqual(snow, snow_again)
        self.assertLess(snow["y_px"], rain["y_px"])


if __name__ == "__main__":
    unittest.main()
