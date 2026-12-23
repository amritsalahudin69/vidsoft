# VIDSOFT

**VIDSOFT v1.1.0 Stable**

### Modular Cinematic Visual Engine for AI Agents

VIDSOFT maps approved visual intent to bounded procedural environments and its distinctive luminous dot-matrix optical treatment. It is a modular visual engine, not a film orchestrator.

![VIDSOFT 1.1.0 Stable](https://img.shields.io/badge/VIDSOFT-1.1.0%20Stable-24364b)
![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB)
![Blender 5.2.2 verified](https://img.shields.io/badge/Blender-5.2.2%20verified-E87D0D)
![Release integrity verified](https://img.shields.io/badge/release-integrity%20verified-2E8B57)

> **Preview:** An actual optical-render still from the retained validation samples. The full VE8.3 accepted video is documented in the release record but is not present in this checkout; this image is not presented as that video.

![VIDSOFT luminous dot-matrix coastal render](.github/skills/vidsoft/validation/renders/coast_ve82/frame_000000_optical.png)

## Table of contents

- [Visual showcase](#visual-showcase)
- [What is VIDSOFT?](#what-is-vidsoft)
- [Architecture](#architecture)
- [Features and capability matrix](#features-and-capability-matrix)
- [System requirements](#system-requirements)
- [Installation](#installation)
- [Quick start](#quick-start)
- [TSAVSkill integration](#integration-with-tsavskill)
- [Configuration and customization](#configuration-and-customization)
- [Validation and evidence](#validation-and-evidence)
- [Known limitations](#known-limitations)
- [Roadmap](#roadmap)
- [License](#license)

## Visual showcase

These are retained 384 x 288 stills from the package's two-frame VE8.2 validation samples. They show actual native environment and optical output, but are smoke evidence - not the accepted VE8.3 film, a complete scene gallery, or proof of general visual quality.

| Environment render | VIDSOFT optical render |
|---|---|
| ![Native rainy coastal environment render](.github/skills/vidsoft/validation/renders/coast_ve82/frames/000000.png) | ![Optical coastal render](.github/skills/vidsoft/validation/renders/coast_ve82/frame_000000_optical.png) |
| ![Native river-valley environment render](.github/skills/vidsoft/validation/renders/river_ve82/frames/000000.png) | ![Optical river-valley render](.github/skills/vidsoft/validation/renders/river_ve82/frame_000000_optical.png) |

The package also retains two-frame MP4 smoke outputs under `validation/renders/`; they are not the six-second VE8.3 delivery. No new render or animation was created for this README. Snowfall is not pictured here.

## What is VIDSOFT?

VIDSOFT is a visual engine skill that resolves a supported visual brief to a registered provider, builds bounded native environment content, and applies VIDSOFT optical rendering and delivery. Its native provider is Blender, but Blender is a subordinate provider - not the architecture of the visual engine itself.

| Component | Responsibility |
|---|---|
| **VIDSOFT** | Visual intent, capability-aware provider selection, supported environment construction, and optical identity. |
| **TSAVSkill `/scene-production`** | Production orchestration and ownership of shot layout, camera, timeline, lifecycle, and assembly. VIDSOFT does not replace or automatically invoke this host skill. |
| **`/execution`** | Downstream film/game/interactive runtime execution under its own contracts. It is a separate authority, not a VIDSOFT provider or an implicit part of the visual adapter. |
| **`vidsoft-blender`** | VIDSOFT's registered subordinate provider for bounded native Blender environment generation. It is not a general-purpose prompt mapper or film orchestrator. |
| **Character engine** | Canonical character construction, rigging, and motion belong to the character authority (for example, `/buildcharacter`). Integration with VIDSOFT is deferred. |

## Architecture

```mermaid
flowchart LR
    A[User brief / Story Bible] --> B[TSAVSkill scene production]
    B -->|approved visual intent and production-owned constraints| C[VIDSOFT visual intent]
    C --> D[Capability-aware provider resolution]
    D --> E[Native environment generation]
    E --> F[Environment dynamics]
    F --> G[VIDSOFT optical rendering]
    G --> H[Video delivery]
    I[vidsoft-blender subordinate provider] -. bounded provider .-> E
    B -. owns camera, layout, timeline and lifecycle .-> H
    J[Character engine] -. deferred integration .-> B
```

VIDSOFT fails closed when a required capability or combination is not supported. The production host retains camera, layout, dimensions, timeline, shot lifecycle, and final assembly authority. The Blender child supplies native scene content only within its registered scope.

## Features and capability matrix

Stable denotes the release status; it does not mean every declared capability is generally production-certified.

| Capability | Status | Evidence and scope |
|---|---|---|
| Luminous dot-matrix optical identity and continuous MP4 delivery | **Implemented / verified** | Parent-owned optical path; retained VE8.3 delivery evidence. |
| Native procedural environment with editable Blender source | **Implemented / verified** | Bounded registered profiles; VE8.3 production evidence. |
| Autumn coastal rain and environment motion | **Verified, bounded** | Observed in the VE8.3 coastal shot; not a physical weather simulation. |
| Summer/autumn river flow and bounded daylight transition | **Verified, bounded** | Demonstrated in the VE8.3 river shot; not hydrodynamics or astronomical simulation. |
| Winter coastal snowfall | **Limited** | A prior candidate has evidence; it was not re-rendered or re-certified for Stable. |
| `stable_preview` | **Limited** | Opt-in spatial processing; not temporal denoising or anti-flicker certification. |
| Blender 5.2.2 LTS compatibility | **Verified** | This exact Blender runtime only. Other versions are unverified. |
| Character motion, interactive camera, shared spatial runtime, production orchestration, audio/subtitle mux | **Deferred / unbound** | Not implemented by this VIDSOFT route. |
| AGY native skill discovery | **Not tested / deferred** | No discovery pass is claimed. |

See the [capability matrix](.github/skills/vidsoft/CAPABILITY_MATRIX.md) and [known limitations](.github/skills/vidsoft/KNOWN_LIMITATIONS.md) for precise contracts and evidence.

## System requirements

- Python 3.10 or later.
- Blender **5.2.2 LTS** for native scene generation; this is the only verified Blender version.
- FFmpeg and FFprobe for video encoding and decode validation.
- Python dependencies from [requirements.txt](.github/skills/vidsoft/requirements.txt): NumPy and Pillow.
- TSAVSkill Modular **2.0.0 Stable** for the documented integrated visual handoff workflow. The tested host had a separate `FAIL_LINE_ENDINGS` distribution-integrity caveat; see [TSAVSkill integration](.github/skills/vidsoft/TSAVSKILL_INTEGRATION.md).

## Installation

VIDSOFT is intended as a complete project-local skill directory. Do not copy only `SKILL.md`. The active repository already contains it at `.github/skills/vidsoft/`.

### Windows PowerShell

From the project root, after obtaining `VIDSOFT_v1.1.0.zip`:

```powershell
New-Item -ItemType Directory -Force .github\skills | Out-Null
Expand-Archive -LiteralPath .\VIDSOFT_v1.1.0.zip -DestinationPath .\.github\skills
python -m pip install -r .github\skills\vidsoft\requirements.txt
copilot skill list --json
```

### Linux / WSL

```bash
mkdir -p .github/skills
unzip VIDSOFT_v1.1.0.zip -d .github/skills
python3 -m pip install -r .github/skills/vidsoft/requirements.txt
copilot skill list --json
```

### Copilot discovery and release integrity

Confirm the listing reports the enabled project skill `vidsoft` from `.github/skills/vidsoft/SKILL.md`. In an interactive session, use `/skills reload` and `/skills list` only if supported by that Copilot CLI build; otherwise reopen the session.

Run the integrity checker from the project root:

```powershell
python .github\skills\vidsoft\scripts\check_release_integrity.py --root .github\skills\vidsoft
```

The checker validates package hashes, exact inventory, required structure, and local Markdown links. It does not validate Blender rendering or host discovery. **AGY installation and discovery remain deferred and not tested**; no AGY path or commands are assumed. See [INSTALL.md](.github/skills/vidsoft/INSTALL.md) for full platform guidance.

## Quick start

Use an ordinary visual brief; the agent authors any required internal job data. The following examples are bounded requests, not guarantees of arbitrary natural-language compilation:

- "Create a winter **coastal** scene in the afternoon with slowly falling snow."
- "Create an autumn coast with rainfall and wind moving the foliage."
- "Create a summer river valley with visible downstream water flow."

The supported provider and its contracts determine whether the complete request can be fulfilled. Unsupported combinations must be reported rather than silently substituted. For integrated production, keep the approved Story Bible and production-owned camera, duration, frame rate, and dimensions authoritative.

## Integration with TSAVSkill

Use the Story Bible as the source of truth. `/scene-production` owns production planning; VIDSOFT can provide a bounded visual handoff for a supported shot; `/execution` remains a separate downstream authority when its runtime contracts apply. These are distinct responsibilities - not an automatic chain of slash-command invocations.

```text
/scene-production
Plan the approved Story Bible shots. Preserve the authored camera, layout,
timeline, cast, and delivery requirements.

/vidsoft
Map the approved shot's supported environment and optical intent. Report
unsupported capabilities; do not change production-owned constraints.

/execution
Implement the approved downstream runtime under its applicable contracts.
```

For the audited TSAVSkill Stable visual-only adapter, author one internal handoff per shot and run from the VIDSOFT skill directory:

```powershell
python -m integration.tsavskill_visual .\results\shot-A.json --tsav-root C:\path\to\tsavskill --bible .\STORY_BIBLE.md --out .\results\shot-A
```

This adapter plans/renders the bounded visual handoff; it does not invoke `/scene-production`, assemble a complete film, or provide audio, subtitles, interactive camera, or character integration. See [TSAVSKILL_INTEGRATION.md](.github/skills/vidsoft/TSAVSKILL_INTEGRATION.md).

## Configuration and customization

- **Resolution, aspect ratio, FPS, and duration:** set by production for each shot; preserve the approved values.
- **Season, weather, time of day, and environment:** express in the approved brief; the agent maps these to supported registry profiles and contracts. Some combinations are restricted - for example, snowfall is bounded to winter coast, while flowing river and daylight transition are bounded to summer/autumn river.
- **Visual identity:** VIDSOFT's luminous dot-matrix treatment is the default. Smooth output is an explicit choice where supported.
- **Camera and timeline:** production-owned. The registered environment provider uses authored static cameras; an interactive camera is not available on this route.

VIDSOFT does not claim an automatic prose-to-scene compiler. See [environment intent](.github/skills/vidsoft/references/environment-intent.md) and the [contracts](.github/skills/vidsoft/contracts/).

## Validation and evidence

- Release status: **VIDSOFT 1.1.0 Stable**.
- Stable ZIP SHA-256: `37c4af6fa52d5a5f29c823fd7e8b9cd1a07641af7f48e76f9a1a72c48d947b30`.
- Release integrity: recorded PASS for the 147-file POSIX-path ZIP; manifest checker reported 146 hashed files, exact inventory, 32 Markdown files checked, and zero issues.
- Native Copilot project-local discovery: recorded PASS in the active repository; an isolated temporary extraction was inconsistent, so no standalone extraction-discovery claim is made.
- VE8.3: user-accepted visual result and Copilot independent production. Recorded output was H.264, 384 x 288, 12 FPS, 72 unique frames, 6 seconds, no audio. This is bounded demo evidence, not general production readiness or visual parity.
- Blender 5.2.2 LTS: compatibility verified on that exact runtime.
- AGY: user waived its release validation; technical status remains **NOT_TESTED / DEFERRED**.

The accepted VE8.3 video is referenced in [RELEASE_VALIDATION.md](.github/skills/vidsoft/RELEASE_VALIDATION.md), but is not available in this checkout for embedding. This README uses only the retained still samples shown above and does not claim a new render.

## Known limitations

- Character integration, interactive camera, shared spatial runtime, audio/subtitles, and full production lifecycle are not implemented in this route.
- Environment profiles and effects are bounded procedural approximations, not unrestricted generation or physical fluid/weather simulation.
- Winter snowfall has earlier candidate evidence but was not re-certified for Stable.
- Only Blender 5.2.2 LTS is verified; other versions are unverified.
- AGY native discovery was not tested.
- The tested TSAVSkill Stable host had a separate known `FAIL_LINE_ENDINGS` issue (five CRLF-only mismatches among 39 files). This is not a VIDSOFT runtime result or a full host-package integrity pass.
- `stable_preview` is not temporal denoising or a guarantee of zero flicker.

## Roadmap

| Area | Status |
|---|---|
| Visual foundation and modular visual engine | Completed |
| Bounded TSAVSkill visual handoff | Completed within verified scope |
| VIDSOFT 1.1.0 Stable release | Completed |
| Character engine integration and shared spatial runtime | Planned |
| Additional visual providers | Future exploration |

## License

No root-level `LICENSE` or `COPYING` file was found during this README update. The repository's license is therefore **unspecified here**; no license terms are asserted.
