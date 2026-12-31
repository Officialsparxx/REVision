"""Hold-out model comparisons between the front seats, roof and trim.

See the cabin references in docs/grand-prix-assembly.md for the important
limits. The PMG manikin pivots are from a different car. The resulting
lines are explicitly hypothetical. Do not infer an actual seating reference
point, any occupant clearance, compliance or a production tolerance.
"""

import argparse
import json
from math import radians,cos,sin
from pathlib import Path

import numpy as np

from ..mesh import Mesh
from .audit import read_groups
from .clearance import Projection, merged
from .occupant import SEATS
from .source import digest, report, require

# Historical H61 convention, seat planes in the vehicle frame.
# Use the inch value for the US catalog comparison. Its rounded metric
# equivalent printed in J1100_198406 is 102 mm.
HEADROOM_IN = 38.3
ADD_IN = 4.0
MM = 25.4
ANGLE = radians(8)
DIRECTION = np.array([0,sin(ANGLE),cos(ANGLE)])
BASIS = np.array([[1,0,0],[0,cos(ANGLE),-sin(ANGLE)],DIRECTION])
SHIFTS = (-240,-120,0,120,240)


def cast(mesh,points):
    """Probe the complete installed triangles. Return their original indices."""
    rotated = Mesh(mesh.p @ BASIS.T, None,mesh.t)
    projection = Projection(rotated)
    hits=[[] for _ in points]
    for ids,faces,gaps in projection.hits(points@BASIS.T):
        for i,face,distance in zip(ids,faces,gaps,strict=True):
            if distance > 0:
                hits[i].append((float(distance),int(face)))
    require(all(hits),"No surface at an inspection line")
    return [min(values) for values in hits]


def independent(mesh,p):
    """Intersect planes in vehicle coordinates and recover barycentric weights."""
    # Keep every triangle carrying the requested X. Intersecting its plane
    # with the line requires no projection tree or rotation.
    x=mesh.p[:,0][mesh.t]
    ids=np.flatnonzero((x.min(1) <= p[0]+1e-7)&(x.max(1) >= p[0]-1e-7))
    a,b,c=mesh.p[mesh.t[ids]].transpose(1,0,2)
    e,f=b-a,c-a
    normal=np.cross(e,f)
    denom=normal@DIRECTION
    ok=np.abs(denom)>1e-10
    ids=ids[ok]
    a,e,f,normal=a[ok],e[ok],f[ok],normal[ok]
    length=(normal*(a-p)).sum(1)/denom[ok]
    offset=p+length[:,None]*DIRECTION-a
    sq=(normal*normal).sum(1)
    u=(np.cross(offset,f)*normal).sum(1)/sq
    v=(np.cross(e,offset)*normal).sum(1)/sq
    good=(length>0)&(u>=-1e-8)&(v>=-1e-8)&(u+v<=1+1e-8)
    require(good.any(),"Independent line missed surface")
    return float(length[good].min())

def probes():
    cases=[]
    for side,hand in (("L",1),("R",-1)):
        seat=SEATS[hand]
        for name,x in (("cushion",seat.cushion),("outboard",seat.hip[0])):
            # PMG's outboard pivot is not on the seat centreline. Carry its
            # height and fore-aft station to that line as a separate scenario.
            for shift in SHIFTS:
                origin=np.array([x,seat.hip[1]+shift,seat.hip[2]])
                cases.append(dict(side=side,lateral=name,shiftMM=shift,originMM=origin.tolist()))
    return cases


def compare(meshes, cases):
    points=np.array([p["originMM"] for p in cases])
    peak=0.0
    for label,mesh in meshes.items():
        picks=cast(mesh,points)
        for point,row,(distance,face) in zip(points,cases,picks,strict=True):
            other=independent(mesh,point)
            peak=max(peak,abs(distance-other))
            row[label]=dict(triangle=face,distanceMM=distance,
                            pointMM=(point+distance*DIRECTION).tolist())
    require(peak<1e-7,"Disagreement between ray tests")
    for row in cases:
        first=row["lining"]["distanceMM"]
        gap=row["paint"]["distanceMM"]-first
        require(gap>0,"Roof is below the lining")
        row.update(skinToLiningMM=gap,analogueIn=first/MM+ADD_IN,
                   deltaMM=first-(HEADROOM_IN-ADD_IN)*MM)
        print(row["side"],row["lateral"],row["shiftMM"],round(first,2),
              round(gap,2),round(row["analogueIn"],3),round(row["deltaMM"],2))
    return peak


def check(manifest,proof,output):
    stamp=digest(manifest)
    assembly=json.loads(proof.read_bytes())
    folders=json.loads(manifest.read_bytes())
    for name in ("body","trim","seats"):
        require(digest(manifest.parent/folders[name]/"index.json")==assembly["sources"][name],name)
    parts=read_groups(manifest,["body","trim"],{"headliner","quarterRoof"})
    meshes={
        "lining":merged(p.mesh for p in parts["headliner"] if p.label=="Headlining"),
        "paint":merged(p.mesh for p in parts["quarterRoof"] if p.finish=="paint"),
    }
    cases=probes()
    peak=compare(meshes,cases)
    require(stamp==digest(manifest),"Different input")
    report(output,dict(
        tableSha256=assembly["tableSha256"],manifestSha256=stamp,
        description="Front roof sensitivity only. X left, Y aft, Z up in mm. Triangle indices within each filtered native mesh. Unknown design seating reference. No physical clearance or compliance claim.",
        angleAftDeg=8,addIn=ADD_IN,comparisonIn=HEADROOM_IN,
        direction=DIRECTION.tolist(),largestRayDifferenceMM=peak,
        triangles={k:len(v.t) for k,v in meshes.items()},probes=cases
    ))


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for key in ("manifest","proof","output"):
        cli.add_argument(key,type=Path)
    check(**vars(cli.parse_args()))
