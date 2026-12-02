// Exploded step scenes for the v4 assembly guide (case/v4_integrated/ASSEMBLY.md).
// Render one step:  openscad -o step3.png -D step=3 --viewall --autocenter assembly_steps.scad
include <pi_tester_integrated.scad>
part = "none";        // keep the main file's own output off
step = 1;

$fn = 36;
RED   = "#e3262f";
BRASS = "#c9a227";
STEEL = "#a3a9b0";
SHELL = "#45464d";
PLATE = "#e07a2a";

// ---------------------------------------------------------------- helpers
module arrow(a, b, d = 1.4, col = RED) {
    v = b - a; L = norm(v);
    color(col) translate(a) rotate([0, acos(v[2] / L), atan2(v[1], v[0])]) {
        cylinder(d = d, h = L - 4.5, $fn = 16);
        translate([0, 0, L - 4.5]) cylinder(d1 = d * 3, d2 = 0, h = 4.5, $fn = 20);
    }
}
module insert_part() color(BRASS) difference() {
    cylinder(d = 3.6, h = 5, $fn = 24);
    translate([0, 0, -1]) cylinder(d = 2.2, h = 7, $fn = 16);
}
// screws point along +Z from the head (head at z = 0)
module screw_cs(len)  color(STEEL) { cylinder(d1 = 5.2, d2 = 2.5, h = 1.4); cylinder(d = 2.5, h = len); }
module screw_pan(len) color(STEEL) { translate([0, 0, -1.8]) cylinder(d = 4.6, h = 1.8); cylinder(d = 2.5, h = len); }
module screw_m3(len)  color(STEEL) { translate([0, 0, -2.2]) cylinder(d = 5.5, h = 2.2); cylinder(d = 3, h = len); }
module nut_m3() color(STEEL) difference() { cylinder(d = 6.2, h = 2.4, $fn = 6); translate([0, 0, -1]) cylinder(d = 3, h = 5); }
// male-female standoff (rear_standoff long): threaded hole (female) at z = 0, body up to rear_standoff, male stud above
module standoff12() color(BRASS) {
    difference() { cylinder(d = 5, h = rear_standoff, $fn = 6); translate([0, 0, -1]) cylinder(d = 2.2, h = 6, $fn = 16); }
    translate([0, 0, rear_standoff]) cylinder(d = 2.4, h = 5);
}

module fan30() {
    color("#2b2b2e") difference() {
        translate([-15, -15, 0]) cube([30, 30, 7]);
        translate([0, 0, -1]) cylinder(d = 28.5, h = 9);
        for (dx = [-12, 12], dy = [-12, 12]) translate([dx, dy, -1]) cylinder(d = 3.2, h = 9);
    }
    color("#3a3a3e") { cylinder(d = 12, h = 7); for (a = [0 : 51.4 : 359]) rotate(a) rotate([25, 0, 0]) translate([5, -1.2, 2]) cube([8.5, 2.4, 0.8]); }
    color("#e8e8e8") translate([0, 0, 7]) cylinder(d = 9, h = 0.1);     // label side (shown up only when flipped)
    color("#d42a2a") translate([14.5, 10, 3]) rotate([0, 90, 0]) cylinder(d = 1.2, h = 8);
    color("#111")    translate([14.5, 8, 3]) rotate([0, 90, 0]) cylinder(d = 1.2, h = 8);
}

