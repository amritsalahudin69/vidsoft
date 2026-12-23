# Install VIDSOFT 1.1.0 Stable

This is a project-local skill package. Keep the complete `vidsoft` directory together; do not copy only `SKILL.md`. No global installation is required or included.

## GitHub Copilot CLI

From the project root, extract the release ZIP into `.github/skills`. The ZIP contains a top-level `vidsoft` directory.

```powershell
New-Item -ItemType Directory -Force .github\skills | Out-Null
Expand-Archive -LiteralPath .\VIDSOFT_v1.1.0.zip -DestinationPath .\.github\skills
copilot skill list --json
```

The output should include the enabled project skill `vidsoft` sourced from `.github/skills/vidsoft/SKILL.md`. In an interactive Copilot session, use `/skills reload` and `/skills list` when those commands are supported by that build. Reopen the session if reload is unavailable.

WSL/Linux equivalent:

```bash
mkdir -p .github/skills
unzip VIDSOFT_v1.1.0.zip -d .github/skills
copilot skill list --json
```

Install Python dependencies in the Python environment used for execution:

```powershell
python -m pip install -r .github\skills\vidsoft\requirements.txt
```

Python 3.10+ is required. Blender 5.2.2 LTS is the only verified Blender runtime. Set the executable explicitly in the visual handoff command when it is not on `PATH`. FFmpeg and FFprobe are required for encoding and decoding video outputs.

## AGY

AGY native skill discovery was not available for verification during this release. Do not assume AGY reads `.github/skills` or use an undocumented global path.

1. Check the installed AGY version's own documentation/settings for its **project-local skill directory**.
2. Place the entire `vidsoft` folder from the ZIP into that configured directory, preserving all nested paths.
3. Use AGY's documented reload/restart action, then its documented skill-list operation. Confirm that `vidsoft` is discovered from the intended project path.
4. If AGY does not expose a documented project-local skill mechanism, do not claim native installation; use the direct Python planner/executor only if that workflow is appropriate.

The AGY skill directory and reload/list commands are intentionally not guessed here. This is procedural guidance, not evidence that AGY discovery works.

## Verify the package

Run the integrity checker after extraction:

```powershell
python .github\skills\vidsoft\scripts\check_release_integrity.py --root .github\skills\vidsoft
```

The checker verifies hashes, exact package file inventory, required files and internal Markdown links. It does not test Blender rendering or host skill discovery.
