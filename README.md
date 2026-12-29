# REVision

Explore a vehicle, compare possible changes and trace each important dimension back to its source.

REVision is a public source preview maintained by **Officialsparxx**. The goal is an open-source vehicle workbench with high-quality shared models and private workspaces for individual designs. Chassis Atlas is the vehicle library. The first studies grew out of a 1997 Buick Riviera with a supercharged 3800 Series II. The data format accepts other manufacturers, models, markets and drivetrains.

## Try it

**[Download REVision for Windows x64](https://github.com/Officialsparxx/REVision/releases/download/v0.2.0-preview.1/REVision-Windows-x64.zip)** · 2.85 MB · [Preview notes and checksums](https://github.com/Officialsparxx/REVision/releases/tag/v0.2.0-preview.1)

1. Extract the entire ZIP and open **REVision.exe**. The Windows preview is unsigned and requires Microsoft Edge WebView2.
2. In **Garage**, choose the **1997 Buick Riviera** and click **Download full sized version**. REVision installs one verified 50.76 MB package for both trims.
3. When **Installed on this PC** appears, the car is available offline. Switch between Supercharged and Base to see the L67 and L36. [Windows setup and storage](docs/desktop.md)

**[Download the offline browser viewer](https://github.com/Officialsparxx/REVision/releases/download/v0.2.0-preview.1/REVision-Stock-Offline.zip)** · 53.93 MB with the stock models included. Extract the ZIP and open **REVision-Stock.html** in a current browser. Both viewers require WebGL 2 and enough graphics memory for the full car. No GitHub account or build tools are needed.

| Workspace | First thing to try |
| --- | --- |
| Garage | Select **1997 Buick Riviera Supercharged**. Try **Open hood** and **Open trunk**. Choose **Hood detail** or **Trunk detail** for a close-up, then **Reassemble**. Use **Find a car → 3D studies** for supported configurations. |
| Parts layout | Choose **Create a part** to design a plate locally, or import your own STL. Save an editable design separately from its layout. [Guide](docs/parts-layout.md) |
| Hardware | Inspect an M8 × 30 hex screw, switch between Part, Stack and Exploded, then download the STEP solid. |
| References | Search for 611-964.1. Open its source record, read the limitations and generate a research prompt. |
| Contribute | Review the wheel nut example or save an observation about your own car. No AI or Git account needed. |

For an offline Windows installation, place the [stock Riviera ZIP](https://github.com/Officialsparxx/REVision/releases/download/riviera-1997-v1/Riviera-1997-Full.zip) beside **REVision.exe** without extracting it, then use the same button. The browser viewer can save a copy of the stock ZIP. Hardware downloads are STEP solids. [Model download guide](docs/model-downloads.md)

In builds made from this source, **Garage → 3800 guide** lists US vehicles by engine generation. The optional [3800 parts comparison](docs/3800-combinations.md) adds side-by-side engine studies when a matching private model is installed. The family guide works without that model.

Save local drafts before leaving. Files are not uploaded or submitted automatically. Changing display units preserves the source values. The source geometry and STEP files use millimetres. GLB exports use metres.

## What is included

- **Windows** starts with the catalog, dimensions and hardware. The optional full-size Riviera keeps the restored original-resolution body, named cabin and matched Series II engines. Other supported Riviera years can use the 1997 exterior as a reference.
- **Offline stock** includes the same Riviera, both engine options and a provisional Grand Prix GTP front cradle. It opens from a single HTML file.
- **Community review** includes the detailed stock 1997 Buick Riviera and a provisional 1997 Grand Prix GTP front cradle. Seven other matching Riviera configurations reuse the 1997 exterior without its engine or transmission. The [review build guide](docs/community-build.md) explains the input revisions and pending rights review.
- **Core** includes the catalog, dimension diagrams, local part designer, CAD library and evidence editor. The application can be built from this source tree alone. For a car with no supported 3D model, choose **Show emergency placeholder** in Dimensions to see a labeled estimate. Changing the vehicle, body, year or trim clears this choice.
- **The full private study** adds Cut and GT Wide, the 4T65-E HD and 4T80-E Swap Bench and the working research index. These optional assets are maintained separately.
- **Hardware** includes 50 hex screws, six nuts, six washers and two partial aftermarket wheel-part references. The analytic geometry is editable through the Python source and dimension catalog. [Hardware guide](hardware/README.md)

A dimensional diagram is not a complete body. A CAD solid can be numerically correct for its recipe and still be wrong for a vehicle. Research notes and model intersections do not establish mechanical compatibility, service requirements or fabrication approval. See [modeling and evidence](docs/modeling.md).

## Improve a part

The source repository also includes [editable Riviera cabin components](https://github.com/Officialsparxx/REVision/blob/main/cabin/README.md) and a [Grand Prix exterior study](https://github.com/Officialsparxx/REVision/blob/main/docs/grand-prix.md). These are independent Python studies. Some components are newer than the installed car. They do not supply the entire vehicle or change the default assemblies.

1. Start with the exact vehicle, part and question. Use [the short observation template](templates/observation.md) or [the assistant prompt](templates/modeling-prompt.md).
2. Preserve reference images as links, identify measurements and explicitly mark any estimates. Constrain anything that locates, fastens, mates or controls a clearance.
3. Read [how to contribute](CONTRIBUTING.md), [the evidence format](docs/evidence.md), [validation and build instructions](docs/validation.md) and [the worked record](examples/riviera-wheel-nut.json).

### Build Core locally

[Download the source](https://github.com/Officialsparxx/REVision/archive/refs/heads/main.zip) or clone the repository. With Node and a separate Python 3.12 environment available, run these commands at the repository root.

~~~text
npm ci --ignore-scripts
npm run lint
npm test
python -m pip install -r hardware/requirements.txt
python hardware/build.py build/hardware
python tests/hardware.py build/hardware
python tools/build_app.py build build/REVision-Core.html
python tools/package.py build/hardware build
python tools/release.py build/hardware build
python tests/packages.py build
~~~

The build only embeds the named files. Open the resulting HTML directly. Source edits do not require the original vehicle archive.

Follow the [Windows build guide](docs/desktop.md) to build the portable executable. For the offline stock viewer, use the original Riviera ZIP and the two pinned cradle files in the offline distribution's `models` folder. Choose a new output directory.

~~~text
python tools/build_stock.py build build/stock Riviera-1997-Full.zip models
node tests/model-downloads.mjs build/stock/REVision-Stock.html Riviera-1997-Full.zip
~~~

### Build the Community review edition

The extracted Community source folder contains the two pinned model pairs in `models/`. After the Core setup above, run the following commands there. The source-only repository does not contain those model files.

~~~text
python tools/build_app.py build build/REVision-Community.html --community-models models
python tools/release.py build/hardware build --community
python tests/packages.py build --community
node tests/panels.mjs models
~~~

### Optional support button

In [app/brand.json](app/brand.json), fill in the `support` fields for the services you use. Choose at most one PayPal destination. Blank fields hide individual options. Leave them all empty to hide **Support REVision** in About and Contribute.

| Field | What to enter |
| --- | --- |
| `stripePaymentLink` | The public `https://buy.stripe.com/` link from [Stripe Payment Links](https://docs.stripe.com/payment-links/create). Choose **Customers choose what to pay** for one-time tips and enable cards. Use the standard live link without query parameters. |
| `paypalMe` | Your [PayPal.Me](https://www.paypal.com/us/cshelp/article/paypalme-frequently-asked-questions-help432) handle only. Leave out the domain. |
| `paypalQrUrl` | The full link from a [PayPal QR code](https://www.paypal.com/us/cshelp/article/how-can-i-use-paypal-qr-code-to-send-or-receive-payments--help1113). The build accepts `https://www.paypal.com/qrcodes/p2pqrc/` followed by 13 uppercase letters or digits. Leave `paypalMe` empty when using this option. |
| `cashApp` | Your [Cash App](https://cash.app/help/us/en-us/3123-cashtags) handle, with or without `$`. |
| `venmo` | Your [Venmo username](https://help.venmo.com/cs/articles/check-or-edit-your-username-vhel208), with or without `@`. |

Use only public destinations you control. Each HTML build and the Community source kit include these settings. If you fork the project, review or clear them before sharing. Keep emails, credentials and API keys out of the settings. Check that each account permits this use. [Venmo advises against personal profiles for donation campaigns](https://help.venmo.com/cs/articles/can-i-use-venmo-to-buy-or-sell-merchandise-goods-or-services-vhel227). [Stripe distinguishes tips for work already provided from charitable donations](https://support.stripe.com/questions/requirements-for-accepting-tips-or-donations).

Rebuild with `python tools/build_app.py build build/REVision-Core.html` and check each recipient before sharing. The build checks formatting only. Opening the menu works offline. Following a link opens the provider in a new tab, where the provider handles the payment.

## Project status

The official repository is [Officialsparxx/REVision](https://github.com/Officialsparxx/REVision). Garage is the vehicle workspace in the app. The maintainer controls the official branch, review decisions and release channel. No public license or contributor agreement has been chosen. This preview does not grant permission to redistribute the private study or third-party content. Review [governance](GOVERNANCE.md) and [credits](CREDITS.md).
