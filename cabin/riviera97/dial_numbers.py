"""Wide, softly squared numerals for the US cluster, drawn in a 100-unit em.

Only the printed scales use these contours. The electronic readouts have their
own segments and the switch legends are a different lettering style.
"""

from functools import lru_cache

import numpy as np
import shapely as sh

# End points and quadratic turns, going down from the upper left. The four
# values in a turn are its control point followed by its endpoint.
PENS = {
    "1": [[(1,9),(27,9),(27,99)]],
    "2": [[(10,30),(10,9,29,9),(70,9),(90,9,90,26),(90,29),
           (90,44,72,46),(32,50),(10,52,10,78),(10,91),(98,91)]],
    "3": [[(9,29),(9,9,31,9),(68,9),(89,9,89,28),(89,49,67,49),(35,49)],
          [(59,49),(91,47,91,70),(91,91,71,91),(29,91),(9,91,9,71)]],
    "4": [[(100,71),(9,71),(9,63),(62,9),(75,9),(75,100)]],
    "5": [[(94,9),(13,9),(12,48),(24,48),(28,43,46,43),(70,43),
           (91,43,91,65),(91,69),(91,91,69,91),(29,91),(9,91,9,72)]],
    "6": [[(89,28),(89,9,67,9),(35,9),(9,9,9,42),(9,69),
           (9,91,34,91),(68,91),(91,91,91,67),(91,43,69,43),
           (34,43),(9,43,9,66)]],
    "7": [[(2,9),(90,9),(90,17),(34,96)]],
}

def pen_path(nodes):
    pts = [np.array(nodes[0])]
    for node in nodes[1:]:
        if len(node) == 2:
            pts.append(np.array(node))
            continue
        start = pts[-1]
        control, end = np.reshape(node, (2,2))
        for t in np.arange(1,9)/8:
            pts.append((1-t)**2*start + 2*t*(1-t)*control + t**2*end)
    return sh.LineString(pts)


@lru_cache(maxsize=10)
def shape(digit):
    if digit == "0":
        box = sh.box(27,26,73,74)
        return sh.difference(sh.buffer(box,26), sh.buffer(box,8))
    if digit == "8":
        eights = []
        for y in (29,71):
            half = sh.box(27,y-3,73,y+3)
            eights.append(sh.difference(sh.buffer(half,25), sh.buffer(half,8)))
        return sh.union_all(eights)
    if digit=="9":
        source=[[tuple(100-np.array(point)) for point in path] for path in PENS["6"]]
    else:
        source=PENS[digit]
    nibs=[sh.buffer(pen_path(stroke),9,cap_style="flat",join_style="mitre") for stroke in source]
    return sh.union_all(nibs)


def dial_number(face,value,x,y,depth,height,aspect=0.94,finish="ivory",name="Scale"):
    """Set one label at a time so 1 takes only its actual width."""
    shapes=[]
    cursor=0
    for digit in str(value):
        outline=shape(digit)
        left,_,right,_=outline.bounds
        shapes.append((outline,cursor-left))
        cursor+=right-left+10.
    center=(cursor-10.)/2
    for outline,offset in shapes:
        outline=sh.transform(outline,lambda pts:(pts+[offset-center,-50.])*[height*aspect*.01,-height*.01]+[x,y])
        face.flat(f"{name} · {value}",finish,outline,depth)
