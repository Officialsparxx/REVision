# Help improve REVision

The easiest contribution is one well-identified measurement or a correction with a source. You can help without CAD or AI. Use [GitHub Issues](https://github.com/Officialsparxx/REVision/issues) for reproducible bug reports and factual observations. Keep private files and identifying details out of public reports.

## From a phone or browser

1. Pick one car and one part. State the year, exact trim or package, engine, transmission and part number if known.
2. Describe what looks wrong. Name the two points you compared, the unit, and whether the dimension came from a drawing, a measurement or an inference. Link the part photo or illustration you used.
3. Use [this short template](templates/observation.md) or the app's contribution form. Save the draft, read it back and remove identifying details. Share only through the maintainer's agreed channel. An exported file stays on your device.
4. Choose a handle for public thanks or stay anonymous. Credit for an observation and authorship of a file are separate.

## Contributing code

Fork [REVision](https://github.com/Officialsparxx/REVision), create a branch and open a focused pull request against `main`. Describe the change, how to reproduce it, the [checks](docs/validation.md) you ran and any remaining limitations. Include stock and affected variant checks for changes to modeling code.

By submitting original code, you agree to license it under [GPL-3.0-or-later](LICENSE), the same terms as REVision's code. You retain your copyright. Submit only work you have authority to share. For reused code, identify the source, revision, license and changes, preserve notices and explain license compatibility.

The [scope notice](NOTICE) distinguishes modeling code from model content. Keep model files, geometry, control data, images and catalog submissions out of code pull requests while their terms are undecided. Flag mixed changes for a rights review before uploading them. Report facts and public references through Issues.

## If you want to model a part

Start with the best existing component. Link the master to each supported application and submit only its differences, with evidence. A year record can reuse a body without claiming that all its brackets or electrical equipment match. Mark rough geometry as a placeholder throughout the app and in exports. See [shared assemblies](docs/modeling.md#shared-assemblies).

Start with [the copyable prompt](templates/modeling-prompt.md) and [modeling rules](docs/modeling.md). The [example submission](examples/riviera-wheel-nut.json) shows how a useful reference can leave the seat location unknown. An unverified measurement stays useful when its limits are visible.

Prepare the editable model, evidence record, a before/after view you can share, validation results and remaining uncertainties locally. Keep legacy revisions accessible. Agree on rights and intended uses with the maintainer before sharing model files. Never submit executable macros or private data with a vehicle pack.

## What happens after review

The maintainer checks applicability, sources, rights, geometry, exports and regressions. A report can be accepted as evidence while fit is still open. Another contributor can reproduce the results. Officialsparxx decides which changes enter the official branch and release, and maintains the credits. An AI assistant may prepare comparisons but cannot authorize a merge or sign off on a vehicle.

You can suggest a feature without submitting code. The project may independently implement a public idea. Keep confidential information out of suggestions. Credit, repository access and any business arrangement are separate decisions under [governance](GOVERNANCE.md).
