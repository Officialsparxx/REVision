"""Upholstery and side controls for the photographed front buckets and rear bench.

The datum for each switch cluster is the outboard face of the existing seat
control housing. Soft-part geometry is pictorial. No track interface is defined.
"""

import numpy as np

from .details import embroidered, panel_grid, strip_line
from .surfaces import Face, rounded


def switches(centre,side):
    """Mirror the two-axis selector. The separate lumbar toggle is on the left."""
    p=Face(centre,np.array([0.,side,0.]),np.array([0.,0.,1.]),np.array([side,0.,0.]))
    x=-14.*side if side==1 else 0.
    p.key("Seat switch recess","welt",x,-5.,99.4,62.,14.,-7.,1.14,1.44)
    p.key("Seat moulding","leather",x,-5.,96.2,59.8,13.2,.3,1.91,.62)
    # Low, common dark return beneath the two scoop switches.
    p.key("Seat adjuster bezel","keyedge",x-6.*side,-22.,74.,21.,10.3,-1.,4.16,1.65)
    p.key("Lift channel","blackout",x-6.*side,-22.,70.6,17.,8.,3.87,4.97,.43)
    tilt=p.offset(x+28.1*side,-4.1,0,-side*20.5)
    tilt.key("Recliner bezel","rimDark",0.,0.,23.,54.,10.,-1.,4.72,1.51)
    tilt.key("Recliner switch","keyedge",0.,2.,18.,37.,5.7,3.86,13.97,2.06)
    tilt.key("Recline lip","satinEdge",0.,12.9,15.,1.67,.76,13.75,14.75,.31)
    for u in np.linspace(-6.41,6.41,11):
        tilt.key("Recline knurl","graphite",u,15.77,.61,3.5,.29,13.7,14.46,.23)
    slider=p.offset(x-9.1*side,-22.)
    slider.key("Cushion switch","keyedge",0,0,41.8,16.8,4.92,4.16,14.47,2.25)
    slider.key("Cushion switch lip","satinEdge",0,5.3,36.,1.69,.79,14.,15.11,.38)
    for u in np.linspace(-17.34,17.34,26):
        slider.key("Cushion switch knurl","graphite",u,4.18,.68,1.67,.31,14.21,14.94,.26)
    for s in [-1,1]:
        for a in [-1,1]:
            arrow=np.array([[-1.24,.77],[1.24,.77],[0.,3.86]])*[1,s]
            slider.flat("Height","ivory",arrow+[a*9.54,-1.69],14.68)
        arrow=np.array([[1.,-1.22],[1.,1.22],[4.73,0.]])*[s,1.]
        tilt.flat("Tilt","ivory",arrow+[0.,.12],14.22)
        slider.flat("Slide","ivory",arrow+[s*12.15,-1.69],14.68)
    if side==1:
        p.key("Lumbar surround","welt",61.,12.43,22.76,24.12,2.8,-7.,.48,.72)
        p.key("Lumbar socket","blackout",61.,12.43,20.13,21.,2.,-3.,1.,.5)
        p.cap("Lumbar base","rimDark",61.,12.43,6.32,.64,3.79,.76,32)
        p.key("Lumbar toggle","keyedge",61.,11.21,7.66,12.38,3.75,2.89,13.97,1.48)
        p.cap("Lumbar detent","graphite",61.,12.61,3.,13.61,14.53,.27,26)
    return p.surfaces


def piping(name, path, radius=1.15, up=(0,0,1)):
    """Follow the sampled cut line, including the trim's existing corner relief."""
    tangent=np.roll(path,-1,axis=0)-np.roll(path,1,axis=0)
    tangent/=np.linalg.norm(tangent,axis=1,keepdims=True)
    u=np.cross(tangent,up)
    u/=np.linalg.norm(u,axis=1,keepdims=True)
    v=np.cross(u,tangent)
    angles=np.linspace(0,2*np.pi,9)[None,:,None]
    strip=path[:,None]+radius*(np.cos(angles)*u[:,None]+np.sin(angles)*v[:,None])
    return panel_grid(name,"welt",strip,True)


