"""Cartoon/casual UI art for Window Cleaning Co-op (buttons, panels, field, menu background, logo)."""
import cairocffi as cairo, math, random, os
OUT = "/mnt/user-data/outputs/ui/tex"
os.makedirs(OUT, exist_ok=True)
NAVY = (0.106, 0.165, 0.290)

def hexc(h, a=1.0):
    h = h.lstrip('#'); return (int(h[0:2],16)/255, int(h[2:4],16)/255, int(h[4:6],16)/255, a)

def rr(ctx, x, y, w, h, r):
    r = min(r, w/2, h/2)
    ctx.new_sub_path()
    ctx.arc(x+w-r, y+r, r, -math.pi/2, 0)
    ctx.arc(x+w-r, y+h-r, r, 0, math.pi/2)
    ctx.arc(x+r, y+h-r, r, math.pi/2, math.pi)
    ctx.arc(x+r, y+r, r, math.pi, 3*math.pi/2)
    ctx.close_path()

def surface(w, h):
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h); c = cairo.Context(s); c.set_antialias(cairo.ANTIALIAS_BEST); return s, c

def mix(a, b, t): return tuple(a[i]*(1-t)+b[i]*t for i in range(3)) + (1.0,)

def button(name, base, state):
    W, H, R, OL, LIP = 192, 96, 30, 5, 9
    s, c = surface(W, H)
    b = hexc(base)
    if state == "hover": b = mix(b, (1,1,1), 0.18)
    if state == "pressed": b = mix(b, (0,0,0), 0.10)
    dark = mix(b, (0,0,0), 0.30)
    top = 4 if state == "pressed" else 0
    lip = 3 if state == "pressed" else LIP
    # outline + lip (whole shape in navy, then lip colour, then face)
    rr(c, 2, 2+top, W-4, H-4-top, R); c.set_source_rgba(*NAVY, 1); c.fill()
    rr(c, 2+OL, 2+OL+top, W-4-2*OL, H-4-2*OL-top, R-OL); c.set_source_rgba(*dark); c.fill()
    rr(c, 2+OL, 2+OL+top, W-4-2*OL, H-4-2*OL-top-lip, R-OL); c.set_source_rgba(*b); c.fill()
    # soft top gloss band
    fx, fy, fw, fh = 2+OL+6, 2+OL+top+4, W-4-2*OL-12, (H-4-2*OL-top-lip)*0.42
    rr(c, fx, fy, fw, fh, fh/2)
    g = cairo.LinearGradient(0, fy, 0, fy+fh); g.add_color_stop_rgba(0, 1,1,1, 0.45); g.add_color_stop_rgba(1, 1,1,1, 0.08)
    c.set_source(g); c.fill()
    # shine dot, like a glossy candy button
    c.set_source_rgba(1,1,1,0.95); c.arc(2+OL+15, 2+OL+top+13, 4.2, 0, 2*math.pi); c.fill()
    c.set_source_rgba(1,1,1,0.8); c.arc(2+OL+25, 2+OL+top+11, 2.4, 0, 2*math.pi); c.fill()
    s.write_to_png(f"{OUT}/T_Btn_{name}_{state}.png")

COLORS = {"Orange": "#FF9F1C", "Teal": "#22C1B0", "Red": "#FF5A5F", "Blue": "#3A9BFF", "Green": "#5BCB3A"}
for n, col in COLORS.items():
    for st in ("normal", "hover", "pressed"):
        button(n, col, st)

def panel(name, fill, inner, W=256, H=256, R=42, OL=7, shadow=10):
    s, c = surface(W, H)
    rr(c, 2, 2+shadow, W-4, H-4-shadow, R); c.set_source_rgba(*NAVY, 0.35); c.fill()
    rr(c, 2, 2, W-4, H-4-shadow, R); c.set_source_rgba(*NAVY, 1); c.fill()
    rr(c, 2+OL, 2+OL, W-4-2*OL, H-4-2*OL-shadow, R-OL); c.set_source_rgba(*hexc(fill)); c.fill()
    rr(c, 2+OL+6, 2+OL+6, W-4-2*OL-12, H-4-2*OL-shadow-12, R-OL-5)
    c.set_line_width(3); c.set_source_rgba(*hexc(inner, 0.9)); c.stroke()
    s.write_to_png(f"{OUT}/T_Panel_{name}.png")

panel("Cream", "#FFF4DC", "#FFFFFF")
panel("Sky", "#E3F4FF", "#FFFFFF")
panel("Dark", "#22335A", "#3B5590", R=34)

# text field: white inset with navy outline
s, c = surface(192, 96)
rr(c, 2, 2, 188, 92, 24); c.set_source_rgba(*NAVY, 1); c.fill()
rr(c, 7, 7, 178, 82, 19); c.set_source_rgba(1,1,1,1); c.fill()
rr(c, 7, 7, 178, 14, 7); c.set_source_rgba(*NAVY, 0.10); c.fill()
s.write_to_png(f"{OUT}/T_Field.png")

