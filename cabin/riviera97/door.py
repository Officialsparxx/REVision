"""Door controls and grilles for the US 1997 floor-shift cabin.

Legends follow the owner's book. Longitudinal positions on the existing
soft trim and the unmeasured rocker profiles are appearance estimates.
"""

import numpy as np

from .surfaces import Face, Surface, circle, rounded, unit


def mirror(p):
    n = 64
    p.cap("Remote mirror bezel", "blackout", 0, 0, 21.8, -1.87, 1.75, 0.82, n)
    p.revolve("Polished lip", "graphite", 0, 0, [(1.57, 21.2), (1.88, 20.85), (2.11, 20.55), (2.0, 20.2)], n)
    for angle in range(0, 360, 90):
        sector = p.offset(0, 0, 0, angle)

        def edge(knock):
            t = np.linspace(-0.695 + knock * 0.04, 0.695 - knock * 0.04, 20)
            r = np.array([np.sin(t), np.cos(t)]).T
            return np.vstack((r * (19.93 - knock), r[::-1] * (10.0 + knock)))

        sector.loft(
            "Mirror directional pad", "keyedge", [(1.0, edge(0)), (3.35, edge(0.21)), (4.26, edge(0.98))]
        )
        sector.flat("Mirror directional pad", "graphite", edge(0.98), 4.26)
        sector.flat("Mirror arrow", "ivory", [(-2.17, 13.44), (2.17, 13.44), (0, 17.45)], 4.42)
    p.key("Mirror side", "keyedge", 0, 0, 14.62, 12.0, 2.0, 1.0, 4.52, 0.76)
    p.key("Mirror grip", "softkey", 0.43, 0, 2.07, 12.0, 0.76, 4.2, 6.69, 0.54)
    for x, s in [(-3.83, "R"), (4.49, "L")]:
        p.print(s, x, 0, 4.68, 2.61, 0.62)
    p.print("MIRRORS", 0, -25.77, 0.27, 3.17, 0.69)


def rocker(p, name, x, y, w, h):
    p.key(name + " surround", "blackout", x, y, w + 2.19, h + 2.24, h * 0.52, -2.12, 1.54, 0.82)
    p.key(name, "keyedge", x, y, w, h, h * 0.473, 1.38, 4.64, 1.42)
    p.key(name+" cap", "graphite", x, y, w-2.23, h-2.36, h*.424, 4.12, 5.38, .57)
    if name=="Lock":
        # Fine tactile ribs identify the lock end in the dark.
        for u in np.linspace(-17.,-5.77,15):
            run=max(0.,abs(u)-14.)
            span=2.*np.sqrt(4.54**2-run**2)
            p.key("Lock grip","keyedge",u,y,.38,span,.17,5.21,5.62,.16)


def memory(p):
    rocker(p, "Memory", 0, -39.57, 38.0, 10.72)
    for x, k in [(-23.86, "1"), (23.86, "2")]:
        p.print(k, x, -39.57, 0.27, 3.85, 0.69)
    p.cap("Set memory", "blackout", -11.74, -55.5, 6.42, -1.0, 1.42, 0.78)
    p.cap("Set memory", "graphite", -11.74, -55.5, 5.53, 1.29, 4.18, 0.71)
    rocker(p, "Easy exit", 9.18, -55.5, 17.84, 10.0)
    p.print("SET", -11.74, -65.0, 0.27, 2.77, 0.71)
    p.print("EXIT", 9.18, -65.0, 0.27, 2.77, 0.71)
    p.print("MEMORY", 0, -70.38, 0.27, 3.1, 0.71)


def windows(p, driver):
    if driver:
        p.print("AUTO", -12.81, 18.11, 0.27, 3.76, 0.72)
    for x in [-12.81, 12.81] if driver else [0.0]:
        p.key("Window pocket", "blackout", x, 0, 22.14, 27.48, 2.11, -1.27, 1.13, 0.59)
        # One lifted tab across the middle of each window well. The automatic
        # driver key carries raised longitudinal finger ribs.
        p.key("Window pivot", "keyedge", x, 0, 20.8, 12.3, 2.71, .96, 2.7, .85)
        p.key("Window grip", "rimDark", x, 0, 19.26, 6.4, 2.91, 2.35, 8.19, 1.93)
        if driver and x<0:
            for t in np.linspace(-1.79,1.79,6):
                p.key("Auto grip", "graphite", x, t, 15.84, .41, .2, 7.87, 8.48, .17)
        else:
            p.key("Rocker cap", "graphite", x, .5, 16.31, 3.94, 1.91, 7.71, 8.4, .32)
    p.print("WINDOWS" if driver else "WINDOW", 0, -18.2, 0.27, 3.67, 0.69)
    rocker(p, "Lock", 0, -35.2, 42.48, 12.72)
    for x, label in [(-11.0, "LOCK"), (9.73, "UNLOCK")]:
        p.print(label, x, -46.37, 0.27, 3.04, 0.72)
    p.print("DOOR", 0, -52.03, 0.27, 3.67, 0.73)


