import numpy as np
from PIL import Image
def edge_preserving_rgb(im):
    if im.mode!="RGB":raise ValueError("RGB input required")
    a=np.asarray(im,dtype=np.float32);h,w,_=a.shape
    p=np.pad(a,((2,2),(2,2),(0,0)),mode="edge")
    total=np.zeros_like(a);weights=np.zeros((h,w,1),dtype=np.float32)
    for dy in range(-2,3):
        for dx in range(-2,3):
            q=p[2+dy:2+dy+h,2+dx:2+dx+w]
            d=np.mean((q-a)**2,axis=2,keepdims=True)
            k=np.exp(-((dx*dx+dy*dy)/2.4+d/(2*22**2)))
            total+=q*k;weights+=k
    return Image.fromarray(np.uint8(np.clip(.15*a+.85*total/weights,0,255)+.5))
def filter_sequence(paths,destination):
    destination.mkdir(exist_ok=False)
    for p in paths:
        with Image.open(p) as im:edge_preserving_rgb(im).save(destination/p.name)
    return destination