# ---------------------------------------------------------------- menu background 1920x1080
random.seed(7)
W, H = 1920, 1080
s, c = surface(W, H)
g = cairo.LinearGradient(0, 0, 0, H)
g.add_color_stop_rgb(0, *hexc("#3AA0FF")[:3]); g.add_color_stop_rgb(0.65, *hexc("#9FD8FF")[:3]); g.add_color_stop_rgb(1, *hexc("#D8F1FF")[:3])
c.set_source(g); c.paint()
# sun glow
rg = cairo.RadialGradient(1500, 200, 10, 1500, 200, 420); rg.add_color_stop_rgba(0, 1, 0.97, 0.8, 0.9); rg.add_color_stop_rgba(1, 1, 1, 1, 0)
c.set_source(rg); c.paint()

def cloud(cx, cy, sc, a=0.95):
    puffs = [(-60,10,42),(-20,-14,52),(30,-8,48),(70,12,36),(0,18,40)]
    c.set_source_rgba(*NAVY, 0.10)
    for dx,dy,r in puffs: c.arc(cx+dx*sc, cy+dy*sc+8*sc, r*sc, 0, 2*math.pi); c.fill()
    c.set_source_rgba(1,1,1,a)
    for dx,dy,r in puffs: c.arc(cx+dx*sc, cy+dy*sc, r*sc, 0, 2*math.pi); c.fill()
for cx, cy, sc in [(260,160,1.1),(980,110,0.8),(1650,330,1.0),(620,380,0.7),(1300,520,0.6)]:
    cloud(cx, cy, sc)

def tower(x, w, h, body, win, cols, rows_h=54, outline=True, crown=None):
    y = H - h
    if outline:
        rr(c, x-5, y-5, w+10, h+20, 10); c.set_source_rgba(*NAVY, 1); c.fill()
    rr(c, x, y, w, h+20, 8); c.set_source_rgba(*hexc(body)); c.fill()
    cw = (w - 16) / cols
    yy = y + 16
    while yy < H - 30:
        for i in range(cols):
            wx = x + 8 + i*cw + 4
            lit = random.random() < 0.18
            col = hexc("#FFF2B3") if lit else hexc(win)
            rr(c, wx, yy, cw-8, rows_h-18, 4); c.set_source_rgba(*col); c.fill()
            c.set_source_rgba(1,1,1,0.35); c.rectangle(wx+3, yy+3, (cw-8)*0.35, 4); c.fill()
        yy += rows_h
    if crown:
        c.set_source_rgba(*NAVY, 1); c.rectangle(x + w/2 - 4, y - crown, 8, crown); c.fill()
        c.set_source_rgba(*hexc("#FF5A5F")); c.arc(x + w/2, y - crown, 9, 0, 2*math.pi); c.fill()

