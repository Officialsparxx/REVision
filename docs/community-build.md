# Community review build

Open **REVision-Community.html** to try the detailed stock models offline. The Community review kit includes the application source, model inputs, tests and CAD tools. The [code license](../LICENSE) covers the original software. The kit remains a local review candidate and [model licensing](../NOTICE) is still open.

| Capability | Core | Community review | Full local study |
| --- | --- | --- | --- |
| Catalog, evidence, local parts, hardware and comparisons | Yes | Yes | Yes |
| Detailed Riviera, hood, trunk, isolation and assembled GLB | — | Yes | Yes |
| Provisional Grand Prix GTP front cradle | — | Yes | Yes |
| Cut, GT Wide, Swap Bench and research archive | — | — | Yes |

The [separate Stock and Cut review](model-downloads.md#stock-and-cut-review) uses a different build command and a verified Cut-only pair. This leaves Core, Community, the standard stock downloads and the private kit archive independent.

The 1997 Riviera Supercharged is a visual reconstruction. Other supported 1995–99 configurations share its exterior under the year, body, tire and dimensional checks in the source. Their powertrains are omitted. The Grand Prix study covers the front cradle and steering. None of these studies establishes physical fit.

## Rebuild from the review kit

Open a terminal in the extracted **Source** folder. Install the locked JavaScript dependencies, copy the included hardware to the local build folder, and run the tests and build. The copy command expects a new destination.

~~~text
npm ci --ignore-scripts
python -c "from shutil import copytree; copytree('../Hardware','build/hardware')"
npm run lint
npm test
node tests/panels.mjs models
python tools/build_app.py build build/REVision-Community.html --community-models models
python tools/release.py build/hardware build --community
~~~

Alternatively, generate the hardware with the [hardware guide](../hardware/README.md). Run the Core and Community checks in [validation](validation.md) before replacing any earlier build. A source checkout without external model inputs can build Core independently.

## What the model files contain

The two model pairs are `stock.json` with `stock.gz`, and `chassis.json` with `chassis.gz`. The JSON describes groups, surface materials, counts and the original panel motion data. The compressed binary holds indexed render surfaces. The viewer decodes these in `app/library.mjs`. In **Body study**, choose **Use in Blender** to export the selected detailed layers as an editable assembled GLB. These are mesh inputs. Native vehicle construction files and source photographs remain separate. The local plate designer has its own [editable dimension format](parts-layout.md).

## Review a revision

1. Check the application, evidence, authorship, permitted uses, exclusions and outstanding uncertainty. Record who reviewed the change. See [governance](../GOVERNANCE.md).
2. Inspect the model pairs independently. The Community builder reads only the two named pairs. The fingerprints in `packs/community-models.json` identify the current candidate. The data fingerprint covers the gzip bytes. The metadata fingerprint covers the sorted, compact JSON produced by `check_community_model` in `tools/build_app.py`. Fingerprints identify revisions only. They convey no approval or license.
3. Keep the source list in `tools/community-files.txt` explicit. All editions use its `packs/profiles/` entries to select catalog profiles. Review each addition. Do not include working directories, photo archives, credentials, personal kits or user layouts. Keep generated model inputs outside the tracked source tree.
4. Check the resulting package, open it offline and rebuild from the extracted source. Verify that Community has the two intended models and no private assets. Test the self-contained master first. See the [engine integration notes](series-ii.md) before changing assembly dependencies.

The app never publishes a build, submits a design or grants redistribution rights. Anyone deciding to share a file should first review its actual contents. A layout may contain private labels, notes and dimensions even when no external STL is attached.
