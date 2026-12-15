# NetProbe wiremap – DIY adapter + remote

Tests a copper cable run (patch lead or installed link) for **opens, shorts, crossed
wires, reversed pairs, crossover and 2-pair cables**, using a passive remote at the
far end. About $10 of parts. Shows up in NetProbe under **Cable Test → Wiremap (remote)**.

It does **not** measure distance to a fault, and can't see **split pairs** (both need
signal-level tests, not DC).

## What it looks like

| | |
|---|---|
| ![System](enclosure/renders/system.png) | ![Adapter board](enclosure/renders/adapter_board.png) |
| Adapter box, patch lead, remote | Adapter board (7 × 9 cm perfboard) |
| ![Adapter open](enclosure/renders/adapter_open.png) | ![Remote open](enclosure/renders/remote_open.png) |
| Adapter in its box | Remote in its box |

### The real boards (Rev 1, made and assembled by PCBWay)

Photos of the first boards off the line. Both boards are built but **not yet tested** in hardware.

| | |
|---|---|
| ![Remote, front](pcb/Rev%201/photos/remote_front.jpg) | ![Remote, back](pcb/Rev%201/photos/remote_back.jpg) |
| Remote, front: RJ45 jack and the eight pin resistors, numbered 1–8 | Remote, back: RJ45 solder joints |
| ![Wiremap board header](pcb/Rev%201/photos/wiremap_header.jpg) | ![Wiremap line resistors](pcb/Rev%201/photos/wiremap_lines.jpg) |
| Wiremap board: the header to the Pi (GND, SCL, L2, L4, L6, L8 on this side) | Line resistors (2.2 k, "222" and 4.7 k, "472") and clamp diodes, beside the RJ45 jack |
| ![Wiremap ADC](pcb/Rev%201/photos/wiremap_adc1.jpg) | ![Wiremap second ADC](pcb/Rev%201/photos/wiremap_adc2.jpg) |
| An ADS1115 ADC with its resistors and clamp diodes | The other ADS1115 corner |
| ![Wiremap corner](pcb/Rev%201/photos/wiremap_corner.jpg) | |
| ADS1115, capacitors and a mounting hole | |

Model: [enclosure/wiremap_hw.scad](enclosure/wiremap_hw.scad) (OpenSCAD). Printable enclosures in `enclosure/stl/`:

| File | Size | Print |
|---|---|---|
| `wiremap_adapter_box.stl` | 75.6 × 95.6 × 27 mm (29 with lid) | open side up, no supports |
| `wiremap_adapter_lid.stl` | lid with raised label | label side up, no supports |
| `wiremap_remote_box.stl` | 37.6 × 41.6 × 21 mm (23 with lid) + lanyard tab | open side up, no supports |
| `wiremap_remote_lid.stl` | lid with raised label | label side up |

PETG or PLA, 0.2 mm layers, 3 walls. The lids are a push fit (locating lip) and can
be glued once tested. The boards screw onto 4 posts with M2.5 × 6 self-tapping screws.
A 40-way IDC ribbon (the standard Pi GPIO ribbon, about 15 cm) runs from the adapter
to the Pi.

## How it works

```
   Pi side (adapter)                                   cable                 remote (far end)
                                                                            
 GPIO n ──[ Rd 2.2k ]──●──[ Rs 4.7k ]── RJ45 pin n ════════════════ RJ45 pin n ──[ R n ]──┐
                       │                                                                  │
              ADS1115 channel n                                                    star point
              + clamp diodes                                              (all 8 resistors meet here)
```

For every pair of wires (28 pairs), NetProbe drives one wire high, the other low,
leaves the rest floating, and reads both sense nodes (●). The current is
`V_low / Rd`, so the resistance between the two pins is known without trusting the
3.3 V rail. That resistance is `R[far pin a] + R[far pin b]`. With all 28 pairs it
solves which far-end pin each wire actually lands on:

| Reading | Means |
|---|---|
| Wire matches its own pin's resistor | straight through ✓ |
| Wire matches another pin's resistor | crossed / reversed / miswired |
| No current to any other wire | open |
| ~0 Ω between two wires | shorted together |

