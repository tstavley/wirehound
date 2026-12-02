// =====================================================================
//  Pi Link Tester - integrated case (v4)
//  The v3 bench case (Waveshare 4.3" DSI + Pi 4B, power bank) with a
//  wiremap bay added below the screen:
//    - compact wiremap board (same circuit as hardware/wiremap) on 4 posts
//    - its own RJ45 "CABLE" port in the bottom end
//    - network test port + USB stay on the top end
//  Wiring: ~10 cm jumper leads from the wiremap board to the Pi GPIO header.
//
//  Coordinates as v3: X right, Y up seen from the front, Z = 0 at the back.
//  Values marked MEASURE are estimates.
// =====================================================================
use <../../hardware/wiremap/enclosure/wiremap_hw.scad>

/* [Render] */
part    = "assembly"; // [assembly, front, back, print_front, print_text, print_back, print_all, label_svg, label_svg_bed, wiremap_board]
ghosts  = true;
cutaway = false;
back_off = false;     // hide the back plate to see inside
front_off = false;    // hide the front shell and screen to see inside

/* [Shell] */
wall      = 2.4;
bezel_t   = 2.0;
back_t    = 2.4;
corner_r  = 6;
edge_ch   = 1.2;
clr       = 0.6;

/* [Display - MEASURED 2026-11-29] */
disp_w    = 67.81;    // MEASURED (A)
disp_h    = 106.11;   // MEASURED (B)
disp_t    = 9.13;     // MEASURED (G) glass to back of frame, standoffs not included (Rev 3 first draft guessed 6)
aa_w      = 54.67;    // MEASURED (C) lit picture width
aa_h      = 94.76;    // MEASURED (D) lit picture height
win_margin= 0.8;
// Picture offsets, front view, ports up. Measured 2026-11-29 plus the user's photo:
//   narrow border 4.7 on the USB-C (left) side; the opposite side is what's left of A
//   (the 9.3 measured there over-adds to A by 0.86, so it's taken as A - C - 4.7 = 8.44).
//   F = 4.8 at the Pi port end (top), so the bottom border is B - D - 4.8 = 6.55.
win_left  = 4.7;
win_top   = 4.8;
win_off_x = win_left + aa_w/2 - disp_w/2;   // -1.87: picture sits toward the USB-C side
win_off_y = disp_h/2 - aa_h/2 - win_top;    // +0.88: picture sits toward the port end

/* [Pi 4B on the display - MEASURE] */
pi_gap    = 4.0;      // MEASURED 2026-11-29: the screen's built-in standoffs are 4 mm (Rev 1/2 assumed 6)
pi_dx     = (disp_w - 56) / 2;   // MEASURED (H = J = 6.2): Pi centred across the module
pi_dy_top = 2.7;      // MEASURED (K): module top edge to the Pi's USB/RJ45 board edge
pcb_t     = 1.6;
pi_comp_h = 16.0;     // tallest Pi part (USB stack)
rear_standoff = 25;   // M2.5 standoffs, Pi -> back plate. Rev 4: Waveshare's 25 mm. Rev 3: 11 (+ 7 mm post), Rev 1/2: 12 (+ 6 mm post)
rear_post = 0;        // printed post under each standoff on the back plate (0 = standoff sits on the plate)
// Pi component face -> inside of the back plate = rear_standoff + rear_post
gpio_plug_h = 2.5 + 14 + 5;   // header base + Dupont housing + wire bend (typical values, Rev 3 only had 18 mm)
port_proud  = 2.5;
rev = 8;              // case revision (8 = WireHound logo inlay instead of the WIREMAP lettering; 6 =bigger label text inlaid flush, second colour; 7 = drawn arrow instead of "v"): 1 = loose ports, 2 = tighter ports, 3 = fitted to the measured screen + 11 mm rear standoffs, 4 = 25 mm rear standoffs (room for Dupont plugs on the GPIO header), 5 = rounded back plate corners
port_margin = 0.3;    // clearance around each Pi port (Rev 1 used 0.7 - too loose on the test print)
usb_w = 14.8;         // USB stack width as printed/measured (photo: ~14.6)
usbc_w    = 15;
usbc_h    = 9;

/* [Wiremap bay] */
bay_h     = 42;      // extra height below the screen
wm_w      = 60;      // wiremap PCB (hardware/wiremap/pcb/netprobe_wiremap.kicad_pcb)
wm_h      = 34;
wm_post   = 4;       // board posts on the back plate

