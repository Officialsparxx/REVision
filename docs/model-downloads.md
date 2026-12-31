# Downloading one model

Choose a vehicle in **Garage** and select **Download full sized version**. Check the name, contents, size and source under the button. Changing make, year, trim or body updates the selection. A shared exterior can offer its explicitly named reference car while it is on screen. A disabled button means that this edition has no full-size package for that selection.

- **REVision for Windows** installs the selected stock model, checks its contents and opens it in Garage. **Installed on this PC** means the same Windows account can reopen it offline. A matching ZIP beside the program allows an offline install. See [storage, recovery and system requirements](desktop.md).
- **Included in this viewer** saves another copy of an embedded package. The original-resolution [1997 Buick Riviera ZIP](https://github.com/Officialsparxx/REVision/releases/download/riviera-1997-v1/Riviera-1997-Full.zip) is 50,759,979 bytes and includes the body, cabin and both L67 and L36 alternatives. Engine and Garage use the same ZIP. Leave it zipped for the Windows app.
- **GitHub** in the standalone Core HTML saves the listed release asset through the browser. Compare the downloaded file's SHA-256 with **File checksum**. A browser download leaves the open HTML unchanged.
- **Hardware** saves the selected STEP solid in millimetres. A displayed stack still has individual parts.

Paint, open panels, hidden parts and isolation do not change the stock download. Optional kits, personal routes, layouts, photos and the private index stay separate. For a mesh of the selected layers use the existing GLB export in Body study or Engine.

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

## Local native edition

The private build accepts `--stock-download PATH_TO_REVIEWED_ZIP` with the matched native Riviera and Series II inputs. This explicit option takes precedence over a hosted link for that pair. Core and Community reject the local option. No file search takes place.

The expected ZIP contains, in order, `geometry/stock.json`, `geometry/stock.gz`, `geometry/series.json`, `geometry/series.gz`, `integrity.json` and `README.txt`. Store the gzip members uncompressed at the ZIP layer. The builder checks the tables, input digests, ZIP entries and exact reconstruction. It embeds only the intervening ZIP bytes alongside the model payloads already in the page. On request the app assembles these bytes without loading a mesh and verifies the whole ZIP with Web Crypto before saving. A mismatch stops the save.

Run `python tests/download_packages.py` and `node tests/model-downloads.mjs` for the small offline checks. For an actual native build pass the HTML and expected ZIP paths to the Node check, in that order. The check exercises the inspector action using a minimal document and compares the resulting Blob to the original ZIP. Use the shared workstation limits where applicable. A browser check is a separate step.

## Optional Grand Prix study

With a compatible [local 1997 GTP sedan study](grand-prix-assembly.md), **Download full sized version** reconstructs its native ZIP, including the separate normals stream. This option requires an explicit input at build time. No model is fetched. The Windows installer and the published catalog remain unchanged.
