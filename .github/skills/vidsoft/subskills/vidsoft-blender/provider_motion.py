"""Blender dynamic provider subprocess, independent from parent implementation."""
from pathlib import Path
import json, subprocess, tempfile

def execute(job,destination,executable):
    with tempfile.TemporaryDirectory() as td:
        spec=Path(td)/"job.json";spec.write_text(json.dumps(job),encoding="utf-8")
        cmd=[executable,"-b","--factory-startup","-t","8","--python-exit-code","1","--python",str(Path(__file__).with_name("render_motion.py")),"--",str(spec),str(destination)]
        # Stream directly to log in a temporary sibling; copy to result even on failure.
        log=Path(td)/"render.log"
        with log.open("w",encoding="utf-8") as f:
            result=subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT,encoding="utf-8",errors="replace")
        if destination.is_dir():
            (destination/"render.log").write_bytes(log.read_bytes())
        if result.returncode:raise RuntimeError(f"provider exited {result.returncode}: {log.read_text(encoding='utf-8')[-1500:]}")
    return {"source_artifact":"native.blend","frames_artifact":"frames","evidence_artifact":"source_evidence.json","log_artifact":"render.log"}
