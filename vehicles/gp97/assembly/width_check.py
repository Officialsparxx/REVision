"""Transverse front-door diagnostics on a frozen set of native surfaces.

Minima taken independently on the two sides give a lower bound. Shooting
paired rays through the same Y and Z gives an upper bound. Agreement at an
attained point certifies the minimum on the *selected* modeled trim. The
bands and seat transfers are proxies, not manufacturer design references.
"""

import argparse
import json
from pathlib import Path

import numpy as np

from .audit import read_groups, stack
from .clearance import Projection, merged
from .occupant import SEATS, from_test
from .source import digest, report, require

MM=25.4
# The 5th-percentile dummy locations are different from the PMG manikin.
# Printed pp. 9 and 10. Same coordinate conversion as the rim and H points.
DUMMY={"L":((2271,-509,512),191), "R":((2276,504,514),187)}
BANDS={"shoulder":58.5,"hip":55.7}


def clipped(poly,axis,value,way):
    """Cut an ordered triangle or clipped polygon by one half space."""
    inside=[]
    prev=poly[-1]
    a=way*(prev[axis]-value)
    for curr in poly:
        b=way*(curr[axis]-value)
        if (a<0)!=(b<0):
            inside.append(prev+(curr-prev)*(a/(a-b)))
        if b>=0:
            inside.append(curr)
        a=b
        prev=curr
    return inside


def boundary(triangles,limits):
    keep=np.ones(len(triangles),bool)
    for axis,lo,hi in limits:
        coords=triangles[:,:,axis]
        keep&=(coords.min(1)<=hi)&(coords.max(1)>=lo)
    for index in np.flatnonzero(keep):
        poly=triangles[index]
        for axis,lo,hi in limits:
            poly=clipped(poly,axis,lo,1)
            if len(poly):
                poly=clipped(poly,axis,hi,-1)
            if not len(poly): break
        for point in poly:
            yield index,point

class Card:
    def __init__(self,panels,hand):
        self.hand=hand
        self.panels=panels
        self.faces,self.tags=stack(panels)
        require(np.all(hand*self.faces[:,:,0]>0),"Front card side")
        self.belt=merged(p.mesh for p in panels if p.label=="Inner weatherstrip")
        self.index=Projection(merged(p.mesh for p in panels),axis=0,sign=hand)

    def lowest_seal(self,y):
        return float(min(p[2] for _,p in boundary(self.belt.p[self.belt.t],[(1,y,y)])))

    def nearest(self,limits):
        face,p=min(boundary(self.faces,limits),key=lambda item: self.hand*item[1][0])
        return dict(pointMM=p.tolist(),name=self.panels[self.tags[face]].label,triangle=int(face))

    def at(self,point):
        records=[]
        for _,indices,gaps in self.index.hits(np.asarray([point])):
            records.extend(zip(gaps,indices,strict=True))
        require(bool(records),"Trim ray missed")
        gap,face=min(records)
        return dict(distanceMM=float(gap),triangle=int(face),name=self.panels[self.tags[face]].label)


def measure(cards,bands,nominal):
    picks=[card.nearest(bands) for card in cards]
    lower=sum(abs(p["pointMM"][0]) for p in picks)
    def test(point):
        origin=[0,*point[1:]]
        hits=[card.at(origin) for card in cards]
        return dict(widthMM=sum(h["distanceMM"] for h in hits),centerMM=origin,faces=hits)
    best=min((test(p["pointMM"]) for p in picks),key=lambda t:t["widthMM"])
    residual=best["widthMM"]-lower
    require(abs(residual)<1e-6,"Minima not registered")
    return dict(bandYZ=[limits[1:] for limits in bands],minima=picks,paired=best,
                boundDifferenceMM=residual,referenceIn=nominal,deltaMM=best["widthMM"]-MM*nominal)

def compare(manifest,proof,output):
    stamp=digest(manifest)
    index=json.loads(proof.read_bytes())
    folders=json.loads(manifest.read_bytes())
    for group in ("trim","seats"):
        require(index["sources"][group]==digest(manifest.parent/folders[group]/"index.json"),group)
    source=read_groups(manifest,["trim"],{"cardFront.L","cardFront.R"})
    cards=[Card(source["cardFront.L"],1),Card(source["cardFront.R"],-1)]
    comparisons={}
    for side,card in zip(("L","R"),cards,strict=True):
        seat=SEATS[card.hand]
        _,y,z=seat.hip
        upper=min(c.lowest_seal(y) for c in cards)
        require(upper>z+10*MM,"Inverted shoulder band")
        limits={
            "shoulder":[(1,y,y),(2,z+10*MM,upper)],
            "hip":[(1,y,y+3*MM),(2,z-MM,z+3*MM)]
        }
        row={}
        for tag,bands in limits.items():
            d=measure(cards,bands,BANDS[tag])
            row[tag]=d
            print(side,tag,round(d["paired"]["widthMM"],3),round(d["deltaMM"],3),d["paired"]["centerMM"],d["paired"]["faces"][0]["name"])
        loc,expected=DUMMY[side]
        p=from_test(*loc)
        hit=card.at(p)
        require(hit["distanceMM"]>0,"Wrong side")
        row["dummy"]=dict(originMM=p.tolist(),reportedMM=expected,first=hit,
                          deltaMM=hit["distanceMM"]-expected)
        print(side,row["dummy"])
        comparisons[side]=row
    require(digest(manifest)==stamp,"Changed manifest")
    report(output,dict(tableSha256=index["tableSha256"],manifestSha256=stamp,
        description="X left, Y aft, Z up, mm. Both front trim surfaces at transferred PMG stations. Indices in each assembled door card. Dummy and manikin references are separate. No certified interior or clearance dimensions.",
        checks=comparisons))


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for key in ("manifest","proof","output"):
        cli.add_argument(key,type=Path)
    compare(**vars(cli.parse_args()))
