"""Solve the photo cameras and landmarks. Run `python -m vehicles.regal.cameras` to rewrite landmarks.json."""

from pathlib import Path

from ..common.cameras import solve
from .datums import HEIGHT, HUB_HEIGHT

if __name__ == "__main__":
    solve(Path(__file__).parent, HEIGHT, HUB_HEIGHT)
