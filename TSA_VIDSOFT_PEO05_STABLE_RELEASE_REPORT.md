# VIDSOFT PEO-05 — Stable Release and Cleanup

## Status

**READY_TO_RELEASE / NO COMMIT.** VIDSOFT v1.1.0 Stable promotion was reconciled, validated and packaged. Git commit and push were not performed.

## Release package

- Package: `C:\Users\HWI-ADMIN\Downloads\VIDSOFT_v1.1.0.zip`
- ZIP SHA-256: `146e9f83665f0449089a1e52982eb057071219e0271ee112e266bfc8ab69f605`
- ZIP size: 9,949,833 bytes
- Archive entries: 155
- CRC check: PASS
- POSIX archive paths: PASS
- Extracted package: top-level `vidsoft/`
- Hashed files: 154
- Manifest inventory excluding `manifest.json`: 154

## Reconciliation

The accepted PEO-04 ZIP SHA-256 matched:

`62ec2e5933f816afcbe36c4d098857d0cd4ed6148c0083914b74061671d01cf5`

Candidate reconciliation against canonical v1.0.0 found exactly:

- Seven changed existing files:
  - `SKILL.md`
  - `core/execute.py`
  - `subskills/vidsoft-blender/provider.py`
  - `subskills/vidsoft-blender/provider_motion.py`
  - `subskills/vidsoft-blender/render_motion.py`
  - `subskills/vidsoft-blender/render_scene.py`
  - `subskills/vidsoft-blender/native/lighting.py`
- Eight new payload files:
  - `core/execute_motion.py`
  - `core/incremental_motion.py`
  - `core/scene_identity.py`
  - `tests/test_incremental_motion.py`
  - `tests/test_scene_identity.py`
  - `subskills/vidsoft-blender/render_motion_reuse.py`
  - `subskills/vidsoft-blender/scene_lifecycle.py`
  - `subskills/vidsoft-blender/scene_signature.py`
- Missing baseline files: none.

Accepted PEO-04 runtime bytes were preserved. The existing optical reference, optical adapter, provider registry and provider authority were not refactored or replaced.

## Metadata and source changes

Promoted v1.1.0 metadata and documentation include:

- `SKILL.md`
- `README.md`
- `CHANGELOG.md`
- `INSTALL.md`
- `MIGRATION.md`
- `KNOWN_LIMITATIONS.md`
- `CAPABILITY_MATRIX.md`
- `RUNTIME_COMPATIBILITY.md`
- `TSA_STATE.md`
- `TSA_KNOWLEDGE.md`
- `RELEASE_VALIDATION.md`
- `manifest.json`
- release manifest/checker scripts
- root README and `.gitignore`
- root `.gitattributes`

The manifest was rebuilt from the actual 154-file inventory. It was not regenerated to conceal source differences.

## Portability

- `.gitattributes` tracks text files and applies LF to Python, JSON, Markdown and text files.
- Windows PowerShell extraction: PASS; 154 hashed files, zero integrity issues.
- WSL extraction: PASS; 154 hashed files, zero integrity issues.
- Python `zipfile` CRC test: PASS.
- POSIX archive paths: PASS.
- Git staged diff whitespace check: PASS.
- Native Copilot discovery: project-local `vidsoft` found at `.github/skills/vidsoft/SKILL.md`.

Native discovery also reported unrelated malformed user-global skill YAML entries and a stale missing `VIDSOFT` scan path. These are unrelated environment findings and are not part of the VIDSOFT package.

## Validation

- Final candidate suite: 161 tests PASS.
- Release integrity: PASS.
- Native discovery: PASS.
- PEO-04 benchmark evidence reused, no production rerender:
  - Full construction: 46.932 s
  - Native reuse: 33.818 s
  - Partial: 23.633 s
  - Resume: 21.831 s
  - Exact repeat: 1.943 s
- Exact repeat: 6 cache hits, 0 Blender render processes.
- All six raw frames were pixel-identically equal across full/reuse/partial/resume/workloads in PEO-04.
- No manual visual acceptance was performed.

Blender 5.2.0 LTS was verified for the bounded PEO-04 capability. Blender 5.2.2 reuse/resume compatibility remains NOT_TESTED.

## External backup

External backup directory:

`C:\Users\HWI-ADMIN\Downloads\VIDSOFT_PEO05_backup_20261223_104604`

External backup ZIP:

`C:\Users\HWI-ADMIN\Downloads\VIDSOFT_PEO05_backup_20261223_104604.zip`

Backup ZIP SHA-256:

`e0d8682499469fd3fab964318babca6499d66bd44c2a64be8de2fb7beaf3c7d5`

The backup manifest in the external directory contains 1,163 file entries. The backup ZIP passed CRC extraction before active development artifacts were removed.

## Known limitations

- The remaining `candidates/peo04` directory is an empty locked directory: PEO04 files and evidence were removed or preserved in the verified external backup, but a Windows process lock prevented removal of the empty directory itself. It contains no files and is ignored by `.gitignore`.
- Release promotion does not claim full production motion reuse, general performance, peak RSS or token savings.
- Blender 5.2.2 reuse/resume compatibility is NOT_TESTED.
- Character integration, interactive camera, shared spatial runtime, audio/subtitle mux and full production orchestration remain deferred.
- The one bounded PEO-04 benchmark is not a statistical production benchmark.
- No Git commit or push was created.
