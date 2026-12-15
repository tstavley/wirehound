# NetProbe – Raspberry Pi network tester (software v0.1)

A touch app for the Pi 4B + 4.3" DSI screen: plug a cable into the Pi's Ethernet
port and tap **AutoTest**.

| Screen | What it does | Uses |
|---|---|---|
| **AutoTest** | Link speed/duplex → DHCP offer time + rogue-server check → IP/gateway → gateway ping → DNS on every server → TCP to your targets → switch name, port, VLAN, PoE from LLDP/CDP | sysfs, `ethtool`, scapy, `ip`, `ping`, dnspython, `lldpd` |
| **Ping / TCP** | Continuous ICMP ping or TCP-connect timing to any host, with loss/min/avg/max | `ping`, sockets |
| **iPerf** | Upload then download throughput against an `iperf3 -s` server | `iperf3` |
| **Cable Test** | Pair A–D open/short with distance to the fault, if the NIC supports it | `ethtool --cable-test` |
| **Blink Port** | Bounces the link so the switch port LED blinks: find the port in a rack | `ip link` |
| **Results** | Every AutoTest / iPerf / cable test saved as JSON in `/var/lib/netprobe/results` | |
| **Settings** | Interface, expected speed / VLAN, DNS names, targets, iPerf server | `/etc/netprobe/settings.json` |
| **Power** | Battery %, reboot / shut down | |
| **Battery** (top bar) | X728 charge %, ⚡ when the charger is in, red countdown before a low-battery shutdown | `netprobe-power` service, I2C, `pinctrl` |

Discovery, Path and Capture are shown greyed out and come in the next phase.

All traffic is forced out of `eth0` (sockets bound to the interface, `ping -I eth0`),
so a Wi-Fi connection on the Pi can't make a dead port look healthy.

## Layout

```
software/
├── netprobe/            Python package (FastAPI backend + static UI)
│   ├── main.py          HTTP API, serves the UI
│   ├── autotest.py      AutoTest sequence
│   ├── checks/          link, dhcp, ipconf, reach (ping/tcp), dns_check, lldp, tools (cable/iperf/blink)
│   ├── static/          index.html, style.css, app.js (no build step)
│   └── mock.py          fake data for PC development
├── install/
│   ├── install.sh       one-shot installer for the Pi
│   ├── netprobe.service systemd unit (runs as root, listens on 127.0.0.1:8080)
│   └── kiosk.sh         opens Chromium full-screen at login
└── run_dev.ps1          run on a Windows PC with fake data
```

## Getting it onto the Pi

1. **Flash a microSD card (32 GB minimum)** with **Raspberry Pi Imager**: *Raspberry Pi 4* → *Raspberry Pi OS
   (64-bit)* (the desktop version, not Lite: the kiosk needs the desktop). In
   *Edit settings*, set a username/password, your Wi-Fi (for installing packages),
   locale, and enable **SSH**.