Simulated with 1 % resistors and realistic tolerances: correct in 6000 / 6000 runs
(straight, crossover, reversed pair, miswire, open, 2-pair cable, short). With 2 %
parts it gets about 5 % wrong, so **use 1 % metal-film resistors**.

## Parts

### Adapter (Pi side)

| Qty | Part | Notes |
|---|---|---|
| 2 | **ADS1115** 16-bit ADC breakout (4 channels each) | the common blue modules; I2C |
| 8 | **2.2 kΩ 1 %** metal film (Rd) | GPIO → sense node |
| 8 | **4.7 kΩ 1 %** metal film (Rs) | sense node → RJ45, protection |
| 16 | **BAT85** (or BAT43 / 1N5819) Schottky diode | clamps each sense node to 3.3 V and GND |
| 1 | RJ45 **keystone jack** or RJ45 breakout with screw terminals | the "wiremap port" |
| 1 | perfboard / proto HAT, header wires | |

### Remote (far end)

| Pin | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|---|---|
| Resistor (1 %) | 1.0 k | 1.5 k | 2.2 k | 3.3 k | 4.7 k | 6.8 k | 10 k | 15 k |

One leg of each resistor goes to its RJ45 pin, the other legs are all soldered
together (the star point). Nothing else: no battery, no ground. Build it on an RJ45
keystone jack and print a small cap for it. For wall outlets, use a short patch lead
between the outlet and the remote. If you change the values, update `remote_ohm` in
`/etc/netprobe/settings.json` to match.

## Wiring the adapter to the Pi

| Line (RJ45 pin) | GPIO (BCM) | Pi header pin | ADS1115 |
|---|---|---|---|
| 1 | GPIO17 | 11 | #1 A0 |
| 2 | GPIO27 | 13 | #1 A1 |
| 3 | GPIO22 | 15 | #1 A2 |
| 4 | GPIO23 | 16 | #1 A3 |
| 5 | GPIO24 | 18 | #2 A0 |
| 6 | GPIO25 | 22 | #2 A1 |
| 7 | GPIO16 | 36 | #2 A2 |
| 8 | GPIO19 | 35 | #2 A3 |

| ADS1115 | #1 | #2 |
|---|---|---|
| VDD | 3.3 V (pin 1) | 3.3 V (pin 1) |
| GND | GND (pin 6) | GND (pin 9) |
| SDA / SCL | pin 3 / pin 5 | pin 3 / pin 5 |
| ADDR | **GND → address 0x48** | **VDD → address 0x49** |

Per line: GPIO → 2.2 k → sense node → 4.7 k → RJ45 pin. At the sense node: the ADS1115
input, a BAT85 to 3.3 V (stripe/cathode to 3.3 V) and a BAT85 to GND (stripe/cathode
to the node).

These pins don't clash with anything else NetProbe uses: I2C is shared with the
X728 battery gauge (0x36), and the X728 (GPIO5/6/12/26) and the fan pin (GPIO14) stay
free. Power the ADS1115s from **3.3 V only**, never 5 V: their inputs must stay
below their supply.

## Safety

- The wiremap port is for **unpowered cable runs only**. Never plug it into a switch,
  router or PoE port. Before every test NetProbe checks all 8 lines for voltage and
  refuses to run if it finds any. The 4.7 k resistors and clamp diodes are there to
  survive a mistake (up to PoE's 57 V), not for regular use.
- A switch port also looks like a short between the two wires of each pair (the
  transformer winding), so "1+2, 3+6 … shorted" on every pair usually means "you're
  plugged into a network device".
- The remote is passive and doesn't look like a PoE device (no 25 kΩ signature), so a
  PoE switch won't power it if it ends up plugged in there.

## Bring-up

1. With the adapter connected and I2C enabled (the installer does this), check both
   ADCs are there:
   ```bash
   sudo i2cdetect -y 1        # expect 48 and 49 (and 36 if an X728 is fitted)
   ```
2. Plug a known-good patch lead between the wiremap port and the remote and run
   **Cable Test → Wiremap**. You should get "Wiremap OK – all 8 wires straight through".
3. Tap a result row in **Results** to see the measured resistance per pin, if something
   reads as "unclear".
