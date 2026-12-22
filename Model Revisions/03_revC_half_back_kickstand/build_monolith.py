"""SurVibe 'Monolith' CAD, rev C. CadQuery.
Units: mm. X = width (+X = right side looking at the screen), Y = height (+Y = top),
Z = thickness (back = 0, screen = +Z).
Run: python3 build_monolith.py -> step/SurVibe_assembly.step, step/parts/*.step, parts.json
"""
import json, os, sys
import cadquery as cq

OUT = os.path.dirname(os.path.abspath(__file__))
os.makedirs(f"{OUT}/step/parts", exist_ok=True)

# ---------------- main dimensions ----------------
W, H, T = 76.0, 138.0, 15.8
R_PLAN = 10.0
WALL, FRONT_WALL, BACK_T = 2.0, 1.6, 1.6

# display: BuyDisplay ER-TFT043A1-7 + capacitive touch (module outline incl. cover glass)
DISP_W, DISP_H, DISP_T = 67.2, 105.5, 4.65
ACT_W, ACT_H = 53.86, 95.04
OPEN_W, OPEN_H = DISP_W + 0.6, DISP_H + 0.6
OPEN_TOP = H / 2 - 3.5
DISP_Y = OPEN_TOP - OPEN_H / 2
DISP_Z0 = T - DISP_T

# chin / keys
KEY_Y = -55.0
KEY_X = {"Approve": 13.0, "Reject": -13.0}

# main board (in the chin)
PCB_Z0, PCB_T = 7.4, 1.0
PCB_TOP = PCB_Z0 + PCB_T

# battery: Adafruit #2011, 2000 mAh, 60 x 36 x 7
BAT = dict(w=36.0, h=60.0, t=7.0, x=8.0, y=2.0)

# back: an outer "skin" 2.6 mm thick split at half height.
#   upper half = fixed back plate (part of the chassis), lower half = kickstand flap
SKIN = 2.6                 # back skin thickness (z 0 .. SKIN)
FLOOR_T = 1.0              # inner floor of the chassis (z SKIN .. SKIN + FLOOR_T)
FLOOR_TOP = SKIN + FLOOR_T
HINGE_Y = 0.0              # the kickstand is literally the lower half of the back
AX_Z = SKIN / 2            # hinge axis runs along X through the middle of the skin
KR = SKIN / 2 - 0.05       # knuckle radius
FLAP_KN = [(-30.0, -10.3), (10.3, 30.0)]                          # knuckles on the kickstand
BODY_KN = [(-38.0, -30.6), (-9.7, 9.7), (30.6, 38.0)]             # knuckles on the chassis
SCREWS_TOP = [(-30.0, 61.0), (30.0, 61.0)]       # visible, tiny, top of the back
SCREWS_BOT = [(-30.0, -62.0), (30.0, -62.0)]     # hidden under the kickstand (like a Switch)


def rrect(w, l, h, r, x=0, y=0, z=0):
    s = cq.Workplane("XY").rect(w, l).extrude(h)
    if r > 0:
        s = s.edges("|Z").fillet(r)
    return s.translate((x, y, z))


def box(w, l, h, x, y, z, r=0.0):
    return rrect(w, l, h, r, x, y, z)


def cyl(d, h, x, y, z, axis="Z", sign=1):
    dv = {"Z": (0, 0, sign), "Y": (0, sign, 0), "X": (sign, 0, 0)}[axis]
    return cq.Workplane("XY").add(cq.Solid.makeCylinder(d / 2, h, cq.Vector(x, y, z), cq.Vector(*dv)))


parts = []


def add(name, shape, color, layer, explode, desc, opacity=1.0, metal=False):
    parts.append(dict(name=name, shape=shape, color=color, layer=layer,
                      explode=explode, desc=desc, opacity=opacity, metal=metal))



# ======================= SHELL (front + sides) =======================
ENV = rrect(W, H, T, R_PLAN).faces(">Z").edges().fillet(2.6).faces("<Z").edges().fillet(2.4)   # outer envelope


def zslab(z0, z1, y0=-200, y1=200):
    return box(300, y1 - y0, z1 - z0, 0, (y0 + y1) / 2, z0)


