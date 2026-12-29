"""1995 US Supercharged coupe, CD-only option. Independent visible surfaces.

Use the 1997 local face frame for comparison only. The recessed dash, separate
shafts and five memories are different parts. No installation depth, plug or
bracket can be inferred. See docs/riviera-cabin.md for the specific photographs.
"""

import numpy as np

from .stack import arrow, demist, fan, panel
from .surfaces import circle, rounded
from .typeface import numeric


def surround(p):
    """A moulded, trim-coloured double recess, without the later wood insert."""
    # The separator lip and the rolled returns are continuous across the openings.
    holes = []
    for y,h,depth in ((53.,49.6,20.6),(-29.,85.2,15.7)):
        def edge(delta):
            return rounded(0.,y,184.5+2*delta,h+2*delta,3.25+delta,10)
        holes.append(edge(6.76))
        p.loft("Funnel", "insert", [(0.5,edge(6.76)),(.18,edge(5.35)),(-.54,edge(4.72)),
                                     (-2.17,edge(4.12)),(-depth+3.2,edge(.57)),(-depth,edge(0.))])
        # Continue the reveal behind the radio rather than filling the
        # aperture through the middle of the return. This is a dark baffle
        # for the visual recess, independent of real installation depth.
        back=depth+7.85
        p.loft("Shadow wall","blackout",[(-depth,edge(0.)),(-back,edge(0.))])
        p.flat("Dark reveal","blackout",edge(0.),-back)
    outside=rounded(0,0,206.,185.,[5,5,8,8],10)
    p.flat("Moulded panel","insert",outside,.5,holes)
    p.loft("Trim return","insert",[(-17.,rounded(0,0,207.,186.,[5,5,8,8],10)),
                                   (-1.76,rounded(0,0,208.,187.,[5,5,8,8],10)),(.5,outside)])


def piano(p,name,x,y,w,h,legend=None,size=2.32,finish="ivory",d=6.53):
    p.key(name+" well","blackout",x,y,w+.83,h+.74,1.54,1.,2.52,.41)
    if name in ('PWR','SET','RCL','Seek','Eject','ST-PL','TRAK') or name.startswith(("Station ", "Player ")):
        # A broad cylindrical highlight runs across the original gloss keys.
        # Narrow the return more vertically than laterally, leaving the central
        # printing pad almost flat. Each ring shares its perimeter tangents.
        section=[(2.11,.11,.14),(d-2.05,0.,0.),(d-1.1,.1,.29),
                 (d-.52,.34,.96),(d-.19,.61,1.61),(d-.04,.93,2.16),(d,1.19,2.58)]
        rings=[(z,rounded(x,y,w-2*s,h-2*t,max(.21,1.29-s),7)) for z,s,t in section]
        p.loft(name,"pianoBlack",rings)
        p.flat(name,"pianoBlack",rings[-1][1],d)
    else:
        p.key(name,"lensTrim",x,y,w,h,1.39,2.11,d,1.12)
    if legend:
        p.print(legend,x,y,d+.19,size,.67,finish,.146)
    return d+.19


def dual_shaft(p,x,y,volume):
    """Concentric balance and fade selectors. Their white indices are at twelve."""
    name="Volume" if volume else "Tuning"
    p.cap(name+" aperture","blackout",x,y,11.05,1.8,2.66,.56)
    p.revolve(name+" thumbwheel","keyedge",x,y,
              [(2.2,10.6),(3.5,11.1),(5.7,10.97),(6.85,10.41),(7.42,9.5),(7.31,5.59)],64)
    p.key(name+" balance tab","keyedge",x,y+10.27,6.12,6.76,1.83,2.29,6.45,1.17)
    p.key(name+" index","ivory",x,y+11.93,1.34,3.38,.44,6.29,6.77,.19)
    # The tune knob is narrower, with a longer collar and a domed end.
    r,tip=(9.62,14.4) if volume else (8.36,20.15)
    p.revolve(name+" grip","rimDark",x,y,
              [(6.74,r-.61),(7.27,r),(tip-1.36,r),(tip-.67,r-.18),
               (tip-.19,r-.6),(tip,r-.99),(tip-.14,r-1.47),(tip-.53,r-1.83)],84)
    for t in np.linspace(0.,360.,92,endpoint=False):
        a=np.radians(t)
        rib=p.offset(x+np.sin(a)*r,y+np.cos(a)*r,0,-t)
        rib.key(name+" knurl","keyedge",0.,0.,.34,.37,.15,7.48,tip-1.52,.16)
    depth=.79 if volume else 2.35
    radius=r-1.4
    end=[(tip-.51,radius-.03),(tip-.08,radius)]
    end.extend((tip+depth*np.sin(t),radius*np.cos(t)) for t in np.linspace(0.,1.49,14))
    p.revolve(name+" cap","keyedge",x,y,end,76)
    p.flat(name+" cap","keyedge",circle(x,y,end[-1][1],76),end[-1][0])
    for s,letter in zip((-1,1),("L","R") if volume else ("R","F"),strict=True):
        p.print(letter,x+s*7.75,y+12.82,2.36,2.15,.7)
        shape=np.array([[0,1.61],[-1.19,.65],[-1.89,.65],[-1.89,-.65],[-1.19,-.65],[0,-1.61]])
        p.stroke(name+" speaker","ivory",shape*[s,1.]+[x+s*11.08,y+12.82],2.39,.35,True)
    text="MUTE" if volume else "BAND"
    p.print(text,x-7.5,y-14.6,2.37,2.17,.7)
    p.stroke(name+" push","ivory",[(x-15.,y-15.69),(x-12.4,y-15.69)],2.4,.44)
    p.flat(name+" pushed","ivory",rounded(x-13.71,y-14.93,1.99,.73,.12),2.41)
    p.stroke(name+" push","ivory",[(x-14.64,y-15.1),(x-14.64,y-14.22),(x-12.82,y-14.22),(x-12.82,y-15.1)],2.4,.35)
    p.cap(name+" pointer","ivory",x+2.73,y-14.52,.91,2.13,2.41,.04,24)
    p.print("VOL" if volume else "TUNE",x+8.5,y-14.6,2.36,2.24,.76)