/* [Cooling] */
fan_30mm = true;
soc_px   = 29;
soc_py   = 32;

/* [Fasteners] */
m25_insert_d = 3.6;
m25_insert_h = 5;
m25_clear    = 2.8;
m25_head     = 5.4;
m25_pilot    = 2.2;
boss_r       = 2.9;

$fn = 40;
P = 2.54;
PCB = 1.6;
B_2k2 = [2, 2, 0, 1];   // resistor colour bands (variables aren't shared through `use`)
B_4k7 = [4, 7, 0, 1];

// ------------------------- derived -------------------------
W_in        = disp_w + clr;
W           = W_in + 2*wall;
D           = bezel_t + disp_t + pi_gap + pcb_t + rear_standoff + rear_post + back_t;
z_disp_back = D - bezel_t - disp_t;
z_pi_bot    = z_disp_back - pi_gap;
z_pc        = z_pi_bot - pcb_t;
disp_x0     = wall + clr/2;
disp_y0     = wall + bay_h + clr/2;
disp_top    = disp_y0 + disp_h;
pi_x0       = disp_x0 + pi_dx;
pi_end      = disp_top - pi_dy_top;
pi_y0       = pi_end - 85;
inner_top   = max(disp_top + clr/2, pi_end + port_proud + 0.2);
H           = inner_top + wall;
rb_h        = rear_post;                  // back-plate post height (D is built from it, so no rounding)

bx          = wall + boss_r - 0.2;
boss_y      = [disp_y0 - 1.6 - boss_r + 0.2, inner_top - boss_r + 0.2];   // below the screen, top corners
boss_full   = [true, false];              // full-height posts vs short gusseted ones
top_boss_h  = 8;

wm_x0       = (W - wm_w) / 2;
wm_y0       = wall + 0.4;                 // RJ45 mouth right at the bottom wall
wm_z        = back_t + wm_post;           // board underside

pi_holes = [[3.5, 3.5], [61.5, 3.5], [3.5, 52.5], [61.5, 52.5]];
function pi2case(p) = [pi_x0 + p[1], pi_y0 + p[0]];
wm_holes = [[3, 3], [wm_w - 3, 3], [3, wm_h - 3], [wm_w - 3, wm_h - 3]];   // matches the PCB

echo(str("INTEGRATED CASE  W x H x D = ", W, " x ", H, " x ", D, " mm"));
assert(rb_h >= 0, "rear_standoff too long");
assert(rear_standoff + rear_post >= pi_comp_h + 1, "no room for the Pi's USB stack");
if (rear_standoff + rear_post < gpio_plug_h) echo(str("WARNING: only ", rear_standoff + rear_post, " mm behind the Pi, Dupont plugs on the GPIO header need ", gpio_plug_h));
assert(wm_z + PCB + 13.6 < D - bezel_t - 0.5, "wiremap RJ45 too tall for the case depth");

// ------------------------- helpers -------------------------
module rrect(w, h, r) {
    rr = min(max(r, 0.01), min(w, h)/2 - 0.01);
    translate([rr, rr]) offset(r = rr) square([w - 2*rr, h - 2*rr]);
}
module stadium(a, b) {
    rr = min(a, b)/2 - 0.01;
    offset(r = rr) square([a - 2*rr, b - 2*rr], center = true);
}
module body_solid() {
    hull() {
        translate([0, 0, edge_ch]) linear_extrude(D - 2*edge_ch) rrect(W, H, corner_r);
        translate([edge_ch, edge_ch, 0]) linear_extrude(D) rrect(W - 2*edge_ch, H - 2*edge_ch, corner_r - edge_ch);
    }
}
// Rev 5+: the back-plate recess and the plate get the shell's corner radius less the wall, so the rim
// round the plate is an even `wall` all the way round. Only the plate's depth is rounded; a 3 mm taper
// leads back to the square-cornered cavity the screen needs (no overhang when printed face down).
back_corner_r = rev >= 5 ? corner_r - wall : 0.5;
back_taper    = 3;
module cavity() {
    if (rev < 5) translate([wall, wall, -1]) linear_extrude(D - bezel_t + 1) rrect(W_in, H - 2*wall, 0.5);
    else cavity_rounded_back();
}
module cavity_rounded_back() {
    translate([wall, wall, -1]) linear_extrude(back_t + 1) rrect(W_in, H - 2*wall, back_corner_r);
    hull() {
        translate([wall, wall, back_t - 0.01]) linear_extrude(0.01) rrect(W_in, H - 2*wall, back_corner_r);
        translate([wall, wall, back_t + back_taper]) linear_extrude(0.01) rrect(W_in, H - 2*wall, 0.5);
    }
    translate([wall, wall, back_t + back_taper]) linear_extrude(D - bezel_t - back_t - back_taper) rrect(W_in, H - 2*wall, 0.5);
}

