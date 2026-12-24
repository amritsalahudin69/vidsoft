---
name: vidsoftnative
description: Execute native C++ CPU geometry ray tracing using scene JSON and existing mesh data; render perspective, shadows, animated water, atmospheric lighting, animated geometry and optional direct luminous-dot light-cell sampling.
---
# Native provider
Use commands from the package root. `python -m vidsoft inspect examples/alpine_lake.json` describes a scene. `python -m vidsoft render <scene.json> --out <directory> --width 1920 --height 1080 --fps 30 --spp 8 --count 1 --mode both` produces raw and dot PNG. Set `--count` to frame count and `--mp4` for video. `--start` selects the initial frame. Do not create a new scene for each frame: one compiled geometry source and BVH are reused within the render run; validated native sample cache receipts enable resume. Optics are a new implementation, not declared equivalent to historical VIDSOFT. No input background image needed. Use explicit unsupported capability reporting; no fake integration.
