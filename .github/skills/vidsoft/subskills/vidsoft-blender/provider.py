"""Provider-owned Blender invocation; no bpy import in host process."""
from pathlib import Path
import json
import subprocess
import tempfile

def execute(recipe, destination, executable):
    with tempfile.TemporaryDirectory() as td:
        path=Path(td)/"recipe.json"
        path.write_text(json.dumps(recipe),encoding="utf-8")
        command=[executable,"-b","--factory-startup","-t","8","--python-exit-code","1","--python",str(Path(__file__).with_name("render_scene.py")),"--",str(path),str(destination)]
        result=subprocess.run(command,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,encoding="utf-8",errors="replace")
        if destination.is_dir():
            (destination/"render.log").write_text(result.stdout,encoding="utf-8")
        if result.returncode:
            raise RuntimeError(f"provider exited {result.returncode}: {result.stdout[-1500:]}")
    return {"source_artifact":"native.blend","smooth_artifact":"smooth.png","evidence_artifact":"source_evidence.json","log_artifact":"render.log"}
