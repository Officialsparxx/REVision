"""1995 US Supercharged example with in-dash cassette and console single CD.

Shared early controls, face registration and photographs are documented in
docs/riviera-cabin.md. Only the exposed face is represented. A pocket, wiring
or chassis behind the face would need independent evidence.
"""

import numpy as np

from . import early
from .panel import media_plane
from .stack import arrow, panel
from .surfaces import rounded
from .typeface import numeric


def emblem(p,x,y,z):
    p.stroke("Delco frame","dimmer",rounded(x,y,11.32,3.78,.24),z,.24,True)
    p.print("DELCO",x,y,z+.02,2.04,.66,"dimmer",.16)


def readout(p):
    p.key("Clock display","lensBlack",54.01,21.96,70.86,34.82,2.05,1.58,2.57,.58)
    numeric(p,"11:32",44.16,26.19,2.82,7.73,.52)
    p.print("ST",63.66,28.91,2.8,2.65,.73,"phosphor",.169)
    p.cap("Indicator", "amberText", 23.45,29.84,1.02,2.34,2.83,.19,32)
    p.print("VOL",29.,20.16,2.81,2.13,.74,"phosphor",.17)
    for i,x in enumerate(np.linspace(30.15,70.03,15)):
        p.flat("Volume scale","phosphor",rounded(x,15.61,2.35,.58,.2,4),2.81)
        if i%2==0:
            arrow(p,x,17.63,2.81,1.89,-1,"phosphor" if i<5 else "ghost")
    emblem(p,29.93,9.12,2.81)


def tape_door(p):
    # Aperture, rolled lip, shallow returns and separate spring door.
    x,y=38.55,-6.98
    p.key("Tape well","blackout",x,y,98.71,15.13,1.58,1.83,2.79,.34)
    well=rounded(x,y,95.65,12.78,1.03)
    p.key("Tape bezel","keyedge",x,y,99.1,15.55,1.59,2.26,4.56,.6,[well])
    p.loft("Lip return","lensTrim",[(4.56,well),(4.05,rounded(x,y,94.29,11.53,.88)),
         (2.73,rounded(x,y,93.51,11.22,.56))])
    for s in (-1,1):
        p.key("Metal door stop","satinEdge",x+s*44.21,y,2.26,10.69,.72,2.51,4.33,.24)
        p.key("Door spring","dimmer",x+s*43.77,y,1.19,8.51,.41,4.01,4.56,.25)
    p.key("Cassette flap","radial",x,y,84.64,10.67,.71,2.88,4.1,.38)
    p.key("Flap highlight","satinEdge",x,y+4.48,82.94,.39,.16,4.,4.31,.09)
    p.print("AUTO REVERSE",x,y+1.85,4.28,2.37,.83,"ivory",.153)
    for side in (-1,1):
        t=np.linspace(-np.pi/2,np.pi/2,19)
        edge=np.column_stack([np.cos(t)*1.13-1.27,np.sin(t)*1.28])
        p.stroke("Noise reduction mark","dimmer",edge*[side,1]+[x-5.6,y-1.96],4.32,.34,True)
    p.print("DOLBY NR",x+2.95,y-1.96,4.29,1.73,.65,"dimmer",.161)