def heated_seat(p):
    """Driver's heated-seat option. The two windows are shown unlit."""
    p.key("Seat heat well","blackout",0.,0.,35.7,35.7,4.86,-1.,1.37,.61)
    p.key("Seat heat rocker","keyedge",0.,0.,32.77,32.77,4.,.92,6.03,2.36)
    p.key("Seat heat crown","graphite",0.,.72,28.96,27.52,3.42,5.88,6.56,.32)
    for name,x in (("LO",-5.34),("HI",5.34)):
        p.key(name+" lens","lensBlack",x,8.7,7.61,5.96,.88,6.42,6.78,.11)
        p.print(name,x,8.7,6.92,2.61,.63,"ghost")
    p.print("HEATED SEAT",0.,-21.4,.31,3.09,.71)


def controls(width, driver):
    """Map the keys onto the same curved armrest as the upper switch plate."""
    side = 1 if driver else -1
    p = Face(np.zeros(3), *np.eye(3))
    if driver:
        mirror(p)
        memory(p.offset(0.,-13.91))
        heated_seat(p.offset(0.,54.67))
    windows(p.offset(0, -141.0 if driver else -120.0), driver)
    for s in p.surfaces:
        u, v, h = s.points.T
        y = -448.0 - v
        z = 680.5 - side * u * 0.587
        deck = 6.47 + 1.4 * np.sin((z - 654.0) / 53.0 * np.pi)
        x = side * (width(y, z) - deck)
        s.points = np.stack([x - side * h * 0.587, y, z + h * 0.81], axis=-1)
    return p.surfaces


def releases(surface):
    """Release buttons sit below the manual latch, slightly facing up."""
    n = unit([-1.0, 0.0, 0.247])
    p=Face(np.zeros(3),*np.eye(3))
    for i, word in enumerate(["FUEL", "TRUNK"]):
        # The release pad sweeps out towards the lower forward corner.
        y=-550.+i*36.35
        origin=np.asarray(surface(y,519.,17.87))
        slope=(np.asarray(surface(y+1.,519.,0.))-np.asarray(surface(y-1.,519.,0.)))*.5
        v=unit(-slope)
        normal=unit(n-v*np.dot(n,v))
        q=Face(origin,np.cross(v,normal),v,normal,p.surfaces)
        q.cap("Release housing", "blackout", 0, 0, 11.72, -6.62, 1.0, 0.66)
        q.cap("Release pushbutton", "graphite", 0, 0, 10.69, 0.65, 3.97, 1.07)
        q.print(word, 0, -3.62, 4.12, 2.46, 0.69)
        if i:
            q.flat(
                "Trunk lid",
                "ivory",
                [
                    (-5.47, 0.1),
                    (-5.65, 2.03),
                    (-3.0, 2.58),
                    (-0.56, 5.0),
                    (2.0, 5.0),
                    (3.61, 2.61),
                    (5.37, 2.47),
                    (5.37, 0.1),
                ],
                4.12,
            )
            q.flat("Window", "graphite", [(-2.11, 2.84), (-0.29, 4.43), (1.72, 4.43), (2.56, 2.84)], 4.24)
            q.stroke("Raised trunk lid", "ivory", [(3.67, 2.4), (5.61, 4.97)], 4.13, 0.83)
            for x in [-3.0, 3.0]:
                q.flat("Wheel", "ivory", circle(x, 0.08, 1.1, 14), 4.12)
        else:
            q.flat("Pump", "ivory", rounded(-0.85, 2.53, 4.56, 6.66, 0.65), 4.12)
            q.flat("Indicator", "graphite", rounded(-0.85, 4.17, 3.57, 2.14, 0.42), 4.24)
            q.stroke(
                "Hose",
                "ivory",
                [(1.41, 2.29), (2.08, 2.29), (2.61, 0.36), (3.85, 0.53), (3.85, 3.76), (2.52, 5.32)],
                4.13,
                0.46,
            )
    return p.surfaces