def rear_armrest(vertices):
    """Base the joint on the actual deformed armrest and shoulder radius."""
    grid=vertices.reshape(32,15,3)
    line=grid[:,7]*.64+grid[:,6]*.36
    yield piping("Armrest edge",line,1.36)
    outward=line-line.mean(0)
    outward[:,2]=0.
    for side in [grid[:,7:],grid[:,6::-1]]:
        yield strip_line(np.concatenate([line[:,None],side],axis=1),3.76,outward,
                         "Armrest top stitch",True,4.45,.82)
    # Top-to-side break along the two flanks, turning down at the leading end.
    path=grid[:,10]
    yield piping("Armrest lid seam",path,.81)
    yield strip_line(grid[:,10:,:],3.15,[0,0,1],"Armrest lid stitch",True,4.68,.8)


def hems(vertices):
    """Fold back the otherwise exposed paper-thin side cut on the seat shell."""
    grid=vertices.reshape(58,36,3)
    # The trim enters the leather roll on three sides, away from the map pocket.
    path=np.concatenate([grid[0,:-1],grid[:-1,-1],grid[-1,::-1]])
    d=np.linspace(0.,1.,13)[None,:,None]
    side=path[:,0]-grid[:,:,0].mean()
    sweep=np.column_stack([side/170.*-6.,np.full(len(side),-56.),np.full(len(side),-1.28)])
    strip=path[:,None]+sweep[:,None]*d**1.45
    strip[:,:,0]+=np.sign(side)[:,None]*np.sin(np.pi*d[:,:,0])**.73*5.4
    yield panel_grid("Back panel return","leather",strip)
    yield embroidered(path,[0,1,0],inset=1.24,pitch=4.3,diameter=.87,name="Seat back edge")


def center_belt():
    """Visible slack of the center lap belt resting below the lowered armrest."""
    # The buckle is deliberately independent of the outboard shoulder belts.
    # Only the photographed visible part of the webbing is represented.
    t=np.linspace(0.,1.,68)
    # Spans the front of the lowered armrest just above the middle cushion.
    x=-110.+220.*t+4.87*np.sin(3.1*np.pi*t)
    y=805.-189.*np.sin(t*np.pi)**.61+3.52*np.sin(t*np.pi*4.77)
    z=477.-11.85*np.sin(t*np.pi)**1.3+4.9*np.sin(t*9.2+1.6)
    path=np.column_stack([x,y,z])
    tangent=np.gradient(path,axis=0)
    tangent/=np.linalg.norm(tangent,axis=1,keepdims=True)
    across=np.cross([0.,0.,1.],tangent)
    across/=np.linalg.norm(across,axis=1,keepdims=True)
    up=np.cross(tangent,across)
    turn=np.radians(39.+33.*np.cos(t*2*np.pi)+8.1*np.sin(t*5.2*np.pi))
    u=across*np.cos(turn[:,None])+up*np.sin(turn[:,None])
    v=np.cross(tangent,u)
    c=rounded(0.,0.,45.,2.1,1.,4)
    grid=path[None]+u[None]*c[:,0,None,None]+v[None]*c[:,1,None,None]
    yield panel_grid("Rear center lap belt","belt",grid,True)
    for side in [-1,1]:
        edge=path+u*20.75*side+v*1.16
        yield embroidered(edge,v,pitch=3.35,diameter=.65,name="Lap belt edge")
    normal=np.array([.19,-.64,.77])
    normal/=np.linalg.norm(normal)
    right=np.cross([0.,1.,0.],normal)
    right/=np.linalg.norm(right)
    p=Face(np.array([-77.,651.,490.]),right,np.cross(normal,right),normal)
    p=p.offset(0,0,0,31.)
    p.key("Center buckle","leather",0.,0.,55.,64.,7.,-18.,8.,4.75)
    p.key("Buckle throat","seam",0.,-14.,46.,28.,6.7,5.,9.21,1.82)
    p.key("Center belt release","red",0.,-14.,40.,22.,5.78,8.71,12.87,1.49)
    yield from p.surfaces


