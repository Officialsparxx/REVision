"""1997 door skins around the dash, lower speaker grille and map pocket.

All section offsets are visual estimates in millimetres. The open-door photograph
and replacement catalog support the features and sides. No clips, electrical
routes, speaker baskets or sealing surfaces are specified.
"""
import numpy as np
import shapely as sh

from .details import panel_grid
from .panel import OUTLET_YZ, driver_air_outlet
from .surfaces import Face, Surface, rounded


def ease(q):
    a=np.clip(q,0.,1.)
    return a*a*(3.-2.*a)


def pocket_end(y):
    return ease((y+448.)/92.)*ease((417.-y)/126.)


def lip_height(y):
    return 507.-27.*ease((y+450.)/194.)-7.*np.cos((y+94.)/282.)


def inner_width(original,y,z):
    """Blend the shared armrest into the outboard face of the instrument panel.

    The inherited door samples have a constant armrest section beneath the
    knee bolster. Sweep it outward ahead of the switch plate, then return to
    the original window and threshold datums. Mirror the base, not the vent.
    """
    base=original(y,z)
    pillar=ease((z-315.)/126.)*ease((944.-z)/77.)
    knee=ease((z-493.)/59.)*ease((760.-z)/41.)
    # The broader transition below the latch avoids transferring the knee
    # contour into the acoustic screen and its nameplate.
    acoustic=ease((573.-z)/72.)
    start=548.-91.*knee
    shoulder=ease((-y-start)/(89.+59.*knee))
    amt=(1.-acoustic)*shoulder**(1.0+knee)+acoustic*ease((-y-387.)/250.)
    target=(760.6+2.43*np.cos((z-669.)/82.)+2.84*ease((-y-699.)/130.)
            +5.81*ease((602.-z)/61.)*ease((z-382.)/68.))
    # The outer return may already lie farther out near the glass.
    return base + pillar*amt*np.maximum(0.,target-base)


def panel(vertices,original,side,skin=False):
    """Move coincident trim layers by the same amount. Recess the pocket and inlet."""
    x,y,z=vertices.T
    h=inner_width(original,y,z)-original(y,z)
    if skin:
        pocket=pocket_end(y)*ease((z-364.)/88.)*ease((587.-z)/54.)
        h+=pocket*42.5
        # Fold the backing into the latch cavity independently of the air duct.
        t=(np.abs((y+471.)/99.)**3.44+np.abs((z-575.+.025*(y+471.))/41.)**3.44)**(1/3.44)
        h+=np.maximum(0.,ease((1.12-t)/.21)*48.-(abs(x)-original(y,z)))
        if side==1:
            # Tuck the continuous backing well behind the duct lining. Keep the
            # 12 mm transition hidden under the rolled outer edge of the seal.
            outline=driver_air_outlet()
            points=sh.points(y-OUTLET_YZ[0],z-OUTLET_YZ[1])
            margin=sh.distance(points,outline)
            h+=37.4*ease((12.1-margin)/10.)
    return np.column_stack([x+side*h,y,z])


def duct():
    """Visible seal and throat up to the first bend, on the driver side only."""
    plane=Face(np.array([762.,*OUTLET_YZ]),np.array([0.,-1.,0.]),np.array([0.,0.,1.]),np.array([-1.,0.,0.]))
    opening=driver_air_outlet()
    # Offset the dash outline along the local outward normal to keep common
    # vertex correspondence around every corner of the return.
    q=np.array(sh.orient_polygons(opening).exterior.coords[:-1])
    tangent=np.roll(q,-1,axis=0)-np.roll(q,1,axis=0)
    outside=tangent[:,[1,0]]*[1.,-1.]
    outside/=np.linalg.norm(outside,axis=1,keepdims=True)
    def edge(offset):
        # Below the lip a parallel offset would exceed the corner radius.
        pos = q + offset*outside if offset >= 0. else (q-q.mean(0))*(1.+offset/58.)+q.mean(0)
        assert sh.Polygon(pos).is_valid
        return pos*[-1.,1.]
    def sweep(title,finish,rows):
        plane.loft(title,finish,[(d,edge(offset)) for d,offset in rows])
    sweep("Inlet backing","leather",[(-7.,16.18),(-1.6,16.17),(1.51,15.58),(3.11,14.1),(3.5,11.)])
    sweep("Air duct seal","rimDark",[(2.16,14.08),(3.47,14.19),(7.22,13.62),
        (10.05,12.14),(11.99,9.82),(12.86,7.29),(12.93,5.63),(12.71,3.55),
        (11.29,1.7),(9.06,.62),(5.18,.08),(-2.99,-.23)])
    sweep("Duct throat","graphite",[(-2.84,.11),(-6.85,-1.4),(-12.93,-4.7),(-21.21,-8.79)])
    plane.flat("Inlet bend","blackout",edge(-8.44),-21.26)
    yield from plane.surfaces


