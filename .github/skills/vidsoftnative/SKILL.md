---
name: vidsoftnative
description: Execute supported VIDSOFT scene jobs with the independent native raster provider.
---

# VIDSOFT Native — v2.0.0 provider

This subordinate provider executes supported structured jobs selected by
`/vidsoft`, or directly when the caller has authored a valid job. It does not
interpret free-form briefs or own the caller's camera, layout or production
timeline.

Run from the extracted candidate root:

```powershell
python -m vidsoftnative plan examples\lake-village\scene.json
python -m vidsoftnative create examples\lake-village\scene.json output\lake-village
python -m vidsoftnative inspect output\lake-village
python -m vidsoftnative evaluate output\lake-village --time 1.5
python -m vidsoftnative render output\lake-village --frame-start 0 --frame-end 12
python -m vidsoftnative export output\lake-village output\lake-village.mp4
```

Python 3.10+, NumPy 1.24+, Pillow 10+, FFmpeg and FFprobe for MP4 are required.
Blender, `bpy`, browser and HTML are not runtime dependencies. The scene
lifecycle, receipts and canonical optical adapter are bundled locally.
Unsupported requirements are `BLOCKED`; this provider never falls back.
The single capability registry is `providers.json`; `provider.json` contains
provider metadata only.

`CREATE` compiles external image layers and masks once; `OPEN`/`REUSE` verify
the persisted scene and dependency hashes. Motion is evaluated from absolute
time, and valid receipt-backed frames may be reused or resumed.

`motion.environmental_dynamics` extends the existing absolute-time motion path
for supported water, wind, fog and falling-leaf behavior. Rain/snow remain
fixture-only. Verify project-local discovery with `copilot skill list --json`
from the extracted project root.
