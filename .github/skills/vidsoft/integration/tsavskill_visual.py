"""VE6B: explicit visual-only handoff, audited TSAVSkill RC1 and Stable contracts.
Not a TSAVSkill automatic router; does not execute host skill or film orchestration.
"""
from pathlib import Path
from copy import deepcopy
import argparse, hashlib,json,re
from core.routing import plan as engine_plan
from core.execute import run as engine_run

HOST_FILES={
    ".github/skills/scene-production/SKILL.md":"28052cb2c627dd641b636bdbab1f22a3e15fb60f7971da8155f03e6a872839af",
    ".github/skills/scene-production/references/engine-integration.md":"7ab5273152db9c2a972e6603f75b3b52e2b7a2501f9b21dc809e053f4ef1141a",
}
# Audited Stable archive has five non-routing files normalized by Git.
# Never normalize or waive either pinned routing contract.
STABLE_EOL_FILES={
    ".github/skills/scene-prodhtml/references/html-canvas2d-workflow.md",
    ".github/skills/scene-prodhtml/scripts/validate_scene.py",
    "CHANGELOG.md", "MIGRATION.md", ".gitattributes",
}
def stable_manifest_audit(root, files):
    mismatches=[]
    for rel,expected in files.items():
        p=Path(rel)
        if p.is_absolute() or ".." in p.parts or (root/p).resolve().is_relative_to(root.resolve()) is False:
            raise ValueError("unsafe host manifest path: "+rel)
        b=(root/p).read_bytes()
        actual=hashlib.sha256(b).hexdigest()
        if actual==expected:continue
        crlf=b.replace(b"\r\n",b"\n").replace(b"\n",b"\r\n")
        if rel not in STABLE_EOL_FILES or hashlib.sha256(crlf).hexdigest()!=expected:
            raise ValueError("host manifest unexpected drift: "+rel)
        mismatches.append(rel)
    return {"status":"FAIL_LINE_ENDINGS" if mismatches else "PASS",
            "declared":len(files),"byte_exact":len(files)-len(mismatches),
            "known_eol_mismatches":sorted(mismatches)}
