"""Tidy an OpenSCAD 2D SVG export for slicers: add a title, solid fill (even-odd), no outline.

    python tidy_label_svg.py in.svg out.svg "WireHound logo, 1:1 mm"
"""
import re
import sys

src, dst, title = sys.argv[1], sys.argv[2], sys.argv[3]
svg = open(src, encoding="utf-8").read()
svg = re.sub(r"(<svg[^>]*>)", r"\1\n<title>" + title + "</title>", svg, count=1)
svg = re.sub(r'"\s*(fill|stroke|stroke-width)="[^"]*"\s*(fill|stroke|stroke-width)="[^"]*"\s*(fill|stroke|stroke-width)="[^"]*"\s*/>',
             '" fill="#000000" fill-rule="evenodd" stroke="none"/>', svg)
if 'fill-rule="evenodd"' not in svg:
    sys.exit("could not find the path's fill/stroke attributes to replace")
open(dst, "w", encoding="utf-8", newline="\n").write(svg)
print("wrote", dst)
