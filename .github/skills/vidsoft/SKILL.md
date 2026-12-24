---
name: vidsoft
description: Map approved visual intent to VIDSOFT contracts and select a declared visual provider.
---

# VIDSOFT — visual authority (v2.0.0)

Use the approved visual brief as the visual source of truth. Convert it into a
structured scene job while preserving requested content, camera, layout,
timing, dimensions and delivery format. This skill owns visual intent mapping
and provider selection; the caller retains production camera, layout and
timeline authority.

Read `providers.json` as the single capability registry and confirm every
explicit requirement before execution. Use `python -m vidsoftrouting plan
JOB.json` and `python -m vidsoftrouting execute JOB.json SCENE_DIR`. Route
supported requests to `vidsoft-native`. Return `BLOCKED` for unsupported
requirements; there is no automatic fallback. `/vidsoftnative` can also be
used directly for supported structured jobs.

The package uses one project-local Shared Core, native provider, registry,
assets and dependencies. It does not import from the maintenance repository
or global skills. Verify both project-local skills with `copilot skill list
--json` from the extracted project root.

Native raster/2.5D capabilities include mathematical water, wind, falling
leaves and fog motion. Rain/snow are fixture-only; unsupported requests block.
Blender provider SR-05 is deferred. No Blender, browser or HTML renderer is
part of this route. Canonical luminous-dot optics remain the delivery
authority; do not substitute a separate renderer.

External TSAVSkill and EXVIDSkill runtime interoperability is not tested.
The lake-village job is a demonstration fixture, not a required production
template.
