# Downloading one model

Open **Garage → Model library → Downloads** to see packages in your edition. Use **All vehicles** to search the complete catalog or **3D studies** to include available downloads, shared references and component studies. If you have the first Windows preview, use the Garage menus below. The [public model library](library.md) lists individual ZIPs, supported selections and checksums.

Choose a vehicle in **Garage** and select **Download full sized version**. Check the name, contents, size and source under the button. Changing make, year, trim or body updates the selection. A shared exterior can offer its explicitly named reference car while it is on screen. A disabled button means that this edition has no full-size package for that selection.

- **REVision for Windows** installs the selected stock model, checks its contents and opens it in Garage. **Installed on this PC** means the same Windows account can reopen it offline. A matching ZIP beside the program allows an offline install. See [storage, recovery and system requirements](desktop.md).
- **Included in this viewer** saves another copy of an embedded package. The original-resolution [1997 Buick Riviera ZIP](https://github.com/Officialsparxx/REVision/releases/download/riviera-1997-v1/Riviera-1997-Full.zip) is 50,759,979 bytes and includes the body, cabin and both L67 and L36 alternatives. Engine and Garage use the same ZIP. Leave it zipped for the Windows app.
- **GitHub** in the standalone Core HTML saves the listed release asset through the browser. Compare the downloaded file's SHA-256 with **File checksum**. A browser download leaves the open HTML unchanged.
- **Hardware** saves the selected STEP solid in millimetres. A displayed stack still has individual parts.

Paint, open panels, hidden parts and isolation do not change the stock download. Optional kits, personal routes, layouts, photos and the private index stay separate. For a mesh of the selected layers use the existing GLB export in Body study or Engine.

## Optional Grand Prix study

A local build accepts either the original exterior or the later assembly of the **1997 US Pontiac Grand Prix GTP sedan**. These are separate optional inputs for that exact car. Core, Community, Windows and the published model list are unchanged. **Download full sized version** saves the selected study's native surface table, geometry, normals, integrity manifest and short guide. Reference photos, private projects and the separate front-frame package are excluded.

Use a fresh output name. The [local viewer guide](grand-prix-viewer.md) lists every step.

~~~text
python tools/build_app.py build review/REVision-Grand-Prix.html --grand-prix EXTRACTED_FOLDER/geometry
~~~

For a standalone review you may also specify `--grand-prix-cradle CHECKED_CHASSIS_FOLDER` with the matching pinned chassis files. **Front frame** stays separate. Its provisional hub overlaps the estimated rotor web. Keep this ZIP out of the Windows stock installer.

The viewer checks geometry and normals against the embedded digests. **Body study** saves a visible selection in its assembled coordinates as GLB (32-bit metres) and its bounds as JSON (millimetres). Use the native ZIP for original polygon order, both wiper options and hidden alternatives. It stores 64-bit positions in millimetres. Storage width cannot restore lost precision from earlier conversions.

- **Sedan Native** covers the exterior only. Its rough cabin and wheel housings are visual backings.
- **Assembly Native** includes revised glass, roof and wheel mounting geometry, a cabin, host components, the partial L67 and MN7, and a schematic underbody. Read its bundled guide before measuring raw positions. Apply the one recorded powertrain translation to the shared series section. Its original triangles, quads, repeated corners and source precision survive in the ZIP. The display split skips 73 zero-area triangle halves. The reference harness and old backing groups are separate options. Both studies remain visual reconstructions with unverified physical fit.

## Stock and Cut review

The original holder, Riviera script plate and screws start visible on all nine US 1995–99 Riviera selections using the stock 1997 nose. [GM bracket 25556786](https://www.gmpartsgiant.com/parts/gm-bracket-f-25556786.html) lists these years. The existing stock ZIP supplies one reference assembly. The [1999 Silver Arrow](riviera-cabin.md#1999-silver-arrow) adds viewer details only. Clear **Front display plate** to hide the assembly for this selection. Use **Body study → Isolate part → Front display plate and carrier** to inspect or export it. The carrier stays off modified bumpers. Previously released viewers keep their original default.

Riviera emergency placeholders include a generic estimated front rim with a [nominal passenger blank](https://www.txdmv.gov/sites/default/files/body-files/License_Plate_Specifications.pdf#page=4). These remain opt-in. The overlapping E-body listings for [1639026](https://www.gmpartsgiant.com/parts/gm-brkt-frt-lic-1639026.html) and [20684521](https://www.gmpartsgiant.com/parts/gm-brkt-frt-lic-black-20684521.html) leave the exact early mounting shape and substitutions unresolved. The blank and carrier supply no registration data or verified mounting dimensions.

The separate local review adds **Cut** to the two 1997 trims. The geometry is REVision’s visual reconstruction of [sqrivi’s bumper project on Riviera Performance](https://rivperformance.editboard.com/t5729-write-up-front-rear-bumper-modification). It retains stock wheels and adds the short front and rear covers, tabs, lamps, outlets, mirror signals and modified deck. There are no source photos, separate deck lip, GT Wide assets or private research data in the add-on. The geometry and original panel order are preserved. Lighting between retained samples is interpolated along the panel edges. Mounting, crash performance and fit remain unverified.

With the checked stock inputs and the separate pair from the review ZIP’s `geometry` directory, build into a new directory and compare with the same revision’s stock HTML. The packaging test checks the exact pair, the stock download, the source credit and every other embedded resource. The review ZIP supplies build inputs only. Windows continues to install the stock ZIP.

```text
python tools/build_cut.py build review-cut Riviera-1997-Full.zip models geometry
python tests/cut_review.py stock/REVision-Stock.html review-cut
node tests/model-downloads.mjs review-cut/REVision-Cut-Review.html Riviera-1997-Full.zip
```

Keep the mixed local kits out of this process. The Cut review has no hosted entry. The maintainer retains the attribution, redistribution and publication decisions.

## Maintainer setup

The public list in `packs/model-downloads.json` currently contains the stock Riviera. A catalog variant can assign a package ID to each applicable body in `modelDownloads`. An assignment alone never creates a link. Only reuse an ID for variants actually supplied by that package. A shared exterior reference uses the same eligibility checks as Garage. Personal vehicle files cannot set download destinations.

For each reviewed public ZIP, use its assigned ID as the key in the public list. Each value has four fields.

| Field | Meaning |
| --- | --- |
| `label` | User-facing model and contents, including any scope restrictions |
| `url` | Direct HTTPS GitHub release asset under `github.com/OWNER/REPO/releases/download/TAG/FILE.zip` |
| `bytes` | Positive integer length of the final ZIP in bytes |
| `sha256` | Lowercase, 64-digit hexadecimal SHA-256 of that ZIP |

Use simple tag and file names with letters, digits, hyphens, underscores or dots, beginning with a letter or digit. Keep one release asset per independently selectable package. A make or family can group many such files. GitHub documents its [release limits](https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases) separately from [Git repository limits](https://docs.github.com/en/repositories/creating-and-managing-repositories/repository-limits).

Before enabling a URL, confirm rights, review the native inputs, test the actual release download, verify the saved length and digest, then rebuild. The offline builder checks structure and assignments. It does not contact GitHub, authorize redistribution or verify the remote bytes. Keep tags and assets stable. The user can verify the displayed digest independently.

## Keeping the public library current

Keep model ZIPs and exported geometry in versioned **Releases**. A source ZIP contains the committed tree and a normal clone also retrieves Git history. Removing a large file in a later commit can leave it in that history. A separate repository is optional. Existing Windows builds use the release URL and checksum they shipped with, so keep old assets available when adding a new version or host.

Run `node tests/model-library.mjs` after staging changes. In a Git checkout it checks the index for model and archive filenames, including files added with force. In an extracted source ZIP it checks the Community source manifest. The test does not scan historic revisions or arbitrary renamed data.

Assign each reviewed ZIP a single ID in `packs/model-downloads.json`. Reuse that ID on the exact supported body and trim records. A shared reference, an engine code or a similar model name does not establish an application. Generate the table in [the model library](library.md) with `python tools/model_catalog.py --write` and review the diff. Run `python tools/model_catalog.py --check` to detect stale rows, assignments or checksums without contacting GitHub. These checks leave published files and permissions unchanged.

The Windows installer accepts only its pinned package. A new catalog link by itself offers a browser ZIP. Supporting another Windows installation requires a validated native package, storage and activation path.

## Local native edition

The private build accepts `--stock-download PATH_TO_REVIEWED_ZIP` with the matched native Riviera and Series II inputs. This explicit option takes precedence over a hosted link for that pair. Core and Community reject the local option. No file search takes place.

The expected ZIP contains, in order, `geometry/stock.json`, `geometry/stock.gz`, `geometry/series.json`, `geometry/series.gz`, `integrity.json` and `README.txt`. Store the gzip members uncompressed at the ZIP layer. The builder checks the tables, input digests, ZIP entries and exact reconstruction. It embeds only the intervening ZIP bytes alongside the model payloads already in the page. On request the app assembles these bytes without loading a mesh and verifies the whole ZIP with Web Crypto before saving. A mismatch stops the save.

Run `python tests/download_packages.py` and `node tests/model-downloads.mjs` for the small offline checks. For an actual native build pass the HTML and expected ZIP paths to the Node check, in that order. The check exercises the inspector action using a minimal document and compares the resulting Blob to the original ZIP. A browser check is a separate step.
