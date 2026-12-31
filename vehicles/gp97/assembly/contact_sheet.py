"""Print the reviewed model from the software projection pass.

Run as a single guarded --render turn after agreeing on an idle workstation.
No browser, WebGL context, Blender process or CAD operation is involved.
"""

import argparse
import hashlib
import json
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

# Label, view width, height and selection in the source assembly.
PANELS = (
    ("body", 1880, 798, "Exterior", "Assembled sedan  /  stock wheel study"),
    ("cabin", 924, 604, "Instrument panel", "Front controls, carpet and door trim"),
    ("bay", 924, 604, "Engine bay", "Hood and L67 cover hidden"),
    ("seats", 924, 604, "Cabin", "Left door trim and shell hidden"),
    ("hub", 924, 604, "Left front hub", "Bearing, knuckle and selected links"),
    ("floor", 1880, 752, "Underbody", "Front at left  /  estimated routing and suspension"),
)

PAPER = "#f7f6f1"
INK = "#152527"
MUTED = "#415559"
ACCENT = "#ae351b"
MARGIN = 56
WIDTH = PANELS[0][1] + 2*MARGIN


def compose(model, proof, output):
    if output.exists():
        raise FileExistsError(output)
    fonts = {
        "title": ImageFont.truetype("segoeuib.ttf", 60),
        "heading": ImageFont.truetype("segoeuib.ttf", 30),
        "note": ImageFont.truetype("segoeui.ttf", 24),
        "label": ImageFont.truetype("consolab.ttf", 24),
        "small": ImageFont.truetype("consola.ttf", 22),
    }
    rows = [[PANELS[0]], PANELS[1:3], PANELS[3:5], [PANELS[5]]]
    top = 175
    height = top + sum(row[0][2] + 115 for row in rows) + 115
    sheet = Image.new("RGB", (WIDTH, height), PAPER)
    page = ImageDraw.Draw(sheet)

    def label(x, y, text, style="note", color=INK, *, right=False):
        box = page.textbbox((x,y), text, font=fonts[style], anchor="rt" if right else "lt")
        if box[0]<0 or box[1]<0 or box[2]>WIDTH or box[3]>height:
            raise ValueError("Text outside the sheet")
        page.text((x,y), text, font=fonts[style], fill=color, anchor="rt" if right else "lt")
        return box

    end = WIDTH - MARGIN
    page.rectangle((0,0,WIDTH,top-1), INK)
    label(MARGIN,34,"REVision   /   PONTIAC   /   1997   /   US SEDAN", "label", "#f68b65")
    label(MARGIN,78,"Grand Prix GTP","title",PAPER)
    label(end,48,"B4S   /   L67   /   MN7   /   FWD","label",PAPER,right=True)
    label(end,100,"Estimated reconstruction   ·   Orthographic views", "note", "#d5e2dc", right=True)

    # Keep the verified GLB in a single process. Only raw RGB is piped back.
    sizes = [p[:3] for p in PANELS]
    tool = Path(__file__).with_name("cpu_view.mjs")
    raw = subprocess.run(
        ["node",str(tool),str(model),str(proof),json.dumps(sizes)],
        stdout=subprocess.PIPE,
        check=True,
    ).stdout
    if len(raw) != sum(w*h*3 for _,w,h in sizes):
        raise ValueError("Incomplete projection")

    number = 0
    offset = 0
    y = top
    for row in rows:
        x = MARGIN
        for _,w,h,title,note in row:
            number += 1
            tag = label(x,y+41,f"{number:02d}", "label", ACCENT)
            heading = label(tag[2]+22,y+34,title,"heading")
            locator = label(x+w,y+41,note,"note",MUTED,right=True)
            if heading[2]+24>locator[0]:
                raise ValueError("Caption collision")
            size = w*h*3
            sheet.paste(Image.frombytes("RGB",(w,h),raw[offset:offset+size]),(x,y+86))
            x += w+32
            offset += size
        y += row[0][2]+115
    page.line((MARGIN,y+9,end,y+9),fill="#b9c4c0",width=2)
    label(MARGIN, y+43, "Visual study only. Use native sections for model dimensions. Physical fit remains unverified.", "note", MUTED)
    label(end, y+46, "275 ACTIVE PARTS  /  10,899,739 TRIANGLES","small",INK,right=True)

    with output.open("xb") as f:
        sheet.save(f,format="PNG",compress_level=4)
    with Image.open(output) as saved:
        if saved.size != sheet.size or saved.tobytes() != sheet.tobytes():
            raise ValueError("PNG round trip")
    print(output.name,sheet.size,output.stat().st_size,hashlib.sha256(output.read_bytes()).hexdigest())


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for key in ("model","proof","output"):
        cli.add_argument(key,type=Path)
    compose(**vars(cli.parse_args()))
