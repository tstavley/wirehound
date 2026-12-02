// =====================================================================
//  NetProbe wiremap hardware: assembled model + printable enclosures
//
//  Adapter: 70 x 90 mm perfboard (standard 7x9 cm) with
//    - RJ45 PCB jack ("wiremap port")
//    - 8x Rs 4.7k, 16x BAT85, 8x Rd 2.2k (1 % metal film, real colour bands)
//    - 2x ADS1115 modules on male headers
//    - 2x20 shrouded IDC header -> 40-way ribbon to the Pi GPIO header
//    in a box with the RJ45 on one side and the ribbon out of the far end.
//  Remote: 32 x 36 mm perfboard, RJ45 jack, 8 standing resistors joined
//    by a bare bus wire (the star point), in a small puck with a lanyard tab.
//
//  Units mm. Component wiring is on the solder side (not modelled).
// =====================================================================

/* [Render] */
part = "system"; // [system, adapter_board, adapter_open, adapter_closed, remote_board, remote_open, remote_closed, adapter_box_stl, adapter_lid_stl, remote_box_stl, remote_lid_stl]

/* [Enclosure] */
wall = 2.0;
floor_t = 2.0;
clr = 0.8;
standoff = 5;
lid_t = 2.0;

$fn = 24;
P = 2.54;
PCB = 1.6;

// ---------------------------------------------------------------- colours
CC = ["#111111", "#7a4a1f", "#d42a2a", "#f08a24", "#f3d23a", "#2e9e44", "#2f62c9", "#7d3fb8", "#8a8a8a", "#f4f4f4"];
// 5-band 1 %: digit, digit, digit, multiplier (tolerance band = brown)
B_1k0 = [1, 0, 0, 1];  B_1k5 = [1, 5, 0, 1];  B_2k2 = [2, 2, 0, 1];  B_3k3 = [3, 3, 0, 1];
B_4k7 = [4, 7, 0, 1];  B_6k8 = [6, 8, 0, 1];  B_10k = [1, 0, 0, 2];  B_15k = [1, 5, 0, 2];
REMOTE_B = [B_1k0, B_1k5, B_2k2, B_3k3, B_4k7, B_6k8, B_10k, B_15k];

ADAPTER_COL = "#34363d";
REMOTE_COL  = "#1d9e75";
FONT = "Liberation Sans:style=Bold";

// ---------------------------------------------------------------- helpers
module rbox(w, l, h, r) {
    linear_extrude(h) translate([r, r]) offset(r = r) square([w - 2*r, l - 2*r]);
}
module rod(a, b, d) { hull() { translate(a) sphere(d = d, $fn = 12); translate(b) sphere(d = d, $fn = 12); } }

// ---------------------------------------------------------------- parts
module perfboard(w, h) {
    color("#c4955a") difference() {
        cube([w, h, PCB]);
        for (x = [P : P : w - 1.5], y = [P : P : h - 1.5]) translate([x, y, -1]) cylinder(d = 1.0, h = 4, $fn = 8);
        for (c = [[3, 3], [w - 3, 3], [3, h - 3], [w - 3, h - 3]]) translate([c[0], c[1], -1]) cylinder(d = 3.2, h = 4);
    }
}

module bands(b, len) {   // along local +z, body from 0..len
    for (k = [0 : 3]) color(CC[b[k]]) translate([0, 0, 1.0 + k * 0.95]) cylinder(d = 2.62, h = 0.5);
    color(CC[1]) translate([0, 0, len - 1.4]) cylinder(d = 2.62, h = 0.5);
}

module resistor(b, p = 10.16) {          // lying, leads at x=0 and x=p, z=0 = board top
    h = 1.5;
    color("#c8c8c8") {
        for (x = [0, p]) translate([x, 0, -PCB - 0.8]) cylinder(d = 0.6, h = PCB + 0.8 + h);
        translate([0, 0, h]) rotate([0, 90, 0]) cylinder(d = 0.6, h = p);
    }
    translate([p/2 - 3.2, 0, h]) rotate([0, 90, 0]) {
        color("#6d9be0") hull() { translate([0, 0, 0.5]) cylinder(d = 2.5, h = 5.4); cylinder(d = 2.1, h = 6.4); }
        bands(b, 6.4);
    }
}

