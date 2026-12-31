"""Check the internal front joints in the installed frame against the aligned checkpoint.

Retain actual row, face and shading hashes on the unaffected parts. Weld
coincident boundaries only on a temporary copy for a topology test. A
continuous display envelope is not a description of an internal bearing.
"""

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components

from ..mesh import Mesh
from ..review.source_check import require
from . import codec, package
from .audit import Patch, cross
from .clearance import merged
from .source import PARENT, Surface, digest, report

PRIOR = "5a79b66e31a8cc6176aa78e21c03399bf5093f7081ff0b7866790e86dd7ad915"
TARGETS = ("control.L","control.R","rack")
JOINT = {"Socket","Socket base","Socket shoulder","Joint seal","Boot lip","Joint stem"}
FLANGE = {"Ball flange", "Ball flange edge", "Flange opening"}
SHANK = {"Tie rod","Inner tie shank"}
RACK = JOINT | SHANK | {"Locknut","Locknut bore","Outer gaiter"}
BODY = {"Arm skin","Arm leaf","Arm leaf edge","Seam","Drawn hole","Leaf opening","Arm draw","Folded arm edge"}


def load(folder, index):
    """Preserve the named patch boundaries even when the row layout changes."""
    panels=defaultdict(list)
    fixed=[]
    retained=[]
    for name,path in index["hashes"].items():
        require(digest(folder/name)==path, "Different section stream")
    with (folder/"geometry.bin").open("rb") as stream:
        for entry, proof in zip(index["entries"],index["rows"],strict=True):
            s=codec.decode(stream,None,entry)
            require(codec.hashes(s)==proof["digests"],"Surface digests")
            name=s.part
            if name not in TARGETS:
                fixed.append((entry,proof))
                continue
            i=j=0
            for label,n,t in proof["labels"]:
                tri=s.mesh.t[j:j+t].astype(np.int64)-i
                require(tri.min()>=0 and tri.max()<n,"Label range")
                patch=Mesh(s.mesh.p[i:i+n],None,tri)
                panels[name].append(Patch(s.material,label,patch))
                unchanged=(name=="rack" and label not in (JOINT|SHANK|{"Locknut","Locknut bore"})) or label in {"Front pivot","Aft pivot"} or (label=="Joint stem" and n==72)
                if unchanged:
                    part=Surface(name,s.material,patch,s.light[i:i+n])
                    retained.append((name,label,s.material,codec.hashes(part)))
                i+=n
                j+=t
            require(i==len(s.mesh.p) and j==len(s.mesh.t),"Incomplete patch")
        require(not stream.read(1),"Extra surface")
    return panels,fixed,retained


def envelope(patches, holes):
    m=merged(piece.mesh for piece in patches)
    # Test on the installed coordinates, before display conversion. Rounding
    # here only pairs coincident vertices from independent patch perimeters.
    points, reverse = np.unique(m.p.round(8), axis=0, return_inverse=True)
    faces = reverse[m.t]
    require(np.all(faces != np.roll(faces,1,axis=1)), "Zero edge")
    directed=np.column_stack((faces.ravel(), faces[:,[1,2,0]].ravel()))
    half=np.unique(directed,axis=0)
    require(len(half)==len(directed),"Repeated half-edge")
    edges, count=np.unique(np.sort(half,axis=1),axis=0,return_counts=True)
    require(np.all(count==2),"Boundary or internal disk")
    graph=csr_matrix((np.ones(len(half)),half.T),shape=(len(points),)*2)
    require(connected_components(graph,directed=False,return_labels=False)==1,"Disconnected joint")
    chi=len(points)-len(edges)+len(faces)
    require(chi==2-2*holes,"Check mounting apertures")
    a,b,c = points[faces].transpose(1,0,2)-points.mean(axis=0)
    volume=float((np.cross(a,b)*c).sum()/6)
    require(volume>0,"Inverted joint")
    return dict(vertices=len(points),edges=len(edges),triangles=len(faces),euler=int(chi),holes=holes,openEdges=0,volumeMM3=volume)

def count(pieces, selector):
    """Keep all tested patch pairs, including the joins within a part."""
    selected=[item for item in pieces if selector(item)]
    hits=Counter()
    tested=0
    narrow=0
    for i,p in enumerate(selected):
        p0,p1=p.mesh.p.min(0),p.mesh.p.max(0)
        for q in selected[i+1:]:
            tested+=1
            if np.any(p0>q.mesh.p.max(0)) or np.any(p1<q.mesh.p.min(0)):
                continue
            narrow+=1
            n=cross([p],[q])["pairs"]
            if n:
                hits["/".join(sorted([p.label,q.label]))]+=n
    require(narrow>0,"Empty surface check")
    return dict(patches=len(selected),pairs=tested,triangleTests=narrow,contacts=dict(hits))

