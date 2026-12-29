"""Bucket-seat floor console. Millimetre visual studies in body coordinates.

The motion descriptors are alternative inspection poses, not hinge measurements
or a kinematic simulation. The receiver, storage insert and remote CD remain
distinct, even where the last two use the same face datum.
"""

import numpy as np
import shapely as sh

from .details import panel_grid
from .panel import media_plane
from .surfaces import Face, Surface, circle, rounded, unit


LID_PIVOT=np.array([0.,182.78,546.89])
CUP_PIVOT=np.array([0.,-457.58,522.67])
CUP_ANGLE=14.45
CUP_OFFSET=np.array([0.,-89.79,.32])


def ash_plane():
    right=np.array([-1.,0.,0.])
    up=unit([0.,-.334,.943])
    return Face(np.array([0.,-622.,604.]),right,up,np.cross(right,up))


def horizontal(p, x, y, d):
    return Face(p.at(x,y,d),p.right,-p.normal,p.up,p.surfaces)


def _motion(action, pivot, degrees, offset=(0.,0.,0.)):
    return dict(action=action, pivotMM=np.asarray(pivot).tolist(),
                angleDeg=degrees, offsetMM=np.asarray(offset).tolist())


def poses():
    """Rotate around +X at the stated datum, then translate in body space."""
    media=media_plane()
    ash=ash_plane()
    result={
        'lid':_motion('lid',LID_PIVOT,-81.5),
        'cups':_motion('cups',CUP_PIVOT+CUP_OFFSET,-CUP_ANGLE,-CUP_OFFSET),
        'shutter':_motion('ash',ash.at(0,27.83,0),-89,ash.normal*13.12),
        'drawer':_motion('ash',ash.origin,0,ash.normal*56.5),
    }
    for i in range(4):
        key=f'tray{i+1}'
        result[key]=_motion(key,media.at(0,(1.5-i)*7.84,-20.45),-66.2,media.normal*33.03)
    return result


def _ash_drawer(p):
    x=-18.33
    # Receiver rim and rolled return, in the sloping face's local frame.
    tray=horizontal(p,x,11.73,-51.47)
    outline=rounded(0.,0.,74.11,57.2,3.31)
    inner=rounded(0.,0.,68.97,51.97,2.31)
    base=rounded(0.,0.,63.5,46.5,4.86)
    tray.loft("Ash pan","graphite",[(-31.2,base),(-3.,outline),(-1.21,outline)])
    tray.loft("Ash pan lip","chrome",[(-1.21,outline),(.38,outline),
              (.78,rounded(0.,0.,73.37,56.4,3.11)),(.78,inner),(-.38,inner)])
    tray.loft("Ash pan interior","keyedge",[(-.38,inner),(-24.1,rounded(0.,0.,65.,48.,4.3)),(-29.,base)])
    tray.flat("Ash pan floor","graphite",base,-29.)
    tray.flat("Ash pan underside","graphite",base,-31.2,reverse=True)
    for side in (-1,1):
        tray.key("Spring tab","satinEdge",side*37.44,-.65,1.36,15.26,.45,-13.72,-3.92,.34)
        tray.key("Finger recess","rimDark",side*24.4,-25.2,8.65,5.88,2.85,.32,.98,.22)
    tray.key("Ash rest","graphite",0.,-23.4,25.67,4.94,1.2,-5.,2.,.56)
    tray.key("Ash rest edge","satinEdge",0.,-23.15,23.62,2.82,.55,1.48,2.37,.32)
    tray.key("Ash rest gutter","rimDark",0.,-23.15,21.67,1.73,.53,2.16,2.52,.16)
    p.key("Removable receiver","graphite",x,-4.74,75.08,32.1,1.44,-23.53,-18.61,.61)
    p.key("Push bumper","softkey",x,-8.75,23.47,8.44,1.73,-19.,-15.4,.7)
    p.print("PUSH",x,-8.75,-15.2,4.34,.62,"keyedge",.116,"Moulded text")


