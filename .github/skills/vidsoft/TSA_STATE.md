# TSA state — VIDSOFT 1.1.0 Stable

## PEO-05 current release

- Release: `1.1.0`, `STABLE`.
- Baseline: immutable VIDSOFT `1.0.0` release retained as rollback.
- Accepted PEO-04 package: SHA-256 `62ec2e5933f816afcbe36c4d098857d0cd4ed6148c0083914b74061671d01cf5`.
- Reconciliation: seven changed existing source files and eight new PEO payload files; no baseline file missing.
- Verified runtime: Blender 5.2.0 LTS for bounded `.blend` reuse, vegetation-wind motion, frame receipts, resume and exact repeat.
- Blender 5.2.2 reuse/resume compatibility remains NOT_TESTED.
- PEO-04 independent suite: 161 tests PASS.
- No commit, push, Stable prior modification rollback, new provider or production rerender was performed.

## Current release — VE9B / VIDSOFT 1.0.0 Stable

The Stable package promotes the authenticated RC1 baseline (original ZIP SHA-256 `c974829546e8814b10db113afae27ebc31edf0087fe953c8a838168fe2d46249`). All 40 runtime files and seven contracts remain byte-identical. Existing VE8.3 production evidence was reused; no new video production was run.

VE8.2 runtime source is byte-identical in the release tree. Compared with canonical VE7, the candidate runtime delta is limited to Blender sky capability selection and Blender 5.2 layered Action/compositor compatibility. Blender 5.2.2 LTS build `d13f752e3b9c` is the only runtime version verified; other versions remain unverified.

VE8.3 evidence: Blender-rendered coast and summer river shots, 384x288, 12 FPS, assembled to one silent six-second H.264 MP4 with 72 unique decoded frames and a frame-36 hard cut. Rain and river motion were observed. The user accepted this visual result; it remains a bounded demonstration, not general production readiness.

Copilot project-local discovery passed three consecutive checks from the active repository; the enabled skill source was `.github/skills/vidsoft`. Discovery from an isolated temporary extraction was inconsistent, so no standalone temp-project discovery claim is made. The CLI also reported unrelated malformed user-global skills and a stale VIDSOFT scan path. Copilot independent production was accepted by the user. AGY validation was waived by the user; its technical status remains `NOT_TESTED / DEFERRED`. TSAVSkill Stable routing-contract hashes passed in the tested host, but its complete distribution integrity remains `FAIL_LINE_ENDINGS` (34/39 exact, five known CRLF-only mismatches). Do not report the host package as fully intact.

Release status: `1.0.0`, `STABLE`. No TSAVSkill modification, new provider, character integration or Git push was performed.
Architecture lock preserved: VIDSOFT visual engine, Blender subordinate optional provider; TSAVSkill /scene-production and /execution orchestrate, /buildcharacter owns character and animation.
VE4C original ZIP recovered; verified SHA-256 bb65649419de7c65e7b1e900fa2c3ca09ffde99ddd6d4c393bc9f7a82bc5d8c6. VE4D source reconstructed from transcript; no byte identity or recovered VE4D video claim. Legacy visual pipeline preserved.
VE5A bounded external-pose bridge uses synthetic fixture only. Real engine source inspection/adapter, locomotion, arbitrary rig, shared runtime and integration gates remain unverified. Next VE5B: acquire actual buildcharacter engine/API and approved original rig; audit coordinate conversion, root ownership, engine version and pose channels, then bind actual output without duplicating algorithms.

VE5A evidence: 105 parent + 8 child tests PASS. Native fixture 24 unique frames, 384x216, 12 FPS, 2 s encoded/decode PASS. 432 sole probes; max absolute error 0.009994 scene units vs fixture tolerance 0.04. Max pose component error 5.73e-8. Four optical frames visually inspected, formal user aesthetic acceptance pending.

## VE6A — visual-only handoff
User deferred character integration. VE5A remains a synthetic fixture proof; VE5B runtime audit blocked, VE5B.1 separate coordinate bridge is not merged. VE6A adds a VIDSOFT-side adapter targeting verified TSAVSkill Modular RC1 document hashes, with no host code changes. Stable and native agent discovery not yet verified. 124 parent and 8 child tests pass. RC1 release checker passes 24 static fixture checks and negative CLI parity, not native discovery/routing/runtime. Next: audit actual Stable contract bytes and independent agent visual-only handoff; no character work before new authorization.
VE6A render completed via actual adapter execute: 36 raw and decoded distinct frames, 480x270, 12 fps, 3 seconds, one encoding process, FFmpeg decode PASS. River motion and daylight parameters resolved, native editable source created with no external image sources. Three contact frames inspected: visible river, cottage and lighting progression; simple procedural scene and residual grain, no claim of photographic fidelity or full aesthetic parity. User visual acceptance pending. This is bounded RC1 contract-handoff technical PASS, not canonical Stable or independent agent validation.

## VE6B — Stable visual contract compatibility
Actual uploaded tsavskill-main(1).zip declares 2.0.0 STABLE; two pinned contract documents byte-identical to RC1. Host structural checker: 12 skill / 24 checks / CLI negative parity PASS. Full manifest byte verification FAIL (34/39 exact; five CRLF->LF only). Allow known non-routing line-ending drift for visual fixture planning only; report explicitly, and block unexpected or routing-contract drift. EXVID upload contains contract sources and validation tooling, not native slash runtime; older HTML master is not a universal visual renderer rule. No modifications to either external archive. Stable plan equals RC1 plan and already executed VE6A plan, with identical job hash. No rerender: reuse unchanged engine evidence. 133 parent + 8 child tests PASS. Stable visual handoff planning PASS, host full release integrity FAIL_LINE_ENDINGS, native agent discovery NOT_TESTED, character deferred. Next VE7 approved visual-only Story Bible -> shot jobs, actual production proof, then independent native agents VE8. Host release metadata repair is a separate owner task before full release integrity can PASS.

## VE7 — demo Story Bible to visual film
Agent-authored demo "Two shores of dusk", not user-approved episode; user authorized milestone. v2 per-shot binding adds Bible SHA-256, explicit authority, host half-open frame interval and semantic weather; verifies Bible bytes, no automated natural-language parsing or native slash invocation claim. Real TSAVSkill Stable contract used for actual two-shot render, with known separate manifest line-ending issue retained. A summer river/lighting transition, B winter coastal snowfall. A initial composition cropped cottages; internal shot camera/placement corrected and A rendered again. No modifications to visual provider/optics/TSAVSkill/EXVID. 145 parent + 8 child tests PASS. Host-side demo assembly: portrait 270x480, 12 fps, 60 unique decoded frames, 5 seconds, exact source-frame parity and PTS continuity; hard cut frame 30. Six decoded contact samples inspected. Technical PASS within demo scope, user aesthetic approval pending; no photographic parity or full temporal visual certification. Native independent agents, real production approval and character integration still unverified/deferred. Next VE8 independent AGY/Copilot validation with new unstructured brief, no fixture copy requirement. Host full release integrity still FAIL_LINE_ENDINGS.