// ------------------------- compact wiremap board -------------------------
// same circuit as hardware/wiremap: 8x (Rs 4.7k, 2x BAT85, Rd 2.2k), 2x ADS1115
module wiremap_board() {
    perfboard(wm_w, wm_h);
    translate([0, 0, PCB]) {
        translate([wm_w/2, -0.6, 0]) rotate([0, 0, 90]) rj45_jack();     // mouth faces -y (bottom wall)
        // left block: lines 1-4, right block: lines 5-8; two rows per line
        for (side = [0, 1], k = [0 : 7]) {
            x0 = side == 0 ? 1.0 : wm_w/2 + 9.5;
            y  = 2.4 + k * 4.2;
            if (k % 2 == 0) { translate([x0, y, 0]) resistor(B_4k7); translate([x0 + 12.5, y, 0]) diode(); }
            else            { translate([x0, y, 0]) resistor(B_2k2); translate([x0 + 12.5, y, 0]) diode(); }
        }
        // ADS1115 modules raised on 8.5 mm female headers over the resistors, turned 90 deg
        for (x = [3.2, wm_w - 3.2 - 17.5]) translate([x, 4, 0]) {
            color("#151515") translate([0, 0, 0]) cube([2.54, 25.4, 8.5]);
            translate([17.5, -1.3, 8.5]) rotate([0, 0, 90]) translate([0, 0, -2.5]) ads_board_only();
        }
        // 2x6 pin header for the jumper leads to the Pi (3V3, GND, SDA, SCL, 8 GPIO)
        color("#151515") translate([wm_w/2 - 7.6, 24.5, 0]) cube([15.24, 5.08, 2.5]);
        color("#e2b44a") for (i = [0 : 5], j = [0 : 1]) translate([wm_w/2 - 6.35 + i * P - 0.32, 25.7 + j * P - 0.32, 0]) cube([0.64, 0.64, 8.5]);
    }
}
// The real PCB (hardware/wiremap/pcb/netprobe_wiremap.kicad_pcb), parts at their KiCad
// positions. KiCad y runs down from the header edge; here y runs up from the RJ45 edge.
function kc(x, y) = [x, wm_h - y];
module smd(x, y, sx, sy, h, col) { p = kc(x, y); color(col) translate([p[0] - sx/2, p[1] - sy/2, 0]) cube([sx, sy, h]); }
module pcb_wiremap() {
    color("#1f6b3a") difference() {
        hull() for (c = [[1.5, 1.5], [wm_w - 1.5, 1.5], [1.5, wm_h - 1.5], [wm_w - 1.5, wm_h - 1.5]])
            translate([c[0], c[1], 0]) cylinder(r = 1.5, h = PCB, $fn = 20);
        for (h = [[3, 3], [57, 3], [3, 31], [57, 31]]) translate([h[0], h[1], -1]) cylinder(d = 2.7, h = 4, $fn = 20);
    }
    translate([0, 0, PCB]) {
        // RJ45 jack (mouth on the bottom edge)
        translate([30, -0.6, 0]) rotate([0, 0, 90]) rj45_jack();
        // ADS1115 (MSOP-10) + leads
        for (x = [10, 50]) { smd(x, 9.5, 3, 3, 1.0, "#151515"); for (s = [-1, 1], k = [0 : 4]) smd(x + s * 2.1, 8.5 + k * 0.5, 0.9, 0.25, 0.3, "#c9c9c9"); }
        // 8 lines: Rs 4.7k, BAT54S, Rd 2.2k
        rows = [17.0, 21.3, 25.6, 29.9];
        for (i = [0 : 7]) {
            y = rows[i % 4];
            xs = i < 4 ? [18.5, 13.0, 8.0] : [41.5, 47.0, 52.0];
            for (x = [xs[0], xs[2]]) { smd(x, y, 1.0, 0.8, 0.45, "#1c1c1c"); for (e = [-0.7, 0.7]) smd(x + e, y, 0.3, 0.8, 0.46, "#c9c9c9"); }
            smd(xs[1], y, 1.3, 2.9, 1.0, "#151515");
        }
        // capacitors
        smd(10, 5.6, 1.6, 0.8, 0.8, "#b08a5c"); smd(50, 5.6, 1.6, 0.8, 0.8, "#b08a5c"); smd(19.5, 4.2, 2.0, 1.25, 1.2, "#b08a5c");
        // 2x6 header with gold pins
        hp = kc(30, 4.3);
        color("#151515") translate([hp[0] - 7.62, hp[1] - 2.54, 0]) cube([15.24, 5.08, 2.5]);
        color("#e2b44a") for (i = [0 : 5], j = [-1, 1]) translate([hp[0] - 6.35 + i * P - 0.32, hp[1] + j * 1.27 - 0.32, 0]) cube([0.64, 0.64, 8.5]);
        // Dupont sockets pressed onto the header
        color("#202020") for (i = [0 : 5], j = [-1, 1]) translate([hp[0] - 6.35 + i * P - 1.2, hp[1] + j * 1.27 - 1.2, 2.6]) cube([2.4, 2.4, 13]);
        color("#f2f2f2") translate([30, wm_h - 13.2, 0]) linear_extrude(0.05) text("NETPROBE WIREMAP v1", size = 1.0, font = "Liberation Sans:style=Bold", halign = "center", valign = "center");
    }
}

