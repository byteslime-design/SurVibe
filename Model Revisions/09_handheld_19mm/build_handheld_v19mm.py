"""SurVibe Handheld: OG-iPhone-style aluminum unibody, light-grey resin antenna cap on top,
the whole aluminum back below the cap is the kickstand. Board: Waveshare ESP32-P4-WIFI6-Touch-LCD-4.3-C (portrait).
Units mm. X right, Y up (top), Z thickness (back = 0, screen = +Z)."""
import json, os, math
import cadquery as cq

OUT = os.path.dirname(os.path.abspath(__file__))

# ---- Waveshare board (outline drawing; thicknesses estimated)
GW, GH, GT = 66.8, 114.4, 5.0
AW, AH = 56.96, 94.40
BW, BH, BT = 60.0, 102.5, 1.6
GAP, CHIPS = 1.5, 3.0                 # 40-pin header snipped short
# ---- body
W = 72.0
TOPF, BOTF = 4.5, 4.5
H = GH + TOPF + BOTF                  # 123.4
SKIN, FLOOR = 2.0, 0.8                # kickstand plate thickness, unibody floor
BAT = dict(w=34.0, h=62.0, t=5.0, x=8.0, y=-14.0)     # Adafruit #258 1200 mAh (≈34 x 62 x 5)
Z_BAT0 = SKIN + FLOOR + 0.1
T = round(Z_BAT0 + BAT["t"] + 0.2 + CHIPS + BT + GAP + GT, 2)   # ~19.2
R_PLAN, WALL = 11.0, 1.8
GLASS_Y = (BOTF - TOPF) / 2
Z_GLASS0 = T - GT
Z_PCB0 = Z_GLASS0 - GAP - BT
Z_CHIP0 = Z_PCB0 - CHIPS
BOARD_TOP = GLASS_Y + GH / 2 - 10.7   # antenna (ESP32-C6) edge of the board, ~10.7 mm in from the glass top
BOARD_Y = BOARD_TOP - BH / 2
CAP_H = 34.0
CAP_Y = H / 2 - CAP_H                 # seam between resin cap and aluminium
HINGE_Y, AX_Z, KR = CAP_Y, SKIN / 2, SKIN / 2 - 0.05
FLAP_KN = [(-24.0, -8.3), (8.3, 24.0)]
BODY_KN = [(-36.0, -24.6), (-7.7, 7.7), (24.6, 36.0)]
OPEN = 30.0
POSTS = [(-24.75, BOARD_TOP - 5.0), (24.75, BOARD_TOP - 5.0), (-24.75, BOARD_Y - BH / 2 + 5.0), (24.75, BOARD_Y - BH / 2 + 5.0)]
CAM = dict(x=-2.0, y=H / 2 - 15.0)
CB = dict(x=-21.0, y=10.0, w=20.0, h=40.0, z0=3.6, t=0.8)      # control board
SIDE_KEYS = {"Volume up": 23.5, "Volume down": 11.0, "Action": -2.0}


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


parts = []


def add(name, shape, color, layer, explode, desc, opacity=1.0, metal=False):
    parts.append(dict(name=name, shape=shape, color=color, layer=layer, explode=explode, desc=desc, opacity=opacity, metal=metal))


ENV = rrect(W, H, T, R_PLAN).faces(">Z").edges().fillet(2.0).faces("<Z").edges().fillet(4.0)    # soft OG-iPhone back curve
cavity = rrect(W - 2 * WALL, H - 2 * WALL, Z_GLASS0 - (SKIN + FLOOR) + 0.01, R_PLAN - WALL, 0, 0, SKIN + FLOOR)
glass_pocket = rrect(GW + 0.3, GH + 0.3, GT + 1, 3.2, 0, GLASS_Y, Z_GLASS0)
body = ENV.intersect(zslab(SKIN, T + 1)).cut(cavity).cut(glass_pocket)
for x, y in POSTS:
    body = body.union(cyl(5.0, Z_PCB0 - (SKIN + FLOOR) - 0.01, x, y, SKIN + FLOOR))
# openings
for x in (-8.6, 8.6):    # USB-C x2 on the bottom edge
    body = body.cut(cq.Workplane("XY").box(9.6, 8, 3.8).edges("|Y").fillet(1.7).translate((x, -H / 2 + 1, Z_PCB0 - 1.6)))
for x in (-25.0, 25.0):  # mic holes (board's MIC1 / MIC2)
    body = body.cut(cyl(1.0, 6, x, -H / 2 - 1, Z_PCB0 - 1.0, axis="Y"))