def ashtray():
    """Storage immediately above the four disc doors. See owner's book 2-61."""
    p=ash_plane()
    opening=rounded(0.,-1.1,182.13,63.85,1.11)
    lining=rounded(0.,-4.33,182.13,53.86,1.11)
    p.loft("Ash housing","keyedge",[(.34,opening),(-7.,opening),(-24.71,lining)])
    # Open the top of the well to take the retracted shutter.
    rim=p.surfaces[-1]
    rim.faces=np.delete(rim.faces,[7,7+len(opening)],axis=0)
    p.key("Cover pocket","blackout",0.,25.6,182.75,25.33,1.3,-57.9,-55.23,.83)
    cut=rounded(-18.33,-3.55,79.28,38.94,1.8)
    recess=rounded(45.64,.45,36.88,28.94,13.1)
    p.flat("Ash housing floor","graphite",lining,-24.71,[cut,recess])
    p.loft("Receiver guides","rimDark",[(-24.71,cut),(-86.46,cut)])
    p.flat("Receiver recess","blackout",cut,-86.46)
    p.loft("Lighter recess","rimDark",[(-24.71,recess),(-28.22,rounded(45.64,.45,34.,27.26,13.)),
              (-31.,rounded(45.64,.45,30.,26.,12.84))])
    p.flat("Lighter backing","blackout",recess,-31.)
    p.revolve("Lighter ring","machined",43.21,.45,[(-31.,11.95),(-24.22,11.84),
              (-23.68,11.02),(-23.68,9.99),(-25.,9.36)])
    p.cap("Lighter sleeve","graphite",43.21,.45,9.51,-31.,-21.6,.82)
    p.cap("Lighter knob","keyedge",43.21,.45,5.39,-22.,-10.48,.89)
    p.cap("Lighter tip","softkey",43.21,.45,5.67,-12.6,-8.74,1.03)
    p.stroke("Lighter mark","radial",[(40.33,1.89),(44.05,-1.5),(45.69,-.63)],-8.58,.55)
    with p.channel("storage.drawer"):
        _ash_drawer(p)
    with p.channel("storage.shutter"):
        p.key("Ashtray cover","insert",0.,.3,178.19,63.5,2.14,-3.21,1.44,1.35)
        p.key("Ashtray cover liner","lensTrim",0.,.3,176.,62.48,1.9,-5.01,-3.,.57)
        for sign in (-1,1):
            p.key("Cover stiffener","graphite",sign*40.82,1.,1.89,55.,.91,-6.52,-4.91,.53)
        p.cap("Liner button","rimDark",0.,-.85,3.45,-5.62,-4.6,.43)
    return p.surfaces


def media_surround():
    """Console aperture common to the tray and the optional earlier player."""
    p=media_plane()
    face=rounded(0.,1.75,175.73,63.92,2.52)
    hole=rounded(0.,0.,169.23,46.81,4.53)
    p.loft("Storage housing","insert",[(-9.34,face),(-.97,face),(.23,rounded(0.,1.75,174.18,62.38,2.))])
    p.flat("Storage housing","insert",rounded(0.,1.75,174.18,62.38,2.),.23,[hole])
    p.loft("Storage opening","welt",[(.23,hole),(-3.02,hole)])
    return p.surfaces


def _shelf(p, y, s):
    # Only the exposed portion of each drop front is modelled. The circular
    # relief takes the profile of the edge of a standard audio CD.
    top=horizontal(p,0,y+.95,0.)
    outline=rounded(0.,7.68,123.42,27.02,1.21)
    top.loft("Disc platform","graphite",[(-2.52,outline),(-.38,outline),(0.,rounded(0.,7.68,122.77,26.36,1.))])
    top.flat("Disc platform","graphite",outline,-2.52,reverse=True)
    groove=sh.Polygon(circle(0.,61.57,60.4,176))
    mask=sh.Polygon(rounded(0.,7.68,122.77,26.36,1.))
    top.flat("Disc platform","softkey",mask-groove,0.)
    top.flat("Disc seat","radial",mask & groove,-.65)
    curve=np.arccos((61.57-20.86)/60.4)
    t=np.linspace(-curve,curve,65)
    xs=60.4*np.sin(t)
    ys=61.57-60.4*np.cos(t)
    profile=np.stack([xs,ys,xs*0],axis=-1)
    top.surfaces.append(panel_grid("Disc seat lip","graphite",
           np.stack([top.at(*profile.T),top.at(xs,ys,-.67)],axis=1)))
    for sign in (-1,1):
        top.key("Disc guide slit","blackout",sign*32.57,11.12,1.67,4.33,.8,-.68,.14,.23)
        top.key("Shelf corner","keyedge",sign*52.37,18.1,6.8,5.58,.89,-.23,.68,.29)
        top.key("Disc guide","satinEdge",sign*52.37,18.94,7.35,1.69,.45,.21,1.11,.32)
    top.key("Disc telltale","redline",s*32.57,11.25,1.32,3.39,.54,-.45,1.27,.51)
    p.key("Disc door","graphite",0.,y,124.28,7.22,.89,5.62,10.07,.56)
    p.key("Press area","rimDark",s*51.36,y,18.18,5.81,1.21,9.66,10.81,.41)
    p.key("Push tab","softkey",s*51.36,y,16.91,3.72,1.02,10.19,12.16,.59)
    p.key("Disc marker","ivory",s*37.79,y,5.23,1.62,.42,9.99,10.54,.25)


