# Changelog

## 1.1.0 - Stable

- Promoted the accepted PEO-03/PEO-04 native scene reuse and motion-cache candidate for the bounded autumn-coast `vegetation_wind` route.
- Added scene identity compatibility, `.blend` reopen/revision reuse, frame-range and resume receipts, stale/corrupt frame rejection, and exact-repeat cache reuse.
- Preserved PEO-04 runtime bytes and the existing luminous-dot optical and FFmpeg/FFprobe delivery paths.
- Blender 5.2.0 was verified for this bounded reuse/resume capability. Blender 5.2.2 compatibility for the new capability remains NOT_TESTED.
- Bounded PEO-04 evidence: 128x128, 6 frames, 12 FPS; full construction 46.932 s, native reuse 33.818 s, and exact repeat 1.943 s in a single bounded sample. This is not a production-scale performance claim.
- Preserved VIDSOFT v1.0.0 as the immutable rollback baseline.

## 1.0.0 - Stable

- Promoted the authenticated 1.0.0-rc.1 baseline (archive SHA-256 `c974829546e8814b10db113afae27ebc31edf0087fe953c8a838168fe2d46249`) without changing runtime files or contracts.
- Preserved all 40 runtime files and seven contracts byte-for-byte; reused VE8.3 evidence without rerendering.
- Recorded user acceptance of VE8.3, Copilot independent production PASS, and the user's AGY validation waiver. AGY technical status remains `NOT_TESTED / DEFERRED`.
- Recorded the separate TSAVSkill `FAIL_LINE_ENDINGS` dependency status; no TSAVSkill files were changed.

## 1.0.0-rc.1

- Prepared a VIDSOFT release-candidate package from the VE8.2 Blender compatibility candidate and VE8.3 production evidence.
- Preserved VE8.2 runtime sources byte-for-byte, including Blender RNA sky selection, 5.2 compositor node-group compatibility and layered Action curve handling.
- Documented Blender 5.2.2 LTS as verified and other Blender versions as unverified.
- Added Copilot and qualified AGY project-local installation guidance, TSAVSKILL Stable handoff guidance, capability matrix, runtime compatibility, known limitations and migration notes.
- Added deterministic package manifest generation and an integrity checker for hashes, exact inventory, required files and local Markdown links.
- Status remains `CANDIDATE_NOT_STABLE`; this release is not Stable.

## Earlier milestones

Earlier VE7 and VE8 milestone history remains in `TSA_STATE.md`, `TSA_KNOWLEDGE.md`, `contracts/` and `validation/`. Those historical entries do not expand the current release's verified capability claims.
