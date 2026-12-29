"""Recessed 1997 US instrument faces. Markings are visual estimates, with the
existing instrument centres, cowl profiles and steering column as datums.
"""

import numpy as np
import shapely as sh

from .dial_numbers import dial_number

from .surfaces import Face, circle, rounded
from .typeface import numeric


def polar(deg, radius):
    a = np.radians(deg)
    return np.array([-np.cos(a), np.sin(a)]).T * np.asarray(radius)[..., None]


def sector(p, name, mat, start, end, r, w, h):
    t = np.linspace(start, end, max(3, int(abs(end - start) * 0.73)))
    path = np.vstack((polar(t, r), polar(t[::-1], r - w)))
    p.flat(name, mat, path, h)


def ticks(p, angles, major, r, short, long, width, h):
    for i, angle in enumerate(angles):
        is_major = i % major == 0
        length = long if is_major else short
        # Straight-ended ink marks, with slightly narrower roots.
        a = np.radians(angle)
        dr = np.array([-np.cos(a),np.sin(a)])
        dw = np.array([np.sin(a),np.cos(a)]) * width * (0.76 if is_major else 0.5)
        p.flat("Index" if is_major else "Graduations","ivory",
               [dr*r-dw,dr*r+dw,dr*(r-length)+.93*dw,dr*(r-length)-.93*dw],h)


def pointer(p, angle, r, scale):
    spindle = .114*r if scale==1.0 else .183*r
    p.cap("Spindle", "rimDark", 0, 0, spindle, 0.61, 2.39, 0.44, 60)
    p.revolve("Spindle rim","keyedge",0,0,[(2.12,spindle),(2.31,spindle*.99),(2.42,spindle*.946)],60)
    arm = p.offset(0, 0, 0, -angle)
    tip=r*(.563 if scale==1.0 else .478)
    shoulder=3.27*scale
    arm.key("Counterweight","keyedge",0,0,spindle*1.89,shoulder,0.47,2.39,3.46,.24)
    arm.flat("Blade shadow","rimDark",np.array([
        [-tip,0],[-tip*.44,1.41],[2.,1.54],[2.,-1.54],[-tip*.44,-1.41]])*[1.,scale],3.52)
    bevel=np.array([
        [-tip,0.],[-tip+.13,.46],[-tip+.6,.61],[-7.,1.06],[-3.,1.09],[-2.47,.78],
        [-2.3,0.],[-2.47,-.78],[-3.,-1.09],[-7.,-1.06],[-tip+.6,-.61],[-tip+.13,-.46]
    ])*[1.,scale]
    arm.loft("Pointer edge","dimmer",[(3.51,bevel),(3.89,bevel+[.18,0.])])
    arm.flat("Pointer","ivory",bevel+[.18,0.],3.89)


def speed_face(p,r):
    # The first printed tick is at 5 mph. The numeric legend begins at 10.
    # These are angles of the printed scale, not a sender calibration.
    def angle(mph):
        return -20.+(mph-5.)*255./115.

    ticks(p,angle(np.arange(5,121)),5,r*.57,3.65,5.17,.396,.87)
    text_angles=(-5.,14.,33.,54.,78.,102.,126.,147.,166.,185.,205.,226.)
    for mph,theta in zip(range(10,121,10),text_angles,strict=True):
        x,y=polar(theta,.719*r)
        dial_number(p,mph,x,y,.41,6.85,.948 if mph<100 else .879,name="MPH")

    # The secondary labels sit inside a separate arc of dots. Keep a single
    # physical scale and transform the metric values with the exact mile.
    for k in range(10,191,10):
        theta=angle(k/1.609344)
        x,y=polar(theta,.421*r)
        p.flat("Metric index","metric",circle(x,y,.407,12),.89)
        if not k%20:
            x,y=polar(theta,.351*r)
            dial_number(p,k,x,y,.87,2.43,.86,"metric","km/h")
    p.print("MPH",-17.42,-12.97,.88,2.54,.896,weight=.133)
    p.print("km/h",-5.76,-12.97,.88,2.57,.79,"metric",.135)
    pointer(p,-24.,r,1.)


