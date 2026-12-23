---
name: vidsoft
description: Map approved visual intent into VIDSOFT visual identity, environment and optical contracts; select a capable subordinate visual provider; preserve production-owned camera, timeline, layout and character constraints without forcing Blender, HTML or raster assets.
---
# VIDSOFT — VE3.4 parent visual engine candidate

## Authority
Use the user-approved architecture lock in knowledge/. VIDSOFT is visual authority, not film orchestration. /scene-production selects the visual engine for the scene; /execution owns production execution under its actual contracts; /buildcharacter owns character rig/articulation/motion. Do not change their contracts, camera ownership, film timeline, cast or audio. Use the approved preproduction or direct visual brief, not every repository file. REUSE → EXTEND → BUILD.

## Workflow
1. Extract only visual intent, scene constraints and required capabilities from the approved brief. Keep explicit output type, dimensions, camera and timing. Internal JSON is agent-authored, not a required user master prompt. No automatic natural-language parser is claimed.
2. Read contracts/backend.md and core/providers.json. Select a provider that supports all required capabilities. Never silently downgrade explicit requirements or use an undeclared backend. If none supports a request, return BLOCKED with reasons. Do not pretend future providers exist.
3. For registered Blender only, read subskills/vidsoft-blender/SKILL.md and author its bounded internal recipe. Use `python -m core.routing JOB.json` to plan; `python -m core.execute JOB.json NEW_OUTPUT_DIR` for the candidate still. This is not a film orchestrator. Other provider implementations must be added and validated separately.
4. Optical authority stays here: runtime/optics_reference.py is immutable; runtime/video.py is the VE2 adapter. Default trademark luminous-dot (not ASCII text), smooth by explicit request; preserve actual dimensions. Read references/optical-delivery.md. Existing frame sequence encoding is independent of native generation; never claim still capability can produce video.
5. Runtime and visual gates differ. Inspect actual output, source provenance, unsupported functionality and evidence. Report dimensions, provider, outputs, tests and limitations. No claim of native skill discovery, full integration or visual parity from this candidate.

## Scope
Only native still environment generation through the registered Blender subskill is bound here. No native environment video generation, camera interaction, character integration, dynamic weather or general environment synthesis. Historical knowledge in references/ is context, not active backend availability. The VE2 preflight and its references/capabilities.json are retained unchanged only for legacy declaration-audit regression; **core/providers.json** is authoritative for VE3.4 routing. Native discovery on AGY/Copilot is not tested.

## VE4A active amendment (supersedes still-only scope for this route)
For a requested video with environmental motion, inspect contracts/environment-dynamics.md and core/providers.json. The candidate Blender child supports bounded autumn coast water ripples, foliage wind and falling leaves with explicit internal timing/effects. Choose only supported capabilities; snow/rain, river flow, time-of-day transitions and character or production runtime remain BLOCKED. Use same CLI for plan/execute. Parent video_delivery.py owns contiguous source validation and VE2 optical encoding. No general animation or aesthetic parity certification.

## VE4B active amendment
Read contracts/seasonal-weather.md for semantic weather mapping before routing. The parent resolves winter + weather:auto into snowfall, while weather:clear overrides it, and weather:rain requests rainfall. Check the registry for season/terrain compatibility; never substitute unsupported weather. The Blender child implements only the bounded native effects declared there. Agent authors the structured visual job from the actual brief; users need not specify particle counts. This supersedes VE4A's precipitation blocker only for supported combinations. Camera/time/layout and production authority are unchanged.

## VE4C active amendment
Read contracts/water-daylight.md for structured water and lighting intent. The parent maps flowing water and an afternoon-to-golden-hour transition into registered capabilities when the agent authors a supported river recipe. Static overrides take precedence or block contradictory effects. Use the existing core.routing/core.execute commands, not a separate demo script. River supports summer/autumn video only with flowing_river and/or dynamic_time_of_day. Preserve the authored camera, timeline and dimensions. Never imply hydrodynamics, all-weather combinations, interactive camera, arbitrary environment generation or external scene-production integration.

## VE4D recovery and VE5A active amendments
Use contracts/temporal-quality.md for opt-in stable_preview. Legacy look is unchanged by default. Use contracts/character-binding.md only when supplied a supported fixture pose job; this is not real /buildcharacter integration. Do not advertise a general motion engine. Explicit unsupported real character motion remains BLOCKED. Registry capability fixture_pose_binding is only a synthetic demonstration, not character_motion. Existing scene-production and execution authority is retained.

## VE6A active amendment — modular visual handoff
Read contracts/tsavskill-visual-handoff.md for this route. With the audited TSAVSkill Modular RC1 instruction contract, explicit VIDSOFT visual-only handoff can be planned/executed by `python -m integration.tsavskill_visual SPEC --tsav-root HOST_ROOT [--out NEW_OUTPUT]`. Retain host camera/timeline/lifecycle authority. This candidate is fixture-scoped; native agent discovery, actual Stable compatibility, approved arbitrary Story Bible translation, audio and character integration remain unverified. A request for an unaudited host release or unavailable capability must block. Existing VE5A synthetic binding remains historical candidate capability, not part of VE6A.

## VE6B active amendment — Stable visual route
This supersedes VE6A's RC1-only host gate. Both audited TSAVSkill 2.0.0-rc.1 and 2.0.0 STABLE (with exact pinned routing contracts) are supported for the bounded fixture handoff. The supplied Stable release has five known non-routing LF/CRLF hash mismatches; report the distribution integrity failure independently of routing compatibility. Unexpected drift blocks. Use the existing adapter; no host source edits, no HTML fallback, no character/audio integration. EXVID contract sources are not a callable runtime. Native skill discovery and approved Story Bible production remain separate milestones.

## VE7 active amendment — visual shots from Story Bible
Use the user-facing Story Bible/brief as truth. Agent maps each delegated visual shot into v2 handoff described in contracts/tsavskill-visual-handoff.md, with exact Bible digest, shot identity and host-owned half-open frame interval; pass --bible when planning/executing. Do not force users to author JSON. Record authority accurately and block unsupported requirements. Weather:auto uses existing semantic resolution; explicit weather and user requirements override defaults. Preserve camera and requested delivery. examples/ve7 demonstrates two separately rendered shots and example host-side hard-cut assembly; not an automatic Story Bible parser, native skill invocation, shared timeline runtime or replacement for scene-production/execution. Character deferred.

## PEO-03 PEO-04 candidate motion reuse
The isolated PEO-03/PEO-04 candidate routes the bounded autumn-coast `vegetation_wind` video case through `core.execute_motion.py` rather than the legacy full-construction-only entrypoint.

Use an existing compatible PEO-02 scene record and the existing native `.blend`:

```text
python -m core.execute_motion JOB.json OUTPUT --scene-record SCENE_RECORD --blender BLENDER [--frame-start N] [--frame-end N] [--resume]
```

Rules:
- Compatible reuse opens the existing `.blend`; it does not require CREATE-style geometry reconstruction.
- The provider writes a bounded motion revision and does not reconstruct geometry.
- Frame receipts are authoritative cache evidence; missing, stale or corrupt frames are rerendered.
- The complete 1..N sequence is validated before existing FFmpeg/FFprobe delivery is invoked.
- Only the verified autumn-coast vegetation-wind capability is in scope.
