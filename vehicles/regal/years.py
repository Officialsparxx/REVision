"""What differs between the model years. Everything else is shared.

Eight photos of a 1997 1/2 GS and nine of a 1998 GS were read separately. 114 body points placed again
from the 1997 1/2 photos alone moved by 4 mm at the median. Two moved by slightly more than two standard
deviations, fewer than chance alone would give. So one body serves both years, and only the records
below change.
"""

# The published sizes of each year, in the units of their source. Source keys refer to packs/gm-3800.json.
YEARS = {
    1997: dict(
        name="1997½",
        vehicle="US 1997½ Buick Regal GS sedan",
        source="reg97book",
        label="Shared exterior · US brochure · inches",
        unit="in",
        values=dict(length=196.2, width=72.7, height=56.6, wheelbase=109.0, frontTrack=62.0, rearTrack=61.3),
        note="Page 5 of the 1997 US brochure, GS column. In millimetres these sizes match the 1998 Canadian table within 2 mm.",
    ),
    1998: dict(
        name="1998",
        vehicle="US 1998 Buick Regal GS sedan",
        source="reg98ca",
        label="Shared exterior · Buick Canada · metric",
        unit="mm",
        values=dict(length=4984, width=1845, height=1438, wheelbase=2769, frontTrack=1576, rearTrack=1556),
        note="Page 14 of the 1998 Canadian brochure. The exterior uses these sizes for both years.",
    ),
}
