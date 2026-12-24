from PIL import Image, ImageFilter, ImageOps
import numpy as np
import argparse

def linear(x): return np.where(x<=.04045,x/12.92,((x+.055)/1.055)**2.4)
def srgb(x): return np.where(x<=.0031308,12.92*x,1.055*np.maximum(x,0)**(1/2.4)-.055)
def render(img, cols=216, rows=228, pitch=6, gain=1.8, white=.12, halo=.12):
    img=ImageOps.fit(img.convert('RGB'), (cols*pitch,rows*pitch),method=Image.Resampling.LANCZOS)
    rgb=linear(np.asarray(img,dtype=np.float32)/255)
    s=np.stack([np.asarray(Image.fromarray(rgb[:,:,c]).resize((cols,rows),Image.Resampling.BOX)) for c in range(3)],-1)
    # Shoulder compression maintains hue for highlights rather than hard clipping each channel.
    peak=s.max(axis=-1,keepdims=True)
    s=s*gain/(1+(gain-1)*peak)
    u=(np.arange(pitch)+.5)/pitch-.5
    r=np.hypot(u[:,None],u[None,:]); mask=np.clip((.47-r)*pitch+.5,0,1)
    center=np.exp(-.5*(r/.16)**2)
    w=white*np.clip((peak-.45)/.55,0,1)
    a=s[:,None,:,None,:]*mask[None,:,None,:,None]
    a=a+(1-a)*w[:,None,:,None,:]*center[None,:,None,:,None]
    a=a.reshape(rows*pitch,cols*pitch,3)
    blur=np.asarray(Image.fromarray(np.uint8(np.clip(a,0,1)*255)).filter(ImageFilter.GaussianBlur(pitch*.28)),dtype=np.float32)/255
    return Image.fromarray(np.uint8(np.clip(srgb(np.clip(a+halo*blur,0,1)),0,1)*255+.5))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('input');p.add_argument('output');p.add_argument('--gain',type=float,default=1.8);p.add_argument('--white',type=float,default=.12);p.add_argument('--halo',type=float,default=.12);a=p.parse_args()
    if not (1<=a.gain<=4 and 0<=a.white<=1 and 0<=a.halo<=1): p.error('gain 1–4, white and halo 0–1')
    render(Image.open(a.input),gain=a.gain,white=a.white,halo=a.halo).save(a.output)
