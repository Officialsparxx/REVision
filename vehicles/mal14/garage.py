"""Attach the study list to one local Core session."""

import argparse
import json
import sys
from pathlib import Path

from .applications import APPLICATIONS, REVISION, ROOT
from .catalog import review
from .export import STEM

sys.path.insert(0, str(ROOT / "tools"))
from build_app import deliver, generate  # noqa: E402


def inputs(directory):
    table = json.loads((directory / (STEM + ".json")).read_text(encoding="utf-8"))
    if table.get("revision") != REVISION or [a["code"] for a in table["applications"]] != [
        a.code for a in APPLICATIONS
    ]:
        raise ValueError("Rebuild the model after an application change")
    # Every reference, choice and assignment must be current. Core also
    # validates the content digest and all native byte counts before use.
    if any(table.get(k) != v for k, v in review(table["entries"]).items()):
        raise ValueError("Review the native metadata against its source")
    return table, (directory / (STEM + ".gz")).read_bytes()


def garage(assets, directory, dest):
    if dest.exists():
        raise FileExistsError("Preserve previous Garage builds")
    result = generate(assets, None, ROOT / "node_modules", exterior_review=inputs(directory))
    deliver(dest, *result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("assets", type=Path, help="Hardware build parent")
    parser.add_argument("directory", type=Path, help="Native study output")
    parser.add_argument("dest", type=Path, help="New local HTML file")
    args = parser.parse_args()
    garage(args.assets, args.directory, args.dest)
