"""Build the NetProbe wiremap PCBs (KiCad 10, run with KiCad's own python).

    python build_boards.py place      -> *.kicad_pcb with parts + nets, and build/*.dsn for Freerouting
    python build_boards.py finish     -> import Freerouting build/*.ses, add ground pours, save

Boards (all parts on top; PCBWay assembles the SMD parts):
  netprobe_wiremap : 60 x 34 mm. 8 lines of  RJ45 pin -[Rs 4.7k]- SENSE -[Rd 2.2k]- GPIO,
                     BAT54S clamp on each SENSE, 2x ADS1115 (0x48 / 0x49), 2x6 header to the Pi.
  netprobe_remote  : 30 x 28 mm. RJ45 pin n -[R n]- STAR, R = 1k..15k (1 %).
"""
import os
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
# KiCad's standard footprint library. Set KICAD_FOOTPRINTS if yours is elsewhere
# (KiCad 10 on Windows: %LOCALAPPDATA%\Programs\KiCad\10.0\share\kicad\footprints).
FPLIB = os.environ.get("KICAD_FOOTPRINTS") or os.path.join(
    os.environ.get("LOCALAPPDATA", ""), "Programs", "KiCad", "10.0", "share", "kicad", "footprints")
OX, OY = 100.0, 100.0          # board origin on the KiCad sheet (mm)


def mm(v):
    return pcbnew.FromMM(v)


def pt(x, y):
    return pcbnew.VECTOR2I(mm(OX + x), mm(OY + y))


class Builder:
    def __init__(self, name, w, h):
        self.name, self.w, self.h = name, w, h
        self.path = os.path.join(HERE, name + ".kicad_pcb")
        self.board = pcbnew.NewBoard(self.path)
        self.nets = {}
        ds = self.board.GetDesignSettings()
        nc = ds.m_NetSettings.GetDefaultNetclass()
        nc.SetTrackWidth(mm(0.2))
        nc.SetClearance(mm(0.18))       # routing rule; finish() sets the real 0.15 mm (margin for widened necks)
        nc.SetViaDiameter(mm(0.6))
        nc.SetViaDrill(mm(0.3))
        ds.SetCopperLayerCount(2)
        self.outline()

    def net(self, name):
        if name not in self.nets:
            n = pcbnew.NETINFO_ITEM(self.board, name)
            self.board.Add(n)
            self.nets[name] = n
        return self.nets[name]

    def outline(self, r=1.5):
        w, h = self.w, self.h
        segs = [((r, 0), (w - r, 0)), ((w, r), (w, h - r)), ((w - r, h), (r, h)), ((0, h - r), (0, r))]
        for a, b in segs:
            s = pcbnew.PCB_SHAPE(self.board)
            s.SetShape(pcbnew.SHAPE_T_SEGMENT)
            s.SetStart(pt(*a)); s.SetEnd(pt(*b))
            s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(mm(0.1))
            self.board.Add(s)
        k = r * (1 - 0.70710678)
        corners = (((0, r), (k, k), (r, 0)), ((w - r, 0), (w - k, k), (w, r)),
                   ((w, h - r), (w - k, h - k), (w - r, h)), ((r, h), (k, h - k), (0, h - r)))
        for s0, m0, e0 in corners:
            a = pcbnew.PCB_SHAPE(self.board)
            a.SetShape(pcbnew.SHAPE_T_ARC)
            a.SetArcGeometry(pt(*s0), pt(*m0), pt(*e0))
            a.SetLayer(pcbnew.Edge_Cuts); a.SetWidth(mm(0.1))
            self.board.Add(a)

    def part(self, lib, fpname, ref, value, x, y, rot=0, pads=None, center_pads=False, mpn="", mfr=""):
        fp = pcbnew.FootprintLoad(os.path.join(FPLIB, lib + ".pretty"), fpname)
        fp.SetReference(ref)
        fp.SetValue(value)
        fp.SetOrientationDegrees(rot)
        fp.SetPosition(pt(0, 0))
        if center_pads:                      # put the centre of the pad cloud at (x, y)
            ps = [p.GetPosition() for p in fp.Pads() if p.GetNumber()]
            cx = sum(p.x for p in ps) / len(ps); cy = sum(p.y for p in ps) / len(ps)
            fp.SetPosition(pcbnew.VECTOR2I(int(mm(OX + x) - (cx - mm(OX))), int(mm(OY + y) - (cy - mm(OY)))))
        else:
            fp.SetPosition(pt(x, y))
        for num, netname in (pads or {}).items():
            for p in fp.Pads():
                if p.GetNumber() == str(num):
                    p.SetNet(self.net(netname))
        if mpn:
            fp.SetField("MPN", mpn)
            fp.SetField("Manufacturer", mfr)
            for fname in ("MPN", "Manufacturer"):
                fld = fp.GetField(fname)
                fld.SetLayer(pcbnew.F_Fab)
                fld.SetVisible(False)
        fp.Reference().SetLayer(pcbnew.F_Fab)     # refs live in the assembly files, not the silkscreen
        fp.Reference().SetVisible(False)
        fp.Value().SetVisible(False)
        self.board.Add(fp)
        return fp

    def text(self, s, x, y, size=1.0, layer=pcbnew.F_SilkS, bold=True):
        t = pcbnew.PCB_TEXT(self.board)
        t.SetText(s)
        t.SetPosition(pt(x, y))
        t.SetLayer(layer)
        t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
        t.SetTextThickness(mm(size * (0.18 if bold else 0.12)))
        self.board.Add(t)

    def zone(self, netname, layer, inset=0.3):
        z = pcbnew.ZONE(self.board)
        z.SetLayer(layer)
        z.SetNet(self.net(netname))
        o = z.Outline()
        o.NewOutline()
        for x, y in ((inset, inset), (self.w - inset, inset), (self.w - inset, self.h - inset), (inset, self.h - inset)):
            o.Append(mm(OX + x), mm(OY + y))
        z.SetLocalClearance(mm(0.3))
        z.SetMinThickness(mm(0.25))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
        z.SetThermalReliefGap(mm(0.3))
        z.SetThermalReliefSpokeWidth(mm(0.3))
        self.board.Add(z)

    def save(self):
        self.board.Save(self.path)


