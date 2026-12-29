"""Floor-console outlet and wraparound shroud, visual study.

The registration for the upper face is the front edge of the rear shroud.
Distances run aft along the crown and down toward the carpet. Photographed
features, sweep and clocking are unmeasured. No internal duct is inferred.
"""

import numpy as np

from .details import panel_grid
from .surfaces import Face, Surface, rounded

REGISTER_CENTRE = 95.25
SIDE = 83.25


def rear_vent():
    """Divided outlet above the rear footwell, owner's book p. 3-6.

    Flat pattern in (vehicle X, arc length, normal offset) coordinates.
    The photographed registers flank a central wheel. Both banks and all
    eight reveals are real openings in the face rather than painted stripes.
    """
    p=Face(np.zeros(3),*np.eye(3))
    center=REGISTER_CENTRE
    face=rounded(0.,center,111.5,61.37,8.65,13)
    shoulder=rounded(0.,center,113.84,63.26,9.35,13)
    edge=rounded(0.,center,116.43,65.34,10.51,13)
    p.loft("Rear register reveal","welt",[(1.35,edge),(-.18,shoulder)])
    p.loft("Rear register bevel","leather",[(-.18,shoulder),(1.93,rounded(0.,center,113.35,62.91,9.,13)),(2.49,face)])
    cuts=[]
    for side in (-1.,1.):
        x=side*28.24
        for row in range(4):
            d=center+(row-1.5)*11.7
            mouth=rounded(x,d,44.58,8.75,3.22,8)
            cuts.append(mouth)
            throat=rounded(x,d,43.34,7.62,2.91,8)
            p.loft("Register radius","insert",[(2.49,mouth),(2.07,rounded(x,d,43.69,8.05,3.06,8)),(1.42,throat)])
            p.loft("Register recess","welt",[(1.42,throat),(-1.45,rounded(x,d,43.3,7.54,2.86,8)),
                (-4.18,rounded(x,d,42.62,7.48,2.72,8))])
            for pos in (-12.,0.,12.):
                p.key("Directional vane","graphite",x+pos,d,1.94,8.57,.45,-7.95,-1.35,.53)
            if row==2:
                u=x-side*4.43
                p.key("Vane tab","leather",u,d,15.16,6.34,2.96,-4.,4.69,.99)
                for i in np.linspace(-5.69,5.69,13):
                    p.key("Tab ribs","hide",u+i,d,.47,3.76,.21,4.31,4.99,.14)
    opening=rounded(0.,center,6.76,45.23,3.03,12)
    cuts.append(opening)
    p.loft("Rear wheel well","keyedge",[(2.49,opening),(1.47,rounded(0.,center,6.2,44.86,2.79,12)),
        (-3.8,rounded(0.,center,6.01,44.31,2.6,12))])
    p.flat("Rear outlet face","leather",face,2.49,cuts)
    p.flat("Air distributor shadow","blackout",shoulder,-8.8)
    # Thumbwheel. The ridge tips follow the exposed arc of the tread.
    for i in range(-18,19):
        offset=i*.794
        height=4.43-.0196*offset**2
        p.key("Air valve knurl","hide",0.,center+offset,5.03,.68,.29,-3.27,height,.27)
    p.key("Air valve drum","leather",0.,center,4.75,29.17,1.9,-4.17,-.42,.65)
    return edge,p.surfaces


def _follow_roll(item,y,z,arc):
    points,faces=item.points,item.faces
    if faces.shape[1]==4:
        faces=faces[:,[0,1,2,0,2,3]].reshape(-1,3)
    # Split long edges where the normal changes rapidly, sharing midpoint
    # indices between adjacent triangles.
    for _ in range(6):
        edges=np.stack([faces,np.roll(faces,-1,axis=1)],axis=-1)
        split=np.abs(np.diff(points[edges,1],axis=2))[:,:,0]>3.28
        if not split.any():break
        pairs,mapping=np.unique(np.sort(edges[split],axis=1),axis=0,return_inverse=True)
        ids=np.full(faces.shape,-1)
        ids[split]=len(points)+mapping.ravel()
        points=np.concatenate([points,points[pairs].mean(axis=1)])
        rows=[]
        for f,mid in zip(faces,ids):
            n=np.count_nonzero(mid>=0)
            if not n:
                rows.append(f)
                continue
            index=np.argmax(mid>=0) if n==1 else (np.argmin(mid)+1)%3
            a,b,c=np.roll(f,-index)
            u,v,w=np.roll(mid,-index)
            if n==1:rows.extend([(a,u,c),(u,b,c)])
            elif n==2:rows.extend([(a,u,c),(u,b,v),(u,v,c)])
            else:rows.extend([(a,u,w),(u,b,v),(w,v,c),(u,v,w)])
        faces=np.array(rows)
    x,d,h=points.T
    u=np.interp(d,arc,y)
    v=np.interp(d,arc,z)
    a=np.arctan2(np.interp(d,arc,np.gradient(z)),np.interp(d,arc,np.gradient(y)))
    return Surface(item.name,item.finish,np.column_stack([x,u-h*np.sin(a),v+h*np.cos(a)]),faces)




def _blend(t):
    t=np.clip(t,0.,1.)
    return t*t*(3.-2.*t)


def _cubic(control, count):
    t=np.linspace(0.,1.,count)[:,None]
    a,b,c,d=np.asarray(control)
    return (1-t)**3*a+3*(1-t)**2*t*b+3*(1-t)*t**2*c+t**3*d


