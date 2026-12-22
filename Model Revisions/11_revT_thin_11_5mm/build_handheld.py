"""SurVibe Handheld rev T ("Thin"): 11.5 mm thick, OG-iPhone style.
Aluminium unibody with an aluminium top section above the screen (battery + Control Board + camera),
a colour-matched resin band over the Wi-Fi antenna, and the whole back below the top section is the kickstand.
Board: Waveshare ESP32-P4-WIFI6-Touch-LCD-4.3-C (portrait). Units mm. X right, Y up, Z thickness (back = 0, glass = +Z)."""
import json, os
import cadquery as cq

OUT = os.path.dirname(os.path.abspath(__file__))

# ---- Waveshare module: listed as 114.3 x 66.8 x 9.9 mm overall (Amazon). Split is estimated; total is what matters.
GW, GH, GT = 66.8, 114.4, 4.3          # glass + bonded LCD
AW, AH = 56.96, 94.40
BW, BH, BT = 60.0, 102.5, 1.6
GAP, CHIPS = 0.5, 3.5                  # 40-pin header snipped flush with the tallest parts
MOD = GT + GAP + BT + CHIPS            # 9.9
# ---- back stack
SKIN = 1.2                             # aluminium back = kickstand
FILM = 0.25                            # insulating polycarbonate sheet over the board's back
AIR = 0.15
T = round(SKIN + FILM + AIR + MOD, 2)  # 11.5
Z_CHIP0 = SKIN + FILM + AIR
Z_PCB0 = Z_CHIP0 + CHIPS
Z_GLASS0 = T - GT
# ---- plan
W, WALL, R_PLAN = 72.0, 1.8, 7.0
FRONT = 1.0                            # front skin of the top section
BOTF = 4.5
BAT = dict(w=30.0, h=32.0, t=8.0)      # 803030 LiPo, 700 mAh, 8.0 x 30 x 32 mm incl. protection PCB
HINGE_ZONE = 3.4                       # hinge + rib between the screen and the top section
TOP_SEC = HINGE_ZONE + BAT["h"] + 0.2 + WALL + 2.4
H = round(BOTF + GH + TOP_SEC, 1)      # ~156
YB = -H / 2
GLASS_Y = YB + BOTF + GH / 2
Y_GT = YB + BOTF + GH                  # glass top edge = start of the aluminium top section
BOARD_TOP = Y_GT - 10.7                # board's antenna edge (ESP32-C6), 10.7 mm in from the glass top
BOARD_Y = BOARD_TOP - BH / 2
ANT = dict(x=20.0, y=BOARD_TOP - 4.0, w=14.0, h=6.0)
CAP_Y = ANT["y"] - ANT["h"] / 2 - 10.0  # resin band starts 10 mm below the antenna
# ---- hinge (lives inside the top section, where there's depth)
HINGE_Y, AX_Z, KR, PIN_D = Y_GT + 1.6, 1.6, 1.5, 1.2
FLAP_KN = [(-24.0, -8.3), (8.3, 24.0)]
BODY_KN = [(-34.0, -24.6), (-7.7, 7.7), (24.6, 34.0)]
OPEN = 30.0
# ---- top section contents
IN_X0, IN_X1 = -W / 2 + WALL, W / 2 - WALL
TS_Y0 = Y_GT + HINGE_ZONE              # contents start here
TOP_IN = H / 2 - WALL                  # top inner wall
BATX = (IN_X1 - 0.8 - BAT["w"], IN_X1 - 0.8)
CAMB = dict(w=25.0, h=24.0, x=BATX[0] - 0.5 - 12.5, y=TOP_IN - 0.3 - 12.0)
CB = dict(w=11.0, h=30.0, x=IN_X0 + 0.8 + 5.5, y=TS_Y0 + 0.2 + 15.0, z0=3.4, t=0.8)
LRA = dict(x=CAMB["x"], y=TS_Y0 + 4.2, d=8.0, t=3.2)
KEY_Z = CB["z0"] + CB["t"] + 1.6
SIDE_KEYS = {"Volume up": CB["y"] + 9.5, "Volume down": CB["y"] + 0.5, "Action": CB["y"] - 8.0}
KEY_L = {"Volume up": 7.0, "Volume down": 7.0, "Action": 5.0}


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
    return box(400, y1 - y0, z1 - z0, 0, (y0 + y1) / 2, z0)


def xseg(x0, x1, solid):
    return solid.intersect(box(x1 - x0, 600, 600, (x0 + x1) / 2, 0, -300))


def hcyl(r):
    return cyl(2 * r, 300, -150, HINGE_Y, AX_Z, axis="X")


