# WireHound v4: parts and assembly order

This guide covers the v4 integrated case (Rev 8) with the PCBWay wiremap board inside, plus the separate wiremap remote.

![Inside the back plate](preview/pcb_open_front.png)

*The back plate from the inside: the Pi on its standoffs (green), and the wiremap board at the bottom with its CABLE port in the end wall. Ten-centimetre leads run from the board's 2×6 header to the Pi.*

---

A step-by-step version with a picture for each step is rendered from `assembly_steps.scad` into `assembly_guide/`.

## 1. Parts

### Already have or already ordered

| Item | Notes |
|---|---|
| Raspberry Pi 4B + microSD card, 32 GB minimum | |
| Waveshare 4.3" DSI LCD | comes with its DSI ribbon. The Pi mounts on the standoffs built into the screen. The **4 loose 25 mm male-female standoffs** in its box go between the Pi and the back plate; the 5 mm ones aren't used |
| PCBWay **wiremap board** (60 × 34 mm) | arrives fully assembled: ADCs, resistors, clamps, RJ45 and the 2×6 header |
| PCBWay **wiremap remote** (30 × 28 mm) | arrives fully assembled: RJ45 and 8 resistors |

The perfboard, loose resistors, diodes and ADS1115 modules in [PARTS_LIST.md](../../PARTS_LIST.md) were for the hand-built version. **The PCBWay boards replace them, so skip that section.**

### Printed (PETG)

| File | Where | Notes |
|---|---|---|
| `Rev 8/integrated_front.stl` | front shell: bezel, walls, wiremap bay | screen face down, no supports |
| `Rev 8/integrated_front_text.stl` | the WireHound logo inlay, inlaid flush | load with the front shell as one object, second colour (see `Rev 8/PRINT_SETTINGS.txt`) |
| `Rev 8/integrated_back.stl` | back plate: fan grille, wiremap board posts | flat side down |
| `hardware/wiremap/enclosure/stl/wiremap_remote_box.stl` | remote housing | open side up |
| `hardware/wiremap/enclosure/stl/wiremap_remote_lid.stl` | remote lid | label side up |

### Hardware to buy

| Qty | Item | Used for |
|---|---|---|
| 4 | **M2.5 heat-set inserts**, ~3.5 mm OD × 4–5 mm long | front shell corner posts |
| 8 | **M2.5 × 6 mm countersunk (flat-head) screws** | back plate: 4 into the inserts, 4 into the 25 mm standoffs |
| 6 | **M2.5 × 6 mm pan-head screws** (self-tapping or machine) | 4 for the wiremap board posts, 2 for the remote board posts |
| 1 | **30 × 30 × 7 mm 5 V fan**, 2-pin Dupont plug | cooling, on the back plate |
| 4 | **M3 × 14 mm screws + nuts** (or the ones that come with the fan) | fan to back plate. 10 mm is too short: fan 7 + plate 2.4 + nut |
| 1 set | **Pi 4 heatsinks**, SoC one **≤ 6 mm tall** | the fan sits just above it |
| 12 | **Dupont jumper wires, female-female, 10 cm** | wiremap board header to Pi GPIO |
| 1 | **Right-angle USB-C to USB-C cable**, ~30 cm, 3 A | power bank to Pi |
| 1 | **USB-C power bank, 5 V / 3 A** | power |
| 1 | Short Cat6 patch cable (30 cm) | to plug the remote in, and as a known-good test cable |

**Tools:** soldering iron with a heat-set insert tip (about 220 °C for PETG), small Phillips screwdriver, and pliers for the M3 nuts.

---

## 2. Assembly order

### A. Prepare the printed parts
1. **Print** the front shell and back plate (Rev 8; the front shell with its lettering in a second colour), and the remote box and lid.
2. **Heat-set the 4 M2.5 inserts** into the front shell posts: 2 beside the bottom of the screen opening, and 2 in the top corners. Press them in straight and flush. Let them cool before moving on.

