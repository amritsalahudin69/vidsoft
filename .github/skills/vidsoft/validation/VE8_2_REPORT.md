# VIDSOFT VE8.2 Blender Compatibility Candidate

## Result

**PASS — scoped compatibility candidate.** The VE7 canonical source was not edited. This package stops after runtime probes and two minimal scene renders; it does not produce the full film.

## Candidate source changes

- `subskills\vidsoft-blender\native\lighting.py` selects `NISHITA` when Blender RNA exposes it, otherwise selects `MULTIPLE_SCATTERING`, and raises if neither is supported. It uses Blender 5.2's `Scene.compositing_node_group` API when the legacy scene node tree is absent, retaining the mist tint operation.
- `subskills\vidsoft-blender\render_motion.py` handles Blender 5.2 layered Action channel bags as well as legacy `Action.fcurves`, preserving linear interpolation for the candidate's animated effects.

These are candidate-only changes; no canonical VE7 files or TSAVSkill files were modified.

## Runtime and validation

- Blender executable: `C:\Program Files\Blender Foundation\Blender 5.2\blender.exe`
- Runtime: Blender 5.2.2 LTS, build `d13f752e3b9c`.
- Sky RNA offers `SINGLE_SCATTERING`, `MULTIPLE_SCATTERING`, `PREETHAM`, and `HOSEK_WILKIE`; it does not offer `NISHITA`. The candidate selected `MULTIPLE_SCATTERING`.
- Writable related sky properties observed: `sun_elevation`, `sun_disc`, `sun_rotation`, `sun_intensity`, `sun_size`, `air_density`, `aerosol_density`, `ground_albedo`, `ozone_density`, and `turbidity`. `dust_density` is absent. Sun-elevation keyframe insertion passed.
- The compositor probe passed on the 5.2 node-group API; its graph contains Render Layers, Set Alpha, Alpha Over, RGB, and Group Output nodes.
- The Blender 5.2 Action API probe confirms `Action.fcurves` is absent and layered channel-bag curves are present; the candidate's compatibility path rendered successfully.
- Candidate unit suite: **145 tests passed**.
- TSAVSkill host: `C:\Users\HP\Documents\project\tsavskill`, release 2.0.0 STABLE. Both pinned routing contracts passed. The archive reports `FAIL_LINE_ENDINGS` separately: 34/39 files byte-exact and five known CRLF-only mismatches; these were not changed.
- The loaded `scene-production` instruction context identifies itself as 2.0.0-rc.1; the visual handoff ran against the Stable host root via the adapter and its pinned routing contracts. Native slash-skill discovery was **NOT_TESTED**.

## Actual render evidence

Both scenes rendered two frames at 384 × 288, 12 fps, through the candidate Blender provider and VIDSOFT optical route. Two frames are the runtime's minimum for a video job; the selected first decoded optical frame from each is supplied as the requested still evidence. These 0.167-second clips are test artifacts, not a production video.

- Coast frame: `validation\renders\coast_ve82\frame_000000_optical.png`
- Coast editable scene and route evidence: `validation\renders\coast_ve82\native.blend`, `source_evidence.json`, `routing_evidence.json`, `tsavskill_handoff_evidence.json`, and `render.log`
- River-valley frame: `validation\renders\river_ve82\frame_000000_optical.png`
- River editable scene and route evidence: `validation\renders\river_ve82\native.blend`, `source_evidence.json`, `routing_evidence.json`, `tsavskill_handoff_evidence.json`, and `render.log`
- `optical.mp4` in each scene folder was decoded and checked at 384 × 288, 12 fps, two frames. No external image sources were recorded.
- Visual inspection confirmed the coast lighthouse/cottage/rain scene and the winding river, banks, cottages, and trees. Final aesthetic acceptance remains with the user.

Supporting evidence is under `validation\`: `sky_runtime_probe_final.log`, `action_api_probe.log`, `plan_coast_final.log`, `plan_river_final.log`, and `candidate_tests.log`. The first failed Blender renders are retained in `validation\render_coast.log` and `render_river.log`; the corrected runs succeeded.

## Limitations

- Only Blender 5.2.2 was exercised. The NISHITA-priority branch could not be exercised on this runtime, and Blender 4.x/6.x compatibility is not certified.
- The probe reports Blender's deprecation warning when reading `Scene.use_nodes`; the 5.2 render itself passed using the compositor node-group API.
- Full-duration production, cross-shot assembly, and native skill discovery were not tested or claimed.