def tach_face(p,r):
    ticks(p,np.linspace(-20.,235.,71),5,r*.57,3.8,5.27,.473,.84)
    for i,t in enumerate((-16.,16.,52.,90.,126.,161.,198.,234.)):
        dial_number(p,i,*polar(t,.708*r),.41,7.23,name="RPM")
    # Three slanted amber strokes are clipped to an annular sector.
    t=np.linspace(188.0,198.,18)
    mask=sh.Polygon(np.vstack([polar(t,.484*r),polar(t[::-1],.404*r)]))
    centre=polar(193.,.445*r)
    for shift in (-2.55,0.,2.55):
        line=sh.LineString(centre+np.array([[-6.+shift,-6.],[6.+shift,6.]]))
        p.flat("Hatched band","dialAmber",sh.intersection(mask,line.buffer(.63)),.94)
    sector(p,"Red band","redline",199.1,235.,r*.484,r*.08,.93)
    p.print("RPM X 1000",-12.97,-12.60,.91,2.6,.93,weight=.145)
    # The high-beam symbol and turn arrows are unlit in the parked study.
    arc=np.linspace(-np.pi/2,np.pi/2,21)
    beam=np.column_stack([1.18+3.45*np.cos(arc),19.77+2.62*np.sin(arc)])
    p.stroke("High beam","mask",np.vstack([[-.031,17.15],beam,[-.031,22.39]]),.9,.45,True)
    for i in range(5):
        p.stroke("Rays","mask",[(-4.09,17.58+1.099*i),(-.84,17.58+1.099*i)],.9,.45)
    for s in (-1,1):
        p.stroke("Indicator","dialInk",
                np.array([[-3.,1.52],[0.,1.52],[0.,3.37],[3.51,0.],[0.,-3.37],[0.,-1.52],[-3.,-1.52]])
                *[s,1]+[s*14.25,43.36],.49,.58,True)
    pointer(p,-20.,r,1.)


def readout(p,speed):
    x,y=-16.36,-29.72
    p.key("Readout", "rimDark", x,y,40.24,16.49,1.77,.21,1.12,.28)
    p.key("Filter", "lensBlack", x,y,39.47,15.92,1.54,1.0,1.46,.22)
    if speed:
        for i,c in enumerate("PRND321"):
            cx=(-32.04,-26.53,-21.02,-14.55,-8.08,-2.96,1.98)[i]
            p.print(c,cx,-26.3,1.73,3.27 if i!=3 else 2.97,.96 if c!="1" else .69,"phosphor",.211)
            p.flat("Selector telltales","phosphor" if i==0 else "ghost",
                   rounded(cx,-32.34,2.26,3.43,.48,5),1.72)
        p.stroke("Overdrive","phosphor",rounded(-14.55,-26.31,5.43,6.05,.91),1.72,.56,True)
    else:
        p.print("TRIP",-26.32,-26.24,1.75,2.03,.9,"phosphor",.145)
        p.print("MILES",-25.86,-33.39,1.75,2.04,.86,"phosphor",.141)
        numeric(p,"0.0",-6.74,-26.33,1.71,4.56,.561)
        for i in range(6):
            p.stroke("Unlit odometer","ghost",
                     rounded(-16.98+3.31*i,-33.39,2.55,4.36,.39),1.72,.27,True)


def major_gauge(p,r,speed):
    p.cap("Outside ring","dialRing",0,0,r*.94,-1.,.2,.25,144)
    p.cap("Dial","dialInk",0,0,r*.586,.02,.59,.26,144)
    p.revolve("Raised dial lip","rimDark",0,0,[(.14,.597*r),(.73,.591*r),(.69,.583*r)],144)
    if speed:
        speed_face(p,r)
    else:
        tach_face(p,r)
    readout(p,speed)


