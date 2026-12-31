"""One visual reference for the 20 black wheel-nut covers. See docs/grand-prix.md."""

import json
from hashlib import sha256
from pathlib import Path

# Original dark lip returns to the old button at X=59 in the wheel frame.
# No seat, thread engagement or fitted depth was measured.
BASE_X = 59.0


def recipe():
    return dict(
        units="mm",
        status="Exterior reference only. Smooth opening. No threads, wheel nut or seat.",
        catalog=dict(gm="10028614", color="black", length=29.0, major=24.0, pitch=2.0, quantity=20),
        replacement=dict(dorman="611-605", acrossFlats=19.0, depth=29.0, material="plastic"),
        estimates=dict(barrelRadius=13.9, shoulder=17.0, bevel=0.8, recessRadius=7.7, crown=2.5),
    )


def design_id():
    digest = sha256(json.dumps(recipe(), sort_keys=True).encode())
    for name in ("cover_specs.py", "cover.py", "rotors.py"):
        digest.update(Path(__file__).with_name(name).read_bytes().replace(b"\r\n", b"\n"))
    return digest.hexdigest()
