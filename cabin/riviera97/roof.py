"""Overhead light, remote compartment and side trim for the solid-roof car."""

import numpy as np
import shapely as sh

from .details import panel_grid
from .surfaces import Face, rounded, unit


def console(top):
    p=Face(np.zeros(3),*np.eye(3))
    p.key("Remote compartment seam","seam",0,42.,151.,88.,18.93,77.,83.1,1.35)
    p.key("Remote cover","pillar",0,41.6,148.71,85.92,18.,81.76,86.1,1.92)
    p.key("Latch recess","welt",0,83.,12.5,6.,2.,82.7,86.37,.5)
    p.key("Finger catch","leather",0,80.,10.5,5.74,2.,86.21,89.6,.77)
    p.key("Transmitter surround","seam",0,39.,53.,24.,10.3,85.8,87.35,.53)
    for sign in [1,-1]:
        q=p.offset(0,39.,0,90*(1-sign))
        outline=np.vstack([rounded(12.9,0,25.,21.52,[10.1,.86,.86,10.1],13)])
        # U-shaped shoulders which flank the central pushbutton.
        cheek=sh.Polygon(outline).difference(sh.Polygon(rounded(0,0,28.2,10.8,3.6,10)))
        trace=np.array(sh.orient_polygons(cheek).exterior.coords[:-1])
        q.loft("Transmitter outer key","insert",[(87.16,trace),(89.75,trace),(90.8,trace*.98)])
        q.flat("Transmitter outer key","leather",trace*.98,90.8)
        p.key("Lamp switch reveal","seam",57.*sign,-11.75,35.2,14.67,7.31,77.,83.,.47)
        p.key("Lamp rocker","leather",57.*sign,-11.75,33.8,13.1,6.5,82.3,84.91,.71)
    p.key("Transmitter centre button","insert",0,39.,26.,9.7,3.46,87.2,91.,1.03)
    p.cap("Remote indicator","chrome",-31.,56.,2.38,85.83,87.2,.46,24)
    p.cap("Remote jewel","honey",-31.,56.,1.43,86.9,87.41,.18,24)
    p.key("Light socket","welt",0,-48.,151.,54.2,14.,74.,82.4,.55)
    p.key("Light backing","alloy",0,-48.,147.,51.,11.7,81.9,83.6,.61)
    p.loft("Map lens","prism",[(82.84,rounded(0,-48.,149.,53.2,13.)),
        (86.28,rounded(0,-48.,148.,52.3,13.)),(88.9,rounded(0,-48.,144.,48.8,12.)),
        (89.78,rounded(0,-48.,139.,46.,11.3)),(90.28,rounded(0,-48.,130.,43.,10.)),
        (90.33,rounded(0,-48.,94.,39.1,9.)),(90.35,rounded(0,-48.,30.,20.,5.)),
        (90.41,rounded(0,-48.,.12,.09,.04))])
    # The reference has one continuous patterned lens over the two lamps.
    for k in [-1,1]:
        for t in np.arange(-74,75,2.43):
            v=np.linspace(-20.,20.,29)
            u=t+.57*k*v
            mask=np.hypot(np.maximum(abs(u)-54,0.),np.maximum(abs(v)-9.,0.))<12.
            if mask.sum()<2:continue
            centre=np.stack([u[mask],v[mask]-48.,np.full(mask.sum(),90.45)],axis=-1)
            groove=centre[:,None,:]+np.array([[-.19,0,-.23],[0,0,.11],[.19,0,-.23]])
            p.surfaces.append(panel_grid("Lens prisms","cutglass",groove))
    for surface in p.surfaces:
        u,v,d=surface.points.T
        surface.points=top(-u,v-271.,-d)
    return p.surfaces


def side_trim(side):
    """Roof assists and garment hooks, routed at the inside face of the rail."""
    p=Face(np.zeros(3),*np.eye(3))
    u=np.array([0.,-side,0.])
    n=unit([-side*.57,0.,-.822])
    top=np.cross(n,u)
    origin=np.array([side*536.,116.,1291.])
    # Curved grip centred between compliant trim caps.
    q=Face(origin,u,top,n,p.surfaces)
    for s in [-1,1]:
        q.key("Assist escutcheon","pillar",s*98.,0,48.,34.,8.9,-11.,10.4,3.11)
        q.key("Assist cover","leather",s*98.,0,42.,29.,8.,9.2,15.42,1.63)
        q.stroke("Cap parting","welt",[(-13.+s*98.,-9.),(13.+s*98.,-9.)],15.55,.86)
    a=np.linspace(-1.,1.,73)
    phi=np.arange(20)*np.pi/10.
    h=12.+25.*(1.-a**8)
    t=98.*a
    tilt=np.arctan2(np.gradient(h),np.gradient(t))[:,None]
    thick=(10.1+2.18*a**6)[:,None]
    w,z=thick*np.cos(phi),thick*.923*np.sin(phi)
    hold=q.at(t[:,None]-z*np.sin(tilt),w,h[:,None]+z*np.cos(tilt))
    # Keep the end cushions following the shape of the existing rail.
    for s in p.surfaces:
        v=s.points
        v[:,2]+=(v[:,1]-116.)*.054
    hold[:,:,2]+=(hold[:,:,1]-116.)*.054
    p.surfaces.append(panel_grid("Roof assist","hide",hold.transpose(1,0,2),True))
    r=Face(np.array([side*523.,717.,1265.]),u,top,n,p.surfaces)
    r.key("Coat hook base","pillar",0.,0.,40.,36.,9.47,-9.9,4.5,1.76)
    r.key("Coat hook neck","leather",0.,5.46,21.,10.44,4.4,3.52,17.61,2.23)
    r.key("Coat hook return","leather",0.,-1.13,21.,22.45,6.21,14.97,21.73,2.11)
    return p.surfaces