def media_bin():
    """Four alternating push areas. Excludes the optional remote CD player."""
    p=media_plane()
    border=rounded(0.,0.,168.91,46.4,4.43)
    b=rounded(0.,0.,164.43,43.62,3.72)
    mask=rounded(0.,0.,149.35,39.4,2.04)
    slot=rounded(0.,0.,127.42,33.2,1.76)
    p.loft("CD storage bezel","insert",[(-4.11,border),(1.23,border),(1.91,b),(1.52,mask)])
    p.flat("Storage recess","keyedge",mask,1.52,[slot])
    p.loft("Disc sleeve lip","rimDark",[(1.52,slot),(6.38,slot),(6.48,rounded(0.,0.,125.59,32.07,1.23))])
    p.loft("Disc sleeve","keyedge",[(6.48,rounded(0.,0.,125.59,32.07,1.23)),(-27.83,slot)])
    p.flat("Disc sleeve back","blackout",slot,-27.83)
    for i in range(4):
        with p.channel(f"storage.tray{i+1}"):
            _shelf(p,(1.5-i)*7.84,1 if i%2 else -1)
    return p.surfaces


def cup_cover():
    """The reference shows the holder uncovered. Author the moving leaf closed
    and transform it to the stowed datum. Its path behind the dash is unknown.
    """
    right=np.array([-1.,0.,0.])
    up=unit([0.,-1.,.0286])
    p=Face(CUP_PIVOT,right,up,np.cross(right,up))
    with p.channel("storage.cups"):
        p.key("Cupholder shutter","insert",0.,52.29,165.37,104.58,2.8,-3.51,0.,1.04)
        p.key("Shutter leading edge","insert",0.,.77,161.28,1.66,.68,-5.26,-2.34,.56)
        for sign in (-1,1):
            x=sign*47.19
            p.key("Cover catch","welt",x,1.12,5.47,2.11,.36,-4.51,.18,.35)
            p.key("Catch marking","padtop",x,2.92,5.34,1.42,.16,-.32,.25,.22)
    angle=np.radians(CUP_ANGLE)
    c,s=np.cos(angle),np.sin(angle)
    rotate=np.array([[1.,0.,0.],[0.,c,-s],[0.,s,c]])
    for item in p.surfaces:
        item.points=(item.points-CUP_PIVOT)@rotate.T+CUP_PIVOT+CUP_OFFSET
        yield item


