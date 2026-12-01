// ornament_backplate.scad — Chapter 9 / cd-342.33, cd-bp3.6.2
// The gift ornament's backplate. Started as a copy of
// ../../Chapter_8/cad/deep_backplate_20mm.scad (left as-is there), and
// still reuses Chapter 8's caliper-verified outline, screw pattern, notch
// and BOOT/RESET positions by including custom_backplate.scad from there.
// Same 20 mm deep cavity, screw wells and poke-tubes, so Chapter 8's
// button_extender_20mm.stl still fits.
//
// WHAT THIS CHANGES (Chris, 2026-11-08, after test-fitting the 350 mAh
// battery in a printed deep_backplate_20mm: fits, ~33 mm deep overall)
//   1. HANGING HOLES: two Ø3 holes through the top wall (the notch side),
//      3 mm back from the notch's centre and 4 mm either side of it, for a
//      ribbon or string loop.
//   2. ROUNDED BACK: the side walls curve in toward the back face, like a
//      bauble. The back face is on the print bed, so the curve is an
//      overhang; it starts at `round_max_deg` from vertical at the bed and
//      eases to vertical, so it prints without supports.
//   3. OPEN SCREW WELLS: each 21 mm deep screw well is slotted open on its
//      outside edge, from the back face down to `well_keep` above the screw
//      head, to make the screws easier to get at. The bottom `well_keep` mm
//      stays a closed tube to guide the screw onto its standoff.
//   4. SCREW SEAT (2026-11-12): the countersink taper is 1 mm instead of
//      2 mm (the well runs 1 mm further down), so the screws reach the
//      board; the well is 1 mm wider (5.2) for Chris's screwdriver and the
//      taper 0.5 mm wider (4.5 -> 2.5).
//   5. CORNER BULGES (2026-11-15): each well sits so close to the edge that
//      even its "closed" tube above the screw head had a hairline gap on the
//      outside. Now the last `well_keep` mm before the screw end is a closed
//      sleeve round each well: a `bulge_wall` thick cylinder that bulges out
//      past the wall, from Z = -well_keep up to the seat plane (Z = 0). It
//      stops there: Z = 0 .. plate_th goes inside the board's screen case,
//      so a bulge there would foul it (tried and backed out, 2026-11-15) --
//      the well's hairline breakout in that band is hidden in the case.
//      Below the sleeve a cone eases back to the wall (~63 deg from flat,
//      `bulge_taper_k`), and the slot (3.) ends in a round arch at the sleeve
//      instead of a flat 5 mm bridge, so it all prints smoothly.
//
// COORDINATE FRAME  (as Chapter 8's stock/deep backplates)
//   Origin at the plate centre. +Y = top (the notch, hanging-on-the-tree
//   up). +Z points INTO the device: Z = 0 .. plate_th is the seat plane
//   region that indexes into the housing, the screw heads sit flush at
//   Z = 0, and the back face is at Z = outer_face (negative).
//   PRINT BACK FACE DOWN (cavity opens upward), no supports.

as_include_custom = true;   // suppress custom_backplate's own render
include <../../Chapter_8/cad/custom_backplate.scad>

/* ============================ PARAMETERS ================================= */

// ---- carried over from deep_backplate_20mm.scad, unchanged ----
extra_depth = 20.0;  // extra interior depth vs. the flat stock plate
shell       = 3.0;   // wall + floor thickness
well_d      = 4.2 + 1.0; // screw-well dia (4.2 in Ch8; +1 so Chris's driver fits, 2026-11-12)
well_boss_d = 8.0;   // solid boss dia around each screw well
btn_wall    = 1.5;
btn_tube_up = 2.0;
btn_bore_lip    = 1.0;
btn_bore_wide_d = 4.5;
btn_bore_flat   = 1.0;
btn_boss_d  = btn_bore_wide_d + 2 * btn_wall;

// ---- 4. screw seat (2026-11-12) ----
// Ch8 tapers the screw path over the whole plate_th (2 mm) from hole_d_out to
// hole_d_in, which left the screws too short to reach the board. Here the
// well runs down to Z = plate_th - taper_h and the taper is only the last
// taper_h, widened by taper_widen at both ends.
taper_h     = 1.0;   // was plate_th (2.0)
taper_widen = 0.5;   // cone dia hole_d_out/hole_d_in (4.0/2.0) -> 4.5/2.5