# far skyline (no outline, hazy)
random.seed(3)
for i in range(18):
    x = i * 115 - 40 + random.randint(-20, 20); w = random.randint(80, 130); h = random.randint(260, 520)
    tower(x, w, h, "#8CC4EE", "#A9D6F5", max(2, w // 40), 46, outline=False)
# mid layer
random.seed(11)
for x, w, h, body, win in [(-30,220,560,"#5B8FD6","#9CC9F2"),(250,170,470,"#F2B25C","#FFE3A6"),(1240,200,600,"#6FC3B8","#B9EFE6"),
                           (1500,240,520,"#E97B7B","#FFD0C7"),(1760,200,640,"#5B8FD6","#9CC9F2")]:
    tower(x, w, h, body, win, max(3, w // 45), 50)
# hero tower (our skyscraper) with gondola + rope + cleaner
random.seed(5)
hx, hw, hh = 470, 330, 900
tower(hx, hw, hh, "#3F6FB8", "#8FD3FF", 6, 58, crown=90)
# dirty / clean stripe: a few panes smudged
for i in range(9):
    px = hx + 20 + random.randint(0, 260); py = H - hh + 120 + random.randint(0, 600)
    c.set_source_rgba(0.45, 0.36, 0.25, 0.28); c.arc(px, py, random.randint(10, 22), 0, 2*math.pi); c.fill()
# gondola
gy = 430
c.set_source_rgba(*NAVY, 1); c.set_line_width(4)
for rx in (hx+70, hx+260):
    c.move_to(rx, H-hh-10); c.line_to(rx, gy); c.stroke()
rr(c, hx+40, gy, 250, 56, 10); c.set_source_rgba(*NAVY, 1); c.fill()
rr(c, hx+46, gy+6, 238, 44, 7); c.set_source_rgba(*hexc("#22C1B0")); c.fill()
c.set_source_rgba(*hexc("#FF9F1C")); 
for k in range(5): c.rectangle(hx+54+k*48, gy+30, 24, 12); c.fill()
# cleaner on a rope, holding a squeegee
cx0, cy0 = hx + 200, 640
c.set_source_rgba(*NAVY, 1); c.set_line_width(3); c.move_to(hx+200, gy+56); c.line_to(cx0, cy0-34); c.stroke()
c.set_source_rgba(*NAVY, 1); c.arc(cx0, cy0-22, 17, 0, 2*math.pi); c.fill()
c.set_source_rgba(*hexc("#FFD9B0")); c.arc(cx0, cy0-22, 13, 0, 2*math.pi); c.fill()
c.set_source_rgba(*hexc("#FF9F1C")); c.arc(cx0, cy0-27, 13, math.pi, 2*math.pi); c.fill()   # cap
rr(c, cx0-17, cy0-6, 34, 44, 10); c.set_source_rgba(*NAVY, 1); c.fill()
rr(c, cx0-13, cy0-2, 26, 36, 8); c.set_source_rgba(*hexc("#FF9F1C")); c.fill()
c.set_source_rgba(*NAVY, 1); c.set_line_width(5); c.move_to(cx0+12, cy0+6); c.line_to(cx0+46, cy0-14); c.stroke()
c.set_line_width(7); c.move_to(cx0+38, cy0-32); c.line_to(cx0+56, cy0+2); c.stroke()
# sparkle trail where it's clean
def sparkle(x, y, r):
    c.set_source_rgba(1,1,1,0.95)
    c.move_to(x, y-r); c.line_to(x+r*0.25, y-r*0.25); c.line_to(x+r, y); c.line_to(x+r*0.25, y+r*0.25)
    c.line_to(x, y+r); c.line_to(x-r*0.25, y+r*0.25); c.line_to(x-r, y); c.line_to(x-r*0.25, y-r*0.25); c.close_path(); c.fill()
for x, y, r in [(hx+120,700,16),(hx+300,560,12),(hx+90,560,10),(hx+280,760,18)]:
    sparkle(x, y, r)
# soap bubbles
random.seed(21)
for i in range(26):
    bx = random.randint(0, W); by = random.randint(80, H-80); br = random.randint(8, 34)
    c.set_source_rgba(1,1,1,0.18); c.arc(bx, by, br, 0, 2*math.pi); c.fill()
    c.set_source_rgba(1,1,1,0.7); c.set_line_width(2); c.arc(bx, by, br, 0, 2*math.pi); c.stroke()
    c.set_source_rgba(1,1,1,0.9); c.arc(bx-br*0.35, by-br*0.35, max(2, br*0.18), 0, 2*math.pi); c.fill()
# street strip
c.set_source_rgba(*NAVY, 1); c.rectangle(0, H-26, W, 26); c.fill()
s.write_to_png(f"{OUT}/T_MenuBackground.png")

# ---------------------------------------------------------------- logo 1200x420
W, H = 1200, 420
s, c = surface(W, H)
c.select_font_face("Lilita One", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)

def outlined(text, size, cx, y, fill_top, fill_bot, ol=16, rot=0.0):
    c.save(); c.set_font_size(size)
    ext = c.text_extents(text); x = cx - ext[4]/2
    c.translate(cx, y); c.rotate(rot); c.translate(-cx, -y)
    # drop shadow
    c.move_to(x+6, y+10); c.text_path(text); c.set_source_rgba(*NAVY, 0.45); c.set_line_width(ol); c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke_preserve(); c.fill(); 
    c.move_to(x, y); c.text_path(text); c.set_source_rgba(*NAVY, 1); c.set_line_width(ol); c.stroke_preserve()
    g = cairo.LinearGradient(0, y-size*0.8, 0, y); g.add_color_stop_rgba(0, *fill_top); g.add_color_stop_rgba(1, *fill_bot)
    c.set_source(g); c.fill()
    # gloss on top half
    c.move_to(x, y); c.text_path(text); c.clip()
    c.rectangle(0, y-size*0.78, W, size*0.30); c.set_source_rgba(1,1,1,0.28); c.fill()
    c.restore()
    return ext

outlined("WINDOW", 150, 600, 160, hexc("#FFFFFF"), hexc("#CFEFFF"), rot=-0.03)
outlined("CLEANING", 150, 600, 300, hexc("#FFE08A"), hexc("#FF9F1C"), rot=-0.03)
# CO-OP badge
c.save(); c.translate(985, 330); c.rotate(-0.12)
rr(c, -118, -46, 236, 92, 40); c.set_source_rgba(*NAVY, 1); c.fill()
rr(c, -110, -40, 220, 74, 34); c.set_source_rgba(*hexc("#22C1B0")); c.fill()
rr(c, -100, -36, 200, 26, 13); c.set_source_rgba(1,1,1,0.3); c.fill()
c.select_font_face("Lilita One"); c.set_font_size(58); e = c.text_extents("CO-OP")
c.move_to(-e[4]/2, 20); c.text_path("CO-OP"); c.set_source_rgba(*NAVY,1); c.set_line_width(8); c.stroke_preserve(); c.set_source_rgba(1,1,1,1); c.fill()
c.restore()
for x, y, r in [(150, 70, 22), (1080, 110, 16), (90, 300, 14)]:
    sparkle(x, y, r)
s.write_to_png(f"{OUT}/T_Logo.png")
print("done", sorted(os.listdir(OUT)))