# ---------------------------------------------------------------- wiremap board
RES = ("Resistor_SMD", "R_0603_1608Metric")
RJ = ("Connector_RJ", "RJ45_Amphenol_54602-x08_Horizontal")
HOLE = ("MountingHole", "MountingHole_2.7mm_M2.5")


def yageo(value_code):
    return f"RC0603FR-07{value_code}L"


def build_wiremap():
    b = Builder("netprobe_wiremap", 60, 34)
    W, H = b.w, b.h
    # RJ45: mouth on the bottom edge (overhangs 0.6 mm so the plug face sits at the case wall)
    b.part(*RJ, "J1", "54602-908LF", 30 - 4.445, H - 14.49 + 0.6,
           pads={n: f"RJ{n}" for n in range(1, 9)}, mpn="54602-908LF", mfr="Amphenol ICC")
    rows = [17.0, 21.3, 25.6, 29.9]
    for i in range(8):
        n = i + 1
        left = i < 4
        y = rows[i % 4]
        xs = (18.5, 13.0, 8.0) if left else (41.5, 47.0, 52.0)    # Rs, BAT54S, Rd
        b.part(*RES, f"R{n}", "4.7k 1%", xs[0], y, 0, {1: f"RJ{n}", 2: f"SENSE{n}"}, mpn=yageo("4K7"), mfr="Yageo")
        b.part("Package_TO_SOT_SMD", "SOT-23", f"D{n}", "BAT54S", xs[1], y, 0 if left else 180,
               {1: "GND", 2: "+3V3", 3: f"SENSE{n}"}, mpn="BAT54S,215", mfr="Nexperia")
        b.part(*RES, f"R{n + 8}", "2.2k 1%", xs[2], y, 0, {1: f"SENSE{n}", 2: f"GPIO{n}"}, mpn=yageo("2K2"), mfr="Yageo")
    for ref, x, addr, base in (("U1", 10.0, "GND", 1), ("U2", 50.0, "+3V3", 5)):
        b.part("Package_SO", "MSOP-10_3x3mm_P0.5mm", ref, "ADS1115IDGSR", x, 9.5, 0,
               {1: addr, 3: "GND", 4: f"SENSE{base}", 5: f"SENSE{base + 1}", 6: f"SENSE{base + 2}",
                7: f"SENSE{base + 3}", 8: "+3V3", 9: "SDA", 10: "SCL"}, mpn="ADS1115IDGSR", mfr="Texas Instruments")
    b.part("Capacitor_SMD", "C_0603_1608Metric", "C1", "100nF", 10.0, 5.6, 0, {1: "+3V3", 2: "GND"},
           mpn="CL10B104KB8NNNC", mfr="Samsung")
    b.part("Capacitor_SMD", "C_0603_1608Metric", "C2", "100nF", 50.0, 5.6, 0, {1: "+3V3", 2: "GND"},
           mpn="CL10B104KB8NNNC", mfr="Samsung")
    b.part("Capacitor_SMD", "C_0805_2012Metric", "C3", "10uF", 19.5, 4.2, 0, {1: "+3V3", 2: "GND"},
           mpn="CL21A106KAYNNNE", mfr="Samsung")
    hdr = {1: "+3V3", 2: "GND", 3: "SDA", 4: "SCL"}
    hdr.update({4 + n: f"GPIO{n}" for n in range(1, 9)})
    j2 = b.part("Connector_PinHeader_2.54mm", "PinHeader_2x06_P2.54mm_Vertical", "J2", "Pi GPIO", 30, 4.3, 90,
                hdr, center_pads=True, mpn="TSW-106-07-G-D", mfr="Samtec")
    for i, (x, y) in enumerate(((3, 3), (57, 3), (3, 31), (57, 31))):
        b.part(*HOLE, f"H{i + 1}", "M2.5", x, y)

    # header pin labels, placed from the real pad positions
    lab = {1: "3V3", 2: "GND", 3: "SDA", 4: "SCL"}
    lab.update({4 + n: f"L{n}" for n in range(1, 9)})
    ys = sorted({p.GetPosition().y for p in j2.Pads()})
    for p in j2.Pads():
        x = pcbnew.ToMM(p.GetPosition().x) - OX
        top_row = p.GetPosition().y == ys[0]
        y = pcbnew.ToMM(p.GetPosition().y) - OY + (-2.0 if top_row else 2.0)
        b.text(lab[int(p.GetNumber())], x, y, 0.8, bold=False)
    b.text("NETPROBE WIREMAP v1", 30, 13.2, 1.0)
    b.text("1", 30 - 4.445 - 1.6, H - 14.49 + 0.6, 0.8)
    b.save()
    return b