// ---- 1. hanging holes ----
hang_on     = true;
hang_d      = 3.0;   // hole dia (was 2)
hang_back   = 3.0;   // from the notch's centre toward the back face (8 -> 5 -> 3 -> 4, Chris 2026-11-08; back to 3, 2026-11-12)
hang_across = 4.0;   // each side of the centre line (8 -> 5 -> 3 -> 4; kept at 4)

// ---- 2. rounded back ----
round_on      = true;
round_r       = 12.0; // radius of the curve. Bigger = taller, gentler curve
round_max_deg = 45;   // overhang at the bed, degrees from vertical (<= ~50)
round_steps   = 12;   // slices the curve is built from

// ---- 3. open screw wells ----
well_slot_on = true;
well_keep    = 10.0;  // closed tube left above the screw head (Z = 0), the bulge's sleeve; 8 -> 10, 2026-11-15
well_slot_w  = well_d; // slot width; = well_d opens the well's outer half

// ---- 5. corner bulges ----
bulge_on    = true;  // the sleeve covers the closed tube: Z = -well_keep .. 0, not the seat plane
bulge_wall  = 1.2;   // sleeve wall round the well: three 0.4 mm lines
bulge_taper_k = 2.0; // cone height / its step out: 1 = 45 deg, 2 = ~63 deg from flat
slot_arch   = true;  // round-arched top to each slot, not a flat bridge

/* ============================== derived ================================= */

floor_top  = plate_th - extra_depth;        // cavity floor top surface
outer_face = floor_top - shell;             // back face (on the print bed)
box_h      = plate_th - outer_face;
btn_bore_flat_at = btn_bore_wide_d / 2 - btn_bore_flat;
hang_z     = plate_th / 2 - hang_back;      // the notch spans Z 0..plate_th

hole_from_centre = sqrt(pow(hole_dx / 2, 2) + pow(hole_dy / 2, 2));
bulge_r      = well_d / 2 + bulge_wall;
bulge_len    = well_keep;                         // stops at Z = 0: the seat plane is in the screen case
bulge_flush  = width_lr / 2 - hole_from_centre;  // a circle this size stays inside the wall
bulge_taper  = (bulge_r - bulge_flush) * bulge_taper_k;  // cone back in to flush
arch_h       = slot_arch ? well_slot_w / 2 : 0;  // semicircle, its top at -well_keep

round_h  = round_on ? round_r * sin(round_max_deg) : 0;        // curve height
round_in = round_on ? round_r * (1 - cos(round_max_deg)) : 0;  // inset at the bed

// How far the outline is pulled in at height dz above the back face: a
// circular arc, vertical at the top of the curve, round_max_deg at the bed.
function inset_at(dz) =
    (!round_on || dz >= round_h) ? 0
    : round_r - sqrt(round_r * round_r - (round_h - dz) * (round_h - dz));

module d2d(dia, flat_at) {
    intersection() {
        circle(d = dia);
        translate([-dia, -flat_at]) square([2 * dia, 2 * dia]);
    }
}
module btn_bore_wide_2d() d2d(btn_bore_wide_d, btn_bore_flat_at);

module slice(z, inset) {
    translate([0, 0, z]) linear_extrude(height = 0.01)
        offset(r = -inset) outline_2d();
}

// The outline swept from z0 to z1, pulled in by `extra` everywhere plus the
// rounded-back curve. The outline is convex, so hulling neighbouring slices
// gives a smooth wall.
module rounded_prism(z0, z1, extra) {
    curve_top = outer_face + round_h;
    if (round_on && z0 < curve_top) {
        top = min(z1, curve_top);
        for (i = [0 : round_steps - 1]) {
            za = z0 + (top - z0) * i / round_steps;
            zb = z0 + (top - z0) * (i + 1) / round_steps;
            hull() {
                slice(za, extra + inset_at(za - outer_face));
                slice(zb - 0.01, extra + inset_at(zb - outer_face));
            }
        }
    }
    straight = max(z0, outer_face + round_h);
    if (z1 > straight)
        translate([0, 0, straight]) linear_extrude(height = z1 - straight)
            offset(r = -extra) outline_2d();
}

/* ================================ part ================================== */