// Pi parts in case coordinates (from the main file's ghosts, without the front)
SOC = pi2case([soc_px, soc_py]);
module pi_stack(standoffs = true, display = true) {
    if (display) {
        color("#1c1c1f") translate([disp_x0, disp_y0, z_disp_back]) cube([disp_w, disp_h, disp_t]);
        color("#2a5caa") translate([disp_x0 + disp_w/2 - aa_w/2 + win_off_x, disp_y0 + disp_h/2 - aa_h/2 + win_off_y, D - bezel_t - 0.01]) cube([aa_w, aa_h, 0.2]);
        // Waveshare's own short standoffs between the display and the Pi
        color("#8a7a3a") for (p = pi_holes) let(q = pi2case(p)) translate([q[0], q[1], z_pi_bot]) cylinder(d = 4.5, h = pi_gap, $fn = 6);
        // DSI ribbon
        color("#e9e2c8") translate([pi_x0 + 2, pi_y0 + 2, z_pi_bot - 0.2]) cube([17, 4, 0.3]);
    }
    color("#2e8b3e") translate([pi_x0, pi_y0, z_pc]) cube([56, 85, pcb_t]);
    color("silver") {
        pi_part(45.75, 16, 13.5, 85 + port_proud - 21,   21);
        pi_part( 9.0,  usb_w, 16,   85 + port_proud - 17.5, 17.5);
        pi_part(27.0,  usb_w, 16,   85 + port_proud - 17.5, 17.5);
    }
    color("#111") pi_part(52.5, 5.1, 8.5, 7, 51);                 // GPIO header
    color("#b9bec4") translate([SOC[0] - 7, SOC[1] - 7, z_pc - 6]) {   // SoC heatsink
        cube([14, 14, 2]);
        for (i = [0 : 4]) translate([0.5 + i * 3.1, 0, 0]) cube([1.2, 14, 6]);
    }
    // male stud up through the Pi into Waveshare's standoff; the female end faces the back plate for its screw
    if (standoffs) for (p = pi_holes) let(q = pi2case(p)) translate([q[0], q[1], z_pc - rear_standoff]) standoff12();
}

// front shell turned screen-down (print / assembly orientation): (x, y, z) -> (x, H - y, D - z)
module face_down() translate([0, H, D]) rotate([180, 0, 0]) children();

module board_with_leads(lead_len = 18) {
    pcb_wiremap();
    hp = kc(30, 4.3);
    cols = ["#d42a2a", "#111", "#2f62c9", "#f3d23a", "#2e9e44", "#f08a24",
            "#8e44ad", "#e8e8e8", "#7f8c8d", "#c0392b", "#16a085", "#d35400"];
    for (i = [0 : 5], j = [0 : 1]) let(k = i * 2 + j,
        a = [hp[0] - 6.35 + i * P, hp[1] + (j == 0 ? -1 : 1) * 1.27, PCB + 15.6])
        color(cols[k]) hull() { translate(a) sphere(d = 1.3, $fn = 8); translate(a + [0, 6 + j * 2, lead_len]) sphere(d = 1.3, $fn = 8); }
}

