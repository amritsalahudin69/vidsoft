"""Execute one candidate still via planned backend, then parent-owned optical pass."""
from pathlib import Path
import argparse
import json
from .routing import plan, load_bundled

def run(job=None, destination=None, blender=None, scene_action="CREATE",
        scene_record=None, expected_runtime=None):
    scene_action = scene_action.upper()
    if scene_action not in {"CREATE", "INSPECT", "OPEN", "REUSE"}:
        raise ValueError(f"unsupported scene action: {scene_action}")
    if scene_action != "CREATE" and not scene_record:
        raise ValueError(f"{scene_action} requires --scene-record")
    if scene_action == "INSPECT":
        from .scene_identity import check_compatibility
        result = check_compatibility(
            skill_root=Path(__file__).resolve().parents[1],
            record_path=Path(scene_record),
            action="INSPECT",
            expected_runtime_version=expected_runtime,
        )
        return result
    if job is None:
        raise ValueError(f"{scene_action} requires a job")
    report=plan(job,blender_executable=blender)
    if report["state"]!="PLANNED":
        return report
    from .weather import resolve_job
    from .environment_intent import resolve_environment
    job=resolve_environment(resolve_job(job))
    # Import optical dependencies only after provider selection. No bpy in parent.
    from PIL import Image
    from runtime.video import optical_frame
    if destination is None:
        raise ValueError(f"{scene_action} requires an output directory")
    destination=Path(destination).resolve()
    destination.parent.mkdir(parents=True,exist_ok=True)
    if scene_action == "CREATE":
        if destination.exists():
            raise FileExistsError(destination)
    if job["output"]["artifact"]=="video":
        if scene_action != "CREATE":
            return {
                "status": "BLOCKED",
                "action": scene_action,
                "blockers": ["PEO-02 scene reuse is bounded to still scenes; video reuse is not implemented"],
                "process_launch_permitted": False,
            }
        from .video_delivery import finalize
        artifacts=load_bundled(report["entrypoint"]).execute(job,destination,report["executable"])
        return finalize(report,destination,artifacts)
    provider=load_bundled(report["entrypoint"])
    if scene_action == "CREATE":
        artifacts=provider.execute(
            job["recipe"],destination,report["executable"],output=job["output"]
        )
    elif scene_action == "OPEN":
        result=provider.open_scene(
            scene_record,job["recipe"],job["output"],destination,
            report["executable"],expected_runtime
        )
        if result.get("status")=="BLOCKED":
            return result
        artifacts=result["artifacts"]
    else:
        result=provider.reuse_scene(
            scene_record,job["recipe"],job["output"],destination,
            report["executable"],expected_runtime
        )
        if result.get("status")=="BLOCKED":
            return result
        artifacts=result["artifacts"]
    meta=json.loads((destination/artifacts["evidence_artifact"]).read_text(encoding="utf-8"))
    if scene_action == "CREATE":
        evidence_valid=meta["rendered"] and not meta["external_image_sources"] and (destination/artifacts["source_artifact"]).is_file()
    else:
        evidence_valid=(
            meta["rendered"]
            and meta["geometry_builder_invocations"]==0
            and meta["geometry_signature_before"]==meta["geometry_signature_after"]
            and meta["material_signature_before"]==meta["material_signature_after"]
            and meta["collection_signature_before"]==meta["collection_signature_after"]
            and meta["reuse_state_unchanged"]
        )
        if scene_action=="REUSE":
            evidence_valid=evidence_valid and (destination/artifacts["source_artifact"]).is_file()
    if not evidence_valid:
        raise RuntimeError("provider evidence check failed")
    with Image.open(destination/artifacts["smooth_artifact"]) as source:
        if list(source.size)!=report["output"]["size"] or list(source.size)!=meta["dimensions"]:
            raise RuntimeError("provider output dimensions mismatch")
        optical=optical_frame(source.convert("RGB"),pitch=report["output"]["pitch"],mode=report["output"]["optical_mode"])
        with (destination/"optical.png").open("xb") as f: optical.save(f,format="PNG")
    report.update(state="RENDERED_STILL", runtime="PASS_BOUNDED_STILL", visual="PENDING_USER_ACCEPTANCE",
                  source_evidence=meta, scene_action=scene_action,
                  artifacts=list(artifacts.values())+["optical.png"])
    (destination/"routing_evidence.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    return report

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("job",type=Path,nargs="?");p.add_argument("destination",type=Path,nargs="?");p.add_argument("--blender")
    p.add_argument("--action",choices=("CREATE","INSPECT","OPEN","REUSE"),default="CREATE")
    p.add_argument("--scene-record",type=Path)
    p.add_argument("--expected-runtime")
    a=p.parse_args()
    if a.action != "INSPECT" and a.job is None:
        p.error("job is required for CREATE, OPEN and REUSE")
    job = json.loads(a.job.read_text(encoding="utf-8")) if a.job else None
    r=run(job,a.destination,a.blender,
          a.action,a.scene_record,a.expected_runtime)
    print(json.dumps(r,indent=2))
    return 0 if (
        r.get("state") in ("RENDERED_STILL","RENDERED_VIDEO")
        or r.get("status") in ("COMPATIBLE","OPENED","REUSED")
    ) else 1

if __name__=="__main__":raise SystemExit(main())