module ads_board_only() {                      // ADS1115 module without its male header
    translate([-1.3, -1.5, 2.5]) {
        color("#2056b8") cube([28, 17.5, 1.6]);
        color("#111") translate([11.5, 7.0, 1.6]) cube([5, 3, 1]);
        color("#f4f4f4") translate([7.2, 12.2, 1.6]) linear_extrude(0.05) text("ADS1115", size = 2.2, font = "Liberation Sans:style=Bold");
    }
}

// ------------------------- front shell -------------------------
module window_cut() {
    cx = disp_x0 + disp_w/2 + win_off_x;
    cy = disp_y0 + disp_h/2 + win_off_y;
    ww = aa_w + 2*win_margin;
    wh = aa_h + 2*win_margin;
    c  = bezel_t * 0.7;
    hull() {
        translate([cx - ww/2, cy - wh/2, D - bezel_t - 0.5]) cube([ww, wh, 0.5 + bezel_t - c]);
        translate([cx - ww/2 - c, cy - wh/2 - c, D]) cube([ww + 2*c, wh + 2*c, 0.5]);
    }
}
module port_box(py_c, w, h) {
    x = pi_x0 + py_c;
    if (rev == 1) {
        // Rev 1 (first test print): 0.7 mm all round, 15 mm USB, 0.8 mm outer relief
        m = 0.7; ww = w == usb_w ? 15.0 : w; r = 0.8;
        translate([x - ww/2 - m, inner_top - 2, z_pc - h - m]) cube([ww + 2*m, wall + 4, h + 2*m]);
        translate([x - ww/2 - m - r, H - wall/2, z_pc - h - m - r]) cube([ww + 2*(m + r), wall, h + 2*(m + r)]);
    } else {
        // Rev 2: sides and the port top get port_margin; the opening stops at the PCB face so the board edge is hidden
        translate([x - w/2 - port_margin, inner_top - 2, z_pc - h - port_margin])
            cube([w + 2*port_margin, wall + 4, h + port_margin]);
    }
}
module bosses() {
    for (i = [0 : 1], x = [bx, W - bx]) {
        if (boss_full[i]) translate([x, boss_y[i], back_t]) cylinder(r = boss_r, h = D - bezel_t - back_t + 0.01);
        else {
            // Rev 6+: the gusset reaches 0.4 mm into the walls so it fuses with them
            g  = rev >= 6 ? -0.4 : 0.1;
            cx = x < W/2 ? wall + g : W - wall - g;
            hull() {
                translate([x, boss_y[i], back_t]) cylinder(r = boss_r, h = top_boss_h);
                translate([cx, inner_top - g, back_t + top_boss_h + boss_r*2]) cube(0.2, center = true);
                // Rev 6+: fill down to the plate too, or Rev 5's corner fillet traps an air pocket under the gusset
                if (rev >= 6) translate([cx, inner_top - g, back_t + 0.1]) cube(0.2, center = true);
            }
        }
    }
}
module front_shell() {
    difference() {
        union() {
            difference() { body_solid(); cavity(); }
            bosses();
            // display stops: rib below the screen and above it (gap left for the ports)
            translate([wall, disp_y0 - clr/2 - 1.6, z_disp_back + 1]) cube([W_in, 1.6, disp_t - 1 + 0.01]);
            if (inner_top - disp_top > 0.8)
                translate([wall, disp_top + clr/2, z_disp_back + 1]) cube([W_in, inner_top - disp_top - clr/2 + 0.01, disp_t - 1 + 0.01]);
        }
        window_cut();
        for (i = [0 : 1], x = [bx, W - bx]) translate([x, boss_y[i], back_t - 0.01]) cylinder(d = m25_insert_d, h = m25_insert_h);
        // Rev 5: the corner screw heads overhang the rounded plate corner a little, so carry their countersink into the rim
        if (rev >= 5) for (i = [0 : 1], x = [bx, W - bx]) translate([x, boss_y[i], -0.01]) cylinder(d1 = m25_head, d2 = m25_clear, h = (m25_head - m25_clear)/2);
        port_box(45.75, 16.0, 13.5);   // network test port
        port_box( 9.0,  usb_w, 16.0);
        port_box(27.0,  usb_w, 16.0);
        translate([-1, pi_y0 + 11.2, z_pc - 1.6]) rotate([0, 90, 0]) linear_extrude(wall + 2) stadium(usbc_h, usbc_w);
        // wiremap CABLE port in the bottom end
        translate([wm_x0 + wm_w/2 - 8.6, -1, wm_z + PCB - 0.4]) cube([17.2, wall + 2, 14.6]);
        // labels on the front, below the screen
        if (rev >= 6) { if (label_cut) translate([0, 0, D - label_depth]) linear_extrude(label_depth + 1) label_2d(); }   // pocket for the inlay
        else {
            translate([W/2, wall + bay_h/2 + 4, D - 0.5]) linear_extrude(1) text("WIREMAP", size = 5, font = "Liberation Sans:style=Bold", halign = "center", valign = "center");
            translate([W/2, wall + bay_h/2 - 6, D - 0.5]) linear_extrude(1) text("CABLE PORT  v", size = 3.2, font = "Liberation Sans:style=Bold", halign = "center", valign = "center");
        }
    }
}
// Rev 6+: label text inlaid flush, as its own body for a second colour. It fills the pocket exactly.
label_depth = 1.0;    // 5 layers at 0.2 mm, deep enough that the body colour doesn't show through
label_col   = "#f5b041";   // preview colour of the inlay (WireHound amber)
label_cut   = true;   // false = plain front face (for adding the lettering in the slicer from the SVG instead)
label_c     = [W/2, wall + bay_h/2];   // centre of the lettering block; the SVG exports are centred on it
module label_2d() {
    if (rev >= 8) translate(label_c) wirehound_logo();
    else if (rev >= 7) {
        // three centred lines, stacked tight: WIREMAP (caps 6.4 mm), CABLE PORT (caps 4.15 mm), then a
        // drawn arrow pointing down at the port. Gaps 2.5 and 2 mm; the block is centred on label_c.
        cw = 6.4; cc = 4.15; g1 = 2.5; g2 = 2.0;
        top = (cw + g1 + cc + g2 + arrow_h) / 2;
        translate([label_c[0], label_c[1] + top - cw/2]) text("WIREMAP", size = 7, font = "Liberation Sans:style=Bold", halign = "center", valign = "center");
        translate([label_c[0], label_c[1] + top - cw - g1 - cc/2]) text("CABLE PORT", size = 4.5, font = "Liberation Sans:style=Bold", halign = "center", valign = "center");
        translate([label_c[0], label_c[1] + top - cw - g1 - cc - g2 - arrow_h/2]) down_arrow();
    }
    else {
        translate([W/2, wall + bay_h/2 + 5, 0]) text("WIREMAP", size = 7, font = "Liberation Sans:style=Bold", halign = "center", valign = "center");
        translate([W/2, wall + bay_h/2 - 5.5, 0]) text("CABLE PORT  v", size = 4.5, font = "Liberation Sans:style=Bold", halign = "center", valign = "center");
    }
}
// down arrow on its own line, centred on (0, 0)
arrow_h = 5.0; arrow_head_w = 5.0; arrow_head_h = 2.6; arrow_shaft_w = 1.6;
module down_arrow() translate([0, -arrow_h/2]) {
    polygon([[-arrow_head_w/2, arrow_head_h], [0, 0], [arrow_head_w/2, arrow_head_h]]);
    translate([-arrow_shaft_w/2, arrow_head_h - 0.01]) square([arrow_shaft_w, arrow_h - arrow_head_h + 0.01]);
}
// Rev 8: WireHound badge as in the on-screen logo (hex, dashed inner hex, WH, LT-1, traces off all six
// corners - two branched ones top-left and bottom-right), with the name and "garage built" beside it.
// Sized for a 0.4 mm nozzle: no line or gap under 0.4 mm apart from sharp letter corners
// (checked with part = "label_check"). 66 x 31 mm, centred on (0, 0).
logo_font = "Liberation Mono:style=Bold";   // bundled with OpenSCAD, so it renders the same anywhere
                                            // (its strokes are 0.19 x the size: size 2.9 = 0.55 mm)