module resistor_standing(b) {             // body at (0,0), hairpin lead to (0,P)
    color("#c8c8c8") {
        translate([0, 0, -PCB - 0.8]) cylinder(d = 0.6, h = PCB + 0.8 + 1);
        translate([0, P, -PCB - 0.8]) cylinder(d = 0.6, h = PCB + 0.8 + 10);
        translate([0, 0, 7.4]) cylinder(d = 0.6, h = 2.6);
        translate([0, 0, 10]) rotate([-90, 0, 0]) cylinder(d = 0.6, h = P);
    }
    translate([0, 0, 1]) {
        color("#6d9be0") hull() { translate([0, 0, 0.5]) cylinder(d = 2.5, h = 5.4); cylinder(d = 2.1, h = 6.4); }
        bands(b, 6.4);
    }
}

module diode(p = 7.62) {                  // DO-35 glass, cathode band at x=0 end
    h = 1.2;
    color("#c8c8c8") {
        for (x = [0, p]) translate([x, 0, -PCB - 0.8]) cylinder(d = 0.5, h = PCB + 0.8 + h);
        translate([0, 0, h]) rotate([0, 90, 0]) cylinder(d = 0.5, h = p);
    }
    translate([p/2 - 1.9, 0, h]) rotate([0, 90, 0]) {
        color("#e8752a", 0.92) cylinder(d = 1.85, h = 3.8);
        color("#151515") translate([0, 0, 0.3]) cylinder(d = 1.95, h = 0.7);
    }
}

module rj45_jack() {                      // front face at x=0, centred on y=0, sits on z=0
    W = 16; D = 21.3; H = 13.6;
    difference() {
        color("#c9cdd2") translate([0, -W/2, 0]) cube([D, W, H]);
        translate([-1, -5.9, 1.8]) cube([15.5, 11.8, 8.6]);
        translate([-1, -2.0, 0.6]) cube([4, 4, 1.4]);              // latch slot
    }
    color("#202020") translate([14.0, -5.9, 1.8]) cube([0.8, 11.8, 8.6]);
    color("#202020") translate([0.5, -5.9, 1.8]) cube([13.6, 11.8, 0.8]);
    color("#e2b44a") for (i = [0 : 7]) translate([2.5, -4.45 + i * 1.27 - 0.2, 9.7]) cube([9, 0.4, 0.4]);
    color("#38d36b") translate([-0.15, -7.6, 11.2]) cube([0.3, 2.4, 1.6]);
    color("#f2b134") translate([-0.15, 5.2, 11.2]) cube([0.3, 2.4, 1.6]);
}

module rj45_plug(cable_col = "#f07a2a") { // plug nose at x=0 pointing -x, cable leaves +x
    color("#e6eef2", 0.55) translate([0, -5.8, 1.9]) cube([21, 11.6, 8.4]);
    color("#e6eef2", 0.7) translate([3, -1.8, 10.3]) rotate([0, -8, 0]) cube([12, 3.6, 0.8]);   // latch
    color("#d9b04a") for (i = [0 : 7]) translate([0.3, -4.45 + i * 1.27 - 0.25, 2.0]) cube([3, 0.5, 1.2]);
    color(cable_col) hull() {
        translate([20, -6.5, 1.2]) cube([1, 13, 9.8]);
        translate([34, 0, 6.1]) rotate([0, 90, 0]) cylinder(d = 7, h = 1);
    }
}

module ads1115() {                        // origin: module corner; header row on y=1.27
    color("#151515") translate([0, 0, 0]) cube([25.4, 2.54, 2.5]);
    color("#e2b44a") for (i = [0 : 9]) translate([1.27 + i * P - 0.32, 1.27 - 0.32, -PCB - 1]) cube([0.64, 0.64, PCB + 1 + 2.5 + PCB + 2.2]);
    translate([-1.3, -1.5, 2.5]) {
        color("#2056b8") difference() {
            cube([28, 17.5, 1.6]);
            for (x = [2.6, 25.4]) translate([x, 14.6, -1]) cylinder(d = 2.6, h = 4);
        }
        color("#111") translate([11.5, 7.0, 1.6]) cube([5, 3, 1]);
        color("#d8c49a") for (x = [6, 20]) translate([x, 8.4, 1.6]) cube([1.6, 0.8, 0.8]);
        color("#f4f4f4") translate([7.2, 12.2, 1.6]) linear_extrude(0.05) text("ADS1115", size = 2.2, font = FONT);
    }
}

