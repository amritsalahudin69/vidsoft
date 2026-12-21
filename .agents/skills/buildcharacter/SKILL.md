---
name: buildcharacter
description: Create, inspect, validate, and integrate canonical 3D character assets using the TSA Protocol. Use for character identity, geometry, rigging, motion, spatial grounding, Three.js, or GLB workflows.
---

# Build Character

Use this skill when the deliverable is a canonical character asset or a character capability. The TSA Protocol source is in `tsa_tools/exvidskill-source/`; read its root `README.md` and `buildcharacter/00_README_AND_MIGRATION.md` first, then load only the contracts relevant to the task.

## Authority and workflow

- Preserve the canonical character identity and inspect the actual source and version before applying any amendment. Amendments are not replacement documents.
- Determine whether existing assets can be reused, extended, or must be built; base the decision on project evidence.
- Keep character construction and character-level validation separate from downstream scene or film implementation.
- Distinguish syntax, startup, runtime, motion, visual, and spatial evidence. Report untested checks as `NOT TESTED`; do not infer acceptance from the presence of a contract.
- Preserve each source document's declared status and do not silently promote proposed material.

## Source validation

The source repository currently contains contract metadata and reference findings. If validation is relevant, run `python tsa_tools/exvidskill-source/tsa_tools/validate_tsa.py --format json` from the project root and report its actual result. Do not treat a nonzero result as PASS or silently rewrite source contracts to suppress findings.
