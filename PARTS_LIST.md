# NetProbe parts list (v4 integrated build)

For the **v4 integrated case** ([case/v4_integrated/pi_tester_integrated.scad](case/v4_integrated/pi_tester_integrated.scad)):
Pi 4B + Waveshare 4.3" DSI LCD + fan, with the wiremap board in the bay below the
screen, plus the wiremap remote. Power for now: a USB-C power bank.

**Already have:** Raspberry Pi 4B, Waveshare 4.3" DSI LCD (with its ribbon and standoffs),
and a **microSD card, 32 GB minimum**. The system uses about 9 GB; the rest leaves room for
updates, logs and saved results. An A1- or A2-rated card makes the Pi noticeably quicker.

Links are **Amazon searches** with exact terms. Amazon listings change too often to
link single products reliably. Pick a listing that matches the "check" column.
Prices are rough US Amazon figures. Most items come in packs, so one pack covers
everything.

## 1. Case hardware and cooling

| Qty needed | Item | Check before buying | Link | ≈ Price |
|---|---|---|---|---|
| 1 | **30 × 30 × 7 mm 5 V fan** with 2-pin Dupont plug | 5 V (not 12 V), **30×30×7**, leads ~10 cm (Pi fans have short leads; good) | [Amazon](https://www.amazon.com/s?k=raspberry+pi+30x30x7mm+5V+fan+dupont) | $8 (2-pack) |
| 1 set | **Pi 4 heatsink set** | SoC heatsink **≤ 6 mm tall** (fan sits 9 mm above the board) | [Amazon](https://www.amazon.com/s?k=raspberry+pi+4+aluminum+heatsink+set) | $6 |
| 4 | **M2.5 × 12 mm male-female brass standoffs** | M2.5 thread, **12 mm body** + male stud | [Amazon](https://www.amazon.com/s?k=M2.5+brass+standoff+kit+male+female) | $10 (kit) |
| ~16 | **M2.5 × 6 mm countersunk (flat-head) screws** | M2.5, flat/countersunk head, 6 mm | [Amazon](https://www.amazon.com/s?k=M2.5+flat+head+countersunk+screw+assortment) | $8 (kit) |
| 4 | **M2.5 heat-set inserts** | **M2.5 × 4 mm long, ~3.5 mm OD** (case holes are 3.6 mm) | [Amazon](https://www.amazon.com/s?k=M2.5+heat+set+threaded+inserts+3D+printing) | $9 |
| 4 | M3 × 14 screws + nuts (fan) | usually included with the fan; else any M3 kit. ×10 is too short (fan 7 + plate 2.4 + nut) | [Amazon](https://www.amazon.com/s?k=M3+screw+nut+assortment+kit) | $8 |
| ~250 g | **PETG filament**, 1.75 mm | PETG (PLA warps in a hot car) | [Amazon](https://www.amazon.com/s?k=PETG+filament+1.75mm+1kg) | $20 / kg |

Screw count: back plate 4 (into Pi standoffs) + 4 (into inserts), wiremap board 4,
remote board 4.

## 2. Power (for now)

| Qty | Item | Check | Link | ≈ Price |
|---|---|---|---|---|
| 1 | **USB-C power bank, 5 V / 3 A out** | Says **5V⎓3A** (or 15 W+) on the USB-C port. Below that the Pi 4 throttles | [Amazon](https://www.amazon.com/s?k=USB-C+power+bank+5V+3A+PD+10000mAh) | $20 |
| 1 | **Right-angle USB-C to USB-C cable, ~30 cm (1 ft)** | **90° plug**, 3 A rated, **short**. The Pi's USB-C is 8.7 mm inside the case; a right-angle plug keeps the cable flat along the side | [Amazon](https://www.amazon.com/s?k=right+angle+USB+C+to+USB+C+cable+1ft+3A) | $9 |

## 3. Wiremap board (inside the case) and remote

| Qty needed | Item | Check | Link | ≈ Price |
|---|---|---|---|---|
| 2 | **ADS1115 16-bit ADC module** | the blue I2C module, **ADDR pin broken out** (all common ones have it); comes with male pins | [Amazon](https://www.amazon.com/s?k=ADS1115+16+bit+ADC+module) | $10 (3-pack) |
| 2 boards | **5 × 7 cm double-sided perfboard** | 2.54 mm pitch. One board is cut to 64 × 34 mm (wiremap), one to 32 × 36 mm (remote) | [Amazon](https://www.amazon.com/s?k=5x7cm+double+sided+prototype+PCB+board) | $8 (10-pack) |
| 2 | **RJ45 8P8C PCB jack, NO magnetics** | **Must be plain 8P8C (no transformer/"MagJack")**. Jacks with magnetics, like HR911105A, short each pair and break the wiremap. Through-hole, ~16 × 21 × 13.5 mm | [Amazon](https://www.amazon.com/s?k=RJ45+8P8C+PCB+mount+jack+without+magnetics) | $8 (10-pack) |
| 1 kit | **1 % metal-film resistor kit, 1/4 W** | **1 %** (blue body). Must include **1k, 1.5k, 2.2k, 3.3k, 4.7k, 6.8k, 10k, 15k**. Need 9× 2.2k and 9× 4.7k (20/value kits are fine) | [Amazon](https://www.amazon.com/s?k=1%25+metal+film+resistor+kit+1%2F4W+E12) | $12 |
| 16 | **BAT85 (or BAT43) Schottky diodes**, DO-35 glass | small **glass** body (fits the 7.62 mm spacing). Avoid 1N5819 (too big) | [Amazon](https://www.amazon.com/s?k=BAT85+schottky+diode+DO-35) · [Digi-Key fallback](https://www.digikey.com/en/products/result?keywords=BAT85) | $7 |
| 2 strips | **2.54 mm female header, 8.5 mm tall** | raises the ADS1115s over the resistors. Cut 2× 10-pin | [Amazon](https://www.amazon.com/s?k=2.54mm+female+pin+header+strip+40+pin) | $7 |
| 1 strip | **2.54 mm male header** (break-away) | for the 2×6 GPIO header on the wiremap board | [Amazon](https://www.amazon.com/s?k=2.54mm+male+pin+header+break+away) | $6 |
| 12 | **Dupont jumper wires, female-female, 10 cm** | **10 cm** (the shortest common length, enough to reach the GPIO header without slack) | [Amazon](https://www.amazon.com/s?k=dupont+jumper+wire+female+to+female+10cm) | $6 |
| 1 spool | **26 AWG solid hookup wire** | solid core, for links on the solder side | [Amazon](https://www.amazon.com/s?k=26+AWG+solid+core+hookup+wire+kit) | $12 |
| small | **Bare tinned copper wire, 22 AWG** | for the remote's star bus and the clamp rails | [Amazon](https://www.amazon.com/s?k=22+AWG+tinned+copper+bus+wire) | $8 |
| 1 | **Short Cat6 patch cable, 30 cm (1 ft)** | for the remote at wall jacks/patch panels, and as a known-good test cable | [Amazon](https://www.amazon.com/s?k=cat6+patch+cable+1ft) | $7 (5-pack) |
| 1 | Keyring / lanyard clip (optional) | for the remote's tab | [Amazon](https://www.amazon.com/s?k=lanyard+clip+keyring) | $5 |

## 4. Tools and consumables (skip what you have)

| Item | Why | Link |
|---|---|---|
| Soldering iron with a **heat-set insert tip** | the inserts, and all board work | [Amazon](https://www.amazon.com/s?k=heat+set+insert+soldering+tip+kit) |
| Solder 0.8 mm, flush cutters, tweezers | | [Amazon](https://www.amazon.com/s?k=electronics+solder+0.8mm+rosin+core) |
| Fine saw or scoring knife | cutting perfboard to size | |
| Multimeter | checking resistor values and continuity before power-up | [Amazon](https://www.amazon.com/s?k=digital+multimeter) |

## Wiring inside the case (no spare cable)

| Run | Length | How |
|---|---|---|
| Wiremap board → Pi GPIO header | ~6–8 cm | 12× 10 cm female-female Dupont on the 2×6 header |
| Fan → Pi GPIO (5 V pin 4, GND pin 14) | ~8 cm | the fan's own leads |
| Display → Pi | as supplied | Waveshare's DSI ribbon + pogo pins, no extra cable |
| Power | outside the case | right-angle USB-C, 30 cm, to the power bank |

GPIO pins used: wiremap = pins 1 (3V3), 3/5 (I2C), 9 (GND), 11, 13, 15, 16, 18, 22, 35, 36.
Fan = 4 (5 V), 14 (GND). Nothing overlaps.

## Rough total

About **$190–$230** if you buy every pack, tools excluded. A lot of that is packs you'll
have parts left over from: resistors, screws, headers, perfboard.
