# Ordering the NetProbe wiremap PCBs from PCBWay (assembled)

Two boards. Order each as its own PCB + assembly line (or ask PCBWay to panelize them together).

| Board | Size | Upload |
|---|---|---|
| Wiremap (goes in the v4 case bay) | 60 × 34 mm | `netprobe_wiremap_gerbers.zip`, `netprobe_wiremap_BOM.csv`, `netprobe_wiremap_CPL.csv` |
| Remote (far end of the cable) | 30 × 28 mm | `netprobe_remote_gerbers.zip`, `netprobe_remote_BOM.csv`, `netprobe_remote_CPL.csv` |

## PCB settings (both boards)

| Setting | Value |
|---|---|
| Layers | 2 |
| Material | FR-4, TG130–150 |
| Thickness | 1.6 mm |
| Min track / spacing | 5/5 mil (smallest on the board: 0.15 mm tracks, 0.15 mm spacing) |
| Min hole | 0.3 mm |
| Solder mask / silkscreen | any colour (renders show green / white) |
| Surface finish | HASL lead-free, or ENIG (better for the 0.5 mm-pitch ADS1115) |
| Quantity | 5 (minimum) |

## Assembly settings

| Setting | Value |
|---|---|
| Assembly | Turnkey (PCBWay sources the parts) |
| Sides | Top only |
| Unique parts | wiremap 8, remote 9 |
| SMD pads | wiremap 82 (2× MSOP-10 = 20, 8× SOT-23 = 24, 19× 0603/0805 = 38), remote 16 |
| THT | wiremap 2 (RJ45, 2×6 header), remote 1 (RJ45). Ask them to solder these too |
| Quantity to assemble | 2 of each is plenty (one spare) |

Placement file origin is the **bottom-left corner** of each board, units mm, rotation
per KiCad. PCBWay's engineers check part rotation against the footprints before
building. Reply to their query if they ask about the ADS1115 or BAT54S pin-1 marks.

**Important note to add to the order:** the RJ45 (Amphenol 54602-908LF) must be a plain
8P8C jack **without magnetics**. If they propose a substitute, it must also have no
magnetics (no "MagJack", not HR911105A).

## Before ordering

- Plug a cable into a sample 54602-908LF if you can, or check its drawing: the jack front
  sits 0.6 mm past the board edge so the plug meets the case wall.
- The v4 case (`case/v4_integrated/Rev 8/integrated_*.stl`) and remote box (`hardware/wiremap/enclosure/stl/wiremap_remote_*.stl`)
  are already sized for these boards. Print them while the boards are being made.
