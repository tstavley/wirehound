// Colour presentation renders of the current revision (orange body, white lettering, black back plate).
// openscad -o view.png -D view=1 --viewall --autocenter --imgsize 1400,1050 --colorscheme Tomorrow render_views.scad
include <pi_tester_integrated.scad>
part = "none";
view = 1;          // 1 front 3/4, 2 back 3/4, 3 lettering close-up, 4 print plate, 5 port end, 6 USB-C side
BODY = "#e8571c";
TEXT = "#f4f4f4";
PLATE = "#232326";

module screen() {
    color("#101012") translate([disp_x0, disp_y0, z_disp_back]) cube([disp_w, disp_h, disp_t - 0.02]);
    color("#2a5caa") translate([disp_x0 + disp_w/2 - aa_w/2 + win_off_x, disp_y0 + disp_h/2 - aa_h/2 + win_off_y, D - bezel_t - 0.02]) cube([aa_w, aa_h, 0.1]);
}
module pi_ports() color("silver") {
    pi_part(45.75, 16, 13.5, 85 + port_proud - 21, 21);
    pi_part(9.0, usb_w, 16, 85 + port_proud - 17.5, 17.5);
    pi_part(27.0, usb_w, 16, 85 + port_proud - 17.5, 17.5);
}
module closed_case() {
    color(BODY) front_shell();
    color(TEXT) label_inlay();
    color(PLATE) back_plate();
    screen(); pi_ports();
    translate([wm_x0, wm_y0, wm_z]) pcb_wiremap();
    color("#2e8b3e") translate([pi_x0, pi_y0, z_pc]) cube([56, 85, pcb_t]);
}

if (view == 1 || view == 3) closed_case();
else if (view == 2) rotate([0, 180, 0]) closed_case();
else if (view == 4) {
    color(BODY) print_front();
    color(TEXT) print_text();
    translate([W + 12, 0, 0]) color(PLATE) back_plate();
}
else if (view == 5) rotate([90, 0, 0]) closed_case();    // Pi port end (+y) toward the camera
else if (view == 6) rotate([0, 90, 0]) closed_case();    // USB-C side (-x) toward the camera