def patch(name,finish,x,y,z,side,swap=False):
    grid=np.stack(np.broadcast_arrays(x*side,y,z),axis=-1)
    if swap != (side < 0):grid=grid[:,::-1]
    return panel_grid(name,finish,grid)


def pocket(width,side):
    """Turn the carpet into the pocket lip and return the lining into the trough."""
    y=np.linspace(-422.,336.,181)[:,None]
    q=np.linspace(0.,1.,32)
    top=lip_height(y)
    weight=pocket_end(y)
    # Let the carpet meet the canted trailing edge of the speaker grille.
    z=327.7+(top-345.7)*q
    start=-416.+55.8*(1.-q)
    yy=start+((y+422.)/758.)*(333.-start)
    a=width(yy,z)
    x=a-7.81-2.1*np.sin(np.pi*q)-8.1*pocket_end(yy)*ease((q+.34)/.91)
    yield patch("Map pocket carpet","carpet",x,yy,z,side,True)
    # A rolled front edge with an open channel and dark lining.
    base=width(y,top)
    lip=base-8.81-7.71*weight
    sections=[(-25.1,10.4),(-22.8,3.72),(-17.5,.8),(-9.3,.04),(-3.7,.33),
              (-1.1,1.24),(.72,3.37),(1.21,6.97),(.84,9.51),(-.57,10.86),
              (-2.8,11.62),(-16.9,11.84),(-32.2,13.4)]
    k=np.asarray(sections)
    x=lip+k[:,1]
    z=top+k[:,0]
    yield patch("Pocket upper roll","leather",x,y,z,side,True)
    front=lip+11.36
    rear=base+weight*43.6+5.62
    t=np.linspace(0.,1.,20)
    ymid=top-19.-weight*59.
    x=front+2.72*t**2+33.*t**2
    z=(1-t)*(top-18.)+t*ymid
    yield patch("Pocket inner return","welt",x,y,z,side)
    x=front+35.41+(rear-front-35.4)*t
    z=ymid-3.67*np.sin(t*np.pi)
    yield patch("Map pocket trough","carpet",x,y,z,side)
    # The ends tuck under the release pad and the original end frame.
    for sign in (-1,1):
        v=np.linspace(0.,1.,27)[:,None]
        yy=(-397. if sign==-1 else 309.)+sign*16.3*v
        edge=lip_height(yy)
        w=width(yy,edge)
        x=w+3.7+v*(26.5+21.1*pocket_end(yy))
        z=edge-81.32+81.6*t
        yield patch("Pocket end","leather",x,yy,z,side,sign<0)


def release_pad(width,side):
    """Raised ledge over the forward speaker. The left side carries two releases."""
    y=np.linspace(-882.,-369.,104)[:,None]
    bottom=lip_height(y)-14.8+6.1*ease((-y-405.)/356.)
    t=np.linspace(0.,1.,31)
    # Continue the soft boundary up to the lower edge of the handle.
    hi=bottom+49.24-12.*ease((-y-607.)/204.)
    z=bottom+t*(hi-bottom)
    dx=(11.25+6.7*np.sin(np.pi*t)-12.6*t**3)*ease((-y-369.)/52.)*ease((y+882.)/36.)
    yield patch("Release ledge","leather",width(y,z)-dx,y,z,side,True)