for nm, y in SIDE_KEYS.items():
    body = body.cut(cq.Workplane("XY").box(6, 9.6 if nm != "Action" else 6.6, 3.4).edges("|X").fillet(1.6).translate((-W / 2, y, CB["z0"] + CB["t"] + 1.6)))
cap = body.intersect(zslab(-1, T + 1, CAP_Y, 300))
uni = body.intersect(zslab(-1, T + 1, -300, CAP_Y))
# cap back wall (the cap owns the back skin above the seam) + camera window
cap_back = ENV.intersect(zslab(0, SKIN + 0.01, HINGE_Y, 300))
for x0, x1 in FLAP_KN:
    cap_back = cap_back.cut(xseg(x0 - 0.3, x1 + 0.3, cyl(2 * (KR + 0.2), 300, -150, HINGE_Y, AX_Z, axis="X")))
for x0, x1 in BODY_KN:
    cap_back = cap_back.union(xseg(x0, x1, ENV.intersect(cyl(2 * KR, 300, -150, HINGE_Y, AX_Z, axis="X"))))
cap = cap.union(cap_back).union(ENV.intersect(box(W, CAP_H, FLOOR, 0, CAP_Y + CAP_H / 2, SKIN)))
cap = cap.cut(cyl(9.6, 10, CAM["x"], CAM["y"], -1)).cut(cyl(1.0, 90, -45, HINGE_Y, AX_Z, axis="X"))
cap = cap.cut(cavity.intersect(zslab(SKIN + FLOOR, T, CAP_Y, 300)))
uni = uni.union(ENV.intersect(box(W, CAP_Y + H / 2, FLOOR, 0, (CAP_Y - H / 2) / 2, SKIN)).cut(cavity))
add("Aluminum unibody", uni, "#c9ccd0", "body", 0,
    "One piece of bead-blasted, light-grey anodised aluminium: front frame around the glass, all four sides and an inner floor. "
    "USB-C x2 and the mics on the bottom edge, three side keys on the left. It stops at the cap so Wi-Fi isn't blocked.", metal=True)
add("Resin antenna cap", cap, "#c4c7cb", "cap", 0,
    "Light-grey SLA resin cap, colour-matched to the aluminium (like the OG iPhone's antenna cap). The ESP32-C6 Wi-Fi antenna sits right under it, "
    "and the camera looks out through it. The kickstand hinge knuckles are part of the cap.")

add("4.3in screen (glass + LCD)", rrect(GW, GH, GT, 3.0, 0, GLASS_Y, Z_GLASS0), "#050607", "board", 30,
    "Waveshare ESP32-P4-WIFI6-Touch-LCD-4.3-C front: 4.3\" IPS 480x800 portrait, optical bonding, toughened glass, even bezels.")
add("Screen (active area)", rrect(AW, AH, 0.03, 0.5, 0, GLASS_Y, T + 0.005), "#0d1015", "board", 30, "Lit area 56.96 x 94.40 mm.")
add("Waveshare ESP32-P4 board", rrect(BW, BH, BT, 1.0, 0, BOARD_Y, Z_PCB0), "#1f4f8f", "board", 16,
    "ESP32-P4 + ESP32-C6 (Wi-Fi 6/BLE 5), 32 MB PSRAM, ES8311/ES7210 audio + dual mics, battery charger, camera connector. Header snipped short.")
chipbox = box(BW - 10, BH - 11, CHIPS - 0.1, 0, BOARD_Y + 2.5, Z_CHIP0 + 0.05)
for x, y in POSTS:
    chipbox = chipbox.cut(cyl(6.4, 10, x, y, 0))
chipbox = chipbox.cut(box(16, 9, 30, 20.0, BOARD_TOP - 4.0, -5))      # antenna keep-out: no chips under the antenna
add("Board chips", chipbox, "#3a3d42", "board", 16, "Chips, SD slot and connectors (≤3 mm).")
add("Wi-Fi antenna (ESP32-C6)", box(14, 6, 1.0, 20.0, BOARD_TOP - 4.0, Z_CHIP0 + 2.0), "#e1b23a", "board", 16,
    "The board's printed Wi-Fi/Bluetooth antenna. It sits under the resin cap with ~6 mm clearance from the aluminium seam.")
usb = None
for x in (-8.6, 8.6):
    u = cq.Workplane("XY").box(8.94, 7.35, 3.2).edges("|Y").fillet(1.45).translate((x, BOARD_Y - BH / 2 + 3.2, Z_PCB0 - 1.6))
    usb = u if usb is None else usb.union(u)