def cupholders():
    """Stepped liners, handle openings, divided rim and felt pads."""
    p=Face(np.array([0.,-503.,517.]),*np.eye(3))
    plate=sh.Polygon(rounded(0.,-3.82,167.42,101.17,3.51))
    # Radial sections of the liners. Leave the interrupted sector open right
    # down to the handle shelf. Directions run from one cut edge to the other.
    shape=np.array([(40.55,-40.2),(40.55,-.72),(40.41,-.27),(40.04,0.),
                    (39.53,0.),(39.14,-.31),(38.95,-1.08),(38.6,-13.9),
                    (38.44,-15.57),(37.88,-16.25),(36.93,-16.74),(35.34,-17.04),
                    (34.65,-17.43),(34.16,-18.36),(33.69,-33.87),
                    (33.26,-35.42),(32.45,-36.52),(31.13,-37.17),
                    (29.9,-37.56),(29.9,-40.2)])
    for side in (-1,1):
        x=side*41.48
        angle=np.pi/2+side*.397
        a=np.linspace(angle+.334,angle+2*np.pi-.334,128)[:,None]
        cs=np.cos(a)
        sn=np.sin(a)
        r,z=shape.T
        grid=p.at(x+r*cs,r*sn,z)
        yield panel_grid("Scalloped cup liner","graphite",grid)
        for j in (0,-1):
            out=Face(p.at(x,0,0),np.array([cs[j,0],sn[j,0],0.]),p.normal,
                     np.array([sn[j,0],-cs[j,0],0.]),p.surfaces)
            out.flat("Cup handle notch","graphite",shape,0.,reverse=j==-1)
        p.cap("Cup base","keyedge",x,0.,33.5,-41.18,-37.52,1.08,90)
        p.cap("Cup pad","matFelt",x,0.,30.25,-37.83,-36.17,.57,92)
        p.revolve("Pad bead","keyedge",x,0.,[(-37.14,31.08),(-36.42,30.94),
                         (-36.31,30.52),(-36.69,30.23)],92)
        mouth=sh.Polygon(circle(x,0.,40.51,170))
        limits=np.r_[angle-.334,angle+.334]
        throat=sh.Polygon([(x,0.),*zip(x+96.*np.cos(limits),96.*np.sin(limits))])
        plate=plate-(mouth|throat)
    # Round off the exposed divider where the two handle cutouts meet.
    plate=plate.buffer(-2.19,quad_segs=6).buffer(2.19,quad_segs=6)
    gap=sh.box(-.85,-55.,.85,47.)
    p.flat("Split cup surround","graphite",plate-gap,-.51)
    p.key("Console centre joint","rimDark",0.,-10.8,1.76,84.23,.84,-41.39,-1.86,.24)
    for side in (-1,1):
        x=side*40.7
        p.cap("Handle shelf","graphite",x,0.,39.52,-41.26,-38.63,.7,90)
        p.key("Tray return","keyedge",side*36.62,43.5,71.,7.2,2.,-42.92,-40.21,.56)
    p.key("Cupholder base","keyedge",0.,-4.,168.91,105.26,4.44,-48.21,-41.15,1.13)
    for piece in sh.get_parts(plate-gap):
        path=np.asarray(piece.exterior.coords)[:-1]
        p.loft("Cup surround return","graphite",[(-.51,path),(-40.98,path)])
    p.key("Lower console shade","blackout",0.,-93.,181.74,203.4,2.1,-116.,-111.,1.9)
    p.key("Tray seal","rimDark",0.,-57.07,172.56,11.11,2.7,-43.24,-4.6,1.34)
    yield from p.surfaces
    yield from cup_cover()


def _rivet(p,x,y,d,r=5.32):
    """Dark circular detail seen on the liner. Drive and thread are unknown."""
    p.cap("Liner recess","rimDark",x,y,r+1.14,d-.42,d+.33,.25,36)
    p.cap("Liner boss","dialRing",x,y,r,d,d+1.07,.68,36)
    p.cap("Liner boss centre","keyedge",x,y,r*.32,d+.93,d+1.25,.13,26)


def _coins(p):
    # Relative sizing from the three photographed pockets. Legal tender
    # diameters bound the illustrative apertures only, not the spring travel.
    wells=((30.44,21.21),(.97,17.91),(-29.78,24.26))
    y=84.4
    p.key("Coin insert base","keyedge",0.,y,96.82,45.67,4.37,-16.15,10.48,1.63)
    p.key("Coin insert edge","graphite",0.,y,96.94,45.83,4.33,9.,12.,.9)
    stock=sh.Polygon(rounded(0.,y,96.45,45.25,4.02))
    top=stock
    for x,nominal in wells:
        rad=nominal*.5+.67
        hole=sh.Polygon(circle(x,y-.97,rad,76))
        feed=sh.box(x-rad,y-30.,x+rad,y-.97)
        slot=hole|feed
        top=top-slot
        p.flat("Coin well","rimDark",slot&stock,12.21)
        p.cap("Coin plunger","softkey",x,y-.97,rad-1.43,11.99,14.03,.72,64)
    top=sh.orient_polygons(top.buffer(-.96).buffer(.96))
    profile=np.asarray(top.exterior.coords)[:-1]
    p.loft("Coin insert rim","graphite",[(11.4,profile),(16.02,profile)])
    p.flat("Coin insert","graphite",top,16.02)


