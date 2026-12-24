"""Parent-owned frame validation and continuous optical video delivery."""
from pathlib import Path
import hashlib,json
from PIL import Image
from runtime.video import frame_paths,encode

def finalize(report,destination,artifacts):
    dest=Path(destination)
    meta=json.loads((dest/artifacts["evidence_artifact"]).read_text(encoding="utf-8"))
    paths=frame_paths(dest/artifacts["frames_artifact"])
    size=report["output"]["size"]; timing=report["timing"]
    if (not meta["rendered"] or meta["external_image_sources"] or
        meta["dimensions"]!=size or meta["fps"]!=timing["fps"] or
        meta["frames"]!=timing["frames"] or len(paths)!=timing["frames"] or
        set(meta["effects"]) != set(report["effects"]) or
        not (dest/artifacts["source_artifact"]).is_file()):
        raise RuntimeError("motion evidence mismatch")
    if "character_binding_sha256" in report:
        b=meta.get("animated_targets",{}).get("character_binding",{})
        if b.get("binding_sha256")!=report["character_binding_sha256"] or b.get("pose_frames")!=timing["frames"]:
            raise RuntimeError("character binding evidence mismatch")
    hashes=[]
    for p in paths:
        with Image.open(p) as im:
            if list(im.size)!=size or im.mode!="RGB":raise RuntimeError("frame format mismatch")
            hashes.append(hashlib.sha256(im.tobytes()).hexdigest())
    if len(set(hashes))!=len(hashes):raise RuntimeError("duplicate rendered frame")
    encode_source=dest/artifacts["frames_artifact"]
    if report.get("quality")=="stable_preview":
        from runtime.quality import filter_sequence
        encode_source=filter_sequence(paths,dest/"quality_frames")
        artifacts["quality_frames_artifact"]="quality_frames"
        report["quality_stage"]={"method":"edge_preserving_spatial_v1","source_frames_retained":True,"temporal_blend":False}
    encoded=encode(encode_source,dest/"optical.mp4",timing["fps"],report["output"]["pitch"],report["output"]["optical_mode"])
    report.update(state="RENDERED_VIDEO",runtime="PASS_BOUNDED_MOTION",visual="PENDING_USER_ACCEPTANCE",
                  source_evidence=meta,unique_frames=len(set(hashes)),encoding=encoded,
                  artifacts=list(artifacts.values())+["optical.mp4"])
    (dest/"routing_evidence.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    return report
