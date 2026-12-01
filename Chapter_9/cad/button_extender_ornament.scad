// button_extender_ornament.scad — Chapter 9 / cd-342.33
// BOOT/RESET push-rods for ornament_backplate.scad's poke-tubes: two of the
// same rod.
//
// Chapter 8's button_extender_20mm.scad prints one each of two variants to
// test-fit. Chris, 2026-11-30: the one that works best is variant B (the
// right-hand rod in Bambu Studio) -- the thick body slightly shorter, the
// skinny tip slightly longer -- so this prints two of B and nothing else.
// The rod itself is Chapter 8's (same module, same clearances); it just
// takes its bore dims from the ornament backplate, which carried Chapter 8's
// poke-tubes over unchanged.
//
//        press ──►  ▐ tip ▌████ body ████  ──► toward the switch
//                   (Ø<lip)     (Ø<wide bore, keyed by the flat)
//
// D shaft => prints flat-side-down, no supports.

as_include_ornament = true;   // ornament_backplate.scad: params + d2d(), no plate
include <ornament_backplate.scad>

/* ============================ PARAMETERS ================================= */

// [over, tip_out] -- see button_extender_20mm.scad. Variant B:
//   over     0.0  mm the body runs past the top of the poke-tube (A was 0.5)
//   tip_out  1.5  mm the tip pokes out the back (A was 1.0)
rod_over    = 0.0;
rod_tip_out = 1.5;
rod_count   = 2;
layout_dx   = 8;          // spacing between rods on the bed

ext_clear  = 0.30;        // sliding clearance rod <-> bore (per side)

/* ============================== derived ================================= */

tube_top     = plate_th + btn_tube_up;               // Z, poke-tube inner end
tip_d        = btn_hole_d - 2 * ext_clear;           // fits the round lip
body_d       = btn_bore_wide_d - 2 * ext_clear;      // fits the wide D bore
body_flat_at = btn_bore_flat_at - ext_clear;         // flat inboard of the bore's
seam_z       = outer_face + btn_bore_lip;            // tip -> body shoulder (fixed)

/* ================================ parts ================================= */

// one rod, built "standing" on the backplate's Z axis (tip end -Z)
module extender_rod(over, tip_out) {
    tip_z0   = outer_face - tip_out;   // tip outer end
    body_top = tube_top + over;
    union() {
        // narrow D tip: pokes out the back, through the round lip
        translate([0, 0, tip_z0])
            linear_extrude(seam_z - tip_z0) d2d(tip_d, body_flat_at);
        // wider D body: slides the wide bore, runs `over` mm past the tube
        translate([0, 0, seam_z])
            linear_extrude(body_top - seam_z) d2d(body_d, body_flat_at);
    }
}

// rotated flat-side-down and lifted so the flat sits on Z=0
module extender_rod_printable(over, tip_out) {
    translate([0, 0, body_flat_at])
        rotate([90, 0, 0])
            extender_rod(over, tip_out);
}

for (i = [0 : rod_count - 1])
    translate([i * layout_dx, 0, 0])
        extender_rod_printable(rod_over, rod_tip_out);

/* ============================ sanity echoes ============================= */

echo(str("EXTENDER x", rod_count, ": tip D ", tip_d, " x ", seam_z - (outer_face - rod_tip_out),
         " mm (", rod_tip_out, " out the back), body D ", body_d, " x ",
         tube_top + rod_over - seam_z, " mm (top at Z = ", tube_top + rod_over, ")"));
