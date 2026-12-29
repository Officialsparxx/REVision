"""Removed Delco 09375624. Off-car study in the existing fascia frame.

Visual proportions only. The datums are the exposed control panel, the main
shell edges and the rear skin. No inferred fastener specification, installation,
connection or clearance. See docs/riviera-cabin.md for registration photos.
"""

from dataclasses import dataclass

import numpy as np
import shapely as sh

from . import stack
from .surfaces import Face, circle, rounded

METALS = {
    "zinc": ("adb1b4", .65, .39),
    "fold": ("babdc0", .63, .36),
    "gunmetal": ("737982", .6, .42),
    "plate": ("979fa2", .63, .45),
    "oxide": ("30323b", .52, .44),
    "extrusion": ("202129", .5, .39),
    "yellow": ("c4a46e", .71, .33),
    "post": ("25262a", .06, .59),
    "socket": ("172740", .05, .42),
    "plug": ("324266", .07, .38),
    "paper": ("dbd6c7", .0, .61),
    "inscription": ("343336", .04, .63),
}


@dataclass(frozen=True)
class Shell:
    # All in mm. The case is offset towards the side opposite the heat sink.
    width: float = 162.4
    height: float = 94.6
    center: float = 5.8
    front: float = 16.8
    length: float = 131.6
    gauge: float = .77

    @property
    def rear(self):
        return self.front + self.length

    def edge(self, s):
        return self.center+s*self.width*.5


CASE=Shell()


def datum():
    return stack.panel().offset(0.,-29.)


def back_plane():
    p=datum()
    return Face(p.at(CASE.center,0.,-CASE.rear),-p.right,p.up,-p.normal)


def cover_plane(side):
    p=datum()
    return Face(p.at(CASE.center,side*CASE.height*.5,-CASE.front),side*p.right,-p.normal,side*p.up)


def side_plane(side):
    p=datum()
    return Face(p.at(CASE.edge(side),0.,-CASE.front),-side*p.normal,p.up,side*p.right)


def outline(pts, radius):
    shape=sh.Polygon(pts).buffer(-radius,quad_segs=5).buffer(radius,quad_segs=5)
    assert shape.geom_type=='Polygon' and not shape.is_empty
    return sh.get_coordinates(sh.orient_polygons(shape))[:-1]


def sheet(p,name,finish,points,front=0.,holes=(),gauge=CASE.gauge):
    """An actual two-sided cut sheet with returns around each opening."""
    p.flat(name,finish,points,front,holes)
    p.flat(name,finish,points,front-gauge,holes,reverse=True)
    p.loft(name,finish,[(front-gauge,points),(front,points)])
    for inner in holes:
        p.loft(name+" cut edge",finish,[(front-gauge,inner),(front,inner)],reverse=True)


def vent_pattern(side):
    """Visible perforation runs in the top and bottom photographs, in local mm.

    Missing portions under the labels are deliberately left unpunched.
    Separate bank offsets retain the stagger, end notches and skipped punches.
    """
    top=side>0
    def run(x, start, count, step=5., skip=()):
        for i in range(count):
            if i not in skip:
                yield (x, start+i*step)
    if top:
        for start,count in [(13.,7),(53.,5),(103.,4)]:
            yield from run(-77.24,start,count)
        for x,n in [(-66.75,17),(-61.78,16),(-56.81,17)]:
            yield from run(x,33.+(2.5 if n==16 else 0),n)
        for i in range(3):
            yield from run(-33.58+i*4.97,33.+(i%2)*2.5,14)
        for i in range(5):
            yield from run(3.38+i*4.97,28.+(2.5 if i%2 else 0.),15,skip=(0,) if i>1 else ())
        yield from run(49.34,30.5,15,skip=(1,8,9,10))
        yield from run(54.31,33.,14,skip=(7,8,9,10))
        yield from run(59.28,30.5,15)
        for j in range(3):
            yield from ((4.1+5.*i+(2.5 if j%2 else 0),117.+5.*j) for i in range(7-j%2))
    else:
        for i in range(3):
            yield from run(-58.74+i*4.97,25.+2.5*(i%2),16-i%2,skip=() if i==0 else (8,9,10) if i==1 else (2,9,10,11))
        for i in range(5):
            yield from run(-21.13+i*4.97,25.+(2.5 if not i%2 else 0.),15+i%2)
        for i in range(3):
            yield from run(25.78+i*4.97,25.+(i%2)*2.5,16-i%2)
        for i in range(3):
            yield from run(58.44+i*4.97,11.5+(i%2)*2.5,21-i%2)
        for start,count in [(11.5,7),(51.5,5),(101.5,4)]:
            yield from run(76.7,start,count)
        for j in range(3):
            yield from ((-34.9+4.94*i+(2.47 if j%2 else 0),118.+j*4.91) for i in range(8-j%2))