def cushion_shell(name,points,faces):
    """Resample the elliptical seat seam by distance before gathering the hide.

    The original angular spacing leaves only a handful of vertices across
    the nose of the cushion. Use an identical parameter on either side of
    the joint. Leave both cut lines and the track-side edge in their frames.
    """
    skirt="apron" in name
    back="Rear" in name
    grid=points.reshape(144,18 if skirt else 34,3).astype(float)
    rim=grid[:,0]
    span=np.linalg.norm(np.roll(rim,-1,axis=0)-rim,axis=1)
    counts=np.maximum(np.ceil(span/4.07).astype(int),1)
    # Always retain every original ring station, including its mirror datum.
    start=np.repeat(np.arange(len(span)),counts)
    end=(start+1)%len(span)
    u=np.concatenate([np.arange(n)/n for n in counts])[:,None,None]
    lengths=(span+np.roll(span,1))[:,None,None]
    tangent=(np.roll(grid,-1,axis=0)-np.roll(grid,1,axis=0))/np.maximum(lengths,.001)
    step=span[start,None,None]
    linear=(1.-u)*grid[start]+u*grid[end]
    smooth=((1.+2.*u)*(1.-u)**2*grid[start]+(3.-2.*u)*u**2*grid[end]
            +step*u*(1.-u)*((1.-u)*tangent[start]-u*tangent[end]))
    t=np.linspace(0.,1.,grid.shape[1])[None,:]
    weight=np.clip((1.-t)*5.,0.,1.)
    p=linear+(smooth-linear)*weight[:,:,None]
    rim=p[:,0]
    arc=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(rim,axis=0),axis=1))][:,None]
    length=arc[-1,0]+np.linalg.norm(rim[-1]-rim[0])
    a=2.*np.pi*arc/length
    q=np.cumsum(np.linalg.norm(np.diff(p,axis=1),axis=-1),axis=1)
    distance=np.column_stack((np.zeros(len(q)),q))
    # The folds fall off within the first few centimetres of the seam.
    # Vary their direction, depth and spacing on the two seats and across
    # each panel, letting a few shorter grooves branch from a longer one.
    side=np.sign(np.mean(rim[:,0]))
    seed=(1.38 if back else .41)+.29*side
    phase=a+.012*np.sin(11.*a+seed)+.026*np.sin(5.*a+2.56*seed)
    phase=phase+distance*(.0005*np.sin(9.*a)+.00044*np.cos(5.*a+seed))*(-1. if skirt else 1.)
    r=74.*phase+seed+.52*np.sin(31.*a+seed)
    small=117.*phase+1.95*np.sin(9.*a)+1.4*seed
    folds=.82*np.cos(r)+.53*np.cos(small)+.31*np.sin(151.*phase+seed)
    folds-=2.01*np.exp(-((np.sin(.5*r)/.38)**2))
    folds-=.86*np.exp(-((np.sin(.5*small)/.26)**2))
    bunch=(.71+.17*np.cos(5.*a+seed)+.21*np.sin(13.*a-seed))
    fade=(1.-np.exp(-distance/6.3))*np.exp(-distance/(28.7 if skirt else 46.7))
    fade*=np.clip((1.-t)*8.,0.,1.)
    height=(.81 if skirt else 1.04)*folds*bunch*fade
    radial=rim-rim.mean(0)
    radial[:,2]=0.
    radial/=np.linalg.norm(radial,axis=1,keepdims=True)
    if skirt:
        # Compress the skirt gently below the roll and allow a small relaxed
        # pull across the flat side above the outer adjuster housing.
        top=6.86*np.sin(np.pi*t)**.8-1.82*np.sin(3.*np.pi*t)
        low=-5.17*np.sin(np.pi*t)**.82*np.exp(-((t-.69)/.155)**2)
        pull=2.33*np.sin(11.3*t+2.6*a+seed)*np.sin(np.pi*t)
        height+=top+low+pull
        p+=radial[:,None]*height[:,:,None]
    else:
        p[:,:,2]+=height
        p+=radial[:,None]*((2.68+1.8*np.sin(4*a))*np.sin(np.pi*t)**.87)[:,:,None]
    q=panel_grid(name,"hide",p,True).faces
    if faces[0,0]==1:q=q[:,::-1]
    return p.reshape(-1,3),q