parts = []


def add(name, shape, color, layer, explode, desc, opacity=1.0, metal=False):
    parts.append(dict(name=name, shape=shape, color=color, layer=layer, explode=explode, desc=desc, opacity=opacity, metal=metal))


ENV = rrect(W, H, T, R_PLAN).faces(">Z").edges().fillet(2.0).faces("<Z").edges().fillet(3.5)

# ---------------- unibody (one aluminium piece)
cav_screen = rrect(IN_X1 - IN_X0, H - 2 * WALL, Z_GLASS0 - SKIN + 0.01, R_PLAN - WALL, 0, 0, SKIN)
cav_top = box(IN_X1 - IN_X0, TOP_IN - Y_GT, T - FRONT - SKIN, 0, (TOP_IN + Y_GT) / 2, SKIN).intersect(rrect(IN_X1 - IN_X0, H - 2 * WALL, T, R_PLAN - WALL, 0, 0, 0))
glass_pocket = rrect(GW + 0.3, GH + 0.3, GT + 1, 3.2, 0, GLASS_Y, Z_GLASS0)
body = ENV.intersect(zslab(SKIN, T + 1)).cut(cav_screen).cut(cav_top).cut(glass_pocket)
# fixed back skin of the top section + hinge rib + body knuckles
top_back = ENV.intersect(zslab(0, SKIN + 0.01, HINGE_Y, 300)).cut(hcyl(KR + 0.4))
rib = box(IN_X1 - IN_X0, HINGE_ZONE - 0.1, T - FRONT - 3.3 + 0.01, 0, Y_GT + (HINGE_ZONE - 0.1) / 2 + 0.05, 3.3)
rib = xseg(-36, -24.6, rib).union(xseg(-7.7, 7.7, rib)).union(xseg(24.6, 36, rib))   # 3 blocks; gaps = cable channels
body = body.union(top_back).union(rib)
for x0, x1 in BODY_KN:
    kn = xseg(x0, x1, hcyl(KR).union(box(300, 1.0, 1.9, 0, HINGE_Y, AX_Z)))
    body = body.union(kn)
body = body.cut(cyl(PIN_D, 300, -150, HINGE_Y, AX_Z, axis="X"))
# openings
for x in (-8.6, 8.6):    # USB-C x2, bottom edge
    body = body.cut(cq.Workplane("XY").box(9.6, 8, 3.8).edges("|Y").fillet(1.7).translate((x, YB + 1, Z_PCB0 - 1.6)))
for x in (-25.0, 25.0):  # mics
    body = body.cut(cyl(1.0, 6, x, YB - 1, Z_PCB0 - 1.0, axis="Y"))
for nm, y in SIDE_KEYS.items():
    body = body.cut(cq.Workplane("XY").box(6, KEY_L[nm] + 0.6, 3.4).edges("|X").fillet(1.6).translate((-W / 2, y, KEY_Z)))
body = body.cut(cyl(9.6, 10, CAMB["x"], CAMB["y"], -1))           # camera window
add("Aluminum unibody", body, "#5f6266", "body", 0,
    "One piece of bead-blasted, space-grey anodised aluminium: the frame around the glass, all four sides, and the top section above the screen "
    "(front, back and sides) that holds the battery, Control Board and camera. USB-C x2 and the mics on the bottom edge; three keys on the upper-left side "
    "like the 2007 iPhone. The hinge knuckles hang off an internal rib so they can be big and strong.", metal=True)

# ---------------- screen + Waveshare module
add("4.3in screen (glass + LCD)", rrect(GW, GH, GT, 3.0, 0, GLASS_Y, Z_GLASS0), "#050607", "board", 30,
    "Waveshare ESP32-P4-WIFI6-Touch-LCD-4.3-C front: 4.3\" IPS 480x800 portrait, optical bonding, toughened glass.")
add("Screen (active area)", rrect(AW, AH, 0.03, 0.5, 0, GLASS_Y, T + 0.005), "#0d1015", "board", 30, "Lit area 56.96 x 94.40 mm.")
add("Waveshare ESP32-P4 board", rrect(BW, BH, BT, 1.0, 0, BOARD_Y, Z_PCB0), "#1f4f8f", "board", 16,
    "ESP32-P4 + ESP32-C6 (Wi-Fi 6/BLE 5), 32 MB PSRAM, audio + dual mics, battery charger, camera connector. "
    "Whole module is listed at 9.9 mm thick; the 40-pin header is snipped flush.")
