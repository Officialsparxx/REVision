"""Floor select grip and sliding cover in the Park position.

A photographic surface study. The lever datum, tilt and gate outline belong
to the host console. The release socket, interlock and travel are unknown.
"""

import numpy as np

from .surfaces import Face, Surface, rounded, unit

# Estimated millimetres along the existing stem, half-width and half-depth.
# Only the exposed wrap is included. The return curves in to the release.
PROFILE=np.array([
    [52.65,7.21,7.21], [53.36,10.62,10.94], [55.55,12.55,12.83],
    [61.44,13.57,14.44], [80.11,14.97,16.73], [100.,19.42,21.48],
    [115.83,23.51,25.48], [124.87,23.92,25.76], [132.5,22.47,24.23],
    [136.54,19.97,21.88], [138.49,17.63,18.59], [139.11,16.46,17.04],
])


def radii(h):
    """Cubic segment interpolation with a tangent at each shoulder."""
    z=PROFILE[:,0]
    cp=PROFILE[:,1:]
    tangent=np.gradient(cp,z,axis=0)
    i=(np.searchsorted(z,h,side="right")-1).clip(0,len(z)-2)
    step=z[i+1]-z[i]
    t=((h-z[i])/step)[...,None]
    a=t*t*(3.-2.*t)
    return (1.-a)*cp[i]+a*cp[i+1]+step[...,None]*t*(1-t)*((1-t)*tangent[i]-t*tangent[i+1])


def drawstring(paths, radius, name, ink):
    """Small swept leather cords following the local run of the seam."""
    paths=np.array(paths)
    tangent=np.gradient(paths,axis=1)
    tangent/=np.linalg.norm(tangent,axis=2,keepdims=True)
    across=np.cross(tangent,[0.,1.,0.])
    across/=np.linalg.norm(across,axis=2,keepdims=True)
    normal=np.cross(across,tangent)
    angle=np.arange(7)[:,None]*2*np.pi/7
    points=paths[:,:,None]+radius*(np.cos(angle)*across[:,:,None]+np.sin(angle)*normal[:,:,None])
    a=np.arange(points.size//3).reshape(points.shape[:-1])[:,:-1]
    b=np.roll(a,-1,axis=-1)
    q=np.stack([a,b,b+7,a+7],axis=-1)
    return Surface(name,ink,points.reshape(-1,3),q.reshape(-1,4))


def grip(origin,axis):
    """Pair the surface depressions and thread ends using one stitch path."""
    shaft=unit(axis)
    left=unit(np.cross([0,1,0],shaft))
    p=Face(np.array(origin),left,np.cross(shaft,left),shaft)
    p.revolve("Selector stem","rimDark",0.,0.,[
        (-3.,5.61),(1.45,6.19),(37.,6.07),(50.18,6.21),(52.18,6.75),(55.37,7.46)
    ],72)
    p.revolve("Leather return","keyedge",0.,0.,[
        (51.61,6.11),(51.8,7.83),(52.7,9.72),(54.64,11.71)
    ],72)
    pitch=3.73
    first=57.16
    levels=np.arange(first,134.,pitch)

    def leather(x,y,z):
        # The two leather edges meet in a pressed valley. Fine lateral
        # puckering runs out towards the undisturbed outer face of the grip.
        scale=np.clip((z-53.)/4.,0.,1.)*np.clip((139.-z)/3.,0.,1.)
        s=np.abs(x)
        phase=2*np.pi*(z-first-1.28*np.minimum(s/4.12,1.))/pitch
        ripple=np.exp(-((s-3.)/3.38)**2)*(.32*np.cos(phase)+.12*np.cos(phase*2))
        groove=.97*np.exp(-(s/.51)**2)+.32*np.exp(-(s/1.11)**2)
        return y-np.where(y>0.,(ripple+groove)*scale,0.)

    # Concentrate the sample rows around the gather and the rolled shoulder.
    angles=np.r_[np.linspace(0.,1.03,25,endpoint=False),
        np.linspace(1.03,np.pi-1.03,67,endpoint=False),
        np.linspace(np.pi-1.03,2*np.pi,69,endpoint=False)]
    height=np.unique(np.r_[PROFILE[:,0],np.linspace(52.74,139.,213)])
    rings=[]
    for h,(w,d) in zip(height,radii(height),strict=True):
        x=w*np.cos(angles)
        y=leather(x,d*np.sin(angles),h)
        rings.append((h,np.column_stack([x,y])))
    p.loft("Leather selector wrap","shiftHide",rings)
    p.flat("Crown","shiftHide",rings[-1][1],139.11,[rounded(0.,0.,22.14,23.34,5.3)])
    p.key("Release opening","blackout",0.,0.,22.,23.21,5.24,134.41,138.66,.56)
    p.key("Release skirt","keyedge",0.,0.,20.64,21.92,4.32,137.99,149.63,1.78)
    p.key("Release button","pianoBlack",0.,0.,19.93,20.97,4.21,148.,152.41,1.74)
    yield from p.surfaces

    def stitch(x,z,lift):
        w,d=radii(z).T
        y=d*np.sqrt(1-(x/w)**2)
        return p.at(x,leather(x,y,z)+lift,z)

    lines=[]
    for side in [-1.,1.]:
        t=np.linspace(0.,1.,12)
        for h in levels:
            x=side*(4.46*t-.23)
            z=h+1.28*t-.39*np.sin(t*np.pi)
            rise=.18+.27*np.sin(np.pi*t)-.73*t**6+.54*np.exp(-(t/.25)**2)
            lines.append(stitch(x,z,rise))
    yield drawstring(lines,.315,"Grip lacing","shiftLace")
    z=np.linspace(first-2.,levels[-1]+1.4,174)
    yield drawstring([stitch(np.zeros_like(z),z,.35)],.39,"Grip seam","rimDark")


def gate(top):
    """The sliding strip sits above the return and follows the wood's crown."""
    p=Face(np.array([-14.,-350.,0.]),np.array([-1.,0.,0.]),np.array([0.,-1.,0.]),np.array([0.,0.,1.]))
    aperture=rounded(0.,65.35,15.21,21.62,7.49)
    p.key("Shifter sliding cover","graphite",0.,0.,17.28,161.4,8.45,-9.6,-5.31,.68,[aperture])
    p.loft("Lever opening","blackout",[(-5.31,aperture),(-8.93,rounded(0.,65.35,14.,20.81,6.98))])
    for t in p.surfaces:
        x,y,_=t.points.T
        t.points[:,2]+=top(y)-8.-2.55*(x/85.)**2
        yield t