shell = ENV.intersect(zslab(SKIN, T + 1))
shell = shell.cut(rrect(W - 2 * WALL, H - 2 * WALL, T - FRONT_WALL - SKIN, R_PLAN - WALL, 0, 0, SKIN - 0.01))  # hollow, open at the back
shell = shell.cut(rrect(OPEN_W, OPEN_H, 5, 3.0, 0, DISP_Y, T - 3))                          # display window
shell = shell.cut(rrect(OPEN_W + 1.2, OPEN_H + 1.2, 0.6, 3.6, 0, DISP_Y, T - 0.6).edges("<Z").chamfer(0.55))  # soft bevel round the window
for nm, x in KEY_X.items():
    shell = shell.cut(cyl(12.2, 5, x, KEY_Y, T - 3))                                        # key holes
usb_slot = cq.Workplane("XY").box(6, 9.4, 3.6).edges("|X").fillet(1.6).translate((W / 2 - 1, KEY_Y, PCB_TOP + 1.58))
shell = shell.cut(usb_slot)                                                                  # USB-C slot
shell = shell.cut(cyl(1.0, 4, -22, -64, T - 3))                                              # mic hole
for x, y in SCREWS_TOP + SCREWS_BOT:                                                         # screw bosses (M2 heat-set inserts)
    top = PCB_Z0 if y < 0 else 9.2          # bottom bosses also hold the board up
    shell = shell.union(cyl(5.0, top - FLOOR_TOP, x, y, FLOOR_TOP).cut(cyl(3.2, 4.0, x, y, FLOOR_TOP)))
add("Front shell", shell, "#ecebe7", "shell", 0,
    "The main body: front face + all four sides in one piece. White SLA resin (PCBWay UTR-8360), sanded and clear-coated. "
    "Has the display window, two key holes, a USB-C slot on the right side, a tiny mic hole, and four screw bosses with M2 heat-set inserts (the bottom two also hold the board up).")

# ======================= DISPLAY =======================
disp = rrect(DISP_W, DISP_H, DISP_T, 2.0, 0, DISP_Y, DISP_Z0)
add("4.3in display + touch", disp, "#050607", "display", 30,
    "BuyDisplay ER-TFT043A1-7: 4.3\" IPS, 800x480, 24-bit RGB, with the capacitive touch panel + cover glass already bonded on. "
    "Outline 67.2 x 105.5 x 4.65 mm. Sits flush in the front window, held from behind by foam tape.")
add("Screen (active area)", rrect(ACT_W, ACT_H, 0.03, 0.5, 0, DISP_Y + 1.5, T + 0.005), "#0d1015", "display", 30,
    "The part of the panel that actually lights up: 53.9 x 95.0 mm.")
fpc = box(24, 6.2, 0.2, 0, DISP_Y - DISP_H / 2 - 2.8, DISP_Z0 - 0.9)
add("Display ribbon (FPC)", fpc, "#c48a2b", "display", 15,
    "40-pin 0.5 mm flex cable from the bottom of the display down into the connector on the main board.")

# ======================= MAIN BOARD =======================
pcb = rrect(W - 2 * WALL - 1.0, 24, PCB_T, R_PLAN - WALL - 0.5, 0, -H / 2 + WALL + 0.5 + 12, PCB_Z0)
add("Main board (PCB)", pcb, "#1f6f43", "board", 0,
    "Your custom 1.0 mm PCB made + assembled by PCBWay. Lives in the 'chin' under the screen. Carries the ESP32-S3, charger, regulator, backlight driver, USB-C, mic and two key switches.")
add("ESP32-S3-WROOM-1 module", box(25.5, 18, 3.1, -14.0, -54.5, PCB_Z0 - 3.1), "#c9ccd1", "board", -6,
    "The brain: WiFi + Bluetooth, 16 MB flash, 8 MB PSRAM. Mounted on the BACK of the board; its antenna end points left, away from the battery.", metal=True)
add("USB-C port", cq.Workplane("XY").box(7.35, 8.94, 3.16).edges("|X").fillet(1.45).translate((W / 2 - 4.1, KEY_Y, PCB_TOP + 1.58)), "#b8bcc2", "board", 0,
    "GCT USB4105 receptacle on the right edge. Charges the battery and flashes firmware.", metal=True)
add("FPC connector", box(26, 4.5, 1.2, 0, -44.0, PCB_TOP), "#2a2c30", "board", 0,
    "Hirose FH12-40S display connector.")