chipbox = box(BW - 10, BH - 11, CHIPS - 0.1, 0, BOARD_Y + 2.5, Z_CHIP0 + 0.05)
chipbox = chipbox.cut(box(16, 9, 30, ANT["x"], ANT["y"], -5))
add("Board chips", chipbox, "#3a3d42", "board", 16, "Chips, SD slot and connectors on the back of the board (≤3.5 mm).")
add("Wi-Fi antenna (ESP32-C6)", box(ANT["w"], ANT["h"], 1.0, ANT["x"], ANT["y"], Z_CHIP0 + 2.0), "#e1b23a", "board", 16,
    "The board's printed Wi-Fi/Bluetooth antenna. Behind it is the resin band, and the aluminium top section starts 10.7 mm above it.")
usb = None
for x in (-8.6, 8.6):
    u = cq.Workplane("XY").box(8.94, 7.35, 3.2).edges("|Y").fillet(1.45).translate((x, BOARD_Y - BH / 2 + 3.2, Z_PCB0 - 1.6))
    usb = u if usb is None else usb.union(u)
add("USB-C ports (x2)", usb, "#b8bcc2", "board", 16, "Charge + program, and USB OTG. Both face out of the bottom edge.", metal=True)
add("Insulating sheet", rrect(IN_X1 - IN_X0 - 0.6, Y_GT - (YB + WALL) - 0.4, FILM, R_PLAN - WALL - 0.3, 0, (Y_GT + YB + WALL) / 2, SKIN), "#2b2d31", "board", 6,
    "0.25 mm black polycarbonate sheet glued to the frame: covers the back of the board when the kickstand is open.")

# ---------------- top section contents
add("OV5647 camera", box(CAMB["w"], CAMB["h"], 1.0, CAMB["x"], CAMB["y"], 6.2).union(box(8.5, 8.5, 6.2 - SKIN - 0.1, CAMB["x"], CAMB["y"], SKIN + 0.1))
    .union(cyl(7.0, SKIN + 0.2, CAMB["x"], CAMB["y"], 0.0)), "#2a2c30", "board", -10,
    "5 MP OV5647 rear camera (comes with the -C board), top-left on the back like the 2007 iPhone. Its ribbon runs down to the board's camera connector.")
add("Battery 700 mAh", rrect(BAT["w"], BAT["h"], BAT["t"], 1.0, (BATX[0] + BATX[1]) / 2, TS_Y0 + 0.1 + BAT["h"] / 2, SKIN + 0.15), "#8f9399", "battery", -10,
    "803030 LiPo, 8.0 x 30 x 32 mm, 700 mAh, JST-PH plug. Lives in the top section, 10+ mm away from the Wi-Fi antenna.", metal=True)
add("SurVibe Control Board (your PCB)", rrect(CB["w"], CB["h"], CB["t"], 1.5, CB["x"], CB["y"], CB["z0"]), "#1f6f43", "control", -6,
    "Your custom PCB (11 x 30 mm): DRV2605L haptic driver, MAX17048 fuel gauge (exact battery %), and the three side buttons. Talks to the P4 over its own I2C bus.")
add("Control chips", box(5.5, 16, 1.2, CB["x"] + 2.2, CB["y"], CB["z0"] + CB["t"]), "#2a2c30", "control", -6, "DRV2605L + MAX17048 + 8-pin JST-SH link.")
add("Haptic motor (LRA)", cyl(LRA["d"], LRA["t"], LRA["x"], LRA["y"], SKIN + 0.1), "#9a9ea4", "control", -6,
    "Vybronics VG0832012 8 x 3.2 mm LRA, under the camera: the tap you feel when an agent needs you.", metal=True)
sw = None
for nm, y in SIDE_KEYS.items():
    s = box(2.9, 5.5, 3.5, IN_X0 + 0.8 + 1.45 + 0.3, y, CB["z0"] + CB["t"])
    sw = s if sw is None else sw.union(s)
add("Side switches (x3)", sw, "#e6e6e6", "control", -6, "Panasonic EVQ-P7A right-angle switches on the Control Board's edge.")
for nm, y in SIDE_KEYS.items():
    L = KEY_L[nm]
    k = cq.Workplane("XY").box(2.6, L, 2.8).edges("|X").fillet(1.3).translate((-W / 2 + 0.4, y, KEY_Z))
    k = k.union(box(0.6, L + 2.0, 3.0, IN_X0 + 0.3, y, KEY_Z - 1.5))
    add(f"{nm} key", k, "#5f6266", "control", -6, {"Volume up": "Volume up.", "Volume down": "Volume down.", "Action": "Action key: hold to talk to your agent."}[nm], metal=True)