hex_r     = 11;      // badge, centre to corner
hex_line  = 1.3;
trace_w   = 0.7;
via_d     = 2.4;     // solder pads: 0.75 mm ring round a 0.9 mm hole
via_hole  = 0.9;
name_sz   = 4.0;     // "WireHound": 29.0 mm wide at normal spacing (measured), ~31 at 1.07
name_sp   = 1.07;
name_w    = 31.0;    // underline length
tag_sz    = 2.8;     // "garage built", spaced 1.15 and thickened 0.07 mm: ~31 mm wide
tag_sp    = 1.15;
// lettering, optionally thickened all round (`bold`, mm) and spaced out (`sp`): this font's horizontal
// strokes and serifs are only ~0.15 x the size, and bold monospace letters sit < 0.4 mm apart
module txt(s, size, halign = "left", bold = 0.05, sp = 1)
    offset(delta = bold) text(s, size = size, font = logo_font, halign = halign, valign = "baseline", spacing = sp);
module hex_ring(r, w) difference() { rotate(30) circle(r = r, $fn = 6); rotate(30) circle(r = r - w / cos(30), $fn = 6); }
module seg(p, q, w = trace_w) hull() { translate(p) circle(d = w, $fn = 16); translate(q) circle(d = w, $fn = 16); }
module path(pts) for (i = [0 : len(pts) - 2]) seg(pts[i], pts[i + 1]);
module via(p) translate(p) difference() { circle(d = via_d, $fn = 32); circle(d = via_hole, $fn = 20); }
// trace through pts, ending in a pad one pad-radius past the last point (in the direction of the last segment)
module trace(pts) {
    path(pts);
    a = pts[len(pts) - 2]; b = pts[len(pts) - 1];
    via(b + (b - a) / norm(b - a) * via_d / 2);
}
// dashes along each edge at fractions [t0, t1]; painted gaps stay >= 0.6 mm at r = 8.3
module dashed_hex(r, w) {
    v = [for (i = [0 : 5]) r * [cos(90 + 60 * i), sin(90 + 60 * i)]];
    for (i = [0 : 5], d = [[0.10, 0.27], [0.42, 0.58], [0.73, 0.90]]) let(a = v[i], b = v[(i + 1) % 6])
        seg(a + (b - a) * d[0], a + (b - a) * d[1], w);
}
module wirehound_badge() {
    a = hex_r * cos(30);                // corner x of the side corners
    in = 0.4;                           // start traces just inside the ring
    hex_ring(hex_r, hex_line);
    dashed_hex(8.3, 0.6);
    difference() {
        translate([0, 0.1]) txt("WH", 5, "center", sp = 1.12);    // spaced so W and H don't close up at the top
        translate([-5.5, 2.9]) square([2.75, 0.7]);                 // glitch slice clean through the W's left arm only
        translate([2.1, 1.1]) square([3.0, 0.7]);                   // and through the H's right stem, lower down
    }
    translate([0, -3.85]) txt("LT-1", 3.0, "center");
    // traces, laid out like the screen logo (shortened so the badge fits the face)
    trace([[0, hex_r - in], [0, 13.6], [5.0, 13.6]]);                                   // top: up, then right
    trace([[0, -hex_r + in], [0, -13.4]]);                                             // bottom: straight down
    trace([[a - in, 5.5 - 0.2], [11.73, 7.1], [15.3, 7.1]]);                           // upper right
    trace([[-a + in, 5.5 - 0.2], [-11.73, 7.1], [-15.3, 7.1]]);                        // upper left, long
    trace([[-11.73, 7.1], [-13.4, 10.4], [-14.2, 10.4]]);                              //   and its branch
    trace([[-a + in, -5.5 + 0.2], [-11.73, -7.1], [-13.6, -7.1]]);                     // lower left
    trace([[a - in, -5.5 + 0.2], [11.73, -7.1], [13.6, -7.1]]);                        // lower right
    trace([[11.73, -7.1], [13.4, -10.4], [15.3, -10.4]]);                              //   and its branch
}
module wirehound_logo() {
    bx0 = -17.7;                        // badge's left edge (left pad) relative to its centre
    tx  = 17.6;                         // name starts here, clear of the right-hand pads
    off = -(bx0 + tx + name_w) / 2;     // centre the whole thing
    translate([off, 0]) {
        wirehound_badge();
        translate([tx, 0.9]) txt("WireHound", name_sz, bold = 0, sp = name_sp);
        translate([tx, -1.1]) square([name_w, 0.8]);
        translate([tx, -4.6]) txt("garage built", tag_sz, bold = 0.07, sp = tag_sp);
    }
}
// printability check for a 0.4 mm nozzle: red = inlay features thinner than check_w,
// blue = gaps between inlay features narrower than check_w (body plastic that wouldn't print).
// Specks right on sharp letter corners are expected (a round nozzle can't fill a sharp corner) and harmless.
check_w = 0.4;
module label_check() {
    k = check_w / 2;
    color("#bbbbbb") linear_extrude(0.1) wirehound_logo();
    color("red") linear_extrude(0.3) difference() { wirehound_logo(); offset(r = k) offset(r = -k) wirehound_logo(); }
    color("blue") linear_extrude(0.3) difference() { offset(r = -k) offset(r = k) wirehound_logo(); wirehound_logo(); }
}
module label_inlay() translate([0, 0, D - label_depth]) linear_extrude(label_depth) label_2d();

