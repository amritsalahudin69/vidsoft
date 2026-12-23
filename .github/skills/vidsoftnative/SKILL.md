---
name: vidsoftnative
description: Independent native VIDSOFT provider candidate for caller-authored layered environments, deterministic motion evaluation, reusable scenes, receipt-backed partial rendering, and canonical optical MP4 export. Use only when VIDSOFT visual authority explicitly selects this candidate and the requested capabilities are declared.
---

# VIDSOFT Native — SR-03 candidate provider

This is a provider skill, not visual authority or film orchestration. `/vidsoft`
retains visual intent mapping and provider-selection authority; production
camera, layout, and timeline remain caller-owned. This candidate may execute
only a structured job routed to it explicitly by that authority. Never select
it by silent fallback and never substitute Blender, browser, or HTML.

## Runtime and discovery

- Executable: `python -m vidsoftnative`
- Package root: `candidates\sr03`
- Shared Core: byte-verified snapshot at `candidates\sr03\vidsoft`
- Requirements: Python 3.10+, NumPy 1.24+, Pillow 10+, and `ffmpeg`/`ffprobe`
  only for MP4 delivery.
- Blender, `bpy`, browser and HTML are not runtime dependencies.
- Verify actual project-local discovery with `copilot skill list --json`;
  file presence alone is not discovery evidence.

Run from the candidate package root:

```powershell
Set-Location candidates\sr03
python -m vidsoftnative plan examples\cove.json
python -m vidsoftnative create examples\cove.json output\cove
python -m vidsoftnative reuse output\cove --job examples\cove.json
python -m vidsoftnative update output\cove update.json
python -m vidsoftnative render output\cove --frame-start 0 --frame-end 12
python -m vidsoftnative export output\cove output\cove.mp4
```

## Provider contract

1. Read `vidsoftnative/provider.json` and confirm every explicit required
   capability is supported before execution. Unsupported or candidate-only
   requirements return `BLOCKED`; do not downgrade or reroute.
2. Keep the approved caller's dimensions, camera, timing, composition, and
   output requirements. The provider does not turn free-form prose into jobs.
3. Use `CREATE` to compile caller-supplied layer shapes/assets and masks once.
   `OPEN` validates source and asset digests; `REUSE` requires matching
   environment identity and does not reconstruct the scene.
4. Evaluate state from absolute time and explicit seed/motion inputs. Do not
   depend on render order or prior frames.
5. `UPDATE` may change motion, timeline, or output only. Environment/assets
   are immutable; create a new scene for such changes. Previous revisions and
   their records remain preserved.
6. Raw-frame reuse is valid only when Shared Core receipts and file integrity
   both verify. Render ranges are half-open and zero-based at the CLI boundary.
7. MP4 export must use the Shared Core canonical optical adapter and video
   validator. Preserve the trademark luminous-dot treatment by default.
8. Report status, provider, scene/revision identity, frame/cache counts,
   encoding/decode results, and any `BLOCKED` reason. Distinguish runtime
   evidence from static inspection.

The supported bounded capabilities are listed in `provider.json`. R2.3
organic deformation is not promoted. Never import or invoke Blender, `bpy`,
browser automation, HTML rendering, a new registry, or a duplicate optical
engine from this provider.