def locate(pieces,name):
    """Recover independent circular controls on the three joint layers and shanks."""
    rings=[]
    for piece in pieces:
        if piece.label!=name or len(piece.mesh.p)%72:
            continue
        points=piece.mesh.p.reshape(-1,72,3)
        if len(points)<2:
            continue
        c=points.mean(axis=1)
        radii=np.linalg.norm(points-c[:,None],axis=-1)
        require(np.ptp(radii,axis=1).max()<1e-8 and np.ptp(c[:,:2],axis=0).max()<1e-8,"Round bore or shank")
        rings.append((c,radii[:,0]))
    return rings

def seats(pieces):
    studs=locate(pieces,"Rivet envelope")
    bores=locate(pieces,"Leaf opening")+locate(pieces,"Flange opening")
    require(len(studs)==3 and len(bores)==9, "Mounting pattern")
    results=[]
    for centers,radii in studs:
        axis=centers[0,:2]
        tests=[(c,r) for c,r in bores if np.linalg.norm(c[0,:2]-axis)<1e-7]
        require(len(tests)==3, "Three seated layers")
        stack=np.asarray(sorted([sorted(c[:,2].tolist()) for c,_ in tests]))
        require(np.max(abs(stack[1:,0]-stack[:-1,1]))<1e-7,"Gap in plate stack")
        require(np.max(abs(stack[[0,-1],[0,1]]-centers[[5,6],2]))<1e-7,"Incorrect grip")
        require(max(np.max(abs(r-6.35)) for _,r in tests)<1e-7 and np.max(abs(radii[5:7]-6))<1e-7,"Different envelope")
        results.append(dict(
            axisXY=axis.tolist(),stackZ=stack.tolist(),portDiameterMM=float(tests[0][1][0]*2),
            shankDiameterMM=float(2*radii[5]),axisResidualMM=float(max(np.linalg.norm(c[0,:2]-axis) for c,_ in tests))
        ))
    return results

def offsets(pieces,gear):
    span={"Tie rod"} if gear else BODY
    faces=[p for p in pieces if p.label in span]
    require(faces,"No joint host")
    return {key:cross(faces,[p for p in pieces if p.label==key])["pairs"] for key in ("Socket","Joint seal","Joint stem")}


def analyze(prior, manifest, output):
    current=manifest.parent/json.loads(manifest.read_bytes())["suspension"]
    require(digest(prior/"index.json")==PRIOR, "Unverified earlier suspension")
    old=json.loads((prior/"index.json").read_bytes())
    new=package.checked("suspension",current)
    require(new["parent"]==old["parent"]==PARENT,"Body input")
    for name,part in old["parts"].items():
        after=new["parts"][name]
        if name in TARGETS:
            after=dict(after,note=part["note"])
        require(part==after,"Part identity or placement "+name)
    require(set(old["parts"])==set(new["parts"]),"Part set")
    before,fixed,rest=load(prior,old)
    after,unchanged,kept=load(current,new)
    require(fixed==unchanged, "Unrelated suspension rows changed")
    require(rest==kept and len(kept)>4,"Bushing, steering or pin changed")
    require(sum(row[1]=="Joint stem" for row in kept)==4, "Not all four stud profiles checked")
    require(not any(new["checks"].values()),"Recheck triangle quality")
    changes={}
    for key in TARGETS:
        gear=key=="rack"
        pieces=after[key]
        old_hits=offsets(before[key],gear)
        new_hits=offsets(pieces,gear)
        require(old_hits["Joint stem"]>0 and not any(new_hits.values()),"Recheck the corrected joints")
        internal=count(pieces,lambda p: not gear or p.label in RACK)
        require(not internal["contacts"],"Internal crossings in "+key)
        shells=[]
        for sign in ((1,-1) if gear else (1,)):
            labels=JOINT|(SHANK if gear else FLANGE)
            group=[p for p in pieces if p.label in labels and (not gear or p.mesh.p[:,0].mean()*sign>0)]
            shells.append(envelope(group,0 if gear else 3))
        changes[key]=dict(previous=old_hits,current=new_hits,intraPart=internal,envelopes=shells)
        if not gear:
            changes[key]["mounts"]=seats(pieces)
        print(key,old_hits,"to",new_hits,internal["pairs"],"pairs",[(s["triangles"],s["euler"]) for s in shells])
    print(len(fixed),"unchanged rows",len(kept),"unchanged patches")
    report(output,dict(
        previous=PRIOR, suspension=digest(current/"index.json"), manifestSha256=digest(manifest),
        unaffectedRows=len(fixed), retainedPatches=len(kept), unaffectedParts=len(new["parts"])-len(TARGETS),
        checks=changes
    ))


if __name__ == "__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for field in ("prior","manifest","output"):
        cli.add_argument(field,type=Path)
    analyze(**vars(cli.parse_args()))