module idc40() {                          // shrouded 2x20 header, origin corner
    L = 55.9; Wd = 8.9; H = 9;
    color("#1c1c1c") difference() {
        cube([L, Wd, H]);
        translate([2, 1.2, 1.5]) cube([L - 4, Wd - 2.4, H]);
        translate([L/2 - 2.25, -1, 4]) cube([4.5, 3, 6]);
    }
    color("#e2b44a") for (i = [0 : 19], j = [0 : 1])
        translate([L/2 - 24.13 + i * P - 0.32, Wd/2 - 1.27 + j * P - 0.32, -PCB - 1]) cube([0.64, 0.64, PCB + 1 + 7.5]);
}

module idc_plug() {                       // ribbon socket pressed onto idc40 (same origin)
    color("#2b2b2b") translate([2.2, 1.4, 3.0]) cube([51.5, 6.1, 11]);
    color("#2b2b2b") translate([1.0, 0.4, 14]) cube([53.9, 8.1, 2.2]);
}

// ---------------------------------------------------------------- adapter board
ABW = 70; ABH = 90;
ROW = [for (i = [0 : 7]) (3 + 2*i) * P];      // line i at y
RJ_Y = 10 * P;

module adapter_board() {
    perfboard(ABW, ABH);
    translate([0, 0, PCB]) {
        translate([-0.6, RJ_Y, 0]) rj45_jack();
        for (i = [0 : 7]) {
            translate([10 * P, ROW[i], 0]) resistor(B_4k7);       // Rs
            translate([15 * P, ROW[i], 0]) diode();               // clamp to GND
            translate([19 * P, ROW[i], 0]) diode();               // clamp to 3.3V
            translate([23 * P, ROW[i], 0]) resistor(B_2k2);       // Rd
        }
        translate([2 * P - 1.27, 22 * P - 1.27, 0]) ads1115();    // lines 1-4  (0x48)
        translate([15 * P - 1.27, 22 * P - 1.27, 0]) ads1115();   // lines 5-8  (0x49)
        translate([6.34, 31 * P - 3.18, 0]) idc40();
        // a few top-side links: bus wires for 3.3 V (red) and GND (black) clamp rails
        color("#d42a2a") rod([18 * P + 0.5, ROW[0] - 1.6, 0.6], [18 * P + 0.5, ROW[7] + 1.6, 0.6], 0.7);
        color("#202020") rod([15 * P + 0.5, ROW[0] - 1.6, 0.6], [15 * P + 0.5, ROW[7] + 1.6, 0.6], 0.7);
    }
}

// ---------------------------------------------------------------- remote board
RBW = 32; RBH = 36;
module remote_board() {
    perfboard(RBW, RBH);
    translate([0, 0, PCB]) {
        translate([-0.6, 7 * P, 0]) rj45_jack();
        cols = [10 * P, 12 * P];
        rows = [1 * P + 0.6, 4 * P + 0.6, 7 * P + 0.6, 10 * P + 0.6];
        for (c = [0 : 1], r = [0 : 3]) translate([cols[c], rows[r], 0]) resistor_standing(REMOTE_B[c * 4 + r]);
        // star point: bare bus wire over all 8 hairpins
        color("#d0d0d0") {
            for (c = cols) rod([c, rows[0] + 1.27, 10.4], [c, rows[3] + 1.27, 10.4], 0.7);
            rod([cols[0], rows[3] + 1.27, 10.4], [cols[1], rows[3] + 1.27, 10.4], 0.7);
        }
    }
}

