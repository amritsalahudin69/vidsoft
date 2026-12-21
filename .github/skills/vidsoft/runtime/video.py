"""Dimension-preserving optical adapter and continuous video encoder."""
import argparse, json, subprocess, tempfile, shutil
from fractions import Fraction
from pathlib import Path
import numpy as np
from PIL import Image
from .optics_reference import render

def optical_frame(image, pitch=6, mode='trademark'):
    if not isinstance(pitch,int) or not 2 <= pitch <= 64: raise ValueError('pitch must be 2..64')
    if image.mode != 'RGB': raise ValueError('source must be RGB; composite alpha upstream')
    if mode == 'smooth': return image.copy()
    if mode != 'trademark': raise ValueError('unsupported mode')
    w,h=image.size
    pw,ph=(-w)%pitch,(-h)%pitch
    padded=Image.fromarray(np.pad(np.asarray(image),((0,ph),(0,pw),(0,0)),mode='edge')) if pw or ph else image
    return render(padded,cols=(w+pw)//pitch,rows=(h+ph)//pitch,pitch=pitch).crop((0,0,w,h))

def frame_paths(folder):
    paths=sorted(Path(folder).glob('*.png'))
    if not paths or any(p.name != f'{i:06d}.png' for i,p in enumerate(paths)):
        raise ValueError('expected contiguous PNG sequence starting 000000.png')
    return paths

def encode(folder, out, fps, pitch=6, mode='trademark'):
    fps=Fraction(fps)
    if fps<=0: raise ValueError('FPS must be positive')
    for exe in ('ffmpeg','ffprobe'):
        if not shutil.which(exe): raise RuntimeError(f'missing {exe}')
    paths=frame_paths(folder); out=Path(out).resolve()
    if out.suffix.lower()!='.mp4': raise ValueError('output must be .mp4')
    if out.exists(): raise FileExistsError(out)
    out.parent.mkdir(parents=True,exist_ok=True)
    with Image.open(paths[0]) as im: w,h=im.size
    pix='yuv420p' if w%2==h%2==0 else 'yuv444p'
    rate=f'{fps.numerator}/{fps.denominator}'
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        target=Path(tmp)/'video.mp4'
        cmd=['ffmpeg','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{w}x{h}','-r',rate,'-i','-','-an','-c:v','libx264','-preset','medium','-crf','17','-pix_fmt',pix,'-movflags','+faststart',str(target)]
        with subprocess.Popen(cmd,stdin=subprocess.PIPE) as p:
            try:
                for path in paths:
                    with Image.open(path) as im:
                        if im.size!=(w,h): raise ValueError(f'dimension mismatch: {path}')
                        p.stdin.write(optical_frame(im,pitch,mode).tobytes())
            finally: p.stdin.close()
            if p.wait()!=0: raise RuntimeError('encoding failed')
        s=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-select_streams','v:0','-show_streams','-of','json',str(target)]))['streams'][0]
        if (s['width'],s['height'],int(s['nb_read_frames']),Fraction(s['avg_frame_rate']))!=(w,h,len(paths),fps): raise RuntimeError('metadata mismatch')
        subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(target),'-f','null','-'],check=True)
        # Exclusive destination creation; no silent overwrite even if another writer raced.
        with out.open('xb') as dest, target.open('rb') as src: shutil.copyfileobj(src,dest)
    return {'output':str(out),'width':w,'height':h,'fps':rate,'frames':len(paths),'duration_seconds':float(len(paths)/fps),'pixel_format':pix,'encoder_processes':1,'decoded':True,'mode':mode,'pitch':pitch,'visual_acceptance':'NOT_TESTED','integrated_production':'NOT_TESTED'}

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--frames',required=True);p.add_argument('--out',required=True);p.add_argument('--fps',required=True);p.add_argument('--pitch',type=int,default=6);p.add_argument('--mode',choices=['trademark','smooth'],default='trademark');a=p.parse_args(); print(json.dumps(encode(a.frames,a.out,a.fps,a.pitch,a.mode),indent=2))
if __name__=='__main__': main()
