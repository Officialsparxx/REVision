# REVision

REVision is an offline app for exploring how cars are put together. Compare two cars at the same scale, look under the hood of a 3D model or design a part using your own measurements. You can check where a dimension came from and see which details are still estimates.

Start with a car from **Chassis Atlas**, the built-in vehicle library, or create a record for your own car by year, make and model. You can get started without an account, programming experience or a 3D model of your car.

**Questions or ideas?** Join the [REVision and WRAITH Facebook group](https://www.facebook.com/groups/1829332021622691) to ask about a model, compare notes and share your builds.

## Try it

**[Download REVision for Windows x64](https://github.com/Officialsparxx/REVision/releases/download/v0.2.0-preview.1/REVision-Windows-x64.zip) (2.85 MB)** to get the app without vehicle packs. Extract the entire ZIP and open **REVision.exe**. Browse the catalog, compare dimensions and use the hardware tools right away.

**[Choose a model](docs/library.md)** when you want detailed 3D. Windows downloads only the package you select in **Garage** and saves it for offline use. One Riviera package covers both 1997 trims.

**[Get the browser viewer with the Riviera included](https://github.com/Officialsparxx/REVision/releases/download/v0.2.0-preview.1/REVision-Stock-Offline.zip) (53.93 MB)** if you want the car bundled. Extract the ZIP and open **REVision-Stock.html** in a current browser.

The 3D view requires WebGL 2 and enough graphics memory for the selected model. The Windows preview is unsigned and requires .NET Framework 4.8 and Microsoft Edge WebView2. [Preview notes and checksums](https://github.com/Officialsparxx/REVision/releases/tag/v0.2.0-preview.1)

<details>
<summary>Install the 3D model on Windows, online or offline</summary>

In **Garage**, choose the **1997 Buick Riviera** and select **Download full sized version**. Both trims share one package. When **Installed on this PC** appears, you can reopen the car offline.

For an offline installation, place the [stock Riviera ZIP from the library](docs/library.md#available-models) beside **REVision.exe** without extracting it, then use the same button. The browser viewer can also save a copy of this ZIP.

[Windows setup and storage](docs/desktop.md) · [Model download guide](docs/model-downloads.md)

</details>

## What would you like to do?

| Goal | Where to start |
| --- | --- |
| Explore a car in 3D | In **Garage**, select the **1997 Buick Riviera Supercharged**. Drag **Open hood** and switch to **Hood detail**. Try **Open trunk**, then **Reassemble** to close both panels. Builds from this source also have [door sliders](docs/riviera-cabin.md#opening-the-doors). |
| Customize a Riviera | In builds from this source, open **Cabin parts** and preview a local STL in place of an original part. Use [Upholstery and inlays](docs/parts-layout.md#change-upholstery-and-inlays) for custom materials or select **1999** for the [Silver Arrow preview](docs/riviera-cabin.md#1999-silver-arrow). |
| Compare two cars | Open **Garage → Compare cars**. Align the outlines at the front axle and compare length, width and wheelbase. Check **Dimension sources** for the original figures. |
| Start a project for your car | Choose **Garage → Add or open → Create a vehicle**. Enter the measurements you know, record their sources and leave the rest blank. Choose **Save project** to keep a copy. |
| Design a part | Open **Garage → Parts layout**. Use **Create a part** to draw a plate and add holes, or import an STL file. [Parts layout guide](docs/parts-layout.md) |
| See how fasteners go together | In **Hardware**, choose an M8 × 30 screw. Switch from **Stack** to **Exploded** to separate the screw, washer and nut. [Hardware guide](hardware/README.md) |
| Research a part number | Search **References** for `611-964.1`. Open the wheel nut record to check its sources and see which dimensions are estimates. |
| Work in Blender | On the Riviera, open **Body study → Use in Blender** to export the visible parts as a GLB in their assembled positions. |

**Save your work before closing.** Vehicle projects, parts layouts and observations are separate files. They stay on your device unless you choose to share them. Keep the original STL files to reattach when you reopen a layout.

## What is included

In builds from this source, select **Accuracy** under a model's name to see its confidence level, supporting checks and limitations. The Riviera can match the published wheelbase and both track widths while individual panel shapes remain estimates. [Read the ratings and see the measurements](docs/accuracy.md).

The library currently focuses on cars with GM’s 3800 engine. The **1997 Buick Riviera** is the detailed 3D example. Switch between **Base** and **Supercharged** to compare the two engines. Choose **Garage → Find a car → 3D studies** to see other supported vehicles.

Other entries may offer a shared exterior, a single assembly, a dimension diagram or just a catalog record. Where available, **Dimensions → Show emergency placeholder** displays a labeled estimate. Changing the vehicle, year, body or trim clears that choice.

Use the models to decide what to measure on the real car. A gap on screen or a matching part number cannot confirm that a part fits or is safe to make or install. [How REVision documents measurements and estimates](docs/modeling.md)

<details>
<summary>Model coverage, hardware and export units</summary>

- Both versions use the same original-resolution Riviera model, including the cabin and both engines (L36 and L67). Some other Riviera years use the 1997 exterior as a reference. The browser viewer also includes a provisional front cradle for the 1997 Pontiac Grand Prix GTP.
- The hardware library contains 50 hex screws, six nuts, six washers and two partial aftermarket wheel-part references. Download individual parts as STEP solids for use in CAD.
- Switching display units preserves the source values. Source geometry and STEP files use millimetres. GLB exports use metres.

</details>

## Improve a part

A single measurement or a correction with a source can help. In **Contribute**, choose **Review a wheel nut example** to see how to describe what you measured and what remains unknown. Use **Review & save** to keep a draft. Remove private details before sharing a [factual observation or bug report](https://github.com/Officialsparxx/REVision/issues).

- **Recording a measurement?** Identify the vehicle, trim and part, then describe the two points you measured and the units. Use the [observation template](templates/observation.md) or see the [worked example](examples/riviera-wheel-nut.json).
- **Modeling a part?** Start with the [contribution guide](CONTRIBUTING.md), [evidence format](docs/evidence.md) and [validation checks](docs/validation.md). An [optional assistant prompt](templates/modeling-prompt.md) covers research and modeling.

## License and contributions

**Code** · REVision's original software is open source under the [GNU GPL version 3 or later](LICENSE) (`GPL-3.0-or-later`). This includes the code that generates models. [Code pull requests are welcome](CONTRIBUTING.md#contributing-code).

**Models** · Licensing for vehicle and part models remains undecided. The code license makes no separate grant for geometry, model downloads, catalog data, documentation or artwork. See the [scope notice](NOTICE) and [third-party credits](CREDITS.md). You can keep your own designs private.

**Official project** · [Officialsparxx](https://github.com/Officialsparxx/REVision) reviews changes and decides what enters the official branch and releases. See [governance](GOVERNANCE.md).

## Build Core locally

**Cloning this repo or using Code → Download ZIP leaves the vehicle packs on GitHub.** The source includes editable design code, the catalog and package metadata. Detailed model ZIPs are separate release assets. Building Core requires development dependencies, and you can use it without any vehicle downloads.

<details>
<summary>Build and test Core, Windows and the offline browser viewer</summary>

[Download the source](https://github.com/Officialsparxx/REVision/archive/refs/heads/main.zip) or clone the repository. With Node.js and a separate Python 3.12 environment, run these commands at the repository root.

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

Open **build/REVision-Core.html** directly in your browser.

Follow the [Windows build guide](docs/desktop.md) to build the portable executable. For the offline stock viewer, use the original Riviera ZIP and the two pinned cradle files in the offline distribution's `models` folder. Choose a new output directory.

~~~text
python tools/build_stock.py build build/stock Riviera-1997-Full.zip models
node tests/model-downloads.mjs build/stock/REVision-Stock.html Riviera-1997-Full.zip
~~~

</details>

<details>
<summary>Explore the source studies and build the Community review edition</summary>

- The US **1997½ and 1998 Buick Regal GS** share one low-confidence exterior study. See `docs/regal.md` in the source repository to build it in Garage. The first 1997½ study with its Blender export is described in `docs/regal-1997.md`. Current downloads are unchanged.
- The US **2014 Chevrolet Malibu** study opens on the LS. Compare eight series and two option packages using the editable body and cabin. See `docs/malibu.md` in the source repository for local Garage and Blender instructions. Surfaces are estimates with low confidence.
- In builds made from this source, **Garage → 3800 guide** lists US vehicles by engine generation. The optional [3800 parts comparison](docs/3800-combinations.md) requires a matching private model. The guide works without it.
- The [editable Riviera cabin components](https://github.com/Officialsparxx/REVision/blob/main/cabin/README.md) and the 1997 Grand Prix GTP [exterior](https://github.com/Officialsparxx/REVision/blob/main/docs/grand-prix.md) and [assembly](https://github.com/Officialsparxx/REVision/blob/main/docs/grand-prix-assembly.md) are independent Python studies. Some components are newer than the installed car. They leave the default assemblies unchanged.
- The [LS1 casting study](https://github.com/Officialsparxx/REVision/blob/main/docs/ls1-assembly.md) builds a standalone 3D viewer and editable CAD for the US 2002 Camaro Z28 with the MM6 manual. It includes the block, clutch housing, engine mounts and a replacement oil pan. Physical fit remains unverified.
- The [2002 Camaro Z28 coupe study](https://github.com/Officialsparxx/REVision/blob/main/docs/fbody.md) includes an editable side elevation, a local ruler, evidence and source for the body, cabin, wheels and selected mechanical parts. It is an unverified study with no Garage installation.
- **Stock and Cut review** adds an independently reconstructed short-bumper appearance to the offline stock viewer. It is a separate [local review build](docs/model-downloads.md#stock-and-cut-review). The published stock ZIP stays unchanged.
- **Community review** includes the detailed stock 1997 Buick Riviera and a provisional 1997 Grand Prix GTP front cradle. Eight other matching Riviera configurations reuse the 1997 exterior without its engine or transmission in this build. The [review build guide](docs/community-build.md) explains the input revisions and pending rights review.
- The full private study adds separate body kits, the transmission Swap Bench and a working research index. These assets are outside the public downloads.

### Build the Community review edition

The extracted Community source folder contains the two pinned model pairs in `models/`. After the Core setup above, run the following commands there. The source-only repository does not contain those model files.

~~~text
python tools/build_app.py build build/REVision-Community.html --community-models models
python tools/release.py build/hardware build --community
python tests/packages.py build --community
node tests/panels.mjs models
~~~

</details>

<details>
<summary>Configure the optional support button</summary>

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

</details>