def canonical_hash(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()
def host_contract(root):
    root=Path(root)
    release=json.loads((root/"RELEASE_MANIFEST.json").read_text(encoding="utf-8"))
    if release["version"] not in ("2.0.0-rc.1","2.0.0"):
        raise ValueError("host release not audited; check actual modular contract first")
    if release["version"]=="2.0.0" and release.get("status")!="STABLE":
        raise ValueError("host 2.0.0 must declare STABLE")
    for p,h in HOST_FILES.items():
        if hashlib.sha256((root/p).read_bytes()).hexdigest()!=h or release["files"].get(p)!=h:
            raise ValueError("host contract hash mismatch: "+p)
    report={"version":release["version"],"contract_hashes":HOST_FILES.copy(),"type":"instruction_contract",
            "routing_contract_integrity":"PASS"}
    if release["version"]=="2.0.0":
        report["release_integrity"]=stable_manifest_audit(root,release["files"])
        report["scope"]="visual_handoff_only; not release certification"
    return report
def exact(obj,keys,what):
    if not isinstance(obj,dict) or set(obj)!=set(keys):raise ValueError("invalid "+what+" fields")
def compile_job(spec):
    fields=["schema","id","revision","authority","binding","scene","delivery","required_capabilities"]
    v2=isinstance(spec,dict) and spec.get("schema")=="vidsoft.tsavskill_visual.v2"
    exact(spec,fields+(["source"] if v2 else []),"handoff")
    if v2:
        if spec["authority"] not in ("VE7_DEMO","USER_APPROVED_STORY_BIBLE"):
            raise ValueError("declare demo or actual user approval; label is not proof of approval")
        source=spec["source"]
        exact(source,["document_sha256","shot_id","start_frame","end_frame_exclusive"],"source")
        if not isinstance(source["document_sha256"],str) or not re.fullmatch("[0-9a-f]{64}",source["document_sha256"]):
            raise ValueError("invalid Bible digest")
        if source["shot_id"]!=spec["id"] or type(source["start_frame"]) is not int or type(source["end_frame_exclusive"]) is not int or not 0<=source["start_frame"]<source["end_frame_exclusive"]:
            raise ValueError("invalid shot identity or interval")
    elif spec["schema"]!="vidsoft.tsavskill_visual.v1" or spec["authority"]!="VE6A_TEST_FIXTURE":
        raise ValueError("v1 accepts explicitly labelled VE6A test fixture only")
    if any(not isinstance(spec[k],str) or not spec[k].strip() for k in ("id","revision")):raise ValueError("spec identity required")
    binding=spec["binding"]
    exact(binding,["engine","roles","timeline_owner","camera_owner","lifecycle_owner"],"binding")
    if binding!={"engine":"vidsoft","roles":["environment","visual_rendering"],"timeline_owner":"scene-production","camera_owner":"scene-production","lifecycle_owner":"scene-production"}:
        raise ValueError("explicit compatible visual-only VIDSOFT binding required; no fallback")
    s=spec["scene"]; exact(s,["environment","camera","characters","audio","subtitles","interactive_camera","water","lighting"]+(["weather"] if v2 else []),"scene")
    if s["characters"]!=[] or s["audio"] is not False or s["subtitles"] is not False or s["interactive_camera"] is not False:
        raise ValueError("character/audio/subtitle/interactive camera integration not bound")
    e=s["environment"];exact(e,["terrain","season","time","seed","components"],"environment")
    c=s["camera"];exact(c,["position","target","lens"],"camera")
    d=spec["delivery"];exact(d,["artifact","size","optical_mode","pitch","fps","frames"],"delivery")
    if v2 and source["end_frame_exclusive"]-source["start_frame"]!=d["frames"]:
        raise ValueError("shot duration differs from host interval")
    if d["artifact"]!="video" or d["optical_mode"]!="trademark":
        raise ValueError("VE6A proof route requires native trademark video")
    req=spec["required_capabilities"]
    mandatory={"native_environment","native_editable_source","no_external_raster","continuous_mp4","optical_trademark"}
    if not isinstance(req,list) or any(not isinstance(x,str) for x in req) or len(req)!=len(set(req)) or not mandatory<=set(req):
        raise ValueError("explicit required capabilities missing or invalid")
    if "fixture_pose_binding" in req or "character_motion" in req:raise ValueError("character deferred")
    j={"requires":deepcopy(req),"recipe":{**deepcopy(e),"camera":deepcopy(c),"size":deepcopy(d["size"])},
       "output":{k:deepcopy(d[k]) for k in ("artifact","size","optical_mode","pitch")},
       "timing":{"fps":d["fps"],"frames":d["frames"]},"water":s["water"],"lighting":s["lighting"],"quality":"stable_preview"}
    if v2:j["weather"]=s["weather"]
    return j
def prepare(spec,tsav_root,*,blender=None,which=None,bible=None):
    try:
        host=host_contract(tsav_root)
        job=compile_job(spec)
        if spec["schema"]=="vidsoft.tsavskill_visual.v2":
            if bible is None or hashlib.sha256(Path(bible).read_bytes()).hexdigest()!=spec["source"]["document_sha256"]:
                raise ValueError("missing or mismatched Story Bible bytes")
        kw={"blender_executable":blender}
        if which is not None:kw["which"]=which
        p=engine_plan(job,**kw)
        report={"state":p["state"],"host":host,"spec_sha256":canonical_hash(spec),"job_sha256":canonical_hash(job),"binding":deepcopy(spec["binding"]),"job":job,"plan":p,"native_discovery":"NOT_TESTED"}
        if spec["schema"]=="vidsoft.tsavskill_visual.v2":
            report.update(source=deepcopy(spec["source"]),authority=spec["authority"],revision=spec["revision"],approval_verified=False)
        return report
    except (ValueError,KeyError,TypeError,OSError,AttributeError) as e:
        return {"state":"BLOCKED","blockers":[str(e)],"native_discovery":"NOT_TESTED"}
def execute(spec,tsav_root,destination,*,blender=None,bible=None):
    r=prepare(spec,tsav_root,blender=blender,bible=bible)
    if r["state"]!="PLANNED":return r
    p=engine_run(r["job"],destination,blender)
    r["result"]=p;r["state"]=p["state"]
    if p["state"]=="RENDERED_VIDEO":
        out=Path(destination)
        (out/"tsavskill_handoff_evidence.json").write_text(json.dumps(r,indent=2),encoding="utf-8")
    return r
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("spec",type=Path);p.add_argument("--tsav-root",required=True,type=Path);p.add_argument("--out",type=Path);p.add_argument("--blender");p.add_argument("--bible",type=Path)
    a=p.parse_args()
    s=json.loads(a.spec.read_text(encoding="utf-8"))
    r=execute(s,a.tsav_root,a.out,blender=a.blender,bible=a.bible) if a.out else prepare(s,a.tsav_root,blender=a.blender,bible=a.bible)
    print(json.dumps(r,indent=2))
    return 0 if r["state"] in ("PLANNED","RENDERED_VIDEO") else 1
if __name__=="__main__":raise SystemExit(main())
