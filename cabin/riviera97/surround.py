"""Circular instrument and vent returns on the existing dashboard surface.

The supplied master is an XZ grid with relief along Y. Keep all the stock
faces except those forming the narrow, sampled lip around each circular
opening. The outer panel and the deep centre of every recess stay fixed.
"""

from dataclasses import dataclass

import numpy as np
import shapely as sh

from .surfaces import Face,Surface,rounded,triangles


@dataclass(frozen=True)
class Opening:
    name: str
    centre: np.ndarray
    normal: np.ndarray
    right: np.ndarray
    up: np.ndarray
    radius: float
    depth: float
    gauge: bool

    def cut(self,points):
        x,y,z=self.centre
        delta=np.hypot((points[:,0]-x)*(1.+.000000006*x*x),
                        (points[:,2]-z)*1.026)-self.radius
        return (delta<7.) & (delta>-4.4)

    def rings(self,skin):
        count=192 if self.radius>40 else 128
        theta=np.arange(count)[:,None]*(2.*np.pi/count)
        radial=np.cos(theta)*self.right+np.sin(theta)*self.up
        edge=3.16 if self.gauge else 1.56
        width=4.93-edge
        # A short tangent reaches the trim ring, followed by the cylindrical
        # pocket for the gauge cup or the switch. Depth is a display estimate.
        profile=[(5.29,0.),(4.94,.008)]
        a=np.linspace(0.,np.pi/2,9)[1:]
        profile.extend(zip(edge+width*(1.-np.sin(a)),2.46*(1.-np.cos(a)),strict=True))
        profile.extend([(edge,4.9),(edge,10.5)])
        if self.gauge:
            profile.extend([(edge,19.4),(edge,28.7),(edge-.45,33.0)])
        else:
            profile.append((edge,14.2))
        for excess,depth in profile:
            pos=self.centre+(self.radius+excess)*radial
            blend=min(1.,depth/2.46)
            pos[:,1]+=(1.-blend)*(skin(pos[:,0],pos[:,2])-pos[:,1])
            yield pos-self.normal*depth
        for excess,back in [(edge,self.depth-3.45),(edge-.33,self.depth-1.36),
                            (edge-1.03,self.depth-.41),(-1.26,self.depth-.033),(-2.54,self.depth)]:
            pos=self.centre+(self.radius+excess)*radial
            pos[:,1]=skin(pos[:,0],pos[:,2])-back
            yield pos


@dataclass(frozen=True)
class StackPocket:
    """Roll the carrier around the two measured-on-model panel envelopes.

    The late wood edge and the early moulding share the same local origin.
    This is a model construction margin. Physical installation is unknown.
    """
    face: Face
    name: str = "Centre stack"

    def cut(self, points):
        dx,dz=np.abs((points-self.face.origin)[:,[0,2]]).T
        return (dx<108.9) & (dz<98.1) & ((dx>89.5) | (dz>77.5))

    def rings(self, skin):
        # Depth behind the face, horizontal and vertical half-extent, top
        # and bottom radii, and blend to the surrounding curved panel.
        sections=[
            (0.,106.84,96.14,7.69,10.70,1.),
            (.02,106.31,95.61,7.13,10.15,.997),
            (.15,105.87,95.17,6.69,9.71,.96),
            (.45,105.42,94.72,6.24,9.26,.85),
            (.82,105.07,94.37,5.89,8.91,.66),
            (1.26,104.82,94.18,5.72,8.74,.41),
            (1.91,104.66,94.1,5.57,8.59,.12),
            (3.,104.61,94.08,5.53,8.55,0.),
            (7.,104.61,94.08,5.53,8.55,0.),
            (18.02,104.61,94.08,5.53,8.55,0.),
            (20.27,104.37,93.81,5.86,8.91,0.),
            (22.12,103.48,92.76,6.34,9.11,0.),
            (23.,101.22,90.76,6.81,9.72,0.),
            (23.33,98.21,87.65,7.03,9.91,0.),
            (27.62,97.54,86.65,6.71,7.56,0.),
        ]
        for depth,w,h,top,bottom,blend in sections:
            rect=rounded(0.,0.,2*w,2*h,[top,top,bottom,bottom],18)
            pos=self.face.at(*rect.T,-depth)
            pos[:,1]+=blend*(skin(pos[:,0],pos[:,2])-pos[:,1]-depth)
            yield pos
        for w,h,depth in [(97.37,85.42,32.12),(96.83,83.21,33.57),(96.,82.,34.)]:
            rect=rounded(0.,0.,2*w,2*h,4.9,18)
            x=self.face.origin[0]-rect[:,0]
            z=self.face.origin[2]+rect[:,1]
            yield np.column_stack([x,skin(x,z)-depth,z])


def outside_edges(polygons):
    edges=np.column_stack([polygons.ravel(),np.roll(polygons,-1,axis=1).ravel()])
    lines,counts=np.unique(np.sort(edges,axis=1),axis=0,return_counts=True)
    assert counts.max()==2
    return lines[counts==1]


def join(points,indices,openings,skin,finish):
    """Return matching boundaries at full native precision. No resampling of retained cells."""
    v=np.asarray(points,dtype=np.float64)
    cuts=np.zeros(len(v),dtype=bool)
    for opening in openings:
        cuts|=opening.cut(v)
    replace=cuts[indices].any(axis=1)
    kept=indices[~replace]
    used,remap=np.unique(kept,return_inverse=True)
    yield Surface("Dash • instrument surround",finish,v[used],remap.reshape(kept.shape))

    edge=outside_edges(indices[replace])
    assert np.isin(edge,used).all()
    outlines=sh.get_parts(sh.polygonize(sh.linestrings(v[edge][:,:,[0,2]])))
    front=[]
    back=[]
    for area in outlines:
        if area.interiors:
            front.append(sh.Polygon(area.exterior))
        else:
            back.append(area)
    assert len(back)==len(openings)
    heights={(x,z):y for x,y,z in v[np.unique(edge)]}
    outside=[]
    inside=[]
    for opening in openings:
        rings=np.stack(list(opening.rings(skin)))
        ix=np.arange(rings.shape[0]*rings.shape[1]).reshape(rings.shape[:2])
        # The circumferential direction is CCW as seen by the occupant.
        grid=np.stack([ix[:-1],np.roll(ix[:-1],-1,axis=1),
                       np.roll(ix[1:],-1,axis=1),ix[1:]],axis=-1)
        yield Surface(opening.name+" • moulded return",finish,rings.reshape(-1,3),grid.reshape(-1,4))
        for group,ring in [(outside,rings[0]),(inside,rings[-1])]:
            group.append(sh.Polygon(ring[:,[0,2]]))
            heights.update({(x,z):y for x,y,z in ring})
    for name,cells,holes in [("outer",front,outside),("inner",inside,back)]:
        shells=sh.MultiPolygon(cells)
        openings2d=sh.MultiPolygon(holes)
        if not (shells.is_valid and openings2d.is_valid and shells.contains(openings2d)):
            raise ValueError("Unexpected instrument panel boundary at "+name)
        xz,faces=triangles(shells.difference(openings2d))
        coords=np.array([(x,heights[x,z],z) for x,z in xz])
        yield Surface("Dash • "+name+" returns",finish,coords,faces[:,::-1])
