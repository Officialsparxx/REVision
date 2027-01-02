"""Generate one isolated FE2 reference per invocation. All sketches in mm."""

import argparse
from pathlib import Path

from . import component, suspension


def centered(x, y, z0, z1, openings=()):
    return dict(bounds=(-x, -y, z0, x, y, z1), holes=openings)


def annular(radius, bore, lo, hi):
    return centered(radius, radius, lo, hi, [((0, 0, (lo + hi) / 2), bore)])


def jounce(api, d):
    """One free bumper and one annular insert used twice.

    The blend stations, returned ears and relief are inferred from the
    photographs. Keep the insert separate. Do not imply a buried plate.
    """
    k = api.k
    length, width, height = d["stopLength"], d["stopWidth"], d["stopHeight"]
    depth = d["seatDepth"]
    eye, bore = d["stopInsert"] / 2, d["stopBore"] / 2
    shoulder = d["shoulderLength"] / 2
    tip = d["tipLength"] / 2
    end = d["stopTerminal"] / 2
    centers = (-d["stopPitch"] / 2, d["stopPitch"] / 2)

    def station(level, half_width, half_length):
        return level, k.rect(-half_width, half_width, -half_length, half_length)

    head = k.loft(k.Z, [
        station(-height, end, tip),
        station(-height + 0.9, end + 2.4, tip + 2.1),
        station(-height + 2.6, end + 3.9, tip + 4.3),
        station(-41, width / 2 - 1, shoulder - 1.3),
        station(-38, width / 2, shoulder),
        station(-27, width / 2, shoulder),
        station(-13, width / 2 - 0.45, shoulder - 1.2),
        station(-4, width / 2 - 1.2, shoulder - 2.8),
        station(-1, width / 2 - 2.2, shoulder - 3.4),
        station(0, width / 2 - 3.6, shoulder - 4),
    ], blend=5.2)
    flange = k.prism(k.Z, -depth - 1.6, 0, k.rect(-16.7, 16.7, -length / 2, length / 2), blend=15)
    flange = k.fillet_at(flange, k.Z, -depth - 1.6, 1)
    form = k.fuse(head, flange)
    # Top cavity, with an offset flat lip and a row of blind impressions.
    pocket = k.loft(k.Z, [
        station(-d["recessDepth"], 7, 29), station(-d["recessDepth"] + 2, 9.4, 32),
        station(-2.6, 10.4, 35), station(0.8, 11.2, 35.7),
    ], blend=6)
    pocket = k.translate(pocket, (2.5, 0, 0))
    dimples = [k.cylinder((-13.6, y, -4), k.Z, 3.1, 5) for y in (-32, -16, 0, 16, 32)]
    form = k.cut(form, pocket, *dimples)
    # Relief below the insert is larger than the nominal hole in the molding.
    # This exposes the ring from each side without cutting the upper rail face.
    clearance = [k.cylinder((0, y, -height), k.Z, eye + 1.3, height - depth) for y in centers]
    seats = [k.cylinder((0, y, -depth - 1), k.Z, eye, depth + 2) for y in centers]
    form = k.cut(k.cut(form, *clearance), *seats)
    holes = [((0, y, -depth / 2), eye) for y in centers]
    yield "molding", form, centered(width / 2, length / 2, -height, 0, holes)

    ring = api.gp.turned([
        (bore + 0.25, -depth), (eye - 0.25, -depth), (eye, -depth + 0.25),
        (eye, -0.25), (eye - 0.25, 0), (bore + 0.25, 0), (bore, -0.25), (bore, -depth + 0.25),
    ])
    yield "insert", ring, annular(eye, bore, -depth, 0)


def link(api, d):
    """Loose coaxial study, with no head or nut inference from the thread."""
    size, length = d["linkSize"], d["linkLength"]
    rod = api.k.cylinder((0, 0, -length), api.k.Z, size / 2, length)
    yield "shank", rod, centered(size / 2, size / 2, -length, 0)
    t = d["cupGauge"]
    tube = d["spacerGuide"] - 2 * t
    bore, radius = d["linkBore"] / 2, d["linkTubeOD"] / 2
    sleeve = api.gp.turned([(bore, -tube), (radius, -tube), (radius, 0), (bore, 0)])
    yield "sleeve", sleeve, annular(radius, bore, -tube, 0)
    r = d["cupWidth"] / 2
    cup = api.gp.turned([
        (bore, -t), (9.8, -t), (11.4, -t + 0.2), (13.6, -t + 0.91),
        (16, 1.5), (r, 3.9), (r, 4.35), (r - 1, 4.9),
        (15.2, 3.2), (13.3, 1.45), (11.5, 0.41), (9.4, 0), (bore, 0),
    ])
    hole = [((0, 0, -t / 2), bore)]
    yield "cup", cup, centered(r, r, -t, 4.9, hole)
    b, m, h = d["bushID"] / 2, d["bushOD"] / 2, d["bushDepth"]
    rubber = api.gp.turned([
        (b + 0.7, 0), (9.4, 0), (11.4, 0.57), (12.9, 1.54), (14.7, 3.36),
        (m - 0.23, 5.4), (m, 7.1), (m, 10.6), (m - 0.45, 12.7),
        (13.6, 15.2), (11.7, 16.6), (9.6, 17), (7.6, 17),
        (7.35, 17.55), (7.1, h - 0.4), (6.55, h), (b + 0.45, h), (b, h - 0.6), (b, 0.7),
    ])
    yield "insulator", rubber, annular(m, b, 0, h)


def masters(api, group):
    yield from {"jounce": jounce, "link": link}[group](api, suspension.dimensions())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("group", choices=suspension.GROUPS)
    parser.add_argument("out", type=Path)
    parser.add_argument("--from-cad", type=Path, help="Convert the checked solids' full mesh to NPZ and GLB.")
    args = parser.parse_args()
    if args.from_cad is None:
        print(component.save(args.out, args.group, suspension.metadata, masters))
        return

    from .export import write

    parts, meta = component.assemble(args.from_cad, suspension.metadata(args.group))
    print(write(args.out, parts, meta))


if __name__ == "__main__":
    main()
