"""SurVibe Monolith rev D: built around Waveshare ESP32-P4-WIFI6-Touch-LCD-4.3 (portrait).
Units mm. X width, Y height (+Y top), Z thickness (back = 0, screen = +Z)."""
import json, os, math
import cadquery as cq

OUT = os.path.dirname(os.path.abspath(__file__))
os.makedirs(f"{OUT}/step/parts", exist_ok=True)

# Waveshare drawing (landscape 114.4 x 66.8 glass, 94.4 x 56.96 active, board 102.5 x 60) -> portrait
GW, GH, GT = 66.8, 114.4, 5.0          # cover glass + LCD stack (thickness estimated: measure!)
AW, AH = 56.96, 94.40
BW, BH, BT = 60.0, 102.5, 1.6          # Waveshare PCB behind the screen
GAP = 1.5                              # LCD back to PCB
HDR_H = 8.5                            # 40-pin header height (estimated: measure!)
# battery: Ameridroid 103450 2000 mAh, JST/MX 1.25 plug, ~50 x 34 x 10
BATW, BATH, BATT = 60.0, 36.0, 7.0      # Adafruit #2011 (thinner) + 1.25 mm plug adapter

W, T = 75.0, 20.5
TOPW = 5.0                             # frame above the glass
CHIN = 33.0                            # battery + key bar below the glass
H = TOPW + GH + CHIN + 1.0
R_PLAN, WALL, FRONT_WALL = 10.0, 2.0, 1.6
GLASS_TOP = H / 2 - TOPW
GLASS_Y = GLASS_TOP - GH / 2
Z_GLASS0 = T - GT
BAND_TOP = GLASS_Y - GH / 2 - 3.0            # key bar fills everything below the screen
BAND_H = BAND_TOP + H / 2
KEY_Y = BAND_TOP - BAND_H / 2
Z_PCB0 = Z_GLASS0 - GAP - BT
SKIN, FLOOR_T = 2.6, 1.0
FLOOR_TOP = SKIN + FLOOR_T
HINGE_Y, AX_Z = 0.0, 1.3
KR = 1.25
FLAP_KN = [(-28.0, -10.3), (10.3, 28.0)]
BODY_KN = [(-36.0, -28.6), (-9.7, 9.7), (28.6, 36.0)]
KEYS = {"Reject": -1, "Home": 0, "Approve": 1}   # left ✗, middle home, right ✓
KEY_X = {k: v * W / 3 for k, v in KEYS.items()}
KB_Z0 = FLOOR_TOP + 0.1 + BATT + 0.3
KB_TOP = KB_Z0 + 1.6
SW_H = 4.3                             # Omron B3F-1000 6x6 tactile switch
SCREWS_TOP = [(-29.0, H / 2 - 6.0), (29.0, H / 2 - 6.0)]
SCREWS_BOT = [(-29.5, -20.0), (29.5, -20.0)]
BOARD_TOP = GLASS_TOP - 1.2            # board sits 1.2 mm in from the glass top edge (USB-C side)
BOARD_Y = BOARD_TOP - BH / 2


def rrect(w, l, h, r, x=0, y=0, z=0):
    s = cq.Workplane("XY").rect(w, l).extrude(h)
    if r > 0:
        s = s.edges("|Z").fillet(r)
    return s.translate((x, y, z))


def box(w, l, h, x, y, z, r=0.0):
    return rrect(w, l, h, r, x, y, z)


def cyl(d, h, x, y, z, axis="Z"):
    dv = {"Z": (0, 0, 1), "Y": (0, 1, 0), "X": (1, 0, 0)}[axis]
    return cq.Workplane("XY").add(cq.Solid.makeCylinder(d / 2, h, cq.Vector(x, y, z), cq.Vector(*dv)))


def zslab(z0, z1, y0=-300, y1=300):
    return box(300, y1 - y0, z1 - z0, 0, (y0 + y1) / 2, z0)


def xseg(x0, x1, solid):
    return solid.intersect(box(x1 - x0, 600, 600, (x0 + x1) / 2, 0, -300))


def bar(x1, y1, x2, y2, w=1.0, h=1.0):
    L = math.hypot(x2 - x1, y2 - y1) + w
    a = math.degrees(math.atan2(y2 - y1, x2 - x1))
    return cq.Workplane("XY").center((x1 + x2) / 2, (y1 + y2) / 2).slot2D(L, w, a).extrude(h)


parts = []


def add(name, shape, color, layer, explode, desc, opacity=1.0, metal=False):
    parts.append(dict(name=name, shape=shape, color=color, layer=layer, explode=explode, desc=desc, opacity=opacity, metal=metal))


