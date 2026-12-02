# WireHound case (v4 integrated, Rev 8)

A two-part PETG case for the Pi 4B on the back of a Waveshare 4.3" DSI LCD (portrait), with a
bay below the screen for the wiremap board and its RJ45 **CABLE** port.

| | |
|---|---|
| Print files | [v4_integrated/Rev 8/](v4_integrated/Rev%208/): front shell, back plate, the logo inlay as its own part for a second colour, and `PRINT_SETTINGS.txt` |
| Assembly | [v4_integrated/ASSEMBLY.md](v4_integrated/ASSEMBLY.md), and a picture guide in [v4_integrated/assembly_guide/](v4_integrated/assembly_guide/) |
| Source | [v4_integrated/pi_tester_integrated.scad](v4_integrated/pi_tester_integrated.scad) (OpenSCAD, parametric). It imports the wiremap board model from `hardware/wiremap/enclosure/wiremap_hw.scad` |

- **Top end:** the Pi's network test port and USB ports.
- **Side:** the Pi's USB-C for power (a right-angle cable fits best).
- **Bottom end:** the wiremap CABLE port.
- **Back:** a 30 mm fan grille over the processor.

The screen pocket and window come from a measured Waveshare 4.3" DSI LCD. If your screen or
standoffs differ, change the values at the top of the `.scad` file (each is commented) and
re-export:

```powershell
.\v4_integrated\export_rev.ps1 9     # writes v4_integrated/Rev 9/ with fresh STLs
```

`assembly_steps.scad` renders the pictures for the assembly guide.
