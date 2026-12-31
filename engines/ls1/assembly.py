"""Build a stand-alone LS1 reconstruction one independently checked stage at a time."""

import argparse
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--source", type=Path, help="Seed a new revision from unchanged part groups")
    parser.add_argument(
        "stage",
        choices=(
            "carry",
            "block",
            "mount",
            "housing",
            "sump",
            "peripherals",
            "step",
            "contacts",
            "seats",
            "floor",
            "mesh",
            "sections",
        ),
    )
    args = parser.parse_args()
    from casting import exchange

    if args.source is not None:
        if args.stage != "carry" and args.stage not in exchange.RECIPES:
            parser.error("--source requires carry or an individual component stage")
        exchange.carry_unchanged(args.folder, args.source, skip=args.stage)
    if args.stage == "carry":
        if args.source is None:
            parser.error("carry needs a previous revision via --source")
        return
    if args.stage in exchange.RECIPES:
        exchange.build_group(args.folder, args.stage)
    elif args.stage == "peripherals":
        for group in ("mount", "sump"):
            exchange.build_group(args.folder, group)
    elif args.stage == "step":
        exchange.assembly(args.folder)
    elif args.stage == "contacts":
        exchange.contacts(args.folder)
    elif args.stage == "seats":
        exchange.seats(args.folder)
    elif args.stage == "floor":
        from casting import floor

        floor.export(args.folder)
    elif args.stage == "sections":
        from casting import sections

        sections.export(args.folder)
    else:
        from casting import mesh

        mesh.export(args.folder)


if __name__ == "__main__":
    main()