def lens(p):
    p.key("Clock display","lensBlack",50.05,20.88,72.,34.56,2.1,1.58,2.57,.47)
    numeric(p,"10:18",43.96,25.,2.82,7.73,.51)
    for name,x,y,size in [("CD",70.11,26.4,2.56),("COMP",68.34,20.53,2.53),("VOL",33.85,16.38,2.21)]:
        p.print(name,x,y,2.8,size,.8,"phosphor",.186)
    for x in np.linspace(31.79,70.13,15):
        p.flat("Volume scale","phosphor",rounded(x,11.81,2.24,.57,.21,4),2.8)
    arrow(p,31.79,13.78,2.81,1.91,-1,"phosphor")
    p.stroke("Delco badge","dimmer",rounded(23.68,8.91,11.33,3.8,.27),2.81,.22,True)
    p.print("DELCO",23.68,8.91,2.82,1.96,.69,"dimmer",.16)
    p.print("DISC",77.39,9.51,2.79,2.77,.79,"dimmer",.17)
    p.print("COMPACT",77.39,11.76,2.79,.92,.78,"dimmer",.17)
    p.print("DIGITAL AUDIO",77.39,7.21,2.8,.96,.54,"dimmer",.17)
    p.stroke("Security badge","dimmer",rounded(75.07,1.38,21.74,3.54,1.29),2.28,.3,True)
    p.print("DELCO-LOC II",75.07,1.38,2.33,1.69,.68,"ivory",.16)


def receiver(face):
    """Shared early escutcheon, concentric dials, power stack and tone keys."""
    p=face.offset(0.,-29.,-12.62)
    p.key("Receiver body","keyedge",0,0,183.,84.,3.6,-9.4,1.96,1.44)
    p.key("Front escutcheon","graphite",0,0,182.41,83.1,3.1,1.31,2.09,.32)
    for y,vol in [(19.,True),(-23.41,False)]:dual_shaft(p,-73.,y,vol)
    p.key("Power bank","keyedge",-48.,19.98,18.7,34.55,2.89,1.,2.17,.45)
    for i,text in enumerate(("PWR","SET","RCL")):
        piano(p,text,-48.,31.43-i*11.52,14.77,7.84,text,2.42,"amberText" if i==0 else "ivory")
    p.key("Tone well","keyedge",-11.44,19.89,37.16,34.77,2.48,1.4,2.4,.44)
    for x,label in [(-21.04,"BASS"),(-1.95,"TREB")]:
        piano(p,label,x,19.91,13.89,7.1,label,2.53,d=5.19)
        for side in (-1,1):
            y=19.91+side*9.73
            z=piano(p,label+" switch",x,y,13.89,11.57,d=6.27)
            arrow(p,x,y,z,6.16,side,"ivory")
    return p


