// Curtain-wall frame around one glass pane. Units: cm. Origin = pane centre, panel-local axes:
// X = depth (-X = outside), Y = width, Z = height. Outer size = pane pitch (300+20 x 250+20) so frames tile edge to edge
// and close the gaps between panes; 12 cm face border, front flush with the pane.
PITCH_W = 320; PITCH_H = 270; OPEN_W = 296; OPEN_H = 246;
difference() {
    translate([-2.2, -PITCH_W / 2, -PITCH_H / 2]) cube([8.2, PITCH_W, PITCH_H]);   // front = pane front (pane is 4 cm thick around the origin)
    translate([-8, -OPEN_W / 2, -OPEN_H / 2]) cube([15, OPEN_W, OPEN_H]);
}
// flush with the pane front (toon look: no thin lips/caps, they alias into dotted ink lines)