def small_gauge(p,r,fuel):
    p.cap("Outer scale","dialRing",0,0, .94*r,-1.0,.23,.31,96)
    p.cap("Scale","dialInk",0,0,.616*r,.08,.43,.23,96)
    p.revolve("Scale bevel","rimDark",0,0,[(.22,.64*r),(.64,.62*r),(.48,.615*r)],96)
    ticks(p,np.linspace(28.,152.,17),4, .57*r,3.17,4.94,.48,.72)
    if fuel:
        for theta,text in zip((0,90,180),("E","1/2","F"),strict=True):
            p.print(text,*polar(theta,19.65),.68,3.15,.78,weight=.161)
        sector(p,"Reserve","dialAmber",28.,46.,11.45,2.98,.72)
        p.stroke("Pump pictogram","ivory",rounded(13.11,14.94,3.35,5.52,.41),.69,.47,True)
        p.stroke("Pump hose","ivory",[(14.96,15.4),(15.79,14.63),(15.79,13.),(16.98,13.),
                                          (16.98,16.),(15.93,17.19)],.69,.46)
        p.stroke("Pump window","ivory",[(11.52,15.54),(14.86,15.54)],.68,.44)
        p.stroke("Pump base","ivory",[(10.98,12.07),(15.22,12.07)],.69,.53)
    else:
        sector(p,"Hot band","redline",121.,152.,11.43,3.2,.73)
        for t,q in zip((0,90,180),(100,200,260),strict=True):
            dial_number(p,q,*polar(t,19.65 if t==90 else 18.95),.67,3.33,.887)
        p.stroke("Thermometer","dimmer",[(-14.49,13.85),(-14.49,18.07)],.71,.61)
        for i in range(3):
            p.stroke("Temperature","dimmer",[(-14.39,15.01+i),(-13.04,15.01+i)],.71,.39)
        p.flat("Thermometer bulb","dimmer",circle(-14.49,13.98,.65,18),.71)
        x=np.linspace(-17.31,-11.54,28)
        for i in range(2):
            p.stroke("Coolant","dimmer",np.column_stack([x,11.95+i*1.07+.23*np.sin(3.1*x)]),.71,.38)
    p.print("FUEL" if fuel else "TEMP",0,-11.12,.68,3.21,.88,weight=.146)
    pointer(p,90 if fuel else 7,r,.67)


def warning(p, r, driver):
    # Lamp masks in the unlit state.
    p.cap("Warnings", "rimDark", 0, 0, 0.96 * r, -1.0, 0.13, 0.31, 72)
    p.cap("Message centre", "dialInk", 0, 0, 17.84, 0.24, 0.5, 0.04, 72)
    p.stroke("Dividers", "dimmer", circle(0, 0, 17.94), 0.77, 0.34, True)
    p.stroke("Dividers", "dimmer", [(-17.95, 0), (17.95, 0)], 0.77, 0.34)
    p.stroke("Dividers", "dimmer", [(0, 0), (0, -17.95)], 0.77, 0.34)
    p.print("ANTI-LOCK" if driver else "AIR BAG", 0, 3.9, 0.74, 2.8, 0.69, "dimmer", 0.152)
    if driver:
        p.print("ABS", 0, 10.0, 0.71, 3.0, 0.69, "dimmer")
        p.stroke("ABS", "dimmer", circle(0, 10.0, 5.07), 0.74, 0.39, True)
        p.stroke("Battery", "dimmer", rounded(7.43, -6.0, 8.18, 6.02, 0.24), 0.73, 0.67, True)
        p.print("-+", 7.43, -6.0, 0.73, 2.25, 0.78, "dimmer")
        p.stroke(
            "Oil",
            "dimmer",
            [(-12, -4), (-4, -4), (-5, -8), (-10, -8), (-12, -5), (-16, -4), (-13, -4)],
            0.74,
            0.66,
            True,
        )
    else:
        for cx, cy, rad in [(-2, 12, 1.71), (3.7, 11, 3.53), (-7, -4, 1.16)]:
            p.cap("Icons", "dimmer", cx, cy, rad, 0.52, 0.78, 0.1, 22)
        for path in [
            [(-4, 10), (-2, 7.2), (1, 7.2), (3, 5.82)],
            [(-7, -7), (-7, -9), (-9, -12)],
            [(-7, -10), (-5, -12)],
            [(-10, -9), (-4, -5)],
        ]:
            p.stroke("Icons", "dimmer", path, 0.76, 1.03)
        for r in [4.77, 2.79]:
            p.stroke(
                "Hazard",
                "dimmer",
                np.array([[-0.91, -0.6], [0.91, -0.6], [0, 0.96]]) * r + [7.87, -6.4],
                0.78,
                0.58,
                True,
            )


def gauge(kind, origin, normal, right, up, r):
    big = kind in ("Road speed", "Tachometer")
    depth = r * (0.43 if big else 0.605)
    face = Face(origin - depth * normal, right, up, normal)
    if big:
        major_gauge(face, r, kind == "Road speed")
    elif kind in ("Coolant", "Fuel"):
        small_gauge(face, r, kind == "Fuel")
    elif kind in ("Messages", "Restraints"):
        warning(face, r, kind == "Messages")
    else:
        raise ValueError(kind)
    return face.surfaces
