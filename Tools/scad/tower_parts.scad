// Main skyscraper parts. Units: cm. W must match 06_level.py (COLS * (PW + GAP) + 400).
// part = "crown": sits on the roof (origin = roof centre), inset so the roof rail and gondola stay clear.
// part = "podium": street-level base around the shaft (origin = shaft centre at ground). Unused since the gondola
//                  starts at street level against the shaft.
// part = "entrance": door portal on the front face (origin = face plane at ground, door centre; -X = outside).
//                    Shallow (25 cm) so the gondola's rail ring (40 cm out) clears it.
part = "crown";
W = 2320;

module crown() {
    translate([-W * 0.44, -W * 0.44, 0]) cube([W * 0.88, W * 0.88, 1200]);
    translate([-W * 0.33, -W * 0.33, 1200]) cube([W * 0.66, W * 0.66, 900]);
    translate([-W * 0.2, -W * 0.2, 2100]) cube([W * 0.4, W * 0.4, 1600]);
    // corner fins on the first tier
    for (a = [0:90:270]) rotate([0, 0, a]) translate([W * 0.44 - 60, W * 0.44 - 60, 0]) cube([60, 60, 2000]);
    // 150 m antenna mast with a beacon ring
    translate([0, 0, 3700]) cylinder(h = 15000, r1 = 140, r2 = 18, $fn = 12);
    translate([0, 0, 3700 + 14500]) cylinder(h = 120, r = 60, $fn = 12);
}

module podium() {
    difference() {
        translate([-3500, -3500, 0]) cube([7000, 7000, 1800]);
        translate([-W / 2 - 5, -W / 2 - 5, -1]) cube([W + 10, W + 10, 2000]);   // shaft passes through
    }
    difference() {
        translate([-2600, -2600, 1800]) cube([5200, 5200, 1400]);
        translate([-W / 2 - 5, -W / 2 - 5, 1700]) cube([W + 10, W + 10, 2000]);
    }
}

module entrance() {
    difference() {                                                    // portal frame
        translate([-25, -350, 0]) cube([25, 700, 520]);
        translate([-26, -280, -1]) cube([27, 560, 431]);
    }
    translate([-25, -350, 520]) cube([25, 700, 60]);                  // lintel band for a sign
    translate([-120, -330, 0]) cube([120, 660, 12]);                  // front step
}

if (part == "crown") crown();
if (part == "entrance") entrance();
if (part == "podium") podium();
