---
name: vidsoft-blender
description: Implement VIDSOFT-approved bounded native environment still recipes with Blender Python geometry, materials, terrain and lighting. Return clean native source and RGB frames to parent optics.
---
# Blender child provider — candidate

Called by VIDSOFT for approved native still generation; not a user prompt mapper, film orchestrator or character rig engine. Source authority is parent SKILL.md and contracts/backend.md. No silent fallback to an alternative engine.

- Execute only selected recipe scope: coast/alpine, autumn/summer, golden_hour/afternoon. Other combinations of these values are candidate, not individually validated. Six component kinds are defined in spec.py. Camera is authored static for still generation; no timeline or interactive camera capability is advertised.
- Read spec.py and examples only as needed. Parent route checks the recipe before execution. Do not use external raster/clean plates; build from an empty Blender scene. Existing .blend is not prerequisite. General environments or custom actors remain outside this bounded provider.
- Parent commands: `python -m core.routing JOB.json`, then `python -m core.execute JOB.json NEW_OUTPUT_DIR` from VIDSOFT root. Blender executable may be supplied with --blender.
- Provider writes native.blend, smooth.png, source_evidence.json. Parent owns the optical stage and evidence checking.
- Blender 4.3.2 Cycles CPU tested historically. Other versions are not certified. Do not claim motion, visual acceptance or arbitrary generation.
- All native source is migrated from VE3.3 without rewriting geometry. Direct Blender script invocation is a lower-level developer interface, not parent scope approval.

## VE4A motion amendment
For an explicitly selected video job use provider_motion.py and render_motion.py. Scope is autumn coast with authored static camera, exact frame count/FPS, real native water shape-key animation, foliage cluster offsets and individual world-space falling leaves. No physical collision certification or arbitrary weather. Other terrain video, snow/rain and animated camera remain unsupported. Parent owns timing contract, final optical video and evidence verification.

## VE4B native weather amendment
Implement resolved parent snowfall/rainfall using weather_native.py via render_motion.py. Do not interpret prose or override production timing/camera; use the parent-normalized job. Particle geometry uses seeded trajectories and approximate ground fade. Rain changes static light/sky/material response. No physical accumulation or splash, dynamic time transition, or interactive camera support is claimed.

## VE4C river child module
river_profile.py and river_native.py provide a bounded native river landscape, fixed banks, downstream material phase and native tracer streaks plus keyed sun/sky. Reuse native geometry, architecture, vegetation, lighting and materials. No required raster or Blender input. Use the parent-normalized job. Existing native coast/alpine source and optics remain unchanged. This is illustrative flow rather than fluid simulation.

## VE4D recovery / VE5A bounded fixture
Stable_preview enables staggered faded weather recycling; parent handles optional RGB filtering. For fixture_pose_binding only, character_native.py renders the explicit synthetic fixture pose samples; root and lower body are planted. Validate evaluated joint transforms and native terrain support. No external motion solving, rig conversion, IK, gait or actual buildcharacter integration.