def _bin(p):
    rim=rounded(0.,-28.4,131.42,346.57,7.64)
    top=rounded(0.,-9.3,103.18,238.41,8.62)
    lip=rounded(0.,-9.3,100.13,235.47,7.53)
    shell=rounded(0.,-9.3,97.13,232.47,6.83)
    bottom=rounded(0.,-9.3,91.15,224.36,9.11)
    p.loft("Storage surround","graphite",[(-9.1,rim),(-1.3,rim),(0.,rounded(0.,-28.4,129.67,345.01,7.5))])
    p.flat("Storage surround","graphite",rounded(0.,-28.4,129.67,345.01,7.5),0.,[top])
    p.loft("Storage roll","graphite",[(0.,top),(-.51,rounded(0.,-9.3,101.49,236.8,8.43)),
           (-1.56,lip),(-22.4,lip),(-24.1,shell)])
    p.loft("Storage lining","matFelt",[(-24.1,shell),(-107.74,bottom)])
    p.flat("Storage lining","matFelt",bottom,-107.74)
    p.flat("Storage mat","keyedge",rounded(0.,-9.3,88.37,221.05,7.98),-107.19)
    for x in (-52.55,52.55):
        for y in (-173.1,117.89):
            _rivet(p,x,y,0.)
    catch=rounded(0.,-172.77,16.82,19.74,1.33)
    p.key("Armrest catch","graphite",0.,-164.24,81.42,65.54,3.42,-1.4,18.56,2.53,[catch])
    p.loft("Catch lining","keyedge",[(18.56,catch),(2.1,catch)])
    p.flat("Catch floor","blackout",catch,2.1)
    p.key("Latch lip","rimDark",0.,-164.04,14.77,1.41,.33,7.48,10.94,.42)
    _coins(p)
    # Static portion of the hinge, edge fasteners and central knuckle.
    p.key("Console hinge pedestal","keyedge",0.,130.24,84.63,33.76,3.43,-1.26,16.13,2.34)
    p.key("Hinge leaf","graphite",0.,131.92,78.67,26.85,1.24,14.8,17.05,.78)
    for x in (-29.44,29.44):
        _rivet(p,x,128.24,16.99,4.31)
    back=Face(np.zeros(3),*np.eye(3),p.surfaces)
    back.key("Hinge plinth","keyedge",0.,158.18,84.81,32.17,3.83,534.85,543.69,.85)
    back.key("Hinge saddle","graphite",0.,180.31,28.84,15.67,1.85,537.61,545.42,.74)
    back.key("Hinge bridge","graphite",0.,157.,73.43,21.37,2.71,542.43,544.04,.62)
    fixed=_hinge_axis(p)
    fixed.cap("Hinge axle","rimDark",0.,0.,1.91,-29.63,29.63,.43)
    fixed.cap("Hinge barrel","keyedge",0.,0.,4.28,-15.15,15.15,.4)
    for x in np.arange(-9.,9.,1.7):
        fixed.cap("Hinge corrugation","graphite",0.,0.,4.53,x,x+1.14,.45,36)


def _hinge_axis(p):
    return Face(LID_PIVOT,*np.eye(3)[[1,2,0]],p.surfaces)


def _knuckles(p):
    joint=_hinge_axis(p)
    mount=Face(np.zeros(3),*np.eye(3),p.surfaces)
    for side in (-1.,1.):
        x=22.52*side
        joint.revolve("Armrest hinge eye","graphite",0.,0.,[
            (x-6.37,2.11),(x-6.37,3.54),(x-6.18,3.97),(x-5.93,4.16),
            (x+5.93,4.16),(x+6.18,3.97),(x+6.37,3.54),(x+6.37,2.11),
            (x-6.37,2.11)],60)
        mount.key("Lid hinge leaf","graphite",x,168.89,11.7,23.17,1.18,544.31,551.11,.78)
        mount.key("Lid hinge tab","graphite",x,180.47,11.7,5.19,.8,549.42,551.14,.44)


def _lid_path(half_width,front,rear,rf,rr):
    """Distribute samples along the straight sides as well as the corner arcs."""
    n=11
    boundary=rounded(0.,(rear+front)*.5,2*half_width,rear-front,[rr,rr,rf,rf],n)
    points=[]
    for corner,count in enumerate((17,39,17,39)):
        end=(corner+1)*n
        points.append(boundary[end-n:end-1])
        points.append(np.linspace(boundary[end-1],boundary[end%len(boundary)],count,endpoint=False))
    return np.vstack(points)