def cover(side):
    p=cover_plane(side)
    name='Lid' if side>0 else 'Base'
    pts=rounded(0.,CASE.length*.5,CASE.width,CASE.length,1.1)
    vents=list(vent_pattern(side))
    holes=[circle(x,y,1.587,18) for x,y in vents]
    s=-side
    holes.extend([rounded(s*77.54,81.,3.22,7.2,.64),rounded(s*77.54,97.5,3.22,3.58,.64)])
    # Turned inlet edge with a dark interior. The perforations pass through
    # the sheet and reveal a separate shadow card instead of playback parts.
    p.flat(name,"zinc",pts,0.,holes)
    p.flat(name,"plate",pts,-CASE.gauge,holes,reverse=True)
    p.loft(name+" bend","fold",[(-CASE.gauge,pts),(0.,pts)])
    for h in holes[-2:]:
        p.loft(name+" notch","gunmetal",[(0.,h),(-CASE.gauge,h)])
    for (x,y),h in zip(vents,holes[:-2],strict=True):
        p.loft(name+" vent","plate",[(0.,h),(-.19,circle(x,y,1.41,18)),
               (-.61,circle(x,y,1.39,18)),(-CASE.gauge,h)])
    p.flat(name+" interior shadow","rimDark",rounded(0.,65.7,159.7,129.1,1.37),-3.81)
    # Long stiffening ribs stop before the corner vents.
    for x,a,b in [(s*72.25,5.3,118.47),(-s*72.,5.23,123.)]:
        p.key(name+" press line","fold",x,(a+b)*.5,1.91,b-a,.91,-.32,.62,.7)
    for x,a,b in [(s*55.9,123.,124.95),(-s*55.9,123.,124.95)]:
        p.key(name+" press line","fold",x,(a+b)*.5,29.6,b-a,.94,-.26,.61,.7)
    if side>0:
        for x,size in [(-45.,51.21),(36.54,49.6)]:
            p.key("Unmarked label","paper",x,16.07,size,28.5,2.12,-.13,.22,.13)
    return p.surfaces


def sides():
    for s in (1,-1):
        p=side_plane(s)
        mid=s*CASE.length/2
        p.key("Side panel","plate",mid,0.,CASE.length-.32,CASE.height-1.04,1.14,-1.26,.13,.42)
        for y in (-43.18,43.18):
            sections=[(1.7,131.)] if s>0 else [(2.,45.05),(50.,77.65),(102.,130.84)]
            for x0,x1 in sections:
                p.key("Cover fold","fold",s*(x0+x1)*.5,y,x1-x0,7.69,1.11,-.17,.87,.32)
                for x in (13.41,49.46,85.51,121.56) if s>0 else ((x0+x1)*.5,):
                    p.key("Catch recess","gunmetal",s*x,y,4.25,1.98,.47,.69,1.06,.13)
                    p.key("Catch tongue","zinc",s*x,y+.28,3.56,1.52,.47,.98,1.48,.15)
        for y in (-31.21,-11.27,11.27,31.21):
            p.key("Front notch","extrusion",s*1.61,y,3.97,2.72,1.16,-.18,.35,.16)
        if s>0:
            # Only the part number identifies the study. No copied barcode,
            # inspection marks, dates, individual serial or donor information.
            p.key("Inventory label","paper",103.19,0.,35.6,69.8,1.63,-.11,.36,.19)
            label=p.offset(103.19,0.,.38,-90)
            for text,x,y,h in [("DELCO ELECTRONICS",-6.81,7.,3.1),("09375624",-16.52,1.47,4.37),("REFERENCE STUDY",-10.51,-11.16,1.92)]:
                label.print(text,x,y,.17,h,.65,"inscription",.17)
            label.stroke("Label rule","inscription",[(-29.6,-6.65),(29.6,-6.65)],.17,.28)
        yield from p.surfaces


