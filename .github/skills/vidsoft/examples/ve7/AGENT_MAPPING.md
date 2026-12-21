# VE7 — Story Bible mapping and run instructions
Source: STORY_BIBLE.md, agent-authored demonstration, demo-1. Not a user-approved production episode; next authorization covered this demo. This mapping was authored by the executing assistant from the prose; no natural-language parser or independently invoked slash skill is claimed.
- A: summer river, static authored camera, clear weather, flowing water and afternoon-to-golden-hour. Existing river component grammar reused; the agent determines geometry placement/scale/seed/focal length. 30 frames, [0,30). First framing iteration cropped a cottage; corrected internal camera and placement; see evidence/VE7/framing_rework.
- B: winter coast, static authored camera, golden hour, weather:auto infers snowfall. No river flow, no moving-light requirement. Native lighthouse, cottages, bare trees and rocks. 30 frames, [30,60).
- Both 270x480 / 12 fps, silent, no character. Explicit trademark pitch 3 and stable_preview are internal demonstration choices.
- Hard cut intentionally separates distinct locations and seasons; this is not continuous same-set weather continuity.
- The production agent, not VIDSOFT, owns the frame intervals and final assembly. Each native .blend is generated output, not supplied input.

From VIDSOFT root, substitute actual host directory:
```powershell
python -m integration.tsavskill_visual examples/ve7/A.json --tsav-root PATH_TO_TSAVSKILL --bible examples/ve7/STORY_BIBLE.md --out output/A
python -m integration.tsavskill_visual examples/ve7/B.json --tsav-root PATH_TO_TSAVSKILL --bible examples/ve7/STORY_BIBLE.md --out output/B
python -m examples.ve7.host_assembly --bible examples/ve7/STORY_BIBLE.md --specs examples/ve7/A.json examples/ve7/B.json --shots output/A output/B --out output/two_shores.mp4
```
The last command is a demonstration of host-side assembly, not a newly registered orchestrator or VIDSOFT main capability. It verifies exact timeline and decoded frame parity without re-encoding. No EXVID runtime is invoked.