def _lid(p):
    from .seating import piping

    _knuckles(p)

    base=rounded(0.,-10.37,135.4,369.52,20.26)
    face=rounded(0.,-10.37,128.44,362.47,17.2)
    centre=rounded(0.,-18.57,102.94,280.25,12.5)
    p.loft("Lid flange","keyedge",[(25.9,face),(26.9,base),(34.2,base)])
    p.flat("Lid backing","graphite",face,25.9,[centre],reverse=True)
    p.loft("Lid return","graphite",[(25.9,centre),(28.84,centre)],reverse=True)
    p.flat("Lid inner pad","keyedge",centre,28.84,reverse=True)
    # Reverse-facing details on the underside, visible once opened.
    inside=Face(p.origin,-p.right,p.up,-p.normal,p.surfaces)
    for x in (-44.52,44.52):
        _rivet(inside,x,137.63,-25.9,4.03)
        _rivet(inside,x,-175.6,-25.9,4.03)
    inside.key("Lid catch","keyedge",0.,-172.21,11.6,9.18,1.3,-26.61,-7.31,.77)
    inside.key("Lid catch tip","graphite",0.,-171.83,12.2,10.51,2.44,-10.67,-5.18,.7)
    rings=[
        (28.,66.64,-195.6,176.74,18.77,22.66),
        (29.12,69.63,-197.88,178.29,19.18,24.44),
        (32.32,72.35,-199.44,179.76,19.55,25.05),
        (37.85,73.1,-199.81,180.13,20.44,26.06),
        (49.66,73.36,-198.23,178.71,21.25,27.51),
        (56.07,72.16,-195.26,175.42,21.61,28.31),
        (61.45,69.28,-189.39,169.84,22.15,28.93),
        (65.72,63.34,-179.62,160.31,22.64,28.43),
        (68.83,54.2,-166.23,146.68,22.16,26.91),
    ]
    rows=[]
    for idx,(z,*values) in enumerate(rings):
        points=_lid_path(*values)
        x,y=points.T
        bow=np.clip(1.-((y+7.)/194.)**2,0.,1.)
        h=z+np.clip((z-37.)/32.,0.,1.)*(3.19*bow+1.76*(1.-(x/74.)**2))
        # Tuck the turned-under seam toward the rails at the sides.
        if idx<=4:
            roll=np.clip((np.abs(x)-58.)/12.,0.,1.)**1.4
            drop=np.interp(y,[-200.,-180.,-124.,0.,88.,143.,179.],[4.05,3.,2.31,1.42,1.94,2.89,.16])
            h-=roll*drop*[.52,.81,1.32,.92,.49][idx]
        rows.append(p.at(x,y,h))
    p.surfaces.append(piping("Front armrest piping",rows[2]*.64+rows[3]*.36,.97))
    end=rows[-1]
    peak=p.at(0.,-11.4,79.03)
    for t in np.linspace(.94,.032,19):
        inner=t*end+(1-t)*peak
        inner[:,2]+=t*(1-t)*(peak[2]-end[:,2])*.82
        rows.append(inner)
    p.surfaces.append(panel_grid("Padded console lid","hide",np.stack(rows,axis=1),True))
    last=rows[-1]
    ids=np.arange(len(last))
    fan=np.column_stack([ids,np.roll(ids,-1),np.full_like(ids,len(last))])
    p.surfaces.append(Surface("Padded console lid","hide",np.vstack([last,peak]),fan))
    p.flat("Lid seam","welt",_lid_path(*rings[0][1:]),28.,[centre],reverse=True)


def armrest():
    y=unit([0.,1.,.031])
    p=Face(np.array([0.,0.,515.]),np.array([1.,0.,0.]),y,np.cross([1.,0.,0.],y))
    _bin(p)
    with p.channel("storage.lid"):
        _lid(p)
    # Button in the ramp from the wood-trimmed gear gate to the armrest.
    along=unit([0.,1.,.266])
    q=Face(np.array([0.,-223.48,519.41]),p.right,along,np.cross(p.right,along),p.surfaces)
    q.key("Release bridge","insert",0.,0.,131.88,49.62,4.92,-15.77,.33,1.97)
    q.key("Release surround","welt",0.,3.02,78.61,39.42,3.64,-4.34,.87,.92)
    with q.channel("storage.release"):
        q.key("Armrest release","leather",0.,3.02,75.07,36.65,4.08,-2.11,3.97,2.47)
    return p.surfaces
