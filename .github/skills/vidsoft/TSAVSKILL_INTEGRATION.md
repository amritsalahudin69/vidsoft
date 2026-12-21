# Use with TSAVSkill Modular Stable

This route is an explicit VIDSOFT-side visual handoff. TSAVSkill `/scene-production` owns production orchestration, camera, timeline and lifecycle. VIDSOFT provides only the supported visual scene and optical render. The adapter does not execute the host slash skill, does not parse arbitrary prose automatically and does not replace `/execution`.

## Preconditions

- Use the approved Story Bible and derive one internal v2 handoff per shot. Keep source digest, shot identity, half-open frame interval, user-owned dimensions, camera and timing intact.
- Use a TSAVSkill Modular 2.0.0 STABLE root with the pinned routing documents. The tested host had both pinned routing files byte-identical, while its full distribution hash audit separately reported `FAIL_LINE_ENDINGS` (34/39 byte-exact; five known CRLF-only mismatches).
- Blender 5.2.2, Python dependencies, FFmpeg and FFprobe must be available.
- The skill package does not include or modify TSAVSkill.

## Plan and render

From the VIDSOFT skill root, plan a handoff without creating output:

```powershell
python -m integration.tsavskill_visual .\results\shot-A.json --tsav-root C:\path\to\tsavskill --bible .\STORY_BIBLE.md
```

Execute to a new output directory by adding `--out`. Use `--blender` when Blender is not on `PATH`:

```powershell
python -m integration.tsavskill_visual .\results\shot-A.json --tsav-root C:\path\to\tsavskill --bible .\STORY_BIBLE.md --blender "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" --out .\results\shot-A
```

Repeat with a distinct handoff and new output directory for each shot. Assembly, audio, subtitles, shared spatial continuity, interactive camera and full film lifecycle remain with the host and are not implemented by this adapter. Do not claim native `/scene-production` invocation from a successful adapter run.

## Verified boundary

VE8.3 executed two Story Bible-derived visual shots through the Stable host root and VIDSOFT candidate adapter. The supplied output was 72 decoded frames at 384x288 and 12 FPS, six seconds total, with a frame-36 hard cut. The test used the VE8-1 Bible and is evidence for that bounded demo only; it is not proof of arbitrary Story Bible interpretation or user aesthetic approval. See [RELEASE_VALIDATION.md](RELEASE_VALIDATION.md).
