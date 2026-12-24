# VIDSOFT 2.0.0 installation

## Requirements

- Python 3.10 or later.
- NumPy 1.24+ and Pillow 10+ (`requirements.txt`).
- FFmpeg and FFprobe on `PATH` for MP4 export.
- No Blender, `bpy`, browser or HTML runtime.

## Windows PowerShell

Extract the release ZIP at the root of a clean project, then from that root:

```powershell
python -m pip install -r .\requirements.txt
copilot skill list --json
```

Confirm the listing reports project-local `/vidsoft` and `/vidsoftnative`
from this extracted package. Presence of `SKILL.md` alone is not discovery
evidence.

## Linux / WSL

```bash
python3 -m pip install -r requirements.txt
copilot skill list --json
```

Confirm both project-local skills resolve inside the extracted release
directory. Open or reload the Copilot session according to the installed CLI's
documented behavior if discovery is stale.

## Run the bounded example

The included source images and derived assets are already present:

```powershell
python -m vidsoftrouting plan .\examples\lake-village\scene.json
python -m vidsoftrouting execute .\examples\lake-village\scene.json .\output\lake-village
python -m vidsoftnative inspect .\output\lake-village
python -m vidsoftnative evaluate .\output\lake-village --time 1.5
python -m vidsoftnative render .\output\lake-village --frame-start 0 --frame-end 12
python -m vidsoftnative export .\output\lake-village .\output\lake-village.mp4
```

The structured job demonstrates the supported native capabilities and is not
a general prompt parser or production template. Frame ranges are half-open
and zero-based. Export uses the canonical optical implementation and validates
the delivered video; it refuses to overwrite an existing destination.

## Tests

```powershell
python -m unittest discover -s tests -v
```

The test suite covers normal native routing, persistence, deterministic
evaluation, cache/resume behavior, registry consistency and supported-scope
blocking. It does not certify third-party host integration or general visual
quality.