chips = box(3, 3, 1.1, 22, -46, PCB_TOP).union(box(3, 3, 1.1, 27, -46, PCB_TOP)).union(box(2.9, 1.6, 1.1, 22, -63, PCB_TOP))
add("Power chips", chips, "#2a2c30", "board", 0,
    "MCP73831 battery charger, AP2112K 3.3 V regulator and MP3302 backlight booster.")
sw = None
for nm, x in KEY_X.items():
    s = box(3.0, 2.5, 1.6, x, KEY_Y, PCB_TOP)
    sw = s if sw is None else sw.union(s)
add("Key switches (x2)", sw, "#e6e6e6", "board", 0, "Omron B3U-1000P tactile switches, one under each key. Short, crisp click.")
add("Microphone", box(3.5, 2.65, 1.0, -22, -64, PCB_TOP), "#b8bcc2", "board", 0,
    "ICS-43434 digital mic for 'Hold to talk' voice commands. Listens through the tiny hole in the front.", metal=True)

# ======================= KEYS =======================
def bar(x1, y1, x2, y2, w=1.0, h=1.0):
    import math
    L = math.hypot(x2 - x1, y2 - y1) + w
    a = math.degrees(math.atan2(y2 - y1, x2 - x1))
    return cq.Workplane("XY").center((x1 + x2) / 2, (y1 + y2) / 2).slot2D(L, w, a).extrude(h)


def icon(kind, x, y, z):
    if kind == "check":
        w = bar(-2.6, 0.1, -0.8, -1.8).union(bar(-0.8, -1.8, 2.8, 2.0))
    else:
        w = bar(-2.1, -2.1, 2.1, 2.1).union(bar(-2.1, 2.1, 2.1, -2.1))
    return w.translate((x, y, z))


for nm, x in KEY_X.items():
    zc = T - 2.8
    cap = cyl(11.6, 2.85, x, KEY_Y, zc).faces(">Z").edges().fillet(0.9)
    cap = cap.union(cyl(14.0, 0.9, x, KEY_Y, zc)).union(cyl(3.0, zc - PCB_TOP - 1.7, x, KEY_Y, PCB_TOP + 1.7))
    cap = cap.cut(icon("check" if nm == "Approve" else "cross", x, KEY_Y, T + 0.05 - 0.35))
    add(f"{nm} key", cap, "#f4f3f0", "keys", 22,
        ("Right key, engraved with a check mark: tells the agent YES. " if nm == "Approve" else "Left key, engraved with an X: tells the agent NO. ") +
        "SLA resin cap with a flange so it can't fall out, and a stem that presses the switch underneath.")

# ======================= BATTERY =======================
add("Battery 2000 mAh", rrect(BAT["w"], BAT["h"], BAT["t"], 1.0, BAT["x"], BAT["y"], FLOOR_TOP + 0.1), "#8f9399", "battery", -14,
    "Adafruit #2011 LiPo, 3.7 V 2000 mAh, 60 x 36 x 7 mm. Sits behind the screen.", metal=True)

# ======================= CHASSIS (upper back + inner floor) =======================
def xseg(x0, x1, solid):
    return solid.intersect(box(x1 - x0, 400, 400, (x0 + x1) / 2, 0, -100))


skin = ENV.intersect(zslab(0, SKIN))
axis_cyl = lambda r: cyl(2 * r, 200, -100, HINGE_Y, AX_Z, axis="X")

upper = skin.intersect(zslab(0, SKIN, HINGE_Y, 200))
for x0, x1 in FLAP_KN:                                   # relief where the kickstand's knuckles turn
    upper = upper.cut(xseg(x0 - 0.3, x1 + 0.3, axis_cyl(KR + 0.2)))
for x0, x1 in BODY_KN:                                   # chassis knuckles (rounded, reach just past the split)
    upper = upper.union(xseg(x0, x1, skin.intersect(axis_cyl(KR))))
floor = rrect(W - 2 * WALL - 0.3, H - 2 * WALL - 0.3, FLOOR_T, R_PLAN - WALL - 0.15, 0, 0, SKIN)
chassis = upper.union(floor)
for x, y in SCREWS_TOP:
    chassis = chassis.cut(cyl(2.4, 10, x, y, -1)).cut(cyl(4.2, 1.0, x, y, -0.01))
for x, y in SCREWS_BOT:
    chassis = chassis.cut(cyl(2.4, 10, x, y, -1))
