"""Native scene compilation and resumable render CLI."""
import argparse,hashlib,json,os,shutil,subprocess,sys,time,math,platform
from pathlib import Path
from PIL import Image
from .scene import Scene
from .optics import luminous_cells
ROOT=Path(__file__).resolve().parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def build():
    source=ROOT/'engine'/'renderer.cpp'
    prebuilt=ROOT/'bin'/'vidsoft-renderer-linux-x86_64'
    hashes=ROOT/'bin'/'BUILD_HASHES.txt'
    if sys.platform.startswith('linux') and platform.machine() in ('x86_64','AMD64') and prebuilt.exists() and hashes.exists():
        expected=[i.split()[0] for i in hashes.read_text().splitlines()]
        if expected==[sha(source),sha(prebuilt)]:
            prebuilt.chmod(prebuilt.stat().st_mode|0o111)
            return prebuilt
    build_dir=ROOT/'.build';build_dir.mkdir(exist_ok=True)
    binary=build_dir/('renderer.exe' if os.name=='nt' else 'renderer')
    receipt=build_dir/'source.sha256';fingerprint=sha(source)
    if not binary.exists() or not receipt.exists() or receipt.read_text()!=fingerprint:
        compiler=os.environ.get('CXX') or shutil.which('g++') or shutil.which('clang++')
        if not compiler: raise SystemExit('Install a C++17 compiler (g++ or clang++).')
        subprocess.run([compiler,'-std=c++17','-O3','-pthread',str(source),'-o',str(binary)],check=True)
        receipt.write_text(fingerprint)
    return binary
def main():
    p=argparse.ArgumentParser(prog='vidsoft');sp=p.add_subparsers(dest='command',required=True)
    sp.add_parser('build');ip=sp.add_parser('inspect');ip.add_argument('scene')
    r=sp.add_parser('render');r.add_argument('scene');r.add_argument('--out',required=True);r.add_argument('--width',type=int,default=1280);r.add_argument('--height',type=int,default=720);r.add_argument('--spp',type=int,default=4);r.add_argument('--fps',type=float);r.add_argument('--start',type=int,default=0);r.add_argument('--count',type=int);r.add_argument('--step',type=int,default=1);r.add_argument('--mode',choices=['raw','dot','both'],default='both');r.add_argument('--pitch',type=int,default=5);r.add_argument('--mp4',action='store_true')
    a=p.parse_args()
    if a.command=='build':print(build());return
    path=Path(a.scene).resolve();cfg=json.loads(path.read_text(encoding='utf-8'))
    if a.command=='inspect':
        print(json.dumps({'name':cfg.get('name'),'objects':len(cfg['objects']),'object_types':sorted({o['type'] for o in cfg['objects']}),'camera_keys':len(cfg['camera']),'source_sha256':sha(path),'provider':'native-cpp'},indent=2));return
    fps=a.fps or cfg.get('fps',30);count=a.count if a.count is not None else math.ceil(cfg.get('duration',1)*fps)
    if min(a.width,a.height,a.spp,a.step,count)<1 or a.start<0 or not math.isfinite(fps) or fps<=0 or a.pitch<2:raise SystemExit('Invalid render specification')
    binary=build();out=Path(a.out).resolve();out.mkdir(parents=True,exist_ok=True);compiled=out/'scene.native';compile_receipt=out/'scene.compile.json'
    deps=[sha(path),sha(ROOT/'vidsoft'/'scene.py')]
    for obj in cfg['objects']:
        if obj['type']=='mesh':
            mesh=(path.parent/obj['path']).resolve()
            if not mesh.is_relative_to(path.parent):raise ValueError('mesh path outside scene directory')
            deps.append(sha(mesh))
    old=json.loads(compile_receipt.read_text()) if compile_receipt.exists() else {}
    if compiled.exists() and old.get('deps')==deps and old.get('sha')==sha(compiled):
        tri=old['triangles']
    else:
        tri=Scene(cfg).compile(compiled,path.parent)
        compile_receipt.write_text(json.dumps({'deps':deps,'sha':sha(compiled),'triangles':tri}))
    modes=['raw','dot'] if a.mode=='both' else [a.mode]
    frames=list(range(a.start,a.start+count*a.step,a.step));stats={};start=time.perf_counter()
    for mode in modes:
        # Dot path traces geometry directly at each logical emitter's sample coordinate.
        # It never renders or reads a full-sized smooth frame first.
        W,H=(a.width,a.height) if mode=='raw' else ((a.width+a.pitch-1)//a.pitch,(a.height+a.pitch-1)//a.pitch)
        settings={'scene':sha(compiled),'renderer':sha(binary),'width':W,'height':H,'fps':fps,'spp':a.spp}
        key=hashlib.sha256(json.dumps(settings,sort_keys=True).encode()).hexdigest()
        cache=out/'cache'/key;cache.mkdir(parents=True,exist_ok=True)
        receipt=cache/'receipts.json';records=json.loads(receipt.read_text()) if receipt.exists() else {};jobs=[]
        def name(f):return cache/f'{f:06d}.ppm'
        for f in frames:
            q=name(f)
            if not q.exists() or records.get(str(f))!=sha(q):jobs.append(f)
        job=out/f'jobs-{mode}.txt';job.write_text(''.join(f'{f} {json.dumps(str(name(f)),ensure_ascii=False)}\n' for f in jobs),encoding='utf-8')
        if jobs:subprocess.run([str(binary),str(compiled),str(W),str(H),str(a.spp),str(fps),str(job)],check=True)
        for f in jobs:
            with Image.open(name(f)) as im:
                im.load()
                if im.size!=(W,H):raise RuntimeError('Invalid frame dimensions')
            records[str(f)]=sha(name(f))
        tmp=receipt.with_suffix('.tmp');tmp.write_text(json.dumps(records,indent=2));tmp.replace(receipt)
        dest=out/mode;dest.mkdir(exist_ok=True)
        for i,f in enumerate(frames):
            with Image.open(name(f)) as im:
                result=im.copy() if mode=='raw' else luminous_cells(im,a.width,a.height,a.pitch)
                result.save(dest/f'{i:06d}.png')
        if a.mp4:
            if not shutil.which('ffmpeg'):raise SystemExit('FFmpeg required for MP4 export')
            subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-framerate',str(fps/a.step),'-i',str(dest/'%06d.png'),'-frames:v',str(count),'-c:v','libx264','-pix_fmt','yuv420p','-crf','18','-movflags','+faststart',str(out/f'{mode}.mp4')],check=True)
        stats[mode]={'native_sample_size':[W,H],'rendered_frames':len(jobs),'cache_hits':len(frames)-len(jobs),'spec':settings}
    report={'geometry_triangles':tri,'provider':'native-cpp','elapsed_seconds':round(time.perf_counter()-start,3),'output_size':[a.width,a.height],'frames':frames,'modes':stats,'pitch':a.pitch}
    (out/'render.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
if __name__=='__main__':main()
