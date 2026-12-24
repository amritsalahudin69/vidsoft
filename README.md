# VIDSOFT 2.0.0

**An independent, native-first visual engine with a distinctive luminous-dot
finish.**

`/vidsoft` maps approved visual intent to a structured scene job and selects
the provider. `/vidsoftnative` executes supported jobs using the same Shared
Core, capability registry, scene lifecycle, and canonical optical renderer.
No Blender, browser, or HTML runtime is required.

## What it supports

- Layered raster and RGBA composition with masks, lighting, atmosphere, and
  parallax.
- Deterministic absolute-time object motion.
- Reusable mathematical travelling-water waves, shared wind, fog advection,
  and falling-leaf motion.
- Receipt-backed frame caching, partial resume, and canonical optical MP4
  delivery.

See the [capability matrix](.github/skills/vidsoft/CAPABILITY_MATRIX.md) and
[known limitations](KNOWN_LIMITATIONS.md) for precise support boundaries.
Rain and snow are fixture-only, not normal production capabilities.

## Install

From the extracted package root:

```powershell
python -m pip install -r requirements.txt
copilot skill list --json
```

Verify project-local discovery of both `vidsoft` and `vidsoftnative`. For
Linux/WSL, use `python3` in place of `python` as needed. Full platform
instructions are in [INSTALL.md](INSTALL.md).

## Route and run

```powershell
python -m vidsoftrouting plan examples\lake-village\scene.json
python -m vidsoftrouting execute examples\lake-village\scene.json output\lake-village
python -m vidsoftnative evaluate output\lake-village --time 1.5
python -m vidsoftnative render output\lake-village --frame-start 0 --frame-end 12
python -m vidsoftnative export output\lake-village output\lake-village.mp4
```

The lake-village job is an illustrative fixture, not a required production
template. `/vidsoft` preserves caller-owned camera, layout, shot timing,
dimensions, timeline, and assembly. Unsupported requirements return
`BLOCKED`; there is no automatic provider fallback.

## Authority and boundaries

VIDSOFT owns visual-intent mapping and provider selection, not film
orchestration. `/execution` and `/buildcharacter` retain their separate
runtime and character responsibilities. TSAVSkill and EXVIDSkill runtime
interoperability with this release is **NOT_TESTED**.

Blender provider work remains **DEFERRED**. The normal native route does not
probe or invoke Blender.

## Package and use

This archive is self-contained and includes both project-local skills, the
Shared Core, native provider, registry, Python dependencies, example assets,
tests and installation instructions. Start with [INSTALL.md](INSTALL.md).
The lake-village job is a bounded demonstration fixture, not a mandatory
production template.

Declared capabilities and evidence status are in
`.github/skills/vidsoft/CAPABILITY_MATRIX.md`; constraints and unresolved
issues are in `.github/skills/vidsoft/KNOWN_LIMITATIONS.md`.

## Recovery and evidence

VIDSOFT v1.1.0 and prior development evidence are retained in a verified
recovery archive outside this release package. Accepted SR-07A and SR-07B
videos are historical evidence, not newly rendered v2.0.0 output.

The included lake-village source photographs are attributed in
`examples/lake-village/assets/ASSET_PROVENANCE.md`; the source Flickr pages
display CC BY 2.0 and required attribution is documented there. No general
repository code license is asserted.
