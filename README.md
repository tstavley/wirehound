# WireHound LT-1

A DIY handheld network and cable tester built on a Raspberry Pi 4B with a 4.3" touchscreen,
in a 3D-printed case. Plug it into a switch port and tap **AutoTest**: it reports link speed, DHCP,
IP and gateway, DNS, reachability, and which switch port, VLAN and PoE class you're on
(LLDP/CDP). A small wiremap board in the case plus a pocket remote test cables pair by pair.

It's inspired by commercial handheld LAN testers, but it's a hobby project, not a calibrated
instrument, and has no connection to any test-equipment maker.

<p align="center">
  <img src="docs/photos/wirehound_build.jpg" width="380"
       alt="The finished WireHound in its orange printed case, showing an AutoTest result, with a patch cable plugged into the top">
  <br>
  <em>The real build: orange PETG case with the logo inlaid in Galaxy Gray PETG, after an AutoTest run</em>
</p>

| Case front (shown without the screen) | Wiremap board (assembled by PCBWay) |
|---|---|
| ![Case front, screen not fitted](case/v4_integrated/preview/front.png) | ![Wiremap board, assembled by PCBWay](hardware/wiremap/pcb/Rev%201/photos/wiremap_lines.jpg) |

## What it does

| Screen | What it does |
|---|---|
| **AutoTest** | Link speed/duplex → DHCP offer time and rogue DHCP servers → IP/gateway → gateway ping → DNS → TCP to your targets → switch name, port, VLAN, voice VLAN and PoE (LLDP, LLDP-MED, CDP) |
| **Ping / TCP** | Continuous ping or TCP-connect timing with loss / min / avg / max |
| **iPerf** | Upload and download throughput against an `iperf3 -s` server |
| **Cable Test** | Wiremap with the remote (opens, shorts, crossed and split pairs), or the NIC's own cable diagnostics where supported |
| **Ping Sweep** | Finds every device on the subnet (ARP + ping) and pairs each IP with its MAC address, maker and hostname. Flags duplicate IPs (an IP conflict) and MACs holding several IPs. The maker list updates from the IEEE with one tap |
| **Export** | Any sweep can be emailed as a CSV attachment (your own SMTP account, e.g. Gmail with an App Password), saved to a USB stick plugged into the Pi, or downloaded from a laptop browser |
| **Blink Port** | Makes the switch port's LED blink so you can find it in a rack (speed change, link flap or traffic) |
| **Results** | Every test saved as JSON |

Keeps itself current: Raspberry Pi OS security and Raspberry Pi updates install automatically
whenever it's online (it never reboots on its own; a badge says when a restart is due), and the MAC
maker list refreshes itself monthly. Wi-Fi power saving is turned off so Wi-Fi comes up in
seconds after a reboot. With it on, the Pi often missed the router's address reply and took about
2 minutes.

Extras: a cybertech screensaver with live link status, an optional desktop wallpaper with a live
CPU/RAM panel, and an optional boot splash.

## Repository layout

```
case/v4_integrated/         the printed case (OpenSCAD source, print-ready STLs, assembly guide)
hardware/wiremap/           wiremap board + remote: KiCad PCBs, PCBWay order files, printed boxes
software/                   the app (FastAPI backend + touch UI), installer, extras
PARTS_LIST.md               what to buy
```

## Building one

1. **Buy the parts:** [PARTS_LIST.md](PARTS_LIST.md) lists the Pi 4B, the Waveshare 4.3" DSI LCD,
   a **microSD card (32 GB minimum)**, the fan and hardware. The wiremap PCBs are ordered assembled; see
   [hardware/wiremap/pcb/Rev 1/pcbway/ORDERING.md](hardware/wiremap/pcb/Rev%201/pcbway/ORDERING.md).
2. **Print the case:** the files and print settings are in [case/v4_integrated/Rev 8/](case/v4_integrated/Rev%208/).
3. **Assemble:** follow [case/v4_integrated/ASSEMBLY.md](case/v4_integrated/ASSEMBLY.md). There's a
   picture version in [case/v4_integrated/assembly_guide/](case/v4_integrated/assembly_guide/);
   open its `index.html`.
4. **Install the software:** see [software/README.md](software/README.md). In short: flash Raspberry
   Pi OS (64-bit, with desktop), copy the `software` folder onto the SD card's boot partition as
   `netprobe`, then run `sudo bash /boot/firmware/netprobe/install/install.sh` and reboot.
5. **Screen in portrait:** rotate the display in *Screen Configuration*. Touch follows the rotation.

To work on the UI without a Pi: `software/run_dev.ps1` (Windows) runs the app with fake data at
http://127.0.0.1:8080.

## Status

- The software, screensaver and case are in daily use on a Pi 4B with the Waveshare 4.3" DSI.
  AutoTest, Ping/TCP, iPerf, Blink Port and Ping Sweep are tested against UniFi switches, and against a
  Cisco switch in a working production network.
- **The wiremap boards are not yet tested in hardware.** PCBWay has made and assembled the Rev 1
  boards ([photos](hardware/wiremap/README.md#the-real-boards-rev-1-made-and-assembled-by-pcbway)).
  The PCB design passes DRC, but treat Rev 1 as a first spin.
- LLDP/CDP parsing is also unit-tested against Cisco-style samples (`software/tests/`).
- Internally the code and services are still called `netprobe` (the project's working name).

## Tools used

OpenSCAD (case), KiCad 10 + Freerouting (PCBs), Python 3 with FastAPI (backend), plain
HTML/JS (UI, no build step).

## License

[MIT](LICENSE): use it, change it, build and sell it; keep the copyright notice.