def profile(start):
    """A tangent-continuous section from the last side welt to the tunnel."""
    _,u,v=start
    first=_cubic([(u,v+8.),(u+37.,v+6.4),(196.,542.2),(220.,520.)],182)
    last=_cubic([(220.,520.),(260.,483.),(258.,442.),(251.,352.)],372)
    y,z=np.vstack([first,last[1:]]).T
    d=np.r_[0.,np.cumsum(np.hypot(np.diff(y),np.diff(z)))]
    return y,z,d


def _wrap(start,curve,d):
    """Blend the rolled rails into an elliptical corner with a vertical skirt."""
    y,z,arc=curve
    u=np.interp(d,arc,y)
    v=np.interp(d,arc,z)
    angle=np.interp(d,arc,np.arctan2(np.gradient(z),np.gradient(y)))
    a=angle*_blend(d/13.)
    w=start[0]+(SIDE-start[0])*_blend(d/21.)
    rx=8.7+12.38*_blend(d/68.)+2.01*_blend((d-140.)/63.)
    rz=rx-.7*(1.-_blend(d/24.))
    return w,rx,rz,u,v,a


def shroud(front):
    """Use a cross section of the host sidewall to keep the seam fixed."""
    start=front[-1]
    curve=profile(start)
    y,z,arc=curve
    cut,register=rear_vent()

    # Align the quadrilateral strips with the corners of the cutout. The
    # rolled surround keeps its tangent even where the aperture gets narrow.
    quarter=len(cut)//4
    near,far=cut[-quarter:],cut[:quarter]
    shoulder=near[0,0]
    spans=np.linspace(0.,1.,13)[:,None]
    middle=np.linspace(near[-1,1],far[0,1],46)[1:-1]
    side_d=np.r_[near[:,1],middle,far[:,1]]
    inner=np.r_[near[:,0],np.full_like(middle,far[0,0]),far[:,0]]

    def patch(d,side=0):
        w,rx,_,u,v,a=_wrap(start,curve,d)
        edge=inner if side else shoulder
        strip=edge+(w-rx-edge)*spans
        if side:
            x=strip if side>0 else -strip[::-1]
        else:
            centre=np.linspace(-edge,edge,35)[1:-1,None]+np.zeros_like(d)
            x=np.vstack([-strip[::-1],centre,strip])
        h=1.35*_blend((w-rx-np.abs(x))/3.46)*_blend(d/28.)
        grid=np.stack([x,u-h*np.sin(a),v+h*np.cos(a)],axis=-1)
        return panel_grid("Console rear roll","leather",grid)

    leading=np.linspace(0.,side_d[0],80)
    trailing=np.linspace(side_d[-1],arc[-1],94)
    yield patch(leading)
    # The visible hinge sits in black trim above the back edge of the bin.
    mount=Face(np.zeros(3),*np.eye(3))
    trim=rounded(0.,22.22,85.73,44.39,4.3)
    mount.loft("Hinge trim","keyedge",[(.64,trim),(1.76,trim)])
    mount.flat("Hinge trim","keyedge",trim,1.76)
    for part in mount.surfaces:
        yield _follow_roll(part,*curve)
    yield patch(side_d,-1)
    yield patch(side_d,1)
    yield patch(trailing)
    for part in register:
        yield _follow_roll(part,*curve)

    distances=np.r_[leading[:-1],side_d[:-1],trailing]
    w,rx,rz,u,v,a=_wrap(start,curve,distances)
    theta=np.r_[0.,np.pi/2-np.arange(10,-1,-1)*np.pi/21.][:,None]
    x=w-rx+rx*np.sin(theta)
    y=u+rz*(1.-np.cos(theta))*np.sin(a)
    z=v-rz*(1.-np.cos(theta))*np.cos(a)
    elbow=np.stack([x,y,z],axis=-1)
    # Match the section supplied by the host through the short transition.
    k=np.searchsorted(distances,23.)
    levels=np.linspace(0.,1.,len(front))
    t=_blend(distances[:k+1]/distances[k])[:,None]
    q=elbow[-1,:k+1]
    lo=front[0,2]+(352.-front[0,2])*t
    blend=np.stack([q[:,0,None]+(1.-t)*(front[:,0]-start[0]),
                    q[:,1,None]+np.zeros_like(levels),
                    lo+(q[:,2,None]-lo)*levels],axis=-1)
    for side in (-1.,1.):
        signs=np.array([side,1.,1.])
        yield panel_grid("Console shoulder","leather",signs*(elbow if side>0 else elbow[::-1]))
        yield panel_grid("Console side blend","leather",signs*(blend if side>0 else blend[::-1]))
        yield from lower_outlet(side,elbow[-1,k:,1:])


def lower_outlet(side,edge):
    """Small louvred relief by the tunnel. The far side is inferred by symmetry."""
    p=Face(np.array([side*SIDE,0.,0.]),np.array([0.,side,0.]),np.array([0.,0.,1.]),np.array([side,0.,0.]))
    plate=np.vstack([edge,[edge[0,0],edge[-1,1]]])*[side,1.]
    u=side*201.7
    z=380.32
    cut=rounded(u,z,49.4,26.03,4.64)
    opening=rounded(u,z,46.25,22.85,3.18)
    p.flat("Lower rear housing","leather",plate,0.,[cut])
    p.loft("Lower air return","insert",[(0.,cut),(-.58,rounded(u,z,47.02,23.97,3.9)),(-1.56,opening)])
    p.loft("Louvre recess","welt",[(-1.56,opening),(-5.12,opening)])
    p.flat("Footwell outlet backing","keyedge",opening,-5.12)
    for y in [z-5.55,z+.19,z+5.93]:
        p.key("Lower louvre","leather",u,y,46.78,3.61,1.15,-4.87,-.83,.99)
    yield from p.surfaces