USB_X = [-8.6, 8.6]
USB_Z = Z_PCB0 - 1.6

ENV = rrect(W, H, T, R_PLAN).faces(">Z").edges().fillet(2.6).faces("<Z").edges().fillet(2.4)
shell = ENV.intersect(zslab(SKIN, T + 1))
shell = shell.cut(rrect(W - 2 * WALL, H - 2 * WALL, T - FRONT_WALL - SKIN, 4.0, 0, 0, SKIN - 0.01))
shell = shell.cut(rrect(GW + 0.5, GH + 0.5, 6, 3.2, 0, GLASS_Y, T - 3))
shell = shell.cut(rrect(GW + 1.7, GH + 1.7, 0.6, 3.8, 0, GLASS_Y, T - 0.6).edges("<Z").chamfer(0.55))
# ledge the glass rests on (glass drops in from the front, the board hangs behind it)
CAP_T = 2.4
band_cut = ENV.intersect(zslab(T - CAP_T - 0.25, T + 1, -H, BAND_TOP + 0.25))
shell = shell.cut(band_cut)
for x in KEY_X.values():                                     # stem holes under each key
    shell = shell.cut(cyl(4.0, 3, x, KEY_Y, T - CAP_T - 2))
for x in USB_X:
    slot = cq.Workplane("XY").box(9.6, 6, 3.8).edges("|Y").fillet(1.7).translate((x, H / 2 - 1, USB_Z))
    shell = shell.cut(slot)
shell = shell.cut(cyl(1.2, 6, -24, H / 2 - 3, Z_PCB0 + 0.8, axis="Y"))      # mic hole (top, over MIC1)
for x, y in SCREWS_TOP + SCREWS_BOT:
    top = Z_PCB0 - 0.4
    shell = shell.union(cyl(5.0, top - FLOOR_TOP, x, y, FLOOR_TOP).cut(cyl(2.0, 5.0, x, y, FLOOR_TOP)))  # real pilot hole 1.6 mm
add("Front shell", shell, "#ecebe7", "shell", 0,
    "White SLA resin body. The Waveshare screen drops into the front window flush. Two USB-C slots on the top edge (charge + program), a mic hole, ✓/✗ key holes, 4 screw bosses.")

add("4.3in screen (glass + LCD)", rrect(GW, GH, GT, 3.0, 0, GLASS_Y, Z_GLASS0), "#050607", "display", 30,
    "Waveshare 4.3\" IPS, 480x800, portrait, toughened glass with optical bonding. Glass 66.8 x 114.4 mm; the bezel is even all round.")
add("Screen (active area)", rrect(AW, AH, 0.03, 0.5, 0, GLASS_Y, T + 0.005), "#0d1015", "display", 30,
    "Lit area 56.96 x 94.40 mm, centred in the glass.")
brd = rrect(BW, BH, BT, 1.0, 0, BOARD_Y, Z_PCB0)
add("Waveshare ESP32-P4 board", brd, "#1f4f8f", "board", 12,
    "The brain: ESP32-P4 + ESP32-C6 (Wi-Fi 6 / BLE 5), dual mics, audio codec, battery charger, power button. Bolted behind the screen at the factory.")
comp = box(BW - 8, BH - 20, 3.0, 0, BOARD_Y + 2, Z_PCB0 - 3.0).cut(box(8, 52, 4, BW / 2 - 7, BOARD_Y - 10, Z_PCB0 - 3.5))
add("Board chips + SD slot", comp, "#3a3d42", "board", 12, "ESP32-P4 core module, Wi-Fi module, SD slot and support chips (max ~3 mm tall).")
add("40-pin header", box(5.1, 50.8, HDR_H, BW / 2 - 7, BOARD_Y - 10, Z_PCB0 - HDR_H), "#151515", "board", 12,
    "2.54 mm header on the back. Spare GPIO + 3V3/GND: the key board plugs in here.")
usb = None
for x in USB_X:
    u = cq.Workplane("XY").box(8.94, 7.35, 3.2).edges("|Y").fillet(1.45).translate((x, BOARD_TOP - 3.2, USB_Z))
    usb = u if usb is None else usb.union(u)
add("USB-C ports (x2)", usb, "#b8bcc2", "board", 12, "USB-to-UART (power, charge, program) and USB OTG. They face up through the top edge.", metal=True)