def fastener_mark(p,x,y,d,r=2.49,finish="yellow"):
    """Surface impression only. No thread, wrench size or mating feature."""
    p.revolve("Fastener impression",finish,x,y,
              [(d-.35,r),(d+.11,r),(d+.68,r*.86),(d+.89,r*.76),(d+.88,r*.27)],28)
    p.flat("Drive shadow","gunmetal",circle(x,y,r*.276,28),d+.9)
    for a in (0.,90.):
        p.offset(x,y,d,a).key("Drive shadow","gunmetal",0.,0.,r*1.14,.46,.17,.78,1.0,.07)


def heatsink():
    p=side_plane(-1)
    p.key("Thermal plate","extrusion",-65.87,0.,130.48,78.15,1.43,-.02,1.68,.61)
    # Groups of 8, 4 and 5 fins break around the visible screw lands.
    for start,step,count in [(11.86,4.34,8),(57.16,5.57,4),(94.39,5.43,5)]:
        for i in range(count):
            x=-(start+i*step)
            p.key("Vertical fin","oxide",x,0.,1.21,77.66,.49,1.62,9.29,.36)
    for x,y,finish in [(-5.82,-32.33,"yellow"),(-118.7,32.33,"yellow"),
        (-52.,-6.15,"zinc"),(-81.66,-6.15,"zinc"),(-121.49,-6.15,"zinc")]:
        fastener_mark(p,x,y,1.68,2.63,finish)
    for x,y in [(-49.7,-31.7),(-115.86,-31.85),(-117.55,20.13)]:
        p.revolve("Cooling rib recess","oxide",x,y,[(1.68,2.61),(2.04,2.44),(1.82,1.68)],32)
        p.flat("Cooling rib recess","blackout",circle(x,y,1.76,32),1.79)
    return p.surfaces



# Rear-view coordinates, in the plane of the sheet.
DISHES=((-50.22,22.49,10.36),(33.54,21.3,10.36),(-68.75,-1.11,5.51),(-45.19,-1.14,5.51))
ANTENNA=(-57.08,-1.13)
POST=(-7.78,-25.79)
PORT=(35.37,-2.67)
CONTACTS=[(12.7+i*2.78,y) for i in range(16) for y in (1.57,-1.19)]


