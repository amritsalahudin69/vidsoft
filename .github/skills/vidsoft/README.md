# VIDSOFT 1.1.0 Stable

VIDSOFT is a visual engine skill with a Blender subordinate provider and a parent-owned optical delivery path. Stable 1.1.0 preserves the authenticated RC1 runtime and contracts, the VE8.3 evidence and adds bounded PEO-03/PEO-04 scene reuse, frame receipts and resume.

## Status and boundaries

- Blender 5.2.2 LTS remains verified for the v1.0.0 runtime. Blender 5.2.0 LTS was separately verified for bounded PEO-04 reuse/resume at 128x128 / 6 frames / 12 FPS. Blender 5.2.2 compatibility for reuse/resume is NOT_TESTED.
- PEO-04 exact repeat used 6 valid receipts, reported 6 cache hits and launched no Blender render process.
- Blender is the only registered visual provider. Capability selection is bounded by `core/providers.json` and the contracts in `contracts/`.
- `/scene-production` retains production orchestration, camera, timeline and lifecycle authority. VIDSOFT owns visual intent, supported environment construction and its optical identity.
- The VE8.3 evidence proves a six-second, 72-frame 384x288 video at 12 FPS with a hard cut between the coast and river-valley shots. User visual acceptance is recorded; this bounded proof does not certify general production readiness or photographic parity.
- The user accepted the VE8.3 visual result and Copilot independent production. The user waived AGY validation for this release; AGY technical status remains `NOT_TESTED / DEFERRED`.
- The TSAVSkill host has a separate known `FAIL_LINE_ENDINGS` integrity issue. Its status is not represented as a VIDSOFT runtime result.

## Install

Read [INSTALL.md](INSTALL.md) for Copilot and AGY instructions, and [MIGRATION.md](MIGRATION.md) before replacing an existing copy. The package is intended to be extracted as a complete `vidsoft` folder so nested references and scripts remain intact.

## Use

- [CAPABILITY_MATRIX.md](CAPABILITY_MATRIX.md) records declared scope separately from demonstrated evidence.
- [RUNTIME_COMPATIBILITY.md](RUNTIME_COMPATIBILITY.md) describes the Blender 5.2.2 sky, compositor and animation API compatibility.
- [TSAVSKILL_INTEGRATION.md](TSAVSKILL_INTEGRATION.md) documents the visual-only handoff boundary and verified TSAVSkill Stable route.
- [KNOWN_LIMITATIONS.md](KNOWN_LIMITATIONS.md) records unsupported and unverified behavior.
- [RELEASE_VALIDATION.md](RELEASE_VALIDATION.md) summarizes source provenance and the existing runtime evidence.

Direct planner and executor examples remain available under `examples/`. For a supported visual-only Story Bible shot, the agent authors an internal handoff and uses `python -m integration.tsavskill_visual`; this adapter does not invoke a native `/scene-production` command.

## Dependencies and integrity

Python 3.10+ is required. Install `requirements.txt` for optical image processing. Blender 5.2.2 is required for native scene generation; FFmpeg and FFprobe are required for video encoding and decode validation.

Run the release checker from the extracted skill root:

```powershell
python scripts\check_release_integrity.py --root .
```

`manifest.json` covers every package file except itself. The checker verifies the file hashes, exact package inventory, required structure and local Markdown links. The release manifest generator is deterministic:

```powershell
python scripts\build_release_manifest.py --root .
```

The generator is for repackaging the unchanged candidate as this same RC; it does not authorize promotion to Stable.
