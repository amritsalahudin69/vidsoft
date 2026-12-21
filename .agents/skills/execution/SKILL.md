---
name: execution
description: Implement downstream HTML films, Three.js games, and interactive simulations using the TSA Protocol. Use for runtime behavior, replay, gameplay, UI, audio, camera, VFX, and environment integration.
---

# TSA Execution

Use this skill for downstream films, games, or interactive runtimes. The TSA Protocol source is in `tsa_tools/exvidskill-source/`; read its root `README.md` and load only the relevant contracts under `execution/`.

## Authority and workflow

- Treat `buildcharacter/` as the authority for canonical character construction and capabilities. Integrate approved assets; do not silently rebuild or change canonical identity to solve a scene-level issue.
- Select contracts by the task's functional domain: `corehandling/`, `gameplayexecution/`, `motionnadfilem/`, `presentationhandling/`, or `reuse/`.
- Preserve each document's declared status. In particular, proposed or not-adopted contracts are not active authority merely because they are present.
- Inspect the project's actual dependency cone and runtime before choosing reuse, extension, or new implementation.
- Distinguish syntax, startup, runtime, motion, visual, and spatial evidence. Report untested checks as `NOT TESTED`; do not infer runtime correctness from documentation.

## Source validation

The source repository currently contains contract metadata and reference findings. If validation is relevant, run `python tsa_tools/exvidskill-source/tsa_tools/validate_tsa.py --format json` from the project root and report its actual result. Do not treat a nonzero result as PASS or silently rewrite source contracts to suppress findings.