// ---------------------------------------------------------------- enclosures
module box(bw, bh, inH, col, rj_y, notch = undef, r = 4, label = "", tab = false, holes = undef) {
    hl = holes == undef ? [[3, 3], [bw - 3, 3], [3, bh - 3], [bw - 3, bh - 3]] : holes;
    inW = bw + 2*clr; inL = bh + 2*clr;
    W = inW + 2*wall; L = inL + 2*wall; Hh = floor_t + inH;
    bz = floor_t + standoff;                         // board underside
    color(col) difference() {
        union() {
            rbox(W, L, Hh, r);
            if (tab) translate([W/2, L - 2, 0]) difference() {
                hull() { translate([-7, 0, 0]) cube([14, 1, 4]); translate([0, 8, 0]) cylinder(d = 12, h = 4); }
                translate([0, 8, -1]) cylinder(d = 5, h = 6);
            }
        }
        translate([wall, wall, floor_t]) rbox(inW, inL, inH + 1, 1);
        translate([-1, wall + clr + rj_y - 8.6, bz + PCB - 0.4]) cube([wall + 2, 17.2, 14.6]);   // RJ45
        if (notch != undef) translate([wall + clr + notch[0], L - wall - 1, Hh - notch[2]]) cube([notch[1], wall + 2, notch[2] + 1]);
    }
    color(col) for (c = hl)
        translate([wall + clr + c[0], wall + clr + c[1], floor_t]) difference() {
            cylinder(d = 6, h = standoff);
            translate([0, 0, 1]) cylinder(d = 2.3, h = standoff);
        }
}

module lid(bw, bh, col, lines, notch = undef, r = 4) {
    inW = bw + 2*clr; inL = bh + 2*clr;
    W = inW + 2*wall; L = inL + 2*wall;
    color(col) difference() {
        union() {
            rbox(W, L, lid_t, r);
            translate([wall + 0.25, wall + 0.25, -2]) difference() {       // locating lip
                rbox(inW - 0.5, inL - 0.5, 2, 1);
                translate([1.6, 1.6, -1]) rbox(inW - 3.7, inL - 3.7, 4, 0.5);
            }
        }
        if (notch != undef) translate([wall + clr + notch[0], L - wall - 2.5, -3]) cube([notch[1], 4, 3]);
    }
    color("#f2f2f2") for (ln = lines)                       // [text, size, y offset from centre]
        translate([W/2, L/2 + ln[2], lid_t])
            linear_extrude(0.4) text(ln[0], size = ln[1], font = FONT, halign = "center", valign = "center");
}

A_INH = 25;  A_NOTCH = [5, 58, 9];          // ribbon exit: x offset, width, depth from top
R_INH = 21;                                  // jack top = 2 + 5 + 1.6 + 13.6 = 22.2 < 23

// Remote PCB (pcb/netprobe_remote.kicad_pcb, 30 x 28 mm) in box coordinates:
// jack mouth on the x = 0 side, KiCad (x, y) -> box (28 - y, x). Holes at KiCad (3,20), (27,20).
RPW = 28; RPL = 30;
R_HOLES = [[8, 3], [8, 27]];

module pcb_remote() {
    color("#1f6b3a") difference() {
        translate([0, 0, 0]) cube([RPW, RPL, PCB]);
        for (h = R_HOLES) translate([h[0], h[1], -1]) cylinder(d = 2.7, h = 4);
    }
    translate([0, 0, PCB]) {
        translate([-0.6, 15, 0]) rj45_jack();
        color("#1a1a1a") for (i = [0 : 7]) translate([28 - 4.2 - 0.8, 4.5 + i * 3 - 0.4, 0]) cube([1.6, 0.8, 0.45]);
        color("#c9c9c9") for (i = [0 : 7], e = [-0.8, 0.6]) translate([28 - 4.2 + e, 4.5 + i * 3 - 0.4, 0]) cube([0.2, 0.8, 0.46]);
        color("#f2f2f2") translate([20, 15, 0]) rotate([0, 0, 90]) linear_extrude(0.05) text("NETPROBE REMOTE", size = 1.1, font = FONT, halign = "center");
    }
}

module adapter_box()  box(ABW, ABH, A_INH, ADAPTER_COL, RJ_Y, A_NOTCH, 4);
module adapter_lid()  lid(ABW, ABH, ADAPTER_COL, [["NETPROBE", 6, 16], ["WIREMAP", 9, 2], ["< CABLE PORT", 3.6, -16]], A_NOTCH, 4);
module remote_box()   box(RPW, RPL, R_INH, REMOTE_COL, 15, undef, 5, tab = true, holes = R_HOLES);
module remote_lid()   lid(RPW, RPL, REMOTE_COL, [["REMOTE", 5, 3], ["NetProbe", 3.2, -5]], undef, 5);

