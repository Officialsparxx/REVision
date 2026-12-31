"""Assemble the lightweight, standalone GP97 inspection worksheet from matched checks."""

import argparse
import json
from pathlib import Path

from tools.grand_prix import REQUIRED, verify_table


def make(directory, chart, report, dest):
    table = json.loads((directory / "gp97.json").read_bytes())
    verify_table(table)
    measurements = json.loads((directory / "proof.json").read_bytes())
    report = json.loads(report.read_bytes())
    chart = json.loads(chart.read_bytes())
    checks = (measurements, report, report["photo"]["profile"], chart, report["extents"])
    if any(t["revision"] != table["revision"] for t in checks):
        raise ValueError("Study versions do not match")
    if any(t["tableSha256"] != table["tableSha256"] for t in [chart, report["extents"]]):
        raise ValueError("Worksheet coordinates are from a different surface table")
    if report["measurements"] != measurements["measurements"] or report["inspection"] != table["inspection"]:
        raise ValueError("Study readings are from a different model")
    intersected = {k for s in chart["stations"] for k in s["traces"]}
    listed = {p["key"] for p in [*report["extents"]["parts"], *report["alternatives"]]}
    if listed != REQUIRED or intersected != listed:
        raise ValueError("Missing selections or traces")
    data = dict(
        table={k: table[k] for k in ("diagram", "camera", "inspection", "application")},
        chart=chart,
        report=report,
        rolling=measurements["measurements"]["rolling"],
    )

    def template(ext):
        return Path(__file__).with_suffix(ext).read_text(encoding="utf8")

    body = json.dumps(data, allow_nan=False, separators=(",", ":")).replace("<", "\\u003c")
    text = template(".html").replace("/* STYLES */", template(".css")).replace("/* CONTENT */", body)
    html = text.replace("/* LOGIC */", template(".mjs"))
    if (
        html.count("const svgNS") != 1
        or html.count("<script") != 2
        or any(
            token in html
            for token in (
                "/* STYLES */",
                "/* CONTENT */",
                "/* LOGIC */",
                "file:///",
                "data:image/",
                "fetch(",
                "WebGL",
            )
        )
    ):
        raise ValueError("Unexpected worksheet inputs")
    with dest.open("x", encoding="utf8", newline="\n") as stream:
        stream.write(html)
    print(dest.name, dest.stat().st_size, "bytes", len(listed), "parts", len(chart["stations"]), "sections")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pack", type=Path)
    parser.add_argument("chart", type=Path)
    parser.add_argument("report", type=Path)
    parser.add_argument("dest", type=Path)
    args = parser.parse_args()
    make(args.pack, args.chart, args.report, args.dest)
