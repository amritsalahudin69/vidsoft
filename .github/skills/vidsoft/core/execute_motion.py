"""Execute a bounded, resumable motion render from a compatible scene record."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from .routing import load_bundled, plan


def run(
    job,
    destination,
    *,
    scene_record,
    blender=None,
    frame_start=1,
    frame_end=None,
    resume=False,
):
    report = plan(job, blender_executable=blender)
    if report["state"] != "PLANNED":
        return report
    if job["output"]["artifact"] != "video":
        return {
            "status": "BLOCKED",
            "action": "MOTION",
            "process_launch_permitted": False,
            "blockers": ["PEO-03 incremental execution requires video output"],
        }
    provider = load_bundled(report["entrypoint"])
    result = provider.execute(
        job,
        destination,
        report["executable"],
        scene_record=scene_record,
        frame_start=frame_start,
        frame_end=frame_end,
        resume=resume,
    )
    if result.get("status") != "RENDERED_VIDEO":
        return result
    from .video_delivery import finalize

    delivered = finalize(report, destination, result["artifacts"])
    delivered["incremental"] = result["metrics"]
    delivered["scene_action"] = result["scene_action"]
    delivered["compatibility"] = result["compatibility"]
    evidence_path = Path(destination) / result["artifacts"]["run_evidence_artifact"]
    delivered["incremental_evidence_artifact"] = evidence_path.name
    (Path(destination) / "routing_evidence.json").write_text(
        json.dumps(delivered, indent=2), encoding="utf-8"
    )
    return delivered


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("job", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--scene-record", type=Path, required=True)
    parser.add_argument("--blender")
    parser.add_argument("--frame-start", type=int, default=1)
    parser.add_argument("--frame-end", type=int)
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    job = json.loads(args.job.read_text(encoding="utf-8"))
    result = run(
        job,
        args.destination,
        scene_record=args.scene_record,
        blender=args.blender,
        frame_start=args.frame_start,
        frame_end=args.frame_end,
        resume=args.resume,
    )
    print(json.dumps(result, indent=2))
    return 0 if result.get("state") in {"RENDERED_VIDEO", "PARTIAL"} else 1


if __name__ == "__main__":
    raise SystemExit(main())