2. Re-insert the card in the PC. The boot partition shows up as a drive (e.g. `D:`
   labelled `bootfs`). Copy the `netprobe` folder there (`D:\netprobe\...`, containing
   `netprobe\` and `install\`).
3. **Display:** add the line for the Waveshare 4.3" DSI LCD to `D:\config.txt`, as given
   on Waveshare's wiki page for the 4.3inch DSI LCD (Bookworm section).
4. Boot the Pi with the screen attached, let it finish first-boot setup, then in a
   terminal (or over SSH):
   ```bash
   sudo bash /boot/firmware/netprobe/install/install.sh
   sudo reboot
   ```
   The installer needs internet (Wi-Fi is fine). It installs the packages, copies the app
   to `/opt/netprobe`, sets up `lldpd` (LLDP + CDP/EDP/FDP), the `netprobe` service and the
   kiosk, and turns off screen blanking.
5. **Portrait:** set the rotation in *Preferences → Screen Configuration* (touch follows).
   If touch ends up rotated wrong, set `ROTATE=90` (or 270) in `/etc/netprobe/kiosk.env`
   instead.
6. **Touch scrolling:** the installer turns off Raspberry Pi OS's touch "mouse emulation" for the
   screen, so you can swipe to scroll. If you later change the rotation in *Screen Configuration*,
   it may switch emulation back on. Set `mouseEmulation="no"` again in `~/.config/labwc/rc.xml`
   (or re-run the installer), then reboot.

### Official Raspberry Pi 5" Touch Display 2 (WireHoundV2)

On a Pi 4B the 5" Touch Display 2 needs no `config.txt` line: plug it into the **DISPLAY** port
and Raspberry Pi OS finds it. It is portrait (720x1280) to begin with, so skip step 5.
The installer recognises this screen and also:

- installs Chromium (the Trixie images don't include it),
- scales the kiosk 1.44x so it looks the same size as on the 4.3",
- opens desktop icons with **one tap** (a finger double-tap doesn't register on the desktop),
- hides the desktop's tooltips (the icon's name otherwise stays stuck on top of the kiosk),
- adds a WireHound button to the taskbar.

None of this runs with the Waveshare 4.3" screen.

To update later: copy the new folder to the boot partition again and re-run the
installer. Settings and results are kept.

## Useful commands on the Pi

| | |
|---|---|
| App log | `sudo journalctl -u netprobe -f` |
| Restart app | `sudo systemctl restart netprobe` |
| What the switch sends | `sudo lldpcli show neighbors details` |
| Under-voltage check (power bank) | `vcgencmd get_throttled` → should be `0x0` |
| Open the UI from a laptop | set `NETPROBE_LISTEN=0.0.0.0` in `/etc/netprobe/netprobe.env`, restart, browse to `http://<pi-ip>:8080` (no login: trusted networks only) |
| Leave the kiosk | `Alt+F4`, or SSH in and `pkill chromium` |

## Battery and auto shutdown (Geekworm X728)

`netprobe/power.py` runs as its own service (`netprobe-power`), separate from the app,
so a crashed or busy app can never stop a safe shutdown.

- Reads the X728 fuel gauge over I2C (0x36) every 5 s: voltage and charge %.
- Reads the X728's power-loss pin (GPIO6) to tell "on battery" from "charger in".
  **Fit the X728's PLD jumper**, or it can't tell, and auto shutdown never triggers.
- Holds GPIO12 high so the X728 knows the Pi is up.
- Power button (hold 1–2 s = reboot, 3–7 s = shut down) is read from GPIO5.
- **Auto shutdown:** on battery, at or below `shutdown_pct` (5 %) or `shutdown_v`
  (3.2 V) for three readings in a row, the screen shows a red countdown (`grace_s`,
  30 s). Plugging the charger in cancels it. At zero it asks the X728 to power off
  (GPIO26 held high 4 s, as Geekworm's own script does), the Pi shuts down cleanly,
  and the X728 cuts the power so the cells don't drain. If the X728 doesn't respond in
  15 s, the Pi shuts itself down anyway.
- The levels are in `/etc/netprobe/settings.json` under `"battery"`, e.g.
  `{"battery": {"shutdown_pct": 8, "grace_s": 60}}`. Set `"auto_shutdown": false` to turn
  it off.
- Don't also install Geekworm's `x728` scripts: they use the same pins. The installer
  warns if it finds them.

| | |
|---|---|
| Battery service log | `sudo journalctl -u netprobe-power -f` |
| Current reading | `cat /run/netprobe/power.json` |
| Is the gauge there? | `sudo i2cdetect -y 1` should show `36` (and `68` for the RTC) |

To try the battery screens on a PC: set `$env:NETPROBE_MOCK_BATT = "4"` (or `15`, or
`60c` for charging) before `.\run_dev.ps1`.

## Temperature and the case fan

The top bar shows a 🌡 badge only when the processor gets warm (75 °C, `cooling.warn_c`), and
an amber banner when the Pi is slowing itself down from heat (80 °C or throttling reported by
the firmware). The Power screen shows the temperature all the time. Low supply voltage is also
reported there.

The case lid has a grille and screw holes for a 30 × 30 × 7 mm 5 V fan over the processor. Fit
it now or later. Fit it label side towards the Pi, so it blows onto the heatsink.

* **Simplest:** plug the fan into the X728's spare 5 V output. It runs whenever the Pi is on.
  Leave `cooling.fan_gpio` as `null`.
* **On only when hot:** switch the fan's negative wire with an NPN transistor (2N2222 or S8050,
  1 kΩ from GPIO14 to the base, emitter to ground, 1N4148 diode across the fan). Then set
  `"cooling": {"fan_gpio": 14}` in `/etc/netprobe/settings.json`. netprobe-power turns it on at
  60 °C and off at 50 °C (`fan_on_c`, `fan_off_c`), and runs it if it can't read the temperature.

| | |
|---|---|
| Temperature now | `vcgencmd measure_temp` |
| Has it slowed down? | `vcgencmd get_throttled` (`0x0` = never) |
| Fan state (switched fan) | `cat /run/netprobe/fan.json` |

To try the warnings on a PC: `$env:NETPROBE_MOCK_TEMP = "78"` (or `83t` for throttling).

## Notes and limits

- **DHCP test** sends its own DISCOVER and listens 3 s for every OFFER. It never takes a
  lease. The Pi's normal DHCP client (NetworkManager) still configures `eth0`.
- **LLDP/CDP** arrives every 30 s (LLDP) or 60 s (CDP). AutoTest waits up to `lldp_wait_s`
  (35 s) from the start. If the cable was plugged in long before, it's instant.
- **Cable test**: the Pi 4's on-board Broadcom PHY may report "not supported". USB NICs
  whose PHY driver implements cable test in Linux will work. Phase 2 adds the DIY wiremap
  remote.
- **iPerf**: run `iperf3 -s` on a PC/server on the network and put its IP in Settings. The
  Pi 4 tops out around 940 Mb/s on its own gigabit port.

## Developing on Windows

```powershell
.\run_dev.ps1
```

This runs with fake data (`NETPROBE_MOCK=1`, a "DEMO" badge shows in the top bar). Open
<http://127.0.0.1:8080>. A browser window around 480 × 800 matches the Pi screen.
