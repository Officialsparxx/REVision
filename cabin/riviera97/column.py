"""Multifunction switch study, 1997 owner's book 2-36 to 2-40.

The existing tilt, lever socket and reach stay in the vehicle frame. Markings
and controls wrap around the stalk, using arc length on its upper face.
"""

import numpy as np

from .surfaces import Face, unit


def stalk(base,axis,normal):
    direction=unit(axis)
    up=unit(np.cross(normal,-direction))
    facing=unit(np.cross(-direction,up))
    axis_face=Face(base,up,-facing,direction)
    axis_face.revolve("Multifunction lever","keyedge",0,0,[
        (-6.,8.46),(0.,10.83),(2.5,12.16),(6.25,11.78),
        (13.5,8.83),(18.,8.3),(31.,8.31),(33.,12.62),(34.,13.21),(62.,13.21),(62.69,12.53),(63.,10.11),
        (110.,10.11),(111.,4.31)],60)
    for name,a,b,r,finish in [
        ("Delay collar",63.,92.,13.44,"graphite"),
        ("Cruise collar",92.65,112.47,13.19,"keyedge"),
        ("Set key",112.89,119.,12.12,"graphite")]:
        axis_face.revolve(name,finish,0,0,[(a,r-1.13),(a+.36,r-.41),(a+1.,r),(b-1.15,r),(b-.46,r-.18),(b,r-.94),(b,.07)],72)
    axis_face.cap("Set button rim","keyedge",0,0,10.72,118.81,120.03,.59,52)
    axis_face.cap("Set button","graphite",0,0,9.23,119.5,120.25,.32,52)
    # A row of short knurled areas wraps around the delay band.
    for t in np.arange(0.,360.,5.):
        if 246<t<303:continue
        grip=axis_face.offset(0.,0.,0.,t)
        grip.key("Delay knurl","radial",13.5,0.,.57,.62,.26,83.,91.,.18)
    yield from axis_face.surfaces
    p=Face(np.zeros(3),*np.eye(3))
    def mark(text,d,v,h,size,aspect):
        # d increases to the driver's left. Use a right-reading local plane.
        flat=Face(p.at(d,v,h),-p.right,p.up,p.normal,p.surfaces)
        flat.print(text,0,0,0,size,aspect)
    # Left-right cues and high-beam lens.
    for s in (-1,1):
        points=np.array([[.62,1.13],[2.07,1.13],[2.07,2.11],[4.37,0.],[2.07,-2.11],[2.07,-1.13],[.62,-1.13]])
        p.stroke("Directional indicator","ivory",points*[s,1.]+[54.,.72],.25,.52,True)
    p.stroke("High beam","ivory",[(54.,-3.42),(52.38,-3.42),(50.99,-4.2),(50.66,-5.2),(51.19,-6.57),(52.37,-6.91),(54.,-6.91)],.23,.47,True)
    for v in np.arange(4):
        p.stroke("Headlight beams","ivory",[(57.29,-3.45-v*1.12),(54.88,-3.45-v*1.12)],.22,.46)
    # Wiper graduations on the rotating sleeve.
    mark("MIST",71.25,13.09,.24,2.1,.73)
    mark("OFF",71.72,9.62,.26,2.5,.78)
    mark("LO",69.81,-8.21,.24,2.39,.73)
    mark("HI",69.81,-12.13,.25,2.36,.73)
    for i,length in enumerate(np.linspace(10.7,4.34,5)):
        p.stroke("Delay scale","dimmer",[(65.6,5.51-i*2.63),(65.6+length,5.51-i*2.63)],.24,1.1)
    for x in (66.,59.64):
        p.stroke("Switch index","ivory",[(x-1.04,9.62),(x+1.04,9.62)],.26,.79)
    mark("WIPER",85.3,2.73,.48,2.61,.74)
    mark("DELAY",85.3,-.94,.48,2.61,.74)
    mark("SET",106.85,6.1,.27,2.44,.74)
    mark("OFF ON R/A",102.61,1.28,.27,1.86,.74)
    p.stroke("Set direction","ivory",[(103.8,4.09),(109.37,4.09)],.28,.45)
    mark("WIPER",102.,12.8,.28,2.08,.82)
    p.stroke("Wipe symbol","ivory",[(111.8,13.87),(109.4,14.17),(107.32,13.87),(108.2,11.8),(110.77,11.8)],.28,.42,True)
    p.flat("Cruise running","dimmer",[(101.3,-.46),(101.3,-1.84),(103.69,-1.84),(103.69,-.46)],.28)
    for s in (-1,1):
        p.flat("Cruise direction","dimmer",np.array([[2.11,.71],[6.06,0.],[2.11,-.71]])*[s,1]+[102.49,-1.14],.29)
    for j,c in enumerate("CRUISE"):
        mark(c,115.78,6.28-j*2.38,.28,1.87,.87)
    for item in p.surfaces:
        d,v,h=item.points.T
        radius=np.select([d>112.63,d>92.53,d>62.91],[12.12,13.19,13.44],13.21)
        t=v/radius
        item.points=base+d[:,None]*direction+(radius+h)[:,None]*(np.sin(t)[:,None]*up+np.cos(t)[:,None]*facing)
        yield item
    # Paddle is in a distinct tangent plane above the stalk barrel.
    q=Face(base+direction*50.,-direction,up,facing)
    q.key("Washer paddle","keyedge",0.,13.19,24.7,12.62,[4.,4.,1.,1.],-6.03,4.36,1.87)
    q.print("PUSH",3.9,15.26,4.59,2.58,.77)
    q.stroke("Washer","ivory",[(-7.88,16.14),(-6.,16.71),(-3.89,16.71),(-2.08,16.14),(-3.54,13.41),(-6.21,13.41)],4.58,.46,True)
    q.stroke("Wiper","ivory",[(-4.9,13.45),(-6.22,15.62)],4.58,.38)
    for s in [-1,0,1]:
        q.stroke("Spray","ivory",[(-4.89+s*.81,17.24),(-4.89+s*1.44,18.03)],4.58,.34)
    t=-.61
    tab=Face(base+direction*102.43,-direction,up*np.cos(t)-facing*np.sin(t),facing*np.cos(t)+up*np.sin(t),q.surfaces)
    tab.key("Cruise channel","blackout",0,0,17.56,8.05,2.7,10.56,13.27,.81)
    tab.key("Cruise slider","keyedge",-3.17,0,5.61,8.16,1.33,12.85,16.41,.87)
    tab.key("Cruise setting","ivory",-3.17,0,.69,5.7,.27,16.13,16.64,.22)
    yield from q.surfaces