def radio(face):
    """CD-only head, recognisable by its lower slot and the ST-PL control."""
    p=receiver(face)
    lens(p)
    p.key("CD bezel","blackout",17.14,-21.5,145.32,36.67,3.1,1.5,3.56,1.08)
    throat=rounded(27.7,-11.4,121.5,8.58,1.03)
    p.key("CD face","graphite",17.14,-21.5,144.11,35.36,2.3,3.06,4.52,.63,[throat])
    p.loft("Disc lip","keyedge",[(4.52,throat),(4.14,rounded(27.7,-11.4,120.3,6.06,.94)),
        (3.63,rounded(27.7,-11.4,119.9,4.86,.86))])
    p.flat("Disc throat","blackout",rounded(27.7,-11.4,120.,4.92,.84),3.67)
    for side in (-1,1):
        p.key("Felt lip","rimDark",27.7,-11.4+side*1.42,119.71,1.7,.23,3.64,3.97,.14)
    for s in (-1,1):
        p.key("Slot ends","satinEdge",27.7+s*60.,-11.4,1.06,2.86,.24,4.14,4.74,.15)
    bank=p.offset(0,0,2.46)
    piano(bank,"Eject",-47.,-11.45,13.1,7.8,"EJCT",2.09,d=5.37)
    bank.key("Key captions","softkey",17.36,-22.71,142.15,7.7,.97,2.02,2.53,.21)
    for i,label in enumerate(("ST-PL",None,"COMP","RDM","REV","FWD","SCAN")):
        x=-47.27+i*16.13
        d=piano(bank,"Station "+str(i),x,-33.29,13.66,8.5,
            None if not i else "SCAN" if i==6 else str(i),2.58 if i<6 else 2.06,d=6.01)
        if label:bank.print(label,x,-22.64,2.73,2.24,.72)
        if not i:bank.flat("Stop mark","ivory",rounded(x,-33.29,2.31,2.31,.22),d)
    d=piano(bank,"Seek",73.32,-33.29,28.04,8.54,"SEEK",2.23,d=5.9)
    for s in (-1,1):
        bank.print("PREV" if s<0 else "NEXT",73.32+s*6.95,-22.64,2.73,2.1,.7)
        arrow(bank.offset(73.32+s*9.4,-33.29,0.,-90*s),0,0,d,3.53,1,"ivory")


def climate(face):
    p=face.offset(0.,53.,-18.51)
    p.key("Climate return","keyedge",0,0,183.,48.4,3.14,-8.79,1.6,1.24)
    p.key("Control panel","graphite",0,0,182.,47.5,2.96,1.27,2.11,.39)
    p.key("Readout","lensBlack",-56.93,7.52,59.98,20.8,1.74,1.8,2.6,.38)
    numeric(p,"59",-54.75,8.24,2.86,7.38,.53)
    p.print("F",-46.83,8.42,2.87,2.11,.73,"phosphor")
    p.print("OUTSIDE",-54.9,1.61,2.85,2.,.72,"phosphor")
    p.print("AUTO",-38.6,8.88,2.84,2.09,.74,"phosphor")
    p.print("FAN",-38.6,5.43,2.85,1.85,.73,"phosphor")
    p.stroke("Air distribution","phosphor",np.array([(-75.9,4.11),(-75.9,6.42),(-73.48,6.5),(-70.88,9.54),(-66.2,9.63),(-63.9,6.46),(-61.79,6.29),(-61.65,4.17)]),2.84,.63)
    p.stroke("Flow","phosphor",[(-74.63,4.67),(-70.9,5.11),(-66.47,5.13),(-62.72,4.48)],2.84,.75)
    p.print("ELECTRONIC",38.52,12.31,2.39,2.9,.64)
    p.print("CLIMATE CONTROL",38.52,7.94,2.38,2.9,.64)
    piano(p,"Passenger zone",80.98,10.4,16.4,12.82,d=5.7)
    for word,y in [("PASS",12.4),("ZONE",8.4)]:p.print(word,80.98,y,5.92,2.42,.64)
    # The second lit indicator is above BLEND. The other lenses are visible
    # unlit in the oblique, power-off photograph.
    for x in (6.1,24.81,43.55,62.24,80.99):
        p.cap("Mode lens", "amberText" if x==62.24 else "dialRing",x,-2.59,1.23,2.,2.63,.14,32)
    p.cap("Passenger lamp","amberText",62.24,17.62,1.23,2.,2.63,.14,32)
    y=-14.16
    for x,label in [(-78.33,"OFF"),(-31.42,"AUTO"),(6.1,"BI-LEVEL"),(24.81,"ECON"),(43.55,"HTR"),(62.24,"BLEND"),(80.99,"DEF")]:
        d=piano(p,label,x,y,17.78,13.29,d=5.82)
        if label=="DEF":demist(p,x,y+2.1,d,True)
        if label=="BI-LEVEL":p.print("BI-",x,y+2.1,d,2.38,.69)
        p.print("LEVEL" if label=="BI-LEVEL" else label,x,y-2.33 if label in ("DEF","BI-LEVEL") else y-1.78,d,2.38,.69)
    d=piano(p,"Fan rocker",-54.94,y,27.35,13.29,d=5.82)
    p.print("FAN",-54.94,y+3.02,d,2.45,.76)
    fan(p,-54.94,y-2.16,d,1.97,"ivory")
    d=piano(p,"Temperature rocker",-12.69,-1.83,17.63,37.32,d=6.1)
    for i,c in enumerate("TEMP"):
        p.print(c,-12.69,4.04-i*3.87,d,2.59,.78)
    for s in [-1,1]:
        arrow(p,-12.69,-1.83+12.63*s,d,5.42,s,"ivory")
        arrow(p,-54.94+s*8.,y-2.34,6.01,4.64,s,"ivory")


def components():
    for key,build in [("bezel",surround),("radio",radio),("climate",climate)]:
        p=panel()
        build(p)
        yield key,p.surfaces
