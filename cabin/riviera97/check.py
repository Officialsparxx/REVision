"""Check the editable Riviera fascia and compare its layout with a second view.

Run from the repository root with python -m cabin.riviera97.check.
Observations and limits of the comparison are in docs/riviera-cabin.md.
"""

import numpy as np

from .stack import FINISHES, components, panel

# Visual readings from Buick, 1997 Riviera owner's book, printed page 3-10.
# Pixel origin is the upper left of a 1400-pixel-wide rendering of the full page.
CENTRES = {
    "P SCAN": (748, 223), "EJECT": (805, 223), "SEEK": (748, 286), "TUNE": (805, 286),
    "SOURCE": (750, 459), "AM-FM": (811, 459), "Volume face": (779, 392),
    "Tone": (890, 356), "BASS": (952, 355), "TREB": (1001, 355), "FADE": (1052, 355),
    "BAL": (1101, 355), "HRS": (1150, 355), "MIN": (1190, 355),
    "Tape EJECT": (881, 403), "Tape RECALL": (1190, 403), "Cassette flap": (1038, 401),
    "Preset 1": (883, 451), "Preset 2": (945, 451), "Preset 3": (1006, 451),
    "Preset 4": (1068, 451), "Preset 5": (1130, 451), "Preset 6": (1191, 451),
}


def local_reference():
    p=panel()
    frame=np.column_stack([p.right,p.up,p.normal])
    np.testing.assert_allclose(frame.T@frame,np.eye(3),atol=1.e-12)
    assert np.linalg.det(frame)>0
    bounds={}
    parts=dict(components())
    for key,surfaces in parts.items():
        groups={}
        for obj in surfaces:
            assert obj.finish in FINISHES
            assert obj.faces.shape[1] in (3,4)
            assert 0<=obj.faces.min() and obj.faces.max()<len(obj.points)
            assert np.isfinite(obj.points).all()
            groups.setdefault(obj.name,[]).append((obj.points-p.origin)@frame)
        for name,patches in groups.items():
            v=np.vstack(patches)
            bounds[key,name]=np.stack([v.min(0),v.max(0)])
    for key,name,xy in [('radio','Receiver return',[183.5,104.3]),
                        ('bezel','Rolled edge',[207.,187.]),('climate','Climate return',[183.5,49.66])]:
        np.testing.assert_allclose(np.ptp(bounds[key,name],axis=0)[:2],xy,atol=.001)
    return {name:b for (part,name),b in bounds.items() if part in ('radio','flap')}


def check():
    radio=local_reference()
    # Register the outside of the switch banks. The control centres are not
    # included as correspondences. The receiver case is not visible in this view.
    corners=np.array([[radio[n][i,0],radio[n][j,1],1.] for n,i,j in [
        ('P SCAN',0,1),('Smoked display',1,1),('Preset 6',1,0),('SOURCE',0,0)]])
    pixels=np.array([[722,202],[1218,201],[1218,472],[723,472]])
    design=np.linalg.lstsq(corners,pixels,rcond=None)[0]
    predicted=np.array([[*radio[name].mean(0)[:2],1.] for name in CENTRES])@design
    offsets=predicted-np.array(list(CENTRES.values()))
    errors=np.linalg.norm(offsets,axis=1)
    for name,delta,e in zip(CENTRES,offsets,errors,strict=True):
        print(f"{name:14} dx {delta[0]:+5.1f}   dy {delta[1]:+5.1f}   {e:5.1f} px")
    rms=np.sqrt(np.mean(errors**2))
    width=pixels[1,0]-pixels[0,0]
    print(f"{len(errors)} centres, RMS {rms:.2f} px ({100*rms/width:.2f}% of active width), max {max(errors):.2f} px")
    # Catch future misregistration. These are regression limits, not measurement uncertainty.
    assert rms<8 and max(errors)<16


if __name__=='__main__':
    check()
