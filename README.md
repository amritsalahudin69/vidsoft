# VIDSOFT Rebuilt — Native 3D Visual Engine

**Independent rebuild, not a patch against v2.0.0.** Historical ZIP materialization returned 404, Library search found no canonical archive, and the Git transport failed certificate verification. Therefore no historical runtime or exact optics is claimed to have been preserved. Original canonical repository is untouched.

This package builds perspective 3D geometry from instructions, rather than taking a photograph and turning it into dots. The native C++17 CPU renderer uses a BVH, direct light, soft-shadow sampling, ambient-occlusion sampling, material textures synthesized from spatial noise, dynamic water reflection, atmospheric extinction, approximate underwater light shafts, cameras and deterministic time-based movement. The luminous-dot render is optional and newly implemented: it directly traces rays through the 3D world at logical light-cell resolution, then reconstructs cell emission at output resolution; no full-resolution image conversion is required. Neither input photographs, Blender, browser, HTML nor external renderer is required.

## Quick start

Linux x86-64 / WSL: a statically linked native executable and all C++ source are included. Python 3.10+ recommended (3.12 used here), NumPy and Pillow. FFmpeg for MP4. On Windows it is recommended to run via WSL. Rebuild with a C++17 g++/clang++ compiler if prebuilt is incompatible or source changes. Windows native compilation was not exercised; MinGW-w64 g++ with threads is required for that route.

From the extracted root:
```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m vidsoft inspect examples/alpine_lake.json
python -m vidsoft render examples/alpine_lake.json --out output/alpine --width 1280 --height 720 --spp 4 --count 1 --mode both
python -m vidsoft render examples/abyssal_garden.json --out output/abyss --width 960 --height 540 --fps 24 --spp 2 --count 48 --mode both --mp4
```

For standard 1080p 30 fps, use `--width 1920 --height 1080 --fps 30 --count 150 --spp 8` for 5 seconds. CPU cost depends on the scene, geometry and samples; no realtime or speed guarantee. Continue the same output directory to reuse verified frames. Change `--start` / `--count` for bounded ranges; retained native sample caches are content-addressed. Each render command writes its selected range as sequential PNGs and optional MP4, so use separate output directories for separate exported clips. The raw cache is not an assembled timeline. No audio is added.

## Author original scenes

Edit or create JSON; the examples are editable references, not mandatory environments.

- Camera: keyframes with time, position, target and vertical FOV. One caller-controlled timeline evaluated at frame/fps.
- Materials: linear RGB `color` values 0–1, roughness, metallic, emission; kinds 0 generic, 1 terrain, 2 timber, 3 foliage, 4 water, 5 roof, 6 reflective window, 7 rock, 9 approximate thin transmissive shell.
- Sun: world-space direction towards source and linear RGB intensity. Atmosphere: density, color and sky_scale; optionally medium underwater.
- Geometry: box position/size, sphere position/radius, mesh OBJ path/position/scale (triangulated polygon faces; local path only), terrain heightfield with bounds/resolution/peaks/islands, pine or forest, groundcover, cabin, pier, boat, jellyfish, particles. Read example JSON for generator parameters and required named materials. Generic objects use their explicitly selected material. Mesh loader uses geometry only, not OBJ material files/UV textures.
- Generic box, sphere and mesh motion: optional `motion` object, type oscillate / rotate / bob / wind; amplitude, frequency (radians/second), phase; use vector for translation, pivot for rotation. Forest sway, waves, jellyfish pulse/tentacle deformation and drifting particles use time functions. This is procedural motion, not a fluid simulation or skeletal animation system.
- Choose raw for clean geometry-based rendering, dot for direct native light-cell sampling, or both to compare. Dot-only does not render a smooth full-size input, and is computationally cheaper in principle; no benchmark claim is made. Dot pitch in pixels controls cell sampling.

## What is actually included
Two original geometry-only scene JSONs, native engine source + Linux executable, Python scene compiler and export CLI, project-local skill descriptions under .github/skills, real output stills and motion preview in proof/. No images are inputs. Camera and motion are renderer-evaluated; visibility and reflection derive from 3D geometry. All source is editable.

Limitations: procedural rendering remains stylized (not guaranteed photorealistic), material/light transport and volumetric effects are approximations, no full path-tracing GI, texture import, character rig or EXVID integration. There is no claim of parity with R1.19 or R2.3. No Windows native runtime or independent agent discovery test performed. This is a standalone new product candidate, not a Stable promotion.

For the historical portrait dimensions, use `--width 1296 --height 1368 --pitch 6 --mode dot` to obtain a direct 216 × 228 logical light-cell grid. This is a compatible sampling dimension, not evidence of identical historic optics.

## Project-local skill installation

The package is self-contained. Launch an agent at this extracted root to expose the two project-local skill descriptors. To use in an existing project, keep this complete package together (not only SKILL.md); install or link the descriptors according to that agent's project-local convention and direct them to the actual package root. Do not replace the canonical v2.0.0 installation until you choose to adopt this new runtime.
