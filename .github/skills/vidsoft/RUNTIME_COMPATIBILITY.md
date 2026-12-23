# Runtime compatibility

## VIDSOFT 1.1.0 bounded reuse

Blender **5.2.0 LTS**, build `fbe6228777e7`, was verified for PEO-03/PEO-04 scene reuse, bounded vegetation-wind motion, frame receipts and exact-repeat cache reuse at 128x128 / 6 frames / 12 FPS.

Blender **5.2.2 LTS** compatibility for the new reuse/resume capability remains **NOT_TESTED**. The v1.0.0 5.2.2 compatibility claim is preserved and does not certify the new PEO-03/PEO-04 code.

## Verified Blender runtime

Only Blender **5.2.2 LTS**, build `d13f752e3b9c`, was exercised for this candidate. This is the only runtime version documented as verified. Blender 4.x, 5.0/5.1, 5.3+, 6.x and other builds are unverified, regardless of earlier historical tests.

The VE8.2 capability-based sky selection queries the actual Blender RNA enum:

1. Select `NISHITA` if the running build exposes it.
2. Otherwise select `MULTIPLE_SCATTERING` if exposed.
3. Raise an explicit runtime error if neither option exists.

On Blender 5.2.2, the observed sky enum values were `SINGLE_SCATTERING`, `MULTIPLE_SCATTERING`, `PREETHAM` and `HOSEK_WILKIE`; `NISHITA` was absent. The candidate therefore used `MULTIPLE_SCATTERING`. Writable related properties observed were `sun_elevation`, `sun_disc`, `sun_rotation`, `sun_intensity`, `sun_size`, `air_density`, `aerosol_density`, `ground_albedo`, `ozone_density` and `turbidity`. `dust_density` was absent and is not set by the compatibility path.

## Other 5.2 API changes

- Blender 5.2.2 exposes compositor configuration through `Scene.compositing_node_group` when the older scene node tree is absent. The candidate preserves the mist-tint operation with the supported node-group interface.
- `Action.fcurves` was absent on the tested Blender 5.2.2 runtime; layered Action channel bags were present. The candidate animation path reads their curves and retains linear interpolation.
- The local runtime probe and coast/river minimal renders passed, and the VE8.2 candidate suite reported 145 passing tests. VE8.3 then rendered the two-shot video through the same candidate.

Candidate-only code changes relative to canonical VE7 are limited to `subskills/vidsoft-blender/native/lighting.py` and `subskills/vidsoft-blender/render_motion.py`. The RC package's corresponding runtime sources are verified byte-identical to the VE8.2 ZIP; canonical VE7 is not modified.

## Dependencies

Python 3.10+; install `requirements.txt` for NumPy and Pillow. Blender is required for native scene creation. FFmpeg and FFprobe are required for video encoding and decode validation. Denoiser availability is build-dependent; the verified VE8.3 output did not claim denoising.