chassis = chassis.cut(cyl(1.0, 80, -40, HINGE_Y, AX_Z, axis="X"))          # hinge pin hole
logo = cq.Workplane("XY").text("SurVibe", 7, 0.4, kind="bold", halign="center", valign="center").mirror("YZ").translate((0, 40, -0.01))
chassis = chassis.cut(logo)
add("Chassis + upper back", chassis, "#e4e3df", "back", -34,
    "One SLA resin part: the top half of the back (with 'SurVibe' engraved) plus a 1 mm inner floor the battery and board sit on. "
    "4x M2 screws hold it to the shell: two tiny ones at the top, two hidden under the kickstand.")

# ======================= KICKSTAND (Switch OLED style) =======================
flap = skin.intersect(zslab(0, SKIN, -200, HINGE_Y))
for x0, x1 in BODY_KN:                                   # relief where the chassis knuckles turn
    flap = flap.cut(xseg(x0 - 0.3, x1 + 0.3, axis_cyl(KR + 0.2)))
for x0, x1 in FLAP_KN:
    flap = flap.union(xseg(x0, x1, skin.intersect(axis_cyl(KR))))
flap = flap.cut(cyl(1.0, 80, -40, HINGE_Y, AX_Z, axis="X"))
for x, y in SCREWS_BOT:                                  # pockets for the hidden screw heads
    flap = flap.cut(cyl(4.6, 1.2, x, y, SKIN - 1.2))
flap = flap.cut(box(18, 2.2, 0.8, 0, -H / 2 + 6, -0.01, r=0.8))     # finger notch to pop it open
add("Kickstand (half the back)", flap, "#dcdbd7", "stand", -56,
    "Switch-OLED-style stand: it IS the lower half of the back, wrapping round the curved edges so it sits perfectly flush. "
    "Pull the little notch at the bottom and it swings out on a hidden full-width hinge; the friction pin holds any angle, up to nearly straight up.")
add("Hinge pin", cyl(1.0, 72, -36, HINGE_Y, AX_Z, axis="X"), "#b8bcc2", "stand", -56,
    "1 mm stainless rod through all five knuckles. It's a snug fit in the kickstand's knuckles, which gives the friction that holds the angle.", metal=True)
scr = None
for x, y in SCREWS_TOP:
    s_ = cyl(3.8, 0.9, x, y, 0.0).union(cyl(2.0, 6.0, x, y, 0.9))
    scr = s_ if scr is None else scr.union(s_)
for x, y in SCREWS_BOT:
    s_ = cyl(3.8, 0.9, x, y, SKIN - 0.9).union(cyl(2.0, 4.0, x, y, SKIN))
    scr = scr.union(s_)
add("M2 screws (2x 6 mm, 2x 4 mm)", scr, "#9a9ea4", "back", -34,
    "Two M2x6 at the top of the back, two M2x4 hidden under the kickstand. They thread into heat-set inserts in the shell.", metal=True)

# ======================= EXPORT =======================
if __name__ == "__main__":
    assy = cq.Assembly(name="SurVibe")
    for p in parts:
        c = p["color"].lstrip("#")
        rgb = tuple(int(c[i:i + 2], 16) / 255 for i in (0, 2, 4))
        safe = "".join(ch if ch.isalnum() else "_" for ch in p["name"]).strip("_")
        assy.add(p["shape"], name=safe, color=cq.Color(*rgb, p["opacity"]))
        cq.exporters.export(p["shape"], f"{OUT}/step/parts/{safe}.step")
    assy.save(f"{OUT}/step/SurVibe_Monolith_assembly.step")
    out = []
    for p in parts:
        verts, tris = [], []
        for s in p["shape"].vals():
            v, t = s.tessellate(0.05, 0.3)
            off = len(verts)
            verts += [(round(a.x, 3), round(a.y, 3), round(a.z, 3)) for a in v]
            tris += [(a + off, b + off, c + off) for a, b, c in t]
        bb = cq.Compound.makeCompound(p["shape"].vals()).BoundingBox()
        out.append(dict(name=p["name"], color=p["color"], layer=p["layer"], explode=p["explode"], desc=p["desc"],
                        opacity=p["opacity"], metal=p["metal"],
                        bbox=[bb.xmin, bb.ymin, bb.zmin, bb.xmax, bb.ymax, bb.zmax],
                        v=[c for xyz in verts for c in xyz], t=[i for tri in tris for i in tri]))
    json.dump(out, open(f"{OUT}/parts.json", "w"), separators=(",", ":"))
    print("parts:", len(parts))