// ------------------------- back plate -------------------------
module fan_grill() {
    difference() {
        union() for (r = [[2, 4.5], [6, 8.5], [10, 12.5]]) difference() { circle(r = r[1]); circle(r = r[0]); }
        for (a = [0, 60, 120]) rotate(a) square([30, 1.8], center = true);
    }
}
module back_plate() {
    s = pi2case([soc_px, soc_py]);
    difference() {
        union() {
            translate([wall + 0.2, wall + 0.2, 0]) linear_extrude(back_t) rrect(W_in - 0.4, H - 2*wall - 0.4, rev >= 5 ? back_corner_r - 0.2 : 0.5);
            if (rb_h > 0) for (p = pi_holes) let(q = pi2case(p)) translate([q[0], q[1], back_t - 0.01]) cylinder(d = 6.2, h = rb_h + 0.01);
            for (h = wm_holes) translate([wm_x0 + h[0], wm_y0 + h[1], back_t - 0.01]) cylinder(d = 5.5, h = wm_post + 0.01);
        }
        for (p = pi_holes) let(q = pi2case(p)) {
            translate([q[0], q[1], -1]) cylinder(d = m25_clear, h = back_t + rb_h + 2);
            translate([q[0], q[1], -0.01]) cylinder(d1 = m25_head, d2 = m25_clear, h = (m25_head - m25_clear)/2);
        }
        for (h = wm_holes) translate([wm_x0 + h[0], wm_y0 + h[1], back_t + 0.6]) cylinder(d = m25_pilot, h = wm_post + 1);
        for (i = [0 : 1], x = [bx, W - bx]) {
            translate([x, boss_y[i], -1]) cylinder(d = m25_clear, h = back_t + 2);
            translate([x, boss_y[i], -0.01]) cylinder(d1 = m25_head, d2 = m25_clear, h = (m25_head - m25_clear)/2);
        }
        if (fan_30mm) {
            translate([s[0], s[1], -1]) linear_extrude(back_t + 2) fan_grill();
            for (dx = [-12, 12], dy = [-12, 12]) translate([s[0] + dx, s[1] + dy, -1]) cylinder(d = 3.2, h = back_t + 2);
        }
        for (i = [-3 : 3]) translate([W/2 + i*5.5 - 1, pi_y0 + 63, -1]) cube([2, 18, back_t + 2]);
    }
}

