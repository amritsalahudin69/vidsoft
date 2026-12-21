# VIDSOFT VE9C Repository Reconciliation

## Scope and decision

Reconciled the active `amritsalahudin69/vidsoft` working tree with the approved VIDSOFT 1.0.0 Stable archive. The Stable ZIP remains unchanged. The package under `.github/skills/vidsoft` is treated as an immutable release payload; TSA task state and this reconciliation record remain outside that package.

The approved archive SHA-256 is `37c4af6fa52d5a5f29c823fd7e8b9cd1a07641af7f48e76f9a1a72c48d947b30`. It matched the archive at reconciliation. Its 147 files comprise 146 manifest-hashed files and `manifest.json`.

## Reconciliation result

- Active package files match all archive members byte-for-byte: 147 files, zero missing, zero changed, zero extras.
- VIDSOFT release integrity checker: PASS; version `1.0.0`, 146 hashed files, 146 actual files excluding the self-excluded manifest, 32 Markdown files checked, zero issues.
- Native Copilot discovery: PASS in the active repository on three consecutive checks; enabled project skill path `.github/skills/vidsoft`.
- The package architecture lock is present at `knowledge/TSA_VIDSOFT_BRAINSTORM_VE34_ARCHITECTURE_LOCK_v1.0.0.md` and its digest matches the Stable manifest. A separate repository-root copy was absent and was not restored.
- Local VIDSOFT and Blender child `SKILL.md` references resolve. The pinned TSAVSkill `/scene-production` reference is an external dependency, not a package-local file.
- Root `.gitignore` excludes `__pycache__/` and `*.py[cod]`; these rules do not exclude research evidence.

## Reversible evidence backup

Before removing non-package files from the active package directory, an external copy was created and every file was checked by size and SHA-256. The backup is:

`C:\Users\HWI-ADMIN\Downloads\VIDSOFT_reconciliation_backup_20261221_0848`

Its `backup_manifest.json` SHA-256 is `341b5046ae5767a06e4a5275b24682eff0ffa1e890f1c5ecb831cb2b69d94df2`. The manifest inventories all 473 files and per-file hashes: 28 Python cache files and 445 research/runtime artifacts, totaling 558,973,431 bytes. No backup verification failures occurred.

## Governance

- TSA CLI: `1.7.5`; project schema: `4`; project ID: `fa4c4f0e-0ecc-468d-904a-e5ebc274ecee`.
- TSA session: `705be131-e1a6-423a-9b53-ba42417cd2f4`.
- TSA task: `b7778d2b-695e-4d9b-8936-91678463e889`.
- No render, Stable package edit, commit, merge, or push was performed during VE9C.
- The project remains on branch `main`. The previously absent root architecture-lock deletion remains untouched.

## Reusable lesson boundary

For checksum-pinned package reconciliation, compare the complete active inventory against the authenticated archive, not only manifest-listed hashes. Preserve every extra file first in a verified external backup with a path/size/hash inventory; only then remove extras and rerun the package checker and host discovery. Keep local research separate from canonical release source. This practice was exercised once on VIDSOFT and is not evidence that every repository layout or symlink policy is covered.
