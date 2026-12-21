"""Backend-independent visual job routing, stdlib only. No Blender imports."""
from pathlib import Path
import argparse
import importlib.util
import json
import shutil
import sys
from .dynamics import validate as validate_motion, CAPABILITIES
from .weather import resolve_job
from .environment_intent import resolve_environment
from .temporal_quality import quality
from .character_binding import validate_binding,digest

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "core/providers.json"

def load_bundled(path):
    # Trusted, bundled, pure-Python child validation only. Never load user code.
    path = ROOT / path
    spec = importlib.util.spec_from_file_location("_vidsoft_child_recipe", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

def plan(job, *, which=shutil.which, blender_executable=None):
    try:
        job=resolve_environment(resolve_job(job))
        profile=quality(job)
    except (ValueError,TypeError,AttributeError) as exc:
        return {"state":"BLOCKED","provider":None,"blockers":[str(exc)],"runtime":"NOT_TESTED","visual":"NOT_TESTED"}
    if not isinstance(job, dict) or set(job) - {"provider", "requires", "recipe", "output", "timing", "effects", "quality", "character_binding"}:
        raise ValueError("invalid job fields")
    required = job.get("requires")
    if (not isinstance(required, list) or not required or
        any(not isinstance(x,str) or not x for x in required) or len(set(required)) != len(required)):
        raise ValueError("requires must be a nonempty unique string list")
    output = job.get("output")
    if not isinstance(output,dict) or set(output) != {"artifact", "size", "optical_mode", "pitch"}:
        raise ValueError("output requires artifact, size, optical_mode, pitch")
    size = output["size"]
    if not isinstance(size,list) or len(size)!=2 or any(type(x) is not int or x<1 for x in size):
        raise ValueError("invalid output size")
    if output["artifact"] not in ("still", "video") or output["optical_mode"] not in ("trademark", "smooth") or type(output["pitch"]) is not int or not 2<=output["pitch"]<=64:
        raise ValueError("invalid output settings")
    provider_name = job.get("provider")
    if provider_name is not None and (not isinstance(provider_name,str) or not provider_name):
        raise ValueError("invalid provider")
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    providers = registry["providers"]
    parent = {"optical_trademark"} if output["optical_mode"]=="trademark" else {"smooth_passthrough"}
    demanded = set(required)
    result = {"state":"BLOCKED", "provider":None, "requested_provider":provider_name,
              "output":output, "blockers":[], "runtime":"NOT_TESTED", "visual":"NOT_TESTED"}
    if provider_name is not None:
        providers = [p for p in providers if p["id"] == provider_name]
        if not providers:
            result["blockers"].append("unknown or unregistered explicit provider")
            return result
    video = output["artifact"] == "video"
    try:
        binding=validate_binding(job)
        if binding:result["character_binding_sha256"]=digest(binding)
    except (ValueError,KeyError,TypeError) as exc:
        result["blockers"].append(str(exc));return result
    if video:
        try:
            timing,effects=validate_motion(job.get("timing"),job.get("effects"))
            if not set(effects) <= demanded or "environment_dynamics" not in demanded:
                raise ValueError("declare every requested effect and environment_dynamics in requires")
            if demanded & CAPABILITIES != set(effects):
                raise ValueError("declared effects must match configured effects")
        except ValueError as exc:
            result["blockers"].append(str(exc))
            return result
        parent.add("continuous_mp4")
        result["quality"]=profile
        result["timing"]=timing
        result["effects"]=effects
    elif "timing" in job or "effects" in job:
        result["blockers"].append("temporal effects require video output")
        return result
    def offered(p):
        return set(p["capabilities"]) | (set(p.get("video_capabilities",[])) if video else set()) | parent
    eligible=[p for p in providers if demanded <= offered(p) and (not video or "video_entrypoint" in p) and (profile=="legacy" or profile in p.get("quality_profiles",[]))]
    if not eligible:
        supported = set().union(*(offered(p) for p in providers)) | parent
        result["blockers"].append("unsupported capabilities: "+", ".join(sorted(demanded-supported)))
        return result
    if len(eligible)>1:
        result["blockers"].append("explicit provider required for ambiguous selection")
        return result
    p=eligible[0]; result["provider"]=p["id"]
    try:
        recipe = load_bundled(p["recipe_validator"]).validate(job.get("recipe"))
        if recipe["size"] != size:
            raise ValueError("recipe dimensions differ from requested output")
        scope=p["video_scope"] if video else p["scope"]
        if binding and recipe["terrain"]!="river":raise ValueError("fixture binding supports river terrain only")
        if video:
            season=recipe["season"]
            allowed=set(p["video_effects_by_season"].get(season,[]))
            if not set(effects)<=allowed:raise ValueError("effect outside candidate season scope")
            if "flowing_river" in effects and recipe["terrain"]!="river":raise ValueError("river flow requires river terrain")
            if recipe["terrain"]=="river" and set(effects)-{"flowing_river","dynamic_time_of_day"}:raise ValueError("river provider effect not bound")
            if recipe["terrain"]=="river" and recipe["season"] not in {"summer","autumn"}:raise ValueError("river season outside candidate scope")
            if "dynamic_time_of_day" in effects and (recipe["terrain"]!="river" or recipe["time"]!="afternoon" or set(effects)&{"snowfall","rainfall"}):raise ValueError("daylight transition requires afternoon river without precipitation")
            if "vegetation_wind" in effects and not any(c["kind"]=="oak" for c in recipe["components"]):raise ValueError("wind target missing")
        for k in ("terrain","season","time"):
            if recipe[k] not in scope[k]:
                raise ValueError(f"{k} outside candidate scope")
    except (ValueError, TypeError, KeyError) as exc:
        result["blockers"].append(f"recipe: {exc}")
        return result
    binary = which(blender_executable or p["executable"])
    if not binary:
        result["blockers"].append("selected provider dependency missing: "+p["executable"])
        return result
    result.update(state="PLANNED", executable=binary, entrypoint=p["video_entrypoint"] if video else p["entrypoint"],
                  capability_scope="candidate bounded coast/river motion with season-specific effects" if video else "candidate still only; no runtime or aesthetic certification")
    return result

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("job",type=Path)
    parser.add_argument("--blender")
    args=parser.parse_args()
    try:
        result=plan(json.loads(args.job.read_text(encoding="utf-8")),blender_executable=args.blender)
    except (ValueError,OSError) as exc:
        print(json.dumps({"state":"INVALID","error":str(exc)}),file=sys.stderr)
        return 2
    print(json.dumps(result,indent=2))
    return 0 if result["state"]=="PLANNED" else 1

if __name__=="__main__":
    raise SystemExit(main())
