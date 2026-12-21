"""Demo host-side hard-cut assembly. Not VIDSOFT runtime or a TSAVSkill implementation."""
import argparse,hashlib,json,shutil,subprocess,tempfile
from pathlib import Path
from fractions import Fraction
from integration.tsavskill_visual import canonical_hash,compile_job

def validate_timeline(specs):
    if not specs:raise ValueError("no shots")
    first=specs[0];offset=0;ids=set()
    for spec in specs:
        compile_job(spec)
        if spec["schema"]!="vidsoft.tsavskill_visual.v2":raise ValueError("v2 required")
        s=spec["source"];d=spec["delivery"]
        if (s["document_sha256"],spec["revision"],spec["authority"])!=(first["source"]["document_sha256"],first["revision"],first["authority"]):
            raise ValueError("mixed Bible/revision/authority")
        if s["shot_id"] in ids or s["start_frame"]!=offset:raise ValueError("duplicate shot or timeline gap/overlap")
        if any(d[k]!=first["delivery"][k] for k in ("size","fps","artifact","optical_mode","pitch")):raise ValueError("incompatible delivery")
        ids.add(s["shot_id"]);offset=s["end_frame_exclusive"]
    return offset

def probe(p,frames,size,fps):
    data=json.loads(subprocess.check_output(["ffprobe","-v","error","-count_frames","-show_streams","-show_frames","-of","json",str(p)]))
    streams=data["streams"]
    if len(streams)!=1 or streams[0]["codec_type"]!="video":raise ValueError("expected silent single video")
    s=streams[0]
    if (s["width"],s["height"],int(s["nb_read_frames"]),Fraction(s["avg_frame_rate"]))!=(*size,frames,Fraction(fps)):raise ValueError("delivery mismatch")
    ticks=[Fraction(f["best_effort_timestamp"])*Fraction(s["time_base"]) for f in data["frames"] if f["media_type"]=="video"]
    if ticks!=[Fraction(i,fps) for i in range(frames)]:raise ValueError("non-contiguous frame timestamps")
    if Fraction(s["duration_ts"])*Fraction(s["time_base"])!=Fraction(frames,fps):raise ValueError("wrong duration")
    raw=subprocess.check_output(["ffmpeg","-v","error","-xerror","-i",str(p),"-f","framemd5","-"],text=True)
    hashes=[row.split(",")[-1].strip() for row in raw.splitlines() if not row.startswith("#")]
    if len(hashes)!=frames or len(set(hashes))!=frames:raise ValueError("duplicate or missing decoded frames")
    return hashes

def assemble(specs,bible,outputs,out):
    n=validate_timeline(specs);d=specs[0]["delivery"];fps=d["fps"];size=d["size"]
    if hashlib.sha256(bible.read_bytes()).hexdigest()!=specs[0]["source"]["document_sha256"]:raise ValueError("Bible changed")
    if out.exists():raise FileExistsError(out)
    if len(outputs)!=len(specs):raise ValueError("missing shot outputs")
    expected=[];paths=[]
    for spec,folder in zip(specs,outputs):
        r=json.loads((folder/"tsavskill_handoff_evidence.json").read_text(encoding="utf-8"))
        if r["state"]!="RENDERED_VIDEO" or r["spec_sha256"]!=canonical_hash(spec) or r["job_sha256"]!=canonical_hash(compile_job(spec)):raise ValueError("shot evidence mismatch")
        p=folder/"optical.mp4";paths.append(p)
        expected+=probe(p,spec["delivery"]["frames"],size,fps)
    with tempfile.TemporaryDirectory(dir=out.parent) as td:
        t=Path(td)
        for i,p in enumerate(paths):shutil.copyfile(p,t/f"shot{i}.mp4")
        (t/"concat.txt").write_text("".join(f"file 'shot{i}.mp4'\n" for i in range(len(paths))),encoding="utf-8")
        subprocess.run(["ffmpeg","-v","error","-xerror","-f","concat","-safe","1","-i",str(t/"concat.txt"),"-c","copy","-movflags","+faststart",str(t/"assembled.mp4")],check=True)
        actual=probe(t/"assembled.mp4",n,size,fps)
        if actual!=expected:raise ValueError("decoded frame mismatch at assembly")
        with out.open("xb") as f,(t/"assembled.mp4").open("rb") as src:shutil.copyfileobj(src,f)
    return {"state":"ASSEMBLED","frames":n,"fps":fps,"dimensions":size,"duration_seconds":float(Fraction(n,fps)),
            "decoded_frames_match_source_shots":True,"unique_decoded_frames":len(set(actual)),
            "pts_contiguous":True,"hard_cut_frame_indices":[s["source"]["start_frame"] for s in specs[1:]],
            "audio":False,"sha256":hashlib.sha256(out.read_bytes()).hexdigest(),
            "visual_acceptance":"PENDING_USER_REVIEW","host_native_discovery":"NOT_TESTED"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--bible",type=Path,required=True);p.add_argument("--specs",nargs="+",type=Path,required=True);p.add_argument("--shots",nargs="+",type=Path,required=True);p.add_argument("--out",type=Path,required=True)
    a=p.parse_args();print(json.dumps(assemble([json.loads(x.read_text(encoding="utf-8")) for x in a.specs],a.bible,a.shots,a.out),indent=2))