add("Battery 2000 mAh", rrect(BATW, BATH, BATT, 1.5, 0, GLASS_Y - GH / 2 + 9.0 - BATH / 2, FLOOR_TOP + 0.1), "#8f9399", "battery", -14,
    "Adafruit #2011 3.7 V 2000 mAh LiPo, 60 x 36 x 7 mm, with a 1.25 mm plug adapter so it fits the board's MX1.25 BAT header. Sits in the chin under the keys. CHECK POLARITY before plugging in.", metal=True)

kb = rrect(64, 14, 1.6, 2.0, 0, KEY_Y, KB_Z0)
add("Key board (your PCB)", kb, "#1f6f43", "board", 6,
    "Your custom PCB: three 6x6 tactile switches + a 4-pin cable to the 40-pin header (GPIO + GND). Simple 2-layer board from PCBWay, hand-soldered.")
sw = None
for x in KEY_X.values():
    s = box(6.0, 6.0, SW_H - 1.0, x, KEY_Y, KB_TOP).union(cyl(3.5, 1.0, x, KEY_Y, KB_TOP + SW_H - 1.0))
    sw = s if sw is None else sw.union(s)
add("Tactile switches (x3)", sw, "#2a2c30", "board", 6, "Omron B3F-1000, 6x6 mm through-hole: easy to solder, satisfying click.")


def icon(kind, x, y, z):
    if kind == "check":
        w = bar(-2.6, 0.1, -0.8, -1.8).union(bar(-0.8, -1.8, 2.8, 2.0))
    elif kind == "cross":
        w = bar(-2.1, -2.1, 2.1, 2.1).union(bar(-2.1, 2.1, 2.1, -2.1))
    else:   # home: little house outline
        w = bar(-2.6, 0.2, 0, 2.8).union(bar(0, 2.8, 2.6, 0.2)).union(bar(-2.0, 0.6, -2.0, -2.4)).union(bar(2.0, 0.6, 2.0, -2.4)).union(bar(-2.0, -2.4, 2.0, -2.4))
    return w.translate((x, y, z))


band = ENV.intersect(zslab(T - CAP_T, T + 1, -H, BAND_TOP))
edges = [-W, -W / 6, W / 6, W]
DESC = {"Reject": "Left key, engraved ✗: tells the agent NO. Wraps round the curved left edge and the bottom.",
        "Home": "Middle key, engraved house: shows every task/agent that's running. Wraps over the bottom curve.",
        "Approve": "Right key, engraved ✓: tells the agent YES. Wraps round the curved right edge and the bottom."}
for k, (nm, v) in enumerate(KEYS.items()):
    x0, x1 = edges[k] + (0.25 if k else 0), edges[k + 1] - (0.25 if k < 2 else 0)
    cap = xseg(x0, x1, band)
    x = KEY_X[nm]
    cap = cap.union(cyl(3.4, (T - CAP_T) - (KB_TOP + SW_H) - 0.1, x, KEY_Y, KB_TOP + SW_H + 0.1))
    cap = cap.cut(icon({"Reject": "cross", "Home": "home", "Approve": "check"}[nm], x, KEY_Y, T - 0.35 - 0.6 if False else T - 0.35))
    add(f"{nm} key", cap, "#f4f3f0", "keys", 22, DESC[nm] + " Three keys sit edge to edge as one bar (like SlashVibe), split by thin 0.5 mm seams.")


skin = ENV.intersect(zslab(0, SKIN))
axis_cyl = lambda r: cyl(2 * r, 300, -150, HINGE_Y, AX_Z, axis="X")
upper = skin.intersect(zslab(0, SKIN, HINGE_Y, 300))
for x0, x1 in FLAP_KN:
    upper = upper.cut(xseg(x0 - 0.3, x1 + 0.3, axis_cyl(KR + 0.2)))
for x0, x1 in BODY_KN:
    upper = upper.union(xseg(x0, x1, skin.intersect(axis_cyl(KR))))
chassis = upper.union(rrect(W - 2 * WALL - 0.3, H - 2 * WALL - 0.3, FLOOR_T, R_PLAN - WALL - 0.15, 0, 0, SKIN))
for x, y in SCREWS_TOP:
    chassis = chassis.cut(cyl(2.4, 10, x, y, -1)).cut(cyl(4.2, 1.0, x, y, -0.01))
for x, y in SCREWS_BOT:
    chassis = chassis.cut(cyl(2.4, 10, x, y, -1))
