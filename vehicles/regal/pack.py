"""Build the study. Run `python -m vehicles.regal.pack OUTPUT_FOLDER SECTION` for sections 0 to 4, then with `join`."""

from ..common.pack import main
from .parts import CAR

if __name__ == "__main__":
    main(CAR)
