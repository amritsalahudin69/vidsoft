from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "providers.json"


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _native_imports():
    from vidsoftnative.contracts import plan_job
    from vidsoftnative.lifecycle import create_scene, inspect_scene, open_scene

    return plan_job, create_scene, inspect_scene, open_scene


def plan(job_path: Path) -> dict[str, Any]:
    job = _read_json(job_path)
    registry = _read_json(REGISTRY)
    provider = next(
        (item for item in registry["providers"] if item["id"] == "vidsoft-native"),
        None,
    )
    if provider is None:
        return {
            "status": "BLOCKED",
            "authority": "vidsoft",
            "provider": None,
            "blockers": ["native provider is not registered"],
            "fallback": "none",
            "blender_probe_count": 0,
            "blender_invocations": 0,
        }

    required = set(job.get("requires", []))
    unsupported = sorted(required - set(provider["capabilities"]))
    if unsupported:
        return {
            "status": "BLOCKED",
            "authority": "vidsoft",
            "provider": None,
            "blockers": ["unsupported native capabilities: " + ", ".join(unsupported)],
            "fallback": "none",
            "blender_probe_count": 0,
            "blender_invocations": 0,
        }

    plan_job, _, _, _ = _native_imports()
    result = plan_job(job)
    if result.get("status") == "PLANNED":
        result.update(
            {
                "authority": "vidsoft",
                "selected_provider": "vidsoft-native",
                "fallback": "none",
                "blender_probe_count": 0,
                "blender_invocations": 0,
            }
        )
    return result


def execute(job_path: Path, scene_path: Path) -> dict[str, Any]:
    route = plan(job_path)
    if route.get("status") != "PLANNED":
        return route
    _, create_scene, _, open_scene = _native_imports()
    created = create_scene(
        _read_json(job_path),
        scene_path,
        source_root=job_path.resolve().parent,
    )
    _, opened = open_scene(scene_path)
    return {
        "status": "ROUTED",
        "authority": "vidsoft",
        "provider": "vidsoft-native",
        "create": created,
        "scene": opened,
        "fallback": "none",
        "blender_probe_count": 0,
        "blender_invocations": 0,
    }


def inspect(scene_path: Path) -> dict[str, Any]:
    _, _, inspect_scene, _ = _native_imports()
    result = inspect_scene(scene_path)
    result.update(
        {
            "authority": "vidsoft",
            "provider": "vidsoft-native",
            "blender_probe_count": 0,
            "blender_invocations": 0,
        }
    )
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m vidsoftrouting",
        description="VIDSOFT visual authority with native-first provider routing",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    plan_parser = commands.add_parser("plan")
    plan_parser.add_argument("job", type=Path)
    execute_parser = commands.add_parser("execute")
    execute_parser.add_argument("job", type=Path)
    execute_parser.add_argument("scene", type=Path)
    inspect_parser = commands.add_parser("inspect")
    inspect_parser.add_argument("scene", type=Path)
    args = parser.parse_args(argv)

    try:
        if args.command == "plan":
            result = plan(args.job)
        elif args.command == "execute":
            result = execute(args.job, args.scene)
        else:
            result = inspect(args.scene)
    except (OSError, ValueError, RuntimeError) as exc:
        print(json.dumps({"status": "ERROR", "error": str(exc)}, indent=2), file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0 if result.get("status") not in {"BLOCKED", "ERROR"} else 1


if __name__ == "__main__":
    raise SystemExit(main())
