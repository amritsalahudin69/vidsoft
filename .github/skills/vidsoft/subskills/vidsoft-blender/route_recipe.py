"""Strict routed-job boundary; preserve VE3.3 geometry and validator."""
from pathlib import Path
import importlib.util

def validate(recipe):
    if not isinstance(recipe,dict) or set(recipe)!={"terrain","season","time","seed","size","camera","components"}:
        raise ValueError("unexpected or missing recipe fields")
    camera=recipe["camera"]
    if not isinstance(camera,dict) or set(camera)!={"position","target","lens"}:
        raise ValueError("unexpected camera fields")
    allowed={"cottage":{"dimensions","yaw"},"lighthouse":{"height"},"oak":{"height"},"fir":{"height"},"rock":set(),"pier":{"length"}}
    if not isinstance(recipe["components"],list):
        raise ValueError("invalid components")
    for c in recipe["components"]:
        if not isinstance(c,dict) or not isinstance(c.get("kind"),str) or c["kind"] not in allowed or set(c)-({"kind","xy"}|allowed[c["kind"]]):
            raise ValueError("unsupported component or property")
    spec=importlib.util.spec_from_file_location("_ve33_spec",Path(__file__).with_name("spec.py"))
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    if recipe["terrain"]=="river":
        # Reuse original scalar/shape validator; river is a child video-only extension.
        validated=m.validate(dict(recipe,terrain="alpine"))
        import sys
        sys.path.insert(0,str(Path(__file__).parent))
        try:
            from river_profile import validate_river
            return validate_river(dict(validated,terrain="river"))
        finally:sys.path.pop(0)
    return m.validate(recipe)
