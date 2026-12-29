"""Generate two small, periodic material samples for the viewer and GLB.

The uncompressed channels go straight to Three.js, and the same pixel array
is PNG-encoded for a synchronous export. There are no linked image files.
"""

from base64 import b64encode
from binascii import crc32
from struct import pack
from zlib import compress

import numpy as np


def tile(rgb):
    """RGB, 8 bits per channel. Top row first in both representations."""
    n = len(rgb)
    assert rgb.dtype == np.uint8 and rgb.shape == (n,n,3)

    def chunk(tag, data):
        return pack(">I",len(data))+tag+data+pack(">I",crc32(tag+data))

    png=(b"\x89PNG\r\n\x1a\n"
         +chunk(b"IHDR",pack(">IIBBBBB",n,n,8,2,0,0,0))
         +chunk(b"IDAT",compress(b"".join(b"\0"+row.tobytes() for row in rgb),9))
         +chunk(b"IEND",b""))
    return {"size":n,"pixels":b64encode(rgb.tobytes()).decode(),"png":b64encode(png).decode()}


def noise(rng,n,x,y):
    """Seamless cubic interpolation on a periodic lattice."""
    lattice=rng.standard_normal((n,n))
    u,v=x*n,y*n
    i,j=np.floor(u).astype(int),np.floor(v).astype(int)
    f,g=u-i,v-j
    f*=f*(3-2*f)
    g*=g*(3-2*g)
    def line(k):
        return (1-f)*lattice[i%n,k%n]+f*lattice[(i+1)%n,k%n]
    return (1-g)*line(j)+g*line(j+1)


def wood(n=256):
    """Warped grain with figured knots and fine pores in the veneer."""
    rng=np.random.default_rng(1997)
    x,y=np.indices((n,n))/n
    a=noise(rng,4,x,y)
    b=noise(rng,6,x,y)
    u=x+.067*b+.021*noise(rng,17,x,y)
    v=y+.056*a+.014*noise(rng,23,x,y)
    low=noise(rng,10,u,v)
    detail=noise(rng,22,u,v)
    ripple=noise(rng,67,u,v)
    growth=np.sin((low+.24*detail)*6.82+.31*ripple)
    high=4.1*rng.standard_normal((n,n))
    tone=224+5.1*low+6.7*detail+6.4*growth+high+3.43*ripple-13*(growth>.81)
    color=tone[...,None]+np.stack([2.6*b,3.2*a,4.9*detail],axis=2)
    return tile(np.rint(color).clip(115,255).astype('u1'))


def leather(n=128):
    """Fine, irregular leather creases. This is a visual grain, not a scan."""
    rng=np.random.default_rng(1995)
    x,y=np.indices((n,n))/n
    cells=27
    u=(x+.0045*noise(rng,38,x,y))*cells
    v=(y+.0035*noise(rng,34,x,y))*cells
    i,j=np.floor(u).astype(int),np.floor(v).astype(int)
    points=rng.uniform(.08,.92,(cells,cells,2))
    distances=[]
    for a in range(-1,2):
        for b in range(-1,2):
            px,py=np.moveaxis(points[(i+a)%cells,(j+b)%cells],2,0)
            distances.append(np.hypot(px+i+a-u,py+j+b-v))
    left,right=np.partition(distances,1,axis=0)[:2]
    height=.14*np.tanh(3.8*(right-left))+.038*noise(rng,45,x,y)+.018*rng.standard_normal((n,n))
    slopes=[np.roll(height,-1,axis=k)-np.roll(height,1,axis=k) for k in range(2)]
    normal=np.stack([-slopes[1],slopes[0],np.ones((n,n))],axis=-1)
    normal/=np.linalg.norm(normal,axis=-1,keepdims=True)
    return tile(np.rint(127.5*(normal+1)).clip(0,255).astype('u1'))