// ---------------------------------------------------------------- steps
if (step == 1) {                        // printed parts
    color(SHELL) print_front();
    if (rev >= 6) color("#f2f2f2") print_text();
    translate([W + 14, 0, 0]) color(PLATE) back_plate();
}
else if (step == 2) {                   // heat-set inserts into the 4 posts
    face_down() {
        color(SHELL) front_shell();
        for (i = [0 : 1], x = [bx, W - bx]) {
            translate([x, boss_y[i], back_t - 16]) insert_part();
            arrow([x, boss_y[i], back_t - 9.5], [x, boss_y[i], back_t + 0.5]);
        }
    }
}
else if (step == 3) {                   // Pi onto the display, 12 mm standoffs on the Pi side
    rotate([0, 180, 0]) {
        pi_stack(standoffs = false);
        for (p = pi_holes) let(q = pi2case(p)) {
            translate([q[0], q[1], z_pc - rear_standoff - 22]) standoff12();  // stud points at the Pi hole
            arrow([q[0] + 5, q[1], z_pc - rear_standoff - 14], [q[0] + 5, q[1], z_pc - 2]);
        }
    }
}
else if (step == 4) {                   // fan onto the back plate
    color(PLATE) back_plate();
    translate([SOC[0], SOC[1], back_t + 16]) fan30();
    arrow([SOC[0], SOC[1] + 22, back_t + 26], [SOC[0], SOC[1] + 22, back_t + 4]);
    for (dx = [-12, 12], dy = [-12, 12]) {
        translate([SOC[0] + dx, SOC[1] + dy, -16]) screw_m3(14);
        translate([SOC[0] + dx, SOC[1] + dy, back_t + 34]) nut_m3();
    }
}
else if (step == 5) {                   // leads onto the wiremap header
    board_with_leads(16);
}
else if (step == 6) {                   // wiremap board onto its 4 posts
    color(PLATE) back_plate();
    translate([SOC[0], SOC[1], back_t]) fan30();
    translate([wm_x0, wm_y0, wm_z + 18]) board_with_leads(10);
    for (h = wm_holes) {
        translate([wm_x0 + h[0], wm_y0 + h[1], wm_z + 18 + PCB + 14]) mirror([0, 0, 1]) screw_pan(6);
        arrow([wm_x0 + h[0] + 4.5, wm_y0 + h[1], wm_z + 16], [wm_x0 + h[0] + 4.5, wm_y0 + h[1], wm_z + 2]);
    }
}
else if (step == 7) {                   // display + Pi into the front shell, screen first
    face_down() {
        color(SHELL) front_shell();
        translate([0, 0, -45]) pi_stack();
        arrow([W / 2, disp_y0 + disp_h / 2, -10], [W / 2, disp_y0 + disp_h / 2, z_pc - 2]);
    }
}
else if (step == 8) {                   // leads to the Pi GPIO header
    color(PLATE) back_plate();
    pi_stack(standoffs = true, display = false);
    translate([SOC[0], SOC[1], back_t]) fan30();
    translate([wm_x0, wm_y0, wm_z]) pcb_wiremap();
    gpio_leads();                       // Dupont plugs on the header + leads (from the main file)
}
else if (step == 9) {                   // close: back plate on, 8 countersunk screws
    E = 40;
    face_down() {
        color(SHELL) front_shell();
        pi_stack();
        translate([0, 0, -E]) {
            color(PLATE) back_plate();
            translate([SOC[0], SOC[1], back_t]) fan30();
            translate([wm_x0, wm_y0, wm_z]) pcb_wiremap();
        }
        for (p = pi_holes) let(q = pi2case(p)) translate([q[0], q[1], -E - 14]) screw_cs(6);
        for (i = [0 : 1], x = [bx, W - bx]) translate([x, boss_y[i], -E - 14]) screw_cs(6);
        arrow([-8, H / 2, -E - 2], [-8, H / 2, -8]);
        arrow([W + 8, H / 2, -E - 2], [W + 8, H / 2, -8]);
    }
}
else if (step == 10) {                  // finished, front
    color(SHELL) front_shell();
    if (rev >= 6) color("#f2f2f2") label_inlay();
    color("#2a5caa") translate([disp_x0 + disp_w/2 - aa_w/2 + win_off_x, disp_y0 + disp_h/2 - aa_h/2 + win_off_y, D - bezel_t]) cube([aa_w, aa_h, 0.3]);
    color("#1c1c1f") translate([disp_x0, disp_y0, z_disp_back]) cube([disp_w, disp_h, disp_t - 0.01]);
    translate([wm_x0, wm_y0, wm_z]) pcb_wiremap();
    color("silver") pi_part(45.75, 16, 13.5, 85 + port_proud - 21, 21);
    color("silver") { pi_part(9.0, usb_w, 16, 85 + port_proud - 17.5, 17.5); pi_part(27.0, usb_w, 16, 85 + port_proud - 17.5, 17.5); }
}
else if (step == 11) {                  // finished, back
    rotate([0, 180, 0]) { color(SHELL) front_shell(); color(PLATE) back_plate(); }
}
else if (step == 12) {                  // wiremap remote
    remote_box();
    translate([0, 0, 16]) in_box() pcb_remote();
    // (R_HOLES and the box wall/clearance live in wiremap_hw.scad, which is only `use`d: values copied here)
    for (h = [[8, 3], [8, 27]]) translate([2.8 + h[0], 2.8 + h[1], 52]) mirror([0, 0, 1]) screw_pan(6);
    translate([0, 0, 70]) remote_lid();
    arrow([-8, 18, 64], [-8, 18, 26]);
}