chassis = chassis.cut(cyl(1.0, 90, -45, HINGE_Y, AX_Z, axis="X"))
chassis = chassis.cut(cq.Workplane("XY").text("SurVibe", 7, 0.4, kind="bold", halign="center", valign="center").mirror("YZ").translate((0, 50, -0.01)))
egg = cq.Workplane("XY").text("Made by Anirudh Suresh", 4.2, 0.35, kind="bold", halign="center", valign="center").mirror("YZ").translate((0, -32.0, SKIN - 0.01))
chassis = chassis.cut(egg)                       # easter egg: only visible with the kickstand open
add("Chassis + upper back", chassis, "#e4e3df", "back", -34, "Top half of the back (with 'SurVibe' engraved) + inner floor. Easter egg: 'Made by Anirudh Suresh' is engraved on the floor under the kickstand. 4x M2 screws; the bottom two hide under the kickstand.")

flap = skin.intersect(zslab(0, SKIN, -300, HINGE_Y))
for x0, x1 in BODY_KN:
    flap = flap.cut(xseg(x0 - 0.3, x1 + 0.3, axis_cyl(KR + 0.2)))
for x0, x1 in FLAP_KN:
    flap = flap.union(xseg(x0, x1, skin.intersect(axis_cyl(KR))))
flap = flap.cut(cyl(1.0, 90, -45, HINGE_Y, AX_Z, axis="X"))
for x, y in SCREWS_BOT:
    flap = flap.cut(cyl(4.6, 1.2, x, y, SKIN - 1.2))
flap = flap.cut(box(18, 2.2, 0.8, 0, -H / 2 + 6, -0.01, r=0.8))
add("Kickstand (half the back)", flap, "#dcdbd7", "stand", -56,
    "Switch-OLED-style: the whole lower half of the back. Wraps the curved edges, flush when closed, swings out on a hidden full-width hinge and holds its angle.")
add("Hinge pin", cyl(1.0, 70, -35, HINGE_Y, AX_Z, axis="X"), "#b8bcc2", "stand", -56, "1 mm stainless rod through the 5 knuckles.", metal=True)
scr = None
for x, y in SCREWS_TOP:
    s_ = cyl(3.8, 0.9, x, y, 0.0).union(cyl(2.0, 6.0, x, y, 0.9))
    scr = s_ if scr is None else scr.union(s_)
for x, y in SCREWS_BOT:
    scr = scr.union(cyl(3.8, 0.9, x, y, SKIN - 0.9)).union(cyl(2.0, 5.0, x, y, SKIN))
add("M2 thread-forming screws (x4)", scr, "#9a9ea4", "back", -34, "Screw straight into the resin bosses: no inserts needed.", metal=True)

if __name__ == "__main__":
    import shutil
    R = f"{OUT}/revF_out"
    os.makedirs(f"{R}/step/parts", exist_ok=True); os.makedirs(f"{R}/stl/parts", exist_ok=True)
    assy = cq.Assembly(name="SurVibe")
    allp, out = [], []
    for p in parts:
        c = p["color"].lstrip("#"); rgb = tuple(int(c[i:i + 2], 16) / 255 for i in (0, 2, 4))
        safe = "".join(ch if ch.isalnum() else "_" for ch in p["name"]).strip("_")
        assy.add(p["shape"], name=safe, color=cq.Color(*rgb, p["opacity"]))
        cq.exporters.export(p["shape"], f"{R}/step/parts/{safe}.step")
        cq.exporters.export(p["shape"], f"{R}/stl/parts/{safe}.stl", tolerance=0.02, angularTolerance=0.15)
        allp += p["shape"].vals()
        verts, tris = [], []
        for s in p["shape"].vals():
            v, t = s.tessellate(0.05, 0.3); off = len(verts)
            verts += [(round(a.x, 3), round(a.y, 3), round(a.z, 3)) for a in v]
            tris += [(a + off, b + off, c + off) for a, b, c in t]
        bb = cq.Compound.makeCompound(p["shape"].vals()).BoundingBox()
        out.append(dict(name=p["name"], color=p["color"], layer=p["layer"], explode=p["explode"], desc=p["desc"], opacity=p["opacity"], metal=p["metal"],
                        bbox=[bb.xmin, bb.ymin, bb.zmin, bb.xmax, bb.ymax, bb.zmax], v=[c for xyz in verts for c in xyz], t=[i for tri in tris for i in tri]))
    assy.save(f"{R}/step/SurVibe_Monolith_revD.step")
    cq.exporters.export(cq.Compound.makeCompound(allp), f"{R}/stl/SurVibe_Monolith_whole.stl", tolerance=0.02, angularTolerance=0.15)
    shutil.copy(__file__, f"{R}/step/")
    json.dump(out, open(f"{OUT}/viewer/parts.json", "w"), separators=(",", ":"))
    print("exported", len(parts), "W x H x T =", W, round(H, 1), T)