add("USB-C ports (x2)", usb, "#b8bcc2", "board", 16, "Charge + program, and USB OTG. Both face out of the bottom edge.", metal=True)
add("OV5647 camera", box(25, 24, 1.0, CAM["x"], CAM["y"], 6.0).union(cyl(8.0, 6.0 - 0.3, CAM["x"], CAM["y"], 0.3)), "#2a2c30", "board", -10,
    "5 MP OV5647 rear camera (included with the -C board). Looks out of the back of the resin cap; its ribbon plugs into the board's camera connector.")
add("Battery 1200 mAh", rrect(BAT["w"], BAT["h"], BAT["t"], 1.5, BAT["x"], BAT["y"], Z_BAT0), "#8f9399", "battery", -10,
    "Thin LiPo (Adafruit #258, ~34 x 62 x 5 mm) behind the board. Needs a 1.25 mm plug adapter for the board's MX1.25 battery header.", metal=True)

cb = rrect(CB["w"], CB["h"], CB["t"], 2.0, CB["x"], CB["y"], CB["z0"])
add("SurVibe Control Board (your PCB)", cb, "#1f6f43", "control", -6,
    "Your custom PCB: DRV2605L haptic driver + LRA motor (taptic clicks), MAX17048 fuel gauge (exact battery %), and three side buttons. Talks to the P4 over I2C.")
add("Control chips", box(10, 14, 1.2, CB["x"] + 2, CB["y"] + 10, CB["z0"] + CB["t"]), "#2a2c30", "control", -6, "DRV2605L + MAX17048 + ESD protection.")
add("Haptic motor (LRA)", cyl(8.0, 3.2, CB["x"], CB["y"] - 28.0, 2.9), "#9a9ea4", "control", -6, "Vybronics VG0832012 8 x 3.2 mm LRA, beside the board on 2 wires: the tap you feel when an agent needs you.", metal=True)
sw = None
for nm, y in SIDE_KEYS.items():
    s = box(3.5, 6.0, 3.0, -W / 2 + WALL + 2.75, y, CB["z0"] + CB["t"])
    sw = s if sw is None else sw.union(s)
add("Side switches (x3)", sw, "#e6e6e6", "control", -6, "Right-angle tactile switches on the board's edge.")
for nm, y in SIDE_KEYS.items():
    L = 9.0 if nm != "Action" else 6.0
    k = cq.Workplane("XY").box(2.6, L, 2.8).edges("|X").fillet(1.3).translate((-W / 2 + 0.4, y, CB["z0"] + CB["t"] + 1.6))
    k = k.union(box(0.8, L + 2.4, 3.2, -W / 2 + WALL + 0.45, y, CB["z0"] + CB["t"] + 1.6 - 1.6))
    add(f"{nm} key", k, "#c9ccd0", "control", -6, {"Volume up": "Volume up.", "Volume down": "Volume down.", "Action": "Action key: hold to talk to your agent (uses the board's mics)."}[nm], metal=True)

flap = ENV.intersect(zslab(0, SKIN, -300, HINGE_Y))
for x0, x1 in BODY_KN:
    flap = flap.cut(xseg(x0 - 0.3, x1 + 0.3, cyl(2 * (KR + 0.2), 300, -150, HINGE_Y, AX_Z, axis="X")))
for x0, x1 in FLAP_KN:
    flap = flap.union(xseg(x0, x1, ENV.intersect(cyl(2 * KR, 300, -150, HINGE_Y, AX_Z, axis="X"))))
flap = flap.cut(cyl(1.0, 90, -45, HINGE_Y, AX_Z, axis="X"))
flap = flap.cut(box(16, 2.0, 0.7, 0, -H / 2 + 5, -0.01, r=0.8))
flap = flap.cut(cq.Workplane("XY").text("Made by Anirudh Suresh", 3.6, 0.3, kind="bold", halign="center", valign="center").translate((0, -20, SKIN - 0.3)))
add("Aluminum kickstand (whole back)", flap, "#c9ccd0", "stand", -30,
    "The entire aluminium back below the cap. Pull the notch at the bottom and it swings out on a hidden full-width hinge; ~30° open stands it almost upright. "
    "Easter egg: 'Made by Anirudh Suresh' is engraved on its inside face.", metal=True)
add("Hinge pin", cyl(1.0, 64, -32, HINGE_Y, AX_Z, axis="X"), "#9a9ea4", "stand", -30, "1 mm stainless rod through the 5 knuckles; snug fit = friction that holds the angle.", metal=True)


def posed(p, open_):
    if p["layer"] == "stand" and open_:
        return p["shape"].rotate((0, HINGE_Y, AX_Z), (1, HINGE_Y, AX_Z), OPEN)
    return p["shape"]


if __name__ == "__main__":
    import shutil
    R = f"{OUT}/handheld_out"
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
    print("exported", len(parts), "size", W, round(H, 1), T)