# ---------------- kickstand = whole back below the top section (resin band + aluminium plate, bonded)
flap = ENV.intersect(zslab(0, SKIN, -300, HINGE_Y))
for x0, x1 in BODY_KN:
    flap = flap.cut(xseg(x0 - 0.3, x1 + 0.3, hcyl(KR + 0.2)))
band = flap.intersect(zslab(-1, 5, CAP_Y, 300))
for x0, x1 in FLAP_KN:
    band = band.union(xseg(x0, x1, hcyl(KR)))
band = band.cut(cyl(PIN_D, 300, -150, HINGE_Y, AX_Z, axis="X"))
plate = flap.intersect(zslab(-1, 5, -300, CAP_Y))
plate = plate.cut(box(16, 2.0, 0.6, 0, YB + 5, -0.01, r=0.8))
plate = plate.cut(cq.Workplane("XY").text("Made by Anirudh Suresh", 3.6, 0.3, kind="bold", halign="center", valign="center").translate((0, YB + 40, SKIN - 0.3)))
add("Resin antenna band", band, "#d97757", "stand", -30,
    "Claude-orange resin (#D97757): a little nod to who this device is for. It's the top part of the kickstand and sits right behind the Wi-Fi antenna "
    "(like the plastic strip on the 2007 iPhone). Its knuckles take the hinge pin.")
add("Aluminum kickstand (whole back)", plate, "#5f6266", "stand", -30,
    "1.2 mm aluminium plate bonded to the resin band: together they're the whole back below the top section. Pull the notch at the bottom and it swings "
    "out ~30°. Easter egg: 'Made by Anirudh Suresh' engraved inside.", metal=True)
add("Hinge pin", cyl(PIN_D - 0.05, 66, -33, HINGE_Y, AX_Z, axis="X"), "#9a9ea4", "stand", -30,
    "1.2 mm stainless rod through 5 knuckles; snug fit = friction that holds the angle.", metal=True)


def posed(p, open_):
    if p["layer"] == "stand" and open_:
        return p["shape"].rotate((0, HINGE_Y, AX_Z), (1, HINGE_Y, AX_Z), OPEN)
    return p["shape"]


if __name__ == "__main__":
    import shutil
    R = f"{OUT}/handheld_out"
    shutil.rmtree(R, ignore_errors=True)
    os.makedirs(f"{R}/step/parts", exist_ok=True); os.makedirs(f"{R}/stl/parts", exist_ok=True)
    assy = cq.Assembly(name="SurVibe_Handheld"); allp, out = [], []
    for p in parts:
        c = p["color"].lstrip("#"); rgb = tuple(int(c[i:i + 2], 16) / 255 for i in (0, 2, 4))
        safe = "".join(ch if ch.isalnum() else "_" for ch in p["name"]).strip("_")
        sh = p["shape"]
        assy.add(sh, name=safe, color=cq.Color(*rgb, p["opacity"]))
        cq.exporters.export(sh, f"{R}/step/parts/{safe}.step")
        cq.exporters.export(sh, f"{R}/stl/parts/{safe}.stl", tolerance=0.02, angularTolerance=0.15)
        allp += sh.vals()
        verts, tris = [], []
        for s in sh.vals():
            v, t = s.tessellate(0.05, 0.3); off = len(verts)
            verts += [(round(a.x, 3), round(a.y, 3), round(a.z, 3)) for a in v]
            tris += [(a + off, b + off, c + off) for a, b, c in t]
        bb = cq.Compound.makeCompound(sh.vals()).BoundingBox()
        out.append(dict(name=p["name"], color=p["color"], layer=p["layer"], explode=p["explode"], desc=p["desc"], opacity=p["opacity"], metal=p["metal"],
                        bbox=[bb.xmin, bb.ymin, bb.zmin, bb.xmax, bb.ymax, bb.zmax], v=[c for xyz in verts for c in xyz], t=[i for tri in tris for i in tri]))
    assy.save(f"{R}/step/SurVibe_Handheld.step")
    cq.exporters.export(cq.Compound.makeCompound(allp), f"{R}/stl/SurVibe_Handheld_whole.stl", tolerance=0.02, angularTolerance=0.15)
    shutil.copy(__file__, f"{R}/step/")
    os.makedirs(f"{OUT}/viewer_handheld", exist_ok=True)
    json.dump(out, open(f"{OUT}/viewer_handheld/parts.json", "w"), separators=(",", ":"))
    json.dump(dict(AXY=HINGE_Y, AXZ=AX_Z, OPEN=OPEN, W=W, H=H, T=T), open(f"{OUT}/viewer_handheld/dims.json", "w"))
    print("exported", len(parts), "size", W, H, T)
