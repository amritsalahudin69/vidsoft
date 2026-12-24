"""Native-sampled light-cell emission. No photograph or full-resolution image required."""
import numpy as np
from PIL import Image,ImageFilter
def luminous_cells(cells_image,width,height,pitch=5):
    if pitch<2:raise ValueError('pitch must be >=2')
    nx=(width+pitch-1)//pitch;ny=(height+pitch-1)//pitch
    if cells_image.size!=(nx,ny):raise ValueError('native cell sample grid does not match output')
    cells=np.asarray(cells_image.convert('RGB'),dtype=np.float32)/255
    yy,xx=np.mgrid[:height,:width];ix=np.minimum(xx//pitch,nx-1);iy=np.minimum(yy//pitch,ny-1);src=cells[iy,ix]
    lum=src@np.array([.2126,.7152,.0722],dtype=np.float32)
    dx=(xx%pitch+.5)/pitch-.5;dy=(yy%pitch+.5)/pitch-.5
    r=np.sqrt(dx*dx+dy*dy);radius=.29+.19*np.sqrt(lum)
    core=np.clip((radius-r)*pitch+0.5,0,1)
    halo=np.exp(-r*r/(.24+.07*lum)**2)*(.10+.19*lum)
    # white luminous core for genuinely bright radiance samples, colored edges
    white=np.clip((lum-.72)*2.1,0,.65)*np.exp(-r*r/.047)
    bright=np.clip(src*1.16+white[...,None],0,1)
    out=src*.065+bright*(core[...,None]*.88+halo[...,None])
    # soft optical diffusion from bright cells, not an external image filter
    signal=np.clip((lum-.68)*2.5,0,1)[...,None]*src
    glow=np.asarray(Image.fromarray(np.uint8(signal*255)).filter(ImageFilter.GaussianBlur(pitch*.65)),dtype=np.float32)/255
    return Image.fromarray(np.uint8(np.clip(out+glow*.17,0,1)*255))
