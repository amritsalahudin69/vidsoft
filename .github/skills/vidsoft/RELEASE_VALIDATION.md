# Release validation record — VIDSOFT 1.1.0 Stable

## PEO-05 — VIDSOFT 1.1.0 Stable reconciliation

- Accepted PEO-04 package SHA-256: `62ec2e5933f816afcbe36c4d098857d0cd4ed6148c0083914b74061671d01cf5`.
- Reconciliation found exactly seven changed existing files and eight new candidate payload files. No baseline file was missing.
- PEO-04 runtime bytes were preserved; only release metadata and manifest tooling were promoted.
- Blender 5.2.0 LTS was verified for bounded scene reuse, 128x128 / 6-frame vegetation-wind motion, partial rendering, resume and exact-repeat cache reuse.
- Blender 5.2.2 compatibility for the new reuse/resume capability is NOT_TESTED.
- PEO-04 independent validation: 161 tests passed; 6/6 raw frames matched across full, reuse, partial/resume and exact-repeat workloads; exact repeat produced 6 cache hits and zero Blender render processes.
- Final release promotion does not claim full production performance, peak RSS, general motion reuse or human visual acceptance.

## VE9B Stable promotion

- The original RC1 ZIP at `C:\Users\HWI-ADMIN\Downloads\VIDSOFT_v1.0.0-rc.1.zip` matched the required SHA-256: `c974829546e8814b10db113afae27ebc31edf0087fe953c8a838168fe2d46249`.
- All 147 files in the authenticated RC1 ZIP matched the active canonical skill source. The 40 runtime files and seven contracts also matched byte-for-byte; no runtime or contract files were changed.
- The clean RC1 package extraction passed the existing integrity checker: 146 hashed files, exact inventory, zero issues. The active workspace itself contains ignored Python caches and unmanifested local evidence; it was not cleaned or used as the release staging directory.
- The Stable package manifest was rebuilt from a clean staging tree. The Stable integrity checker passed with 146 hashed files, exact inventory, 32 Markdown files checked and zero issues. The final ZIP contains 147 files and uses POSIX paths.
- Final ZIP extraction passed with Windows PowerShell `Expand-Archive`, WSL `unzip`, and Python `zipfile`; each produced the complete 147-file package. Integrity checks passed on the Windows and Python extractions.
- Native Copilot discovery passed three consecutive checks from the active repository; the enabled project skill source was `C:\Users\HWI-ADMIN\Documents\amritsalahudin\hehehe\vidsoft\.github\skills\vidsoft`. Discovery from an isolated temporary extraction was inconsistent, so no standalone temp-project discovery claim is made. The CLI also emitted unrelated warnings for malformed user-global skill frontmatter and a stale VIDSOFT scan path.
- User acceptance: VE8.3 visual result accepted; Copilot independent production accepted. AGY validation waived by the user; technical status remains `NOT_TESTED / DEFERRED`.
- The final Stable ZIP uses POSIX archive paths and its SHA-256 is reported alongside the delivered package, not embedded in its own manifest.
- TSAVSkill host `FAIL_LINE_ENDINGS` remains a separate known dependency issue. No TSAVSkill files were changed.

This package was built as a separate VE9A candidate. Canonical VE7 and the VE8.2 input ZIP were not edited. No new production render was started.

## Provenance and source identity

- VE8.2 input: `validation/ve8/copilot/results/VIDSOFT_VE8_2_Compatibility_Candidate.zip`
- Input SHA-256: `D16D605C362E1DE388C9B0666EBD6B2EF86D681F543A911879DBC9EE1A52FE41`
- Canonical baseline: project-local `.github/skills/vidsoft` (same manifest/version as `vidsoft-ve7/VIDSOFT`).
- The candidate's runtime comparison against canonical VE7 found exactly two changed runtime files: `subskills/vidsoft-blender/native/lighting.py` and `subskills/vidsoft-blender/render_motion.py`.
- All 40 runtime Python/JSON files and all seven contract files in this RC were compared byte-for-byte with their VE8.2 ZIP entries; every comparison passed. Per-file digests are in `evidence/VE9A/runtime_source_comparison.json`.
- No `core/providers.json`, contract, optical reference, host skill or canonical VE7 source was changed.
- The incoming ZIP's old 0.7.0-candidate manifest listed 536 paths, while the archive contained 183 file entries; it had 445 missing manifest entries, 92 unlisted entries (including the manifest and Python caches), and two runtime hash mismatches. The RC manifest was rebuilt from the exact clean release inventory rather than trusting that stale inventory.

## Existing VE8.3 production evidence

Reused evidence (not a VE9A rerender):

- Workspace: `validation/ve8/copilot/VE8_3_Workspace/results`
- Video: `final.mp4`, SHA-256 `9B2F31552FE816D73BAFDA1ABA78EDA2B3B64D10FB7DA509E3CCE4578E261C3C`
- H.264, 384x288, 12 FPS, 72 unique decoded frames, 6.000 seconds, no audio; hard cut at frame 36.
- `contact.png`, both native Blender scene files, per-shot outputs, motion readback, timeline/source parity and gate results are documented in the existing VE8.3 report.
- Blender 5.2.2 LTS build `d13f752e3b9c` used `MULTIPLE_SCATTERING`; rain and river motion were observed. The output is a bounded procedural demonstration, not physical fluid simulation.

## Release checks

The release manifest is regenerated over the actual packaged files. `manifest.json` is self-excluded from its own file-hash map. `scripts/check_release_integrity.py` verifies hash values, exact inventory, required package structure and local Markdown links. The RC copy's existing 145-test suite is run before manifest generation; the final result is recorded in the VE9A task report.

The final ZIP is extracted to a clean project-local Copilot skill path and checked with the native skill listing command. AGY discovery is not tested. These result counts and command outputs are recorded in the VE9A task report outside this skill package.
