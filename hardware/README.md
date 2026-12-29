# Chassis Atlas · Metric hardware 0.1

Choose a part in **parts.csv** or the app. Open its **STEP** file in a solid CAD program. Every model is a solid in millimetres. The Python generators and catalog are the editable design sources. A STEP import normally brings in a solid without its original feature history.

## What is here

- 50 regular hex head screw envelopes, across M5, M6, M8, M10, M12 and M16. Length is measured from the bearing face to the end of the shank. Lengths are a project selection, not an inventory or a claim about stock.
- Six regular hex nut envelopes and six normal-series plain washers.
- Two partial aftermarket examples, Dorman 611-964.1 and 610-254. The wheel nut has a documented 19 mm hex, M12 × 1.5 thread designation and 60° included cone angle. The stud has a documented 16.129 mm head diameter. Several other dimensions are estimates.
- Two GM catalog callouts in **parts.json** have no matching released stock geometry. A generic M8 × 35 and an M12 × 30 screw do not establish replacements for those bolts.

## How to use the geometry

The thread axis is local Z. For screws and studs, the underside of the head is at Z = 0. The shank extends toward negative Z. Nuts and washers start at their lower face and rise along positive Z. The wheel nut starts at the small end of its cone. This end is not a verified installed seating datum. Across-flats width is normal to X.

Threads are represented by a **plain nominal major-diameter** external cylinder and matching open bore. Pitch is a property in the catalog. Helices, runout, class of fit, installation torque, strength, coatings and engagement are outside this set. The bore is not a tap-drill size. The indicated minor diameter is a calculated basic thread dimension. Do not use contact between matching simplified threads as a test of physical fit. The stud uses a smooth knurl envelope. Do not use it to size a press fit.

Nominal screw head heights, maximum hex widths, maximum regular nut heights, minimum washer bores, maximum washer outside diameters and nominal washer thicknesses are intentional. Selected ranges, dimensional conventions and source links are in **parts.json**. The head lands, corner chamfers, end treatments and several wheel-part features are simplified. A standard reference is not certification of compliance, production tolerance, vehicle application or material grade.

**Watch for conflicting source precision.** The stud listing gives a 41.5 mm under-head length, 0.31 in shoulder and 1.33 in thread. The latter two sum to 41.656 mm. The model uses the 41.5 mm total and 33.782 mm thread, leaving 7.718 mm for the shoulder. The 12.73 mm knurl label and 0.5 in specification also differ by 0.03 mm. That difference matters to a press fit. The nut uses the listed 0.905 in length (22.987 mm), consistent with its rounded 23 mm description. Its 0.972 in width is interpreted as the maximum bulge diameter. Its end diameter and cone location remain estimates.

## Inspection

The generator reads every STEP back into Open CASCADE. **CAD-checks.json** logs solid validity, volume, axial limits and applicable seat, bore, hex, radius and outside-diameter checks. The 0.0001 mm numerical comparison threshold tests the file against the recipe. It says nothing about real-part tolerance. An unmodeled grade, recess, seat offset, flange or mating surface can invalidate an application even after every check passes.

The diagrams, product photos and tables are linked in the catalog. The package contains project-generated geometry. No manufacturer approval is implied.

## Regenerating locally

Use Python 3.12 in a virtual environment. Install the pinned modules from **requirements.txt** and run **python build.py ../build/hardware** from the hardware source directory. Never run unreviewed scripts from downloaded contributions. The desktop app does not need Python.
