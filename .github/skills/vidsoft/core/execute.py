"""Execute one candidate still via planned backend, then parent-owned optical pass."""
from pathlib import Path
import argparse
import json
from .routing import plan, load_bundled

def run(job, destination, blender=None):
    report=plan(job,blender_executable=blender)
    if report["state"]!="PLANNED":
        return report
    from .weather import resolve_job
    from .environment_intent import resolve_environment
    job=resolve_environment(resolve_job(job))
    # Import optical dependencies only after provider selection. No bpy in parent.
    from PIL import Image
    from runtime.video import optical_frame
    destination=Path(destination).resolve()
    destination.parent.mkdir(parents=True,exist_ok=True)
    if destination.exists():
        raise FileExistsError(destination)
    if job["output"]["artifact"]=="video":
        from .video_delivery import finalize
        artifacts=load_bundled(report["entrypoint"]).execute(job,destination,report["executable"])
        return finalize(report,destination,artifacts)
    artifacts=load_bundled(report["entrypoint"]).execute(job["recipe"],destination,report["executable"])
    meta=json.loads((destination/artifacts["evidence_artifact"]).read_text(encoding="utf-8"))
    if not meta["rendered"] or meta["external_image_sources"] or not (destination/artifacts["source_artifact"]).is_file():
        raise RuntimeError("provider evidence check failed")
    with Image.open(destination/artifacts["smooth_artifact"]) as source:
        if list(source.size)!=report["output"]["size"] or list(source.size)!=meta["dimensions"]:
            raise RuntimeError("provider output dimensions mismatch")
        optical=optical_frame(source.convert("RGB"),pitch=report["output"]["pitch"],mode=report["output"]["optical_mode"])
        with (destination/"optical.png").open("xb") as f: optical.save(f,format="PNG")
    report.update(state="RENDERED_STILL", runtime="PASS_BOUNDED_STILL", visual="PENDING_USER_ACCEPTANCE",
                  source_evidence=meta, artifacts=list(artifacts.values())+["optical.png"])
    (destination/"routing_evidence.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    return report

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("job",type=Path);p.add_argument("destination",type=Path);p.add_argument("--blender")
    a=p.parse_args()
    r=run(json.loads(a.job.read_text(encoding="utf-8")),a.destination,a.blender)
    print(json.dumps(r,indent=2))
    return 0 if r["state"] in ("RENDERED_STILL","RENDERED_VIDEO") else 1

if __name__=="__main__":raise SystemExit(main())