def switch_plate(width,side):
    """One continuous lip on all four sides of the armrest controls."""
    # Densely sample the long edges as the face curves around the instrument panel.
    for edge in [1,-1]:
        y=np.linspace(-615.,-110.,129)[:,None]
        z=680.5+edge*np.array([26.5,27.72,28.47,29.7,31.12])
        x=width(y,z)-np.array([6.47,5.62,3.54,1.08,-.86])
        yield patch("Switch plate side roll","leather",x,y,z,side,edge==1)
        z=680.5+edge*np.array([30.39,31.08,31.82])
        x=width(y,z)-np.array([-.28,1.23,-.49])
        yield patch("Switch plate seam","seam",x,y,z,side,edge==1)
    for edge in [1,-1]:
        y=(-615. if edge==-1 else -110.)+edge*np.array([0.,1.43,2.78,4.34,5.11])
        z=np.linspace(654.,707.,18)[:,None]
        d=6.47+1.4*np.sin((z-654.)/53.*np.pi)
        x=width(y,z)-d*np.array([1.,.97,.71,.28,-.06])
        yield patch("Switch plate end","leather",x,y,z,side,edge==-1)


def grille_surface(width,side):
    """Outline of the sloping door speaker cover above the carpet edge."""
    a=np.linspace(0.,1.,83)[:,None]
    b=np.linspace(0.,1.,16)
    # The rear edge retreats towards the front as it rises.
    y1=-881.+44.2*(1.-b)**4
    y2=-415.+55.8*(1.-b)
    y=y1+(y2-y1)*a
    h=lip_height(y)-14.8+6.1*ease((-y-405.)/356.)
    z=327.7+(h-327.7)*b
    x=width(y,z)-9.84-1.71*np.sin(np.pi*b)-1.02*np.sin(np.pi*a)
    # Keep the front of the cover broad, without the inherited knee cutout
    # telegraphing into the grille. Blend at the same curved rear edge.
    t=ease((z-333.)/122.)
    front=751.17+9.46*(1.-t)**2
    x+=ease((-y-570.)/75.)*(front-x)
    x=np.minimum(x,width(y,z)-6.8)
    plate=patch("Acoustic screen","seam",x,y,z,side,True)
    yield plate
    coords=np.stack([side*x,y,z],axis=-1)
    for edge in [coords[:,0],coords[-1],coords[::-1,-1],coords[0,::-1]]:
        d=np.linspace(0.,1.,6)[None,:,None]
        yield panel_grid("Speaker edge return","leather",edge[:,None]+d*[side*16.,0.,0.])


def mapped(face,width,side,y0,z0,slope=0.):
    for surface in face.surfaces:
        u,v,h=surface.points.T
        y=y0-side*u
        z=z0+v+slope*(y-y0)
        x=side*(width(y,z)-h)
        surface.points=np.column_stack([x,y,z])
        yield surface