def rear_panel():
    p=back_plane()
    # An irregular cable opening with a taller top-left relief and a lower slot.
    opening=outline([[7.41,-12.2],[63.19,-12.2],[63.19,6.86],[20.65,6.86],[20.65,12.84],[7.41,12.84]],.44)
    apertures=[opening,rounded(35.4,-16.82,19.74,7.63,.33),circle(*ANTENNA,4.26,42)]
    apertures.extend([circle(x,y,r,42) for x,y,r in DISHES])
    # Stamped cantilever catches. The shadows have no implied mating part.
    catches=[(-30.48,15.52,13.39,12.84,1),(23.81,-30.37,9.41,7.68,-1),
             (47.13,-30.37,9.41,7.68,-1),(57.27,38.66,9.38,7.18,-1)]
    apertures.extend(rounded(x,y,w,h,min(h*.36,2.71)) for x,y,w,h,_ in catches)
    for x,y in [(-33.98,39.94),(33.95,39.94),(-33.17,-40.72),(38.4,-40.72)]:
        apertures.append(rounded(x,y,5.4,2.59,.36))
    sheet(p,"Rear wall","zinc",rounded(0.,0.,CASE.width-1.27,CASE.height-1.16,1.38),holes=apertures)
    p.flat("Cavity shadow","blackout",rounded(0.,0.,158.72,90.9,1.34),-10.16)
    for x,y,r in DISHES:
        p.revolve("Stamped recess","plate",x,y,[(0.,r),(.23,r-.6),(.17,r-1.04),(-.55,r-1.64),(-1.12,r-1.87),(-1.62,r-2.56)],42)
        p.flat("Recess floor","plate",circle(x,y,r-2.53,42),-1.62)
        fastener_mark(p,x,y,-1.62,2.35,"yellow")
    for x,y,w,h,s in catches:
        p.key("Return tab","plate",x,y-s*h*.44,w*.59,h*.54,.58,-1.54,.39,.34)
        p.key("Bent edge","fold",x,y-s*h*.16,w*.59,1.43,.52,-.73,.55,.51)
    for s in (-1,1):
        p.key("Rear cover lap","fold",0.,s*44.45,86.02,5.71,1.12,-.4,.99,.39)
        x,y=0.,s*41.31
        p.cap("Fold boss","fold",x,y,4.23,-.11,.99,.51,42)
        fastener_mark(p,x,y,.99,2.54)
        for a in (-1,1):
            p.key("Rear corner lap","fold",a*72.11,s*44.66,15.8,5.18,.78,-.26,.98,.42)
    fastener_mark(p,34.71,-26.8,.03,2.49)
    fastener_mark(p,-26.55,-9.38,.06,2.28,"fold")
    x,y=POST
    p.revolve("Post landing","gunmetal",x,y,[(-.31,9.03),(.38,8.71),(.44,7.23)],46)
    p.revolve("Post collar","post",x,y,[(0.,8.47),(1.,8.64),(3.,8.63),(3.63,7.64),(3.61,4.46)],6)
    p.revolve("Rear post","post",x,y,[(3.34,4.82),(4.89,4.77),(5.61,4.24),(10.76,4.23),
                                       (12.17,3.91),(15.43,1.96),(15.7,1.63)],42)
    p.flat("Rear post","post",circle(x,y,1.63,42),15.7)
    return p.surfaces


def connections():
    p=back_plane()
    # Black socket lining, keyed blue surround and 2 x 16 visible contact tips.
    # No pin assignments, latch dimensions, terminal family or wiring inferred.
    x,y=PORT
    p.key("Header shadow","blackout",x,y,55.03,18.94,.84,-10.88,-6.33,.73)
    def border(k):
        return outline([(9.74+k,-8.56+k),(9.74+k,-10.21+k),(14.81-k,-10.21+k),
            (14.81-k,-8.56+k),(52.52+k,-8.56+k),(52.52+k,-10.21+k),(57.73-k,-10.21+k),
            (57.73-k,-8.56+k),(59.97-k,-8.56+k),(59.97-k,6.16-k),(9.01+k,6.16-k),
            (9.01+k,-8.56+k)],.26)
    outer=border(0.)
    inner=rounded(34.48,-1.36,47.95,11.95,.63)
    sheet(p,"Keyed connector","socket",outer,front=-1.32,holes=[inner],gauge=5.16)
    p.loft("Socket lip","plug",[(-1.16,inner),(-1.43,rounded(34.48,-1.36,47.34,11.36,.57)),
                               (-5.57,rounded(34.48,-1.36,46.72,10.48,.55))])
    p.flat("Socket throat","rimDark",rounded(34.48,-1.36,46.76,10.49,.55),-5.56)
    for x,y in [(13.4,4.29),(31.7,4.31),(49.34,4.31),(57.12,-6.84)]:
        p.key("Locator","socket",x,y,1.78,2.58,.42,-6.12,-1.02,.24)
    for u,v in CONTACTS:
        p.key("Contact base","graphite",u,v,1.17,1.19,.27,-5.8,-5.09,.19)
        p.key("Contact tip","fold",u,v,.68,.59,.09,-5.39,-2.28,.11)
    x,y=ANTENNA
    p.revolve("Aerial inlet","gunmetal",x,y,[(0.,4.26),(.94,4.89),(1.42,4.41),(1.42,3.92),
                                          (.83,3.64),(-5.32,3.56)],42)
    p.revolve("Aerial liner","rimDark",x,y,[(-5.32,3.56),(-6.04,2.64),(-6.39,.92)],42)
    p.flat("Aerial aperture","blackout",circle(x,y,.97,32),-6.41)
    return p.surfaces


