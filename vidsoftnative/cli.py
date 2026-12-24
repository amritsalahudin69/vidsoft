"""Command-line entry point for VIDSOFT Native."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from .contracts import plan_job
from .lifecycle import (
    create_scene,
    evaluate_scene,
    export_scene,
    inspect_scene,
    open_scene,
    render_scene,
    reuse_scene,
    update_scene,
)


def _read_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"cannot read JSON input {path}: {exc}") from exc


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m vidsoftnative",
        description="VIDSOFT v2.0.0 native visual provider",
    )
    commands = parser.add_subparsers(dest="command", required=True)

    plan = commands.add_parser("plan", help="validate scope without creating a scene")
    plan.add_argument("job", type=Path)

    create = commands.add_parser("create", help="compile and persist a new scene")
    create.add_argument("job", type=Path)
    create.add_argument("scene", type=Path)

    inspect = commands.add_parser("inspect", help="validate scene identity and assets")
    inspect.add_argument("scene", type=Path)

    open_command = commands.add_parser("open", help="load a compiled scene once")
    open_command.add_argument("scene", type=Path)

    reuse = commands.add_parser("reuse", help="reuse a compatible compiled scene")
    reuse.add_argument("scene", type=Path)
    reuse.add_argument("--job", type=Path)

    update = commands.add_parser("update", help="write a non-destructive motion revision")
    update.add_argument("scene", type=Path)
    update.add_argument("patch", type=Path)

    evaluate = commands.add_parser("evaluate", help="evaluate an absolute time")
    evaluate.add_argument("scene", type=Path)
    evaluate.add_argument("--time", type=float, required=True)

    render = commands.add_parser("render", help="render raw frames with valid receipts")
    render.add_argument("scene", type=Path)
    render.add_argument("--frame-start", type=int, default=0)
    render.add_argument("--frame-end", type=int)

    export = commands.add_parser("export", help="validate and encode a complete MP4")
    export.add_argument("scene", type=Path)
    export.add_argument("output", type=Path)
    return parser


def run(args: argparse.Namespace) -> dict[str, Any]:
    if args.command == "plan":
        return plan_job(_read_json(args.job))
    if args.command == "create":
        return create_scene(
            _read_json(args.job),
            args.scene,
            source_root=args.job.resolve().parent,
        )
    if args.command == "inspect":
        return inspect_scene(args.scene)
    if args.command == "open":
        _scene, result = open_scene(args.scene)
        return result
    if args.command == "reuse":
        job = _read_json(args.job) if args.job else None
        _scene, result = reuse_scene(args.scene, job)
        return result
    if args.command == "update":
        return update_scene(args.scene, _read_json(args.patch))
    if args.command == "evaluate":
        return evaluate_scene(args.scene, args.time)
    if args.command == "render":
        return render_scene(
            args.scene,
            frame_start=args.frame_start,
            frame_end=args.frame_end,
        )
    if args.command == "export":
        return export_scene(args.scene, args.output)
    raise ValueError(f"unsupported command: {args.command}")


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        result = run(args)
    except (OSError, ValueError, RuntimeError) as exc:
        print(
            json.dumps(
                {"status": "ERROR", "error": str(exc)},
                indent=2,
                ensure_ascii=False,
            ),
            file=sys.stderr,
        )
        return 2
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0 if result.get("status") not in {"BLOCKED", "ERROR"} else 1
