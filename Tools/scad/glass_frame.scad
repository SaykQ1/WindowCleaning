// Curtain-wall frame around one glass pane. Units: cm. Origin = pane centre, panel-local axes:
// X = depth (-X = outside), Y = width, Z = height. Outer size = pane pitch (300+20 x 250+20) so frames tile edge to edge
// and close the gaps between panes; 12 cm face border; pressure caps on the vertical joints stand out 3 cm.
PITCH_W = 320; PITCH_H = 270; OPEN_W = 296; OPEN_H = 246;
difference() {
    translate([-7, -PITCH_W / 2, -PITCH_H / 2]) cube([13, PITCH_W, PITCH_H]);
    translate([-8, -OPEN_W / 2, -OPEN_H / 2]) cube([15, OPEN_W, OPEN_H]);
}
for (s = [-1, 1]) translate([-10, s * PITCH_W / 2 - 3, -PITCH_H / 2]) cube([3, 6, PITCH_H]);      // vertical caps
translate([-9, -PITCH_W / 2, -PITCH_H / 2]) cube([2, PITCH_W, 4]);                                // sill drip edge
