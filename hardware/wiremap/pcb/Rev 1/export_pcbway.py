"""Write PCBWay assembly files for each routed board (run with KiCad's python):
    <board>_BOM.csv  : PCBWay BOM template columns
    <board>_CPL.csv  : centroid / pick-and-place (mm, origin = board bottom-left)
Gerbers + drill are made with kicad-cli (see make_outputs.ps1).
"""
import csv
import os
from collections import OrderedDict

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
DESC = {
    "ADS1115IDGSR": "16-bit ADC, I2C, 4 ch, VSSOP-10",
    "BAT54S,215": "Schottky diode pair, series, 30 V 200 mA, SOT-23",
    "CL10B104KB8NNNC": "Capacitor 100 nF 50 V X7R 0603",
    "CL21A106KAYNNNE": "Capacitor 10 uF 25 V X5R 0805",
    "54602-908LF": "RJ45 8P8C jack, horizontal, unshielded, NO magnetics, THT",
    "TSW-106-07-G-D": "Pin header 2x6, 2.54 mm, vertical, THT",
}


def is_tht(fp):
    return any(p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH for p in fp.Pads())


for name in ("netprobe_wiremap", "netprobe_remote"):
    board = pcbnew.LoadBoard(os.path.join(HERE, name + ".kicad_pcb"))
    bb = board.GetBoardEdgesBoundingBox()
    x0, y0 = bb.GetLeft(), bb.GetBottom()          # bottom-left of the board
    groups = OrderedDict()
    cpl = []
    for fp in sorted(board.GetFootprints(), key=lambda f: (f.GetReference()[0], int(''.join(c for c in f.GetReference() if c.isdigit()) or 0))):
        mpn = fp.GetFieldText("MPN") if fp.HasField("MPN") else ""
        if not mpn:
            continue                                  # mounting holes
        mfr = fp.GetFieldText("Manufacturer")
        key = (mpn, fp.GetValue())
        g = groups.setdefault(key, {"refs": [], "mfr": mfr, "fp": fp.GetFPID().GetLibItemName().wx_str(), "tht": is_tht(fp)})
        g["refs"].append(fp.GetReference())
        pos = fp.GetPosition()
        cpl.append([fp.GetReference(), f"{pcbnew.ToMM(pos.x - x0):.3f}", f"{pcbnew.ToMM(y0 - pos.y):.3f}",
                    "Top", f"{fp.GetOrientationDegrees() % 360:.0f}"])

    with open(os.path.join(HERE, name + "_BOM.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Item #", "Designator", "Qty", "Manufacturer", "Mfg Part #", "Description / Value",
                    "Package/Footprint", "Type", "Your Instructions / Notes"])
        for i, ((mpn, val), g) in enumerate(groups.items(), 1):
            desc = DESC.get(mpn, f"Resistor {val} 1/10 W 0603" if mpn.startswith("RC0603") else val)
            note = "Must be a jack WITHOUT magnetics" if mpn == "54602-908LF" else ""
            w.writerow([i, ",".join(g["refs"]), len(g["refs"]), g["mfr"], mpn, desc, g["fp"],
                        "THT" if g["tht"] else "SMD", note])
    with open(os.path.join(HERE, name + "_CPL.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        w.writerows(cpl)
    print(f"{name}: {sum(len(g['refs']) for g in groups.values())} placed parts, {len(groups)} BOM lines")