// ------------------------- ghosts -------------------------
module pi_part(py_c, w, h, px0, len) { translate([pi_x0 + py_c - w/2, pi_y0 + px0, z_pc - h]) cube([w, len, h]); }
module ghosts() {
    s = pi2case([soc_px, soc_py]);
    if (!front_off) color("#202020") translate([disp_x0, disp_y0, z_disp_back]) cube([disp_w, disp_h, disp_t]);
    if (!front_off) color("#2a5caa") translate([disp_x0 + disp_w/2 - aa_w/2 + win_off_x, disp_y0 + disp_h/2 - aa_h/2 + win_off_y, D - bezel_t]) cube([aa_w, aa_h, 0.2]);
    color("#2e8b3e") translate([pi_x0, pi_y0, z_pc]) cube([56, 85, pcb_t]);
    color("silver") {
        pi_part(45.75, 16, 13.5, 85 + port_proud - 21,   21);
        pi_part( 9.0,  usb_w, 16,   85 + port_proud - 17.5, 17.5);
        pi_part(27.0,  usb_w, 16,   85 + port_proud - 17.5, 17.5);
    }
    color("#111") pi_part(52.5, 5.1, 8.5, 7, 51);
    color("gold") for (p = pi_holes) let(q = pi2case(p)) translate([q[0], q[1], z_pc - rear_standoff]) cylinder(d = 5, h = rear_standoff, $fn = 6);
    if (fan_30mm) color("#444") translate([s[0] - 15, s[1] - 15, back_t]) cube([30, 30, 7]);
    // wiremap board on 4 posts, components facing the front, RJ45 mouth at the bottom wall
    translate([wm_x0, wm_y0, wm_z]) pcb_wiremap();
    gpio_leads();
}
// Pi GPIO pin n (1..40) in case coordinates: odd pins on the inner row, pin 1 at the end away from the USB ports
function gpio_xy(n) = [pi_x0 + 52.5 + (n % 2 == 1 ? -1.27 : 1.27), pi_y0 + 8.3 + floor((n - 1) / 2) * 2.54];
gpio_used = [1, 3, 5, 9, 11, 13, 15, 16, 18, 22, 35, 36, 4, 14];   // wiremap board + fan
// Dupont plugs pushed onto the GPIO header (housing 14 mm on the 2.5 mm header base)
module gpio_plugs() color("#151515") for (n = gpio_used) let(p = gpio_xy(n))
    translate([p[0] - 1.25, p[1] - 1.25, z_pc - 16.5]) cube([2.5, 2.5, 14]);