def latch(width,side):
    """Asymmetric chrome lever nesting under a separate thumb latch."""
    p=Face(np.zeros(3),*np.eye(3))
    # Lift the outer seam to the underside of the armrest. The end toward
    # the power lock is square, the free end rolls into the lining.
    def shape(a,b,r):
        return rounded(0.,0.,a,b,[r*1.13,r*.66,r*.59,r*1.37] if side==1 else
                       [r*.66,r*1.13,r*1.37,r*.59],14)
    p.loft("Handle bezel","insert",[
        (-1.85,shape(232.,102.,31.)),(.44,shape(231.,101.92,31.)),
        (2.68,shape(229.,100.5,30.)),(3.56,shape(224.,99.,28.)),
        (4.,shape(212.6,88.74,25.4)),(4.49,shape(200.,80.,23.6)),
        (4.12,shape(194.,76.4,22.7)),(3.33,shape(190.,73.,22.4)),
        (1.3,shape(186.5,70.,21.8)),(-5.92,shape(180.4,68.7,20.7)),
        (-21.8,shape(171.,64.5,19.72)),(-30.3,shape(166.64,60.,18.8)),
        (-35.,shape(158.6,56.,16.3)),(-37.5,shape(149.,50.,14.5)),
        (-38.5,shape(139.,44.,13.7))])
    p.flat("Latch basin","leather",shape(139.,44.,13.7),-38.52)
    p.stroke("Latch edge","seam",shape(232.,102.,31.),.84,1.19,True)
    yield from mapped(p,width,side,-471.,575.,-.025)

    # Use one rigid frame for the chrome and lock. The finger section thins
    # and rolls up at the free end, unlike a constant-diameter tube.
    centre=np.array([side*width(-471.,575.),-471.,575.])
    f=Face(centre,np.array([0.,-side,0.]),np.array([0.,0.,1.]),np.array([-side,0.,0.]))
    f.cap("Screw cover reveal","seam",-4.*side,1.92,15.76,-42.,-31.2,.48,54)
    f.cap("Screw cover","insert",-4.*side,1.92,14.37,-32.,-30.93,.43,54)
    f.cap("Flood lamp recess","blackout",-14.83*side,21.3,4.27,-38.,-24.7,.46,38)
    f.cap("Flood lamp","bulbGlass",-14.83*side,21.3,2.87,-25.2,-24.65,.23,28)
    lock=f.offset(-58.6*side,15.2)
    lock.key("Lock pivot","keyedge",0.,-1.14,45.,31.,10.1,-33.,.53,3.19)
    lock.key("Door lock","leather",0.,1.65,43.14,26.6,8.,-9.,9.96,5.97)
    lock.key("Lock flag","ruby",16.43*side,1.1,6.16,20.,3.06,6.14,10.98,1.56)
    # Station columns are longitudinal position, height, projection, depth
    # radius, vertical radius. Cubic interpolation keeps the highlight intact.
    control=np.array([[-78.,9.,-13.,4.,5.],[-75.,7.,-6.,11.,9.],
                      [-64.,5.,1.,13.,12.4],[-48.,.1,6.4,11.78,13.7],
                      [-37.,-6.21,9.7,9.65,11.96],[-23.,-11.21,10.16,8.61,9.11],
                      [-3.,-12.8,10.68,7.88,8.6],[39.,-10.9,7.14,8.06,8.83],
                      [56.,-7.73,3.68,7.46,9.15],[63.,-5.91,.55,5.52,6.75],
                      [65.,-5.6,.04,.33,.71]])
    # Catmull–Rom interpolation of the five scalar profiles. The two tips
    # terminate under a rolled end cap.
    chain=np.concatenate([control[:1],control,control[-1:]],axis=0)
    t=np.linspace(0.,1.,10,endpoint=False)[:,None]
    path=[.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t**2+(-a+3*b-3*c+d)*t**3)
          for a,b,c,d in zip(chain,chain[1:],chain[2:],chain[3:])]
    u,v,d,r,w=np.vstack([*path,control[-1:]]).T[:,:,None]
    theta=np.linspace(0.,2*np.pi,30,endpoint=False)
    def sp(x):
        return np.sign(x)*np.abs(x)**.78
    chrome=f.at(u*side,v+w*sp(np.cos(theta)),d+r*sp(np.sin(theta)))
    chrome=np.swapaxes(chrome,0,1)
    yield panel_grid("Chrome lever","chrome",chrome if side==1 else chrome[::-1],True)
    for i in [0,-1]:
        ring=chrome[:,i]
        edge=np.arange(len(ring))
        q=np.column_stack([edge,np.roll(edge,-1),np.full_like(edge,len(ring))])
        yield Surface("Lever return","chrome",np.vstack([ring,ring.mean(0)]),q)
    yield from f.surfaces


def lamps(width,side):
    """Fluted trailing courtesy lens, amber pocket light and their seats."""
    # Both lamps sit on the armrest. The ruby lens wraps over the end return.
    for label,y,z,w,h,r,c in [("Door warning",351.,603.,143.,49.,22.4,"ruby"),
                              ("Map light",68.,565.,117.,17.,2.61,"honey")]:
        p=Face(np.zeros(3),*np.eye(3))
        p.key(label+" reveal","seam",0.,0.,w+6.,h+6.,r+3.,-7.7,1.35,1.2)
        p.key(label+" rim","welt",0.,0.,w+3.4,h+3.4,r+1.7,.9,2.77,.83)
        p.key(label+" reflector",c,0.,0.,w,h,r,1.91,5.32,1.65)
        # Short molded ribs terminate at the inside tangent of the lens.
        for u in np.arange(-w*.5+3.72,w*.5-3.,2.44):
            delta=max(abs(u)-(w*.5-r),0.)
            hh=(h-2.*r)+2.*np.sqrt(max(0.,(r-2.)**2-delta**2))
            if hh>2.6:
                p.key(label+" fluting","redprism" if c=="ruby" else "honey",u,0.,.91,hh,.425,5.04,5.91,.25)
        yield from mapped(p,width,side,y,z,.016)