### B. Pi and display
3. **Stick the heatsinks** on the Pi: SoC (the big chip), RAM and USB controller.
4. **Mount the Pi on the back of the display** on the standoffs built into the screen. On the Pi side, use the **4 × M2.5 × 25 mm male-female standoffs from the Waveshare box** instead of Waveshare's screws: their male stud goes through the Pi into the screen's built-in standoffs, and their female ends point back toward the back plate.
5. **Connect the DSI ribbon** between the display and the Pi's DISPLAY connector, following Waveshare's instructions.

> **The case is fitted to the measured screen** (67.81 × 106.11 × 9.13 mm module, 54.67 × 94.76 mm picture, Pi centred with its port edge 2.7 mm in from the top). The window is slightly off-centre toward the USB-C side because the picture is. From Rev 4 on, the case uses the 25 mm standoffs, which leaves 25 mm behind the Pi: enough for straight Dupont plugs on the GPIO header (about 21.5 mm with the wire bend). The case is 73.2 × 153.5 × 44.1 mm, from Rev 5 the back plate has rounded corners, and from Rev 6 the lettering is inlaid flush in a second colour.

### C. Back plate
6. **Screw the fan to the back plate** with 4 × M3 screws and nuts. The **label faces the Pi** (away from the plate), so the fan pulls cool air in through the grille and pushes it onto the heatsinks. The warm air leaves through the slots near the top of the back plate and around the ports. The nuts go on the inside.
7. **Plug 12 Dupont leads onto the board's 2×6 header.** The pins are labelled on the board: 3V3, GND, SDA, SCL, L1 to L8. This is easier before the board is screwed down.
8. **Screw the wiremap board onto its 4 posts** at the bottom of the back plate with 4 × M2.5 × 6 pan-head screws. Components face up, toward the front of the case, and the **RJ45 opening faces the bottom edge**. Snug the screws gently; they cut their own thread in the plastic.

### D. Put it together
9. **Lay the front shell screen-down** and drop the display and Pi in, screen first. The Pi's RJ45 and USB ports go to the top end. It sits against the bezel, held by the rib below the screen and the top wall, with about 0.3 mm of play each side.
10. **Connect the leads to the Pi's GPIO header.** Pin 1 is at the end of the header away from the USB ports, on the **inner** row (it has a square solder pad underneath). Odd pins are on the inner row, even pins on the board edge.

| Wiremap board pin | Pi physical pin | Pi name |
|---|---|---|
| 3V3 | **1** | 3.3 V |
| SDA | **3** | GPIO2 / SDA |
| SCL | **5** | GPIO3 / SCL |
| GND | **9** | Ground |
| L1 | **11** | GPIO17 |
| L2 | **13** | GPIO27 |
| L3 | **15** | GPIO22 |
| L4 | **16** | GPIO23 |
| L5 | **18** | GPIO24 |
| L6 | **22** | GPIO25 |
| L7 | **36** | GPIO16 |
| L8 | **35** | GPIO19 |
| **Fan red (+)** | **4** | 5 V |
| **Fan black (−)** | **14** | Ground |

  **Don't put 3V3 on pin 2 or 4.** Those are 5 V and would damage the wiremap board.

11. **Fold the leads flat** in the gap between the Pi and the wiremap board, so nothing touches the fan blades.
12. **Close the case.** Lower the back plate on and line the 4 Pi standoffs up with their holes. Start all 8 countersunk screws loosely: 4 into the Pi standoffs and 4 into the corner inserts. Then tighten them evenly. Stop when snug; PETG cracks if overtightened.
13. **Plug in power** with the right-angle USB-C cable on the side.

### E. Wiremap remote
14. **Screw the remote board** into its box with 2 × M2.5 × 6 pan-head screws, with the RJ45 facing the box's opening.
15. **Press the lid on.** It's a push fit. Glue it once you've tested the remote.

---

## 3. First power-up checks

| Check | How | Expect |
|---|---|---|
| Screen and touch | power on | NetProbe opens full screen |
| Fan | listen and feel the back grille | spinning, air being pulled in at the grille |
| Wiremap board seen | SSH: `i2cdetect -y 1` | `48` and `49` in the grid |
| Wiremap works | Cable Test → Wiremap, with the 30 cm patch cable from CABLE to the remote | 8 green wires, 1→1 through 8→8 |
| Power OK | SSH: `vcgencmd get_throttled` | `throttled=0x0`. Anything else means the power bank is too weak |