def ignition(socket,axis):
    """Key in the LOCK orientation. A dark slot represents the keyway."""
    normal=unit(axis)
    right=unit(np.cross([0.,0.,1.],normal))
    p=Face(socket,right,np.cross(normal,right),normal)
    p.cap("Ignition socket","rimDark",0,0,27.54,-8.4,4.17,1.9,80)
    p.cap("Ignition bezel","keyedge",0,0,26.15,3.29,6.49,1.23,80)
    p.cap("Cylinder recess","blackout",0,0,20.81,5.5,6.82,.66,80)
    for angle,label in [(-62,"ACC"),(-32.7,"LOCK"),(7.4,"OFF"),(34.4,"RUN"),(66.,"START")]:
        for a,c in zip(angle+(np.arange(len(label))-(len(label)-1)*.5)*5.52,label):
            p.offset(0,0,0,-a).print(c,0.,23.35,6.73,2.46,.69)
    p.cap("Ignition rim","keyedge",0,0,19.8,5.89,11.4,1.82,72)
    p.cap("Cylinder seat","blackout",0.,0.,14.1,10.76,11.87,.58)
    p.cap("Lock cylinder","graphite",0.,0.,13.14,11.14,12.34,.53)
    q=p.offset(0,0,0,-46.)
    q.key("Keyway","blackout",0,0,11.89,3.57,.52,12.,12.92,.24)
    q.key("Ward","rimDark",0.,.85,6.,1.6,.29,12.81,13.1,.14)
    for s in [-1,1]:
        q.key("Ignition ear","keyedge",s*14.54,0.,9.71,14.44,4.,8.77,20.56,2.85)
    yield from p.surfaces