def build_remote():
    b = Builder("netprobe_remote", 30, 28)
    W, H = b.w, b.h
    b.part(*RJ, "J1", "54602-908LF", 15 - 4.445, H - 14.49 + 0.6,
           pads={n: f"RJ{n}" for n in range(1, 9)}, mpn="54602-908LF", mfr="Amphenol ICC")
    vals = [("1.0k", "1K"), ("1.5k", "1K5"), ("2.2k", "2K2"), ("3.3k", "3K3"),
            ("4.7k", "4K7"), ("6.8k", "6K8"), ("10k", "10K"), ("15k", "15K")]
    for i, (v, code) in enumerate(vals):
        b.part(*RES, f"R{i + 1}", v + " 1%", 4.5 + i * 3.0, 4.2, 90, {2: f"RJ{i + 1}", 1: "STAR"},
               mpn=yageo(code), mfr="Yageo")
        b.text(str(i + 1), 4.5 + i * 3.0, 1.5, 0.8, bold=False)
    for i, (x, y) in enumerate(((3, 20), (27, 20))):
        b.part(*HOLE, f"H{i + 1}", "M2.5", x, y)
    b.text("NETPROBE REMOTE", 15, 8.0, 0.9)
    b.save()
    return b


# ---------------------------------------------------------------- steps
def place():
    for b in (build_wiremap(), build_remote()):
        os.makedirs(os.path.join(HERE, "build"), exist_ok=True)
        ok = pcbnew.ExportSpecctraDSN(b.board, dsn)
        print(f"{b.name}: {len(b.board.GetFootprints())} parts, {len(b.nets)} nets, DSN export {'ok' if ok else 'FAILED'}")


def finish():
    for name, pours in (("netprobe_wiremap", True), ("netprobe_remote", False)):
        path = os.path.join(HERE, name + ".kicad_pcb")
        board = pcbnew.LoadBoard(path)
        ses = os.path.join(HERE, "build", name + ".ses")
        ok = pcbnew.ImportSpecctraSES(board, ses)
        print(f"{name}: SES import {'ok' if ok else 'FAILED'}, {len(board.GetTracks())} tracks/vias")
        ds = board.GetDesignSettings()
        ds.m_NetSettings.GetDefaultNetclass().SetClearance(mm(0.15))   # MSOP pins are 0.5 mm pitch
        for t in board.GetTracks():                                    # no necks below 0.15 mm
            if t.GetClass() == "PCB_TRACK" and t.GetWidth() < mm(0.15):
                t.SetWidth(mm(0.15))
        ds.m_TrackMinWidth = mm(0.15)
        bb = board.GetBoardEdgesBoundingBox()                 # drill/placement origin = bottom-left
        board.GetDesignSettings().SetAuxOrigin(pcbnew.VECTOR2I(bb.GetLeft(), bb.GetBottom()))
        if pours:
            b = Builder.__new__(Builder)
            b.board, b.w, b.h = board, 60, 34
            b.nets = {n: board.FindNet(n) for n in ("GND",)}
            b.zone("GND", pcbnew.B_Cu)
            b.zone("GND", pcbnew.F_Cu)
            pcbnew.ZONE_FILLER(board).Fill(board.Zones())
        board.Save(path)


if __name__ == "__main__":
    {"place": place, "finish": finish}[sys.argv[1]]()