module ornament_backplate() {
    difference() {
        union() {
            // the shell: the rounded outline, less the cavity, except where
            // the screw-well bosses run from the floor up to the seat plane
            difference() {
                rounded_prism(outer_face, plate_th, 0);
                difference() {
                    rounded_prism(floor_top, plate_th + 1, shell);
                    hole_positions()
                        translate([0, 0, floor_top - 1])
                            cylinder(d = well_boss_d, h = plate_th - floor_top + 2);
                }
            }

            // rim notch, seat-plane region only, unchanged from stock
            if (notch_on)
                translate([-notch_w / 2, flat_tb / 2 - 1, 0])
                    cube([notch_w, notch_out + 1, plate_th]);

            // 5. the corner bulges: a sleeve round each well's closed tube up
            // to the seat plane, with a cone under it (toward the bed)
            if (bulge_on)
                hole_positions() {
                    translate([0, 0, -well_keep])
                        cylinder(r = bulge_r, h = bulge_len, $fn = 64);
                    translate([0, 0, -well_keep - bulge_taper])
                        cylinder(r1 = bulge_flush, r2 = bulge_r, h = bulge_taper + eps, $fn = 64);
                }

            // BOOT/RESET poke-tube bosses
            if (buttons_on)
                button_positions()
                    translate([0, 0, floor_top])
                        cylinder(d = btn_boss_d,
                                 h = plate_th - floor_top + btn_tube_up);
        }

        // screw path: a short countersink cone at the inner end of the
        // seat plane...
        hole_positions()
            translate([0, 0, plate_th - taper_h - eps])
                cylinder(d1 = hole_d_out + taper_widen, d2 = hole_d_in + taper_widen,
                         h = taper_h + 2 * eps);
        // ...and the well from the back face down to it
        hole_positions()
            translate([0, 0, outer_face - eps])
                cylinder(d = well_d, h = plate_th - taper_h - outer_face + 2 * eps);

        // 3. each well slotted open on its outside edge (pointing away from
        // the centre), back face to well_keep above the screw head, its top
        // a round arch (a flat top would be a bridge)
        if (well_slot_on)
            for (sx = [-1, 1], sy = [-1, 1])
                translate([sx * hole_dx / 2, sy * hole_dy / 2, 0])
                    rotate([0, 0, atan2(sy * hole_dy, sx * hole_dx)]) {
                        translate([0, -well_slot_w / 2, outer_face - 1])
                            cube([width_lr, well_slot_w, -well_keep - arch_h - outer_face + 1]);
                        if (slot_arch)
                            translate([0, 0, -well_keep - arch_h])
                                rotate([0, 90, 0])
                                    cylinder(r = arch_h, h = width_lr, $fn = 48);
                    }

        // BOOT/RESET bores: round lip at the back face, then the wider D
        if (buttons_on)
            button_positions() {
                translate([0, 0, outer_face - eps])
                    cylinder(d = btn_hole_d, h = btn_bore_lip + eps);
                translate([0, 0, outer_face + btn_bore_lip])
                    linear_extrude(box_h + btn_tube_up - btn_bore_lip + eps)
                        btn_bore_wide_2d();
            }

        // 1. hanging holes through the top wall, along Y
        if (hang_on)
            for (sx = [-1, 1])
                translate([sx * hang_across, flat_tb / 2 - shell - 1, hang_z])
                    rotate([-90, 0, 0])
                        cylinder(d = hang_d, h = shell + notch_out + 2, $fn = 48);
    }
}

// button_extender_ornament.scad sets as_include_ornament=true to reuse the
// bore params + d2d() without rendering the plate
if (is_undef(as_include_ornament) || !as_include_ornament) ornament_backplate();

/* ============================ sanity echoes ============================= */

echo(str("ORNAMENT: depth ", box_h, " mm (back face Z = ", outer_face,
         ", cavity floor Z = ", floor_top, ")"));
echo(str("rounded back: ", round_in, " mm in at the bed, curve ", round_h,
         " mm tall, ", round_max_deg, " deg max overhang"));
echo(str("hanging holes: dia ", hang_d, " at X = +/-", hang_across, ", Z = ", hang_z,
         " (", hang_back, " mm back from the notch centre)"));
echo(str("screw seat: well dia ", well_d, " to Z = ", plate_th - taper_h,
         ", then taper ", hole_d_out + taper_widen, " -> ", hole_d_in + taper_widen,
         " over ", taper_h, " mm"));
echo(str("screw-well slots: back face to Z = ", -well_keep, " (", -well_keep - outer_face,
         " mm open, ", well_keep, " mm closed above the screw head)"));
echo(str("corner bulges: sleeve r ", bulge_r, " (wall ", bulge_wall, ") Z = ", -well_keep,
         " .. ", -well_keep + bulge_len, " (", bulge_len, " mm), ", bulge_r - bulge_flush,
         " mm proud of the outline, cone ", bulge_taper, " mm tall below; slot arch ", arch_h, " mm"));