// placement of board inside its box
module in_box(h) translate([wall + clr, wall + clr, floor_t + standoff]) children();

module adapter_assembled(open = false) {
    adapter_box();
    in_box() adapter_board();
    in_box() translate([0, 0, PCB]) translate([6.34, 31 * P - 3.18, 0]) idc_plug();
    if (!open) translate([0, 0, floor_t + A_INH]) adapter_lid();
    else translate([2 * ABW + 26, ABH + 2 * (wall + clr), lid_t]) rotate([0, 0, 180]) adapter_lid();
}

module remote_assembled(open = false) {
    remote_box();
    in_box() pcb_remote();
    if (!open) translate([0, 0, floor_t + R_INH]) remote_lid();
    else translate([2 * RPW + 24, RPL + 2 * (wall + clr), lid_t]) rotate([0, 0, 180]) remote_lid();
}

// ---------------------------------------------------------------- system scene
module ribbon(start) {                        // grey 40-way ribbon leaving the adapter and curling away
    color("#a7acb3") for (k = [0 : 11]) {
        a0 = k * 9; a1 = (k + 1) * 9; R = 28;
        p0 = [0, R * sin(a0), R * (1 - cos(a0))]; p1 = [0, R * sin(a1), R * (1 - cos(a1))];
        translate(start) hull() { translate(p0) cube([51, 0.2, 1.2]); translate(p1) cube([51, 0.2, 1.2]); }
    }
}

module patch_cable(a, b, col = "#f07a2a") {
    pts = [for (t = [0 : 0.05 : 1.0001]) let(
        m = (a + b) / 2 + [0, -45, -6],
        q = (1 - t) * (1 - t) * a + 2 * (1 - t) * t * m + t * t * b) q];
    color(col) for (i = [0 : len(pts) - 2]) hull() {
        translate(pts[i]) sphere(d = 6, $fn = 14);
        translate(pts[i + 1]) sphere(d = 6, $fn = 14);
    }
}

module system() {
    adapter_assembled(false);
    // adapter jack opens towards -x; plug goes in 14 mm with its cable trailing to -x
    A_jack = [wall + clr - 0.6, wall + clr + RJ_Y, floor_t + standoff + PCB];
    translate(A_jack + [14, 0, 0]) mirror([1, 0, 0]) rj45_plug();
    ribbon([wall + clr + A_NOTCH[0] + 3, wall * 2 + 2 * clr + ABH, floor_t + A_INH - 4]);

    // remote turned 180 deg so its jack opens towards +x, facing the adapter
    R_off = [-150, -10, 0];
    translate(R_off) translate([2 * (wall + clr) + RPW, 2 * (wall + clr) + RPL, 0]) rotate([0, 0, 180]) remote_assembled(false);
    R_jack = R_off + [2 * (wall + clr) + RPW - (wall + clr - 0.6), 2 * (wall + clr) + RPL - (wall + clr + 15), floor_t + standoff + PCB];
    translate(R_jack + [-14, 0, 0]) rj45_plug();
    patch_cable(A_jack + [-21, 0, 6.1], R_jack + [21, 0, 6.1]);
}

// ---------------------------------------------------------------- output
if (part == "system") system();
else if (part == "adapter_board") adapter_board();
else if (part == "adapter_open") adapter_assembled(true);
else if (part == "adapter_closed") adapter_assembled(false);
else if (part == "remote_board") pcb_remote();
else if (part == "remote_perfboard") remote_board();
else if (part == "remote_open") remote_assembled(true);
else if (part == "remote_closed") remote_assembled(false);
else if (part == "adapter_box_stl") adapter_box();
else if (part == "adapter_lid_stl") translate([0, 0, lid_t]) rotate([180, 0, 0]) adapter_lid();
else if (part == "remote_box_stl") remote_box();
else if (part == "remote_lid_stl") translate([0, 0, lid_t]) rotate([180, 0, 0]) remote_lid();