// jumper leads from the wiremap header to the Pi GPIO plugs (6 drawn)
module gpio_leads() {
    gpio_plugs();
    for (k = [0 : 5]) color(["#d42a2a", "#111", "#2f62c9", "#f3d23a", "#2e9e44", "#f08a24"][k])
        let(p = gpio_xy(gpio_used[k])) hull_wire([wm_x0 + wm_w/2 - 6.35 + k * 2.54, wm_y0 + wm_h - 4.3, wm_z + PCB + 15.6],
                  [p[0], p[1], z_pc - 16.5]);
}
module hull_wire(a, b) {
    m = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2, min(max(a[2], b[2]) + 4, z_pc - 1)];
    hull() { translate(a) sphere(d = 1.4, $fn = 8); translate(m) sphere(d = 1.4, $fn = 8); }
    hull() { translate(m) sphere(d = 1.4, $fn = 8); translate(b) sphere(d = 1.4, $fn = 8); }
}

// ------------------------- output -------------------------
module cut() {
    if (cutaway) intersection() { children(); translate([-1, -1, -1]) cube([W/2 + 1, H + 2, D + 2]); }
    else children();
}
module print_front() translate([0, H, D]) rotate([180, 0, 0]) front_shell();
module print_text()  translate([0, H, D]) rotate([180, 0, 0]) label_inlay();   // same placement as print_front

if (part == "assembly") {
    if (ghosts) ghosts();
    if (!front_off) cut() color(ghosts ? [0.25, 0.25, 0.28, 0.35] : "#3a3a40") front_shell();
    if (!front_off && rev >= 6) cut() color(label_col) label_inlay();
    if (!back_off) cut() color("#e07a2a") back_plate();
}
else if (part == "front")       front_shell();
else if (part == "back")        back_plate();
else if (part == "print_front") print_front();
else if (part == "print_text")  print_text();
else if (part == "label_svg")   translate(-label_c) label_2d();                     // 2D: reads normally (place on the outside face)
else if (part == "label_svg_bed") mirror([1, 0]) translate(-label_c) label_2d();    // 2D: mirrored, for drawing straight onto the bed
else if (part == "print_back")  back_plate();
else if (part == "print_all") { print_front(); translate([W + 10, 0, 0]) back_plate(); }
else if (part == "wiremap_board") wiremap_board();
else if (part == "label_check") label_check();
