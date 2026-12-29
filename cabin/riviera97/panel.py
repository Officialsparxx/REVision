"""Switch panel furnishings, with a separate, closed CD storage rack."""

import numpy as np

from .details import panel_grid
from .surfaces import Face, circle, rounded, unit


def glove_latch():
    # The latch follows the rolled lower edge of the padded glove door.
    normal=unit([.033,1.,-.34])
    right=unit([-1.,.033,0])
    p=Face(np.array([-333.,-647.,684.8]),right,np.cross(normal,right),normal)
    p.key("Handle frame","welt",0,0,118.,30.,3.,-9.,1.78,1.29)
    p.key("Handle bezel","leather",0,0,115.8,27.5,2.63,.93,2.54,.62)
    p.cap("Lock surround","welt",-40.6,.34,9.17,2.2,3.14,.39)
    p.cap("Glove lock","alloy",-40.6,.34,7.42,2.97,3.69,.46)
    p.cap("Lock cylinder","graphite",-40.6,.34,6.43,3.41,3.97,.21)
    p.key("Key slot","blackout",-40.6,.34,1.4,8.17,.61,3.86,4.12,.08)
    p.key("Handle shadow","seam",16.1,0,80.,26.,2.2,1.72,3.15,.51)
    cut=rounded(14.27,-1.,42.,15.,3.17)
    p.key("Glove box paddle","insert",16.1,0,77.41,23.71,1.91,3.,6.48,1.62,[cut])
    p.loft("Finger grip","leather",[(6.48,cut),(5.38,rounded(14.,-1.,40.,14.2,2.72)),
        (3.45,rounded(12.,.74,33.,10.,2.76))])
    p.key("Finger well","welt",12.,.74,33.,10.,2.73,3.24,3.55,.13)
    return p.surfaces


def centre_vents(y):
    p=Face(np.array([0.,y,694.]),np.array([-1.,0.,0.]),np.array([0.,0.,1.]),np.array([0.,1.,0.]))
    p.stroke("Roller open","ivory",circle(0,18.36,1.98,24),4.54,.65,True)
    p.flat("Roller closed","ivory",rounded(0,-18.1,4.07,2.25,1.1),4.55)
    for x in [-49.,49.]:
        p.key("Outlet thumb pad","insert",x,0,17.6,5.36,2.57,8.77,13.41,1.04)
        for u in np.linspace(-6.69,6.69,16):
            p.key("Outlet grip","hide",x+u,0,.57,3.61,.28,13.15,13.81,.23)
    return p.surfaces


def temp_grille(origin):
    up=np.array([0.,0.,1.])
    p=Face(origin,np.array([-1.,0.,0.]),up,np.array([0.,1.,0.]))
    p.cap("Temperature intake","insert",0,0,18.77,-7.2,1.01,1.42,56)
    p.cap("Temperature chamber","seam",0,0,14.59,.7,1.26,.22,56)
    for y in [-7.38,0.,7.38]:
        w=2*np.sqrt(15.43**2-y*y)
        p.key("Sampling bars","leather",0,y,w,2.5,1.22,.93,3.16,.82)
    p.offset(0,0,0,16).key("Intake division","leather",0,0,2.79,28.87,1.36,.98,3.27,.57)
    return p.surfaces


def media_plane():
    """Assembly reference for either a storage insert or the early remote CD."""

    up=unit([0.,-.654,.778])
    right=np.array([-1.,0,0])
    return Face(np.array([0.,-581.,551.]),right,up,np.cross(right,up))


# The door-side lip uses this same outline and axis. This datum only ties the
# two visible approximations together. The seal section has not been measured.
OUTLET_YZ = (-737., 660.)


def driver_air_outlet():
    import shapely as sh
    shape=[[-63.,43.],[-57.,56.],[-46.,57.],[29.,38.],[47.,22.],[43.,11.],
           [11.,-42.],[-9.,-49.],[-47.,-46.],[-61.,-36.]]
    return sh.Polygon(shape).buffer(-6.).buffer(6.)


def end_cap(edge,side):
    """Trim closure along the bolster end, with the driver's outboard grille.

    The passenger end is smooth. The lower lip and rolled edge of the panel
    reuse the existing knee bolster and glove box profiles.
    """
    import shapely as sh

    center=np.array([746.*side,*OUTLET_YZ])
    p=Face(center,np.array([0.,side,0.]),np.array([0.,0.,1.]),np.array([side,0.,0.]))
    points=np.vstack([edge[:,1:],[-915.,589.],[-934.,611.],[-937.,741.],[-640.,741.]])
    yz=(points-center[1:])*[side,1.]
    if side==1:
        opening=driver_air_outlet()
        holes=[np.asarray(opening.exterior.coords[:-1])]
    else:holes=[]
    p.flat("Bolster cheek","leather",yz,1.34,holes)
    p.loft("Bolster end wrap","leather",[(-3.15,yz),(.85,yz*.999),(1.34,yz)])
    if side==1:
        q=holes[0]
        p.loft("Warm air return","insert",[(1.34,q),(.52,q*.972),(-1.54,q*.948),(-8.76,q*.905)])
        p.flat("Vent depth","rimDark",q*.905,-8.69)
        for y in [-33.,-16.,1.,18.,35.]:
            # The tilted panel tapers toward the lower edge.
            section=opening.intersection(sh.LineString([(-71.,y),(58.,y)]))
            a,_,b,_=section.bounds
            p.key("End louvre","insert",(a+b)*.5,y,b-a-1.15,3.22,1.47,-9.,1.45,.68)
        p.key("Fuse cover reveal","welt",-92.,4.,40.,94.,5.82,-2.15,1.67,.44)
        p.key("Fuse cover","leather",-92.,4.,38.4,92.5,5.,1.44,2.37,.39)
        p.key("Service tab recess","welt",-74.31,5.,5.04,12.76,2.34,2.11,2.52,.18)
    yield from p.surfaces
