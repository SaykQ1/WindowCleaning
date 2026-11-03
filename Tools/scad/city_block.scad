// City block for the ground far below the tower. Units: cm (Unreal units).
// 100 m x 100 m plot, origin = plot centre at street level, 3 x 3 lots, seeded so every variant differs.
// Render: openscad -D seed=3 -o block_3.stl city_block.scad
seed = 1;
plot = 10000;      // 100 m
pad = 300;         // sidewalk inset from the street
slab = 20;         // sidewalk height
lot = (plot - 2 * pad) / 3;
r = rands(0, 1, 64, seed);

// stacked massing: base, one setback, rooftop plant room
module building(w, d, h, k) {
    s1 = 0.72 + 0.18 * r[k];
    h1 = h * (0.5 + 0.35 * r[k + 1]);
    cube([w, d, h1]);
    translate([w * (1 - s1) / 2, d * (1 - s1) / 2, h1]) cube([w * s1, d * s1, h - h1]);
    translate([w * 0.33, d * 0.33, h]) cube([w * 0.34, d * 0.34, 250 + 350 * r[k + 2]]);
}

translate([-plot / 2, -plot / 2, 0]) {
    cube([plot, plot, slab]);
    for (i = [0:2]) for (j = [0:2]) {
        k = (i * 3 + j) * 6;
        if (r[k + 3] > 0.12) {
            w = lot * (0.62 + 0.33 * r[k + 4]);
            d = lot * (0.62 + 0.33 * r[k + 5]);
            tall = r[k] > 0.86;                                   // a few 120-300 m towers per district
            h = tall ? 12000 + 18000 * r[k + 1] : 1500 + 7000 * r[k + 2] * r[k + 4];
            translate([pad + i * lot + (lot - w) / 2, pad + j * lot + (lot - d) / 2, slab]) building(w, d, h, k);
        }
    }
}