# Hole centres regularized from the two bracket close-ups, including the
# asymmetry of the brackets. These are estimated surface features only.
EAR_SLOTS = {
    -1:[(-99.21,21.54,9.38,6.26),(-99.21,7.58,9.38,6.26),(-99.21,-13.9,9.38,6.26)],
    1:[(96.12,6.91,5.91,5.91),(99.18,-2.41,8.76,5.8)],
}


def brackets():
    p=datum()
    ears={
        -1:rounded(-97.86,3.54,17.47,49.51,[.61,4.76,4.75,.61]),
        1:outline([(89.1,-7.83),(100.87,-7.83),(103.87,-6.17),(105.16,-3.38),
             (105.16,-1.52),(103.71,1.37),(100.96,3.11),(100.96,8.83),(99.11,11.46),
             (96.73,12.29),(89.1,12.29)],1.32)
    }
    for s,slots in EAR_SLOTS.items():
        holes=[rounded(x,y,w,h,.5*h,11) for x,y,w,h in slots]
        sheet(p,"Left flange" if s<0 else "Right flange","zinc",ears[s],-12.36,holes,1.06)
        h,cy=(47.56,3.54) if s<0 else (19.37,2.23)
        p.key("Folded lug","fold",s*88.99,cy,1.32,h,.41,-16.82,-12.36,.38)
        p.key("Ear return","plate",s*84.77,cy,9.4,h,.71,-17.29,-16.04,.36)
    return p.surfaces


def front_bridge():
    p=datum()
    p.key("Backing rim","zinc",0.,0.,178.33,99.71,1.71,-17.07,-11.67,.53)
    p.key("Stamped apron","plate",0.,0.,173.7,97.3,1.24,-17.82,-16.82,.34)
    for s in (-1,1):
        for x in (-59.,59.):
            p.key("Lid tang","keyedge",x,s*50.47,11.49,2.78,.81,-11.56,2.38,.62)
            p.key("Top catch","plate",x,s*51.38,7.28,1.75,.74,-9.04,-.78,.48)
        p.key("Edge catch","plate",s*90.77,4.12,1.47,11.31,.61,-8.13,1.82,.66)
        for y in (-31.,31.):
            p.key("Side tang","keyedge",s*91.2,y,2.32,11.52,.84,-11.94,3.27,.43)
            p.key("Side catch","fold",s*92.33,y,1.43,6.62,.51,-7.86,1.16,.54)
    return p.surfaces


def service_face():
    """Reuse the control masters. Substitute the exposed, square-edged rim."""
    p=stack.panel()
    p.key("Bare receiver rim","keyedge",0.,-29.,183.5,104.3,.94,-11.8,4.31,.59)
    p.key("Bare fascia","graphite",0.,-29.,183.22,104.04,1.03,2.07,6.18,.62)
    stack.tuner(p,removed=True)
    stack.disc(p)
    stack.audio_settings(p)
    stack.cassette(p)
    # Match the unpowered inspection view. No sample illumination on the bench.
    for obj in p.surfaces:
        if obj.finish in ("amberText","clockOnly","phosphor","frequencyOnly"):
            obj.finish="ghost"
    return p.surfaces


def components():
    yield "radio",service_face()
    yield "apron",front_bridge()
    yield "ears",brackets()
    yield "sides",list(sides())
    yield "sink",heatsink()
    yield "lid",cover(1)
    yield "base",cover(-1)
    yield "rear",rear_panel()
    yield "plugs",connections()