def grille(vertices,side):
    """Recess the stippled Concert Sound II screen in the curved door face.

    Every opening has its own return to a dark acoustic backing. The pitch is
    a visual estimate. The back of the speaker remains unmodelled.
    """
    panel=vertices.reshape(83,16,3)
    if panel[0,0,2]>panel[0,-1,2]:panel=panel[:,::-1]
    def xyz(a,b,d):
        a=np.clip(a,0.,1.)*82
        b=np.clip(b,0.,1.)*15
        i,j=np.minimum(81,a.astype(int)),np.minimum(14,b.astype(int))
        w,h=(a-i)[...,None],(b-j)[...,None]
        xyz0=(1.-w)*panel[i,j]+w*panel[i+1,j]
        xyz1=(1.-w)*panel[i,j+1]+w*panel[i+1,j+1]
        return (1.-h)*xyz0+h*xyz1+np.asarray(d)[...,None]*np.array([-side,0.,0.])
    columns,rows=104,42
    a,b=np.meshgrid(np.arange(columns),np.arange(rows))
    ca=a.ravel()[:,None]+.5
    cb=b.ravel()[:,None]+.5
    corner=np.arange(8)*np.pi/4
    rx,ry=np.cos(corner),np.sin(corner)
    reach=.5/np.maximum(np.abs(rx),np.abs(ry))
    rim=xyz((ca+rx*reach)/columns,(cb+ry*reach)/rows,1.57)
    locations=xyz(ca/columns,cb/rows,0.)[:,0]
    plate=(np.abs(locations[:,1]+567.)<53.) & (np.abs(locations[:,2]-474.)<9.21)
    margin=(ca.ravel()<1.)|(ca.ravel()>columns-1.)|(cb.ravel()<1.)|(cb.ravel()>rows-1.)
    mask=margin|plate
    fill=rim[mask]
    # A center fan avoids degenerate faces at each side midpoint.
    fill=np.concatenate((fill,fill.mean(axis=1,keepdims=True)),axis=1)
    ids=np.arange(len(fill))[:,None,None]*9
    tris=np.array([[k,(k+1)%8,8] for k in range(8)])
    q=(ids+tris).reshape(-1,3)
    yield Surface("Grille border","insert",fill.reshape(-1,3),q[:,::-1] if side==1 else q)
    ca=ca[~mask]+.146*np.where(cb[~mask]%2>1,1.,-1.)
    cb=cb[~mask]
    frames=[rim[~mask]]
    for r,d in [(.291,1.57),(.244,.93),(.232,.03)]:
        frames.append(xyz((ca+r*rx)/columns,(cb+r*ry)/rows,d))
    for k,(a,b) in enumerate(zip(frames,frames[1:])):
        v=np.stack([a,b],axis=1).reshape(-1,3)
        i=np.arange(len(v)).reshape(-1,2,8)[:,0]
        j=np.roll(i,-1,axis=-1)
        q=np.stack([i,j,j+8,i+8],axis=-1).reshape(-1,4)
        yield Surface("Perforated speaker grille" if k==0 else "Perforation walls",
                      "insert" if k==0 else "welt",v,q[:,::-1] if side==1 else q)

    # The nameplate itself is rigid. A single large triangulated face bent
    # onto a curved mesh would cut through the lettering at its centre.
    def fit(u,v):
        y=-567.-side*(u+v*.185)
        z=474.+v
        b=(z-327.7)/160.
        for _ in range(5):
            left=xyz(np.zeros_like(b),b,0.)[:,1]
            right=xyz(np.ones_like(b),b,0.)[:,1]
            a=(y-left)/(right-left)
            bottom=xyz(a,np.zeros_like(a),0.)[:,2]
            top=xyz(a,np.ones_like(a),0.)[:,2]
            b=(z-bottom)/(top-bottom)
        return xyz(a,b,1.57)
    u,v=np.meshgrid(np.linspace(-51.,51.,13),np.linspace(-7.,7.,4))
    a=fit(u.ravel(),v.ravel())
    centre=a.mean(axis=0)
    axis=unit(np.linalg.svd(a-centre,full_matrices=False)[2][-1])
    if np.sign(axis[0])==side:axis*=-1.
    right=unit(np.cross([0.,0.,1.],axis))
    h=(a-centre)@axis
    pos=centre+axis*(h.max()+.21)
    p=Face(pos,right,np.cross(axis,right),axis)
    p.key("Sound badge","welt",0,0,101.8,13.86,1.54,-np.ptp(h)-1.11,.96,.57)
    p.key("Sound badge face","leather",0,0,99.6,12.3,1.28,.7,1.43,.27)
    p.stroke("Badge piping","welt",rounded(0,0,98.,10.87,1.13),1.61,.43,True)
    p.print("CONCERT SOUND II",0,0,1.83,6.05,.745,"ivory",.139)
    yield from p.surfaces
