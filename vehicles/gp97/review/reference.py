"""Identity of the frozen, pre-guard sections used by the first 1997 review.

The original model stays reopenable after edits to the authoring scripts.
Never label a new build as that earlier source. Accept only the archived
section set or the source fingerprint that is actually installed.
"""

from hashlib import file_digest
from pathlib import Path

from ..pack import fingerprint

DRAWING = "c32ceefb3deb8d5362c7a316e176643f379e63c30f139c31bb886f7a2aa07fc8"
DETAIL = "518c3aaba40014dcfbbd719406fbbeaaee735eb291f4485b6d8590e3bdee3bbb"
TABLE = "2e22300aba8de63116d239ebbaa94da9c0258df85e7359b07462c8951c676aad"
SECTIONS = (
    "ed4cd302a5dee099d23e72194160cba87055e1223974ff081acfe260744f5968",
    "1ead4361aac1fb063eef9d1a3999e89f2a5e0113449cdb905f6e5e216e581b62",
    "d1c860bcf95e6212b40f3342fccaf4a0740b7dc2da3d0b467c094be5a8eef96a",
    "5461fe0fe1f6a8a091a007dfbcf36a8db3f588d4553d85c861c2bae0d4b10031",
    "4710ca3ca0c46e6b2ad105544f602e8bc2f398480342885b7e6acce74bda4870",
)


def saved_source(folder, source):
    if source == fingerprint():
        return True
    if source != DRAWING:
        return False
    for i, expected in enumerate(SECTIONS):
        with (Path(folder) / f"section{i}.npz").open("rb") as stream:
            if file_digest(stream, "sha256").hexdigest() != expected:
                return False
    return True


def matches_revision(verified_table, current_revision):
    """Caller verifies the complete table checksum and streams independently."""
    source = verified_table["source"]
    if source == DRAWING and verified_table["revision"] == DETAIL:
        return verified_table["tableSha256"] == TABLE
    return source in (DRAWING, fingerprint()) and verified_table["revision"] == current_revision