def tape_radio(face):
    p=early.receiver(face)
    readout(p)
    tape_door(p)
    for name,x,text in [("Eject",-46.72,"EJCT"),("ST-PL",-28.27,"ST-PL")]:
        early.piano(p,name,x,-6.52,15.61,9.13,text,2.36,d=6.55)
    p.key("Transport recess","blackout",17.91,-28.44,143.12,25.49,2.12,1.6,3.13,.76)
    p.key("Transport panel","graphite",17.91,-28.44,142.63,24.75,2.02,2.66,4.26,.55)
    bank=p.offset(0.,0.,2.17)
    bank.key("Key captions","softkey",17.91,-22.72,141.53,8.66,1.25,1.91,2.56,.29)
    for i,label in enumerate(("PROG","CRO",None,None,"REV","FWD")):
        x=-46.13+i*18.99
        early.piano(bank,"Station "+str(i+1) if i<5 else "Station scan",x,-33.72,15.61,8.49,
                    str(i+1) if i<5 else "SCAN",2.68 if i<5 else 2.29,d=6.17)
        if label:
            bank.print(label,x-(.66 if i==1 else 0.),-22.82,2.72,2.41,.7)
            if i==1:
                bank.print("2",x+3.87,-23.52,2.72,1.42,.73)
    seek=74.14
    d=early.piano(bank,"Seek",seek,-33.72,25.84,8.49,"SEEK",2.31,d=6.17)
    for s in (-1,1):
        bank.print("PREV" if s<0 else "NEXT",seek+s*6.17,-22.82,2.71,2.26,.68)
        arrow(bank.offset(seek+s*9.17,-33.72,0.,-90*s),0,0,d,3.61,1,"ivory")


def slot(x,y,w,h,r,relief):
    # Broad thumb recess in the top edge. Keep vertex counts and order fixed
    # through all three rings so the rolled lip is continuous at either end.
    rim=rounded(x,y,w,h,r,10)
    t=np.linspace(-1.,1.,31)
    return np.vstack([rim[:10],np.column_stack([x-10.2*t,y+h*.5+relief*(1.-t*t)**2]),rim[10:]])


def remote():
    p=media_plane()
    # Absolute scale is estimated. Keep a plausible mouth for a 120 mm disc.
    p.key("Console player bezel","welt",0,0,168.74,46.03,4.04,-8.,4.82,1.74)
    p.key("Player reveal","blackout",0,0,164.95,42.91,3.,3.8,5.28,.61)
    x,y=10.84,9.41
    throat=slot(x,y,123.18,7.82,1.35,2.57)
    p.key("Player face","graphite",0,0,161.52,40.34,2.01,4.82,7.23,.9,[throat])
    p.loft("Disc guide","lensTrim",[(7.23,throat),(6.95,slot(x,y,122.12,6.28,1.05,2.63)),
          (5.27,slot(x,y,120.96,4.88,.8,2.47))])
    p.flat("Disc throat","blackout",slot(x,y,121.06,4.97,.83,2.51),5.33)
    for s in (-1,1):
        p.key("Felt flap","rimDark",x,y+s*1.52,119.47,1.93,.59,5.3,5.74,.19)
    p.key("Loader","ghost",x,y,9.95,.87,.29,5.38,5.66,.11)
    bank=p.offset(0.,0.,5.16)
    z=early.piano(bank,"TRAK",-65.41,8.64,23.16,10.87,"TRAK",2.29,d=5.71)
    for s in (-1,1):
        arrow(bank.offset(-65.41+s*8.32,8.64,0.,-90*s),0.,0.,z,3.23,1,"ivory")
    for i,word in enumerate(("EJCT","STOP","SCAN","COMP","RCL")):
        early.piano(bank,"Player "+word,-68.7+i*19.54,-13.72,17.01,8.81,word,2.34,d=6.25)
    emblem(p,5.15,-3.72,7.43)
    p.print("COMPACT",19.38,-1.11,7.43,.97,.78,"dimmer",.169)
    p.print("DISC",19.38,-3.52,7.43,2.92,.77,"dimmer",.18)
    p.print("DIGITAL AUDIO",19.38,-6.05,7.43,.91,.62,"dimmer",.169)
    p.key("Track display rim","keyedge",52.32,-9.41,48.63,17.18,1.47,7.14,8.03,.31)
    p.key("Track display lens","lensBlack",52.32,-9.41,47.61,16.29,1.08,7.73,8.32,.22)
    numeric(p,"88:88",53.71,-7.59,8.53,7.19,.55,finish="ghost")
    p.print("TIME / TRK",53.71,-14.07,8.54,1.98,.69,"ghost",.19)
    return p.surfaces


def components():
    p=panel()
    tape_radio(p)
    yield "radio",p.surfaces
    yield "media",remote()
