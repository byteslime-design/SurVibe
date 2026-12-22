"""SurVibe rev X mock layouts: custom mainboard, bare 4.3in MIPI panel, under 10 mm. Units mm, Z back=0."""
import json, os
import cadquery as cq
OUT = os.path.dirname(os.path.abspath(__file__))
PW, PH, PT = 63.0, 104.9, 5.89          # Focus LCDs E43GB-I-MW800-CB (panel + touch)
AW, AH = 56.16, 93.6
BACK, LAYER = 1.0, 3.0
FLAP, SHEET = 0.8, 0.2                  # 0.8 mm kickstand + 0.2 mm black inner sheet = 1.0 mm back
FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts", "BagelFatOne-Regular.ttf")
T = round(BACK + LAYER + PT, 2)         # 9.89
FR = 2.2
W, H, R = PW + 0.2 + 2 * FR, PH + 0.2 + 2 * FR, 7.0
Z0, ZP = BACK + 0.05, BACK + LAYER      # layer floor, panel back
AL, OR = "#5f6266", "#d97757"

def box(w, l, h, x, y, z, r=0.0):
    s = cq.Workplane("XY").rect(w, l).extrude(h)
    if r > 0: s = s.edges("|Z").fillet(r)
    return s.translate((x, y, z))
def cyl(d, h, x, y, z, axis="Z"):
    dv = {"Z": (0, 0, 1), "X": (1, 0, 0)}[axis]
    return cq.Workplane("XY").add(cq.Solid.makeCylinder(d / 2, h, cq.Vector(x, y, z), cq.Vector(*dv)))
def yslab(y0, y1, z0=-5, z1=20): return box(400, y1 - y0, z1 - z0, 0, (y0 + y1) / 2, z0)

ENV = box(W, H, T, 0, 0, 0, R).faces(">Z").edges().fillet(1.5).faces("<Z").edges().fillet(2.5)
CAV = box(PW + 0.2, PH + 0.2, T + 1, 0, 0, BACK, 2.2)
CAVS = box(PW + 0.2, PH + 0.2, T + 1, 0, 0, FLAP, 2.2)   # sheet opening

def build(v):
    P = []
    def add(n, s, c, layer, ex, d, metal=False, op=1.0):
        P.append(dict(name=n, shape=s, color=c, layer=layer, explode=ex, desc=d, metal=metal, opacity=op))
    ring = ENV.intersect(box(400, 400, T + 1 - FLAP, 0, 0, FLAP)).cut(CAVS)
    back = ENV.intersect(box(400, 400, BACK, 0, 0, 0))
    # --- layout per variant
    if v == "A":   # Orange top cap (OG iPhone flipped), board bottom, battery middle
        capy = H / 2 - 13.0
        hinge = capy
        board = dict(x=0, y=-PH / 2 + 15.5, w=PW - 1, h=30)
        bat = dict(x=0, y=board["y"] + 15 + 1.5 + 30.5, w=56, h=60)
        cam = (-20.0, H / 2 - 7.0); ant = (12.0, H / 2 - 6.0, 34, 6)
        sd_side, keys_y = -1, board["y"]
        fixed_or = ENV.intersect(yslab(capy, 300)).cut(CAV.intersect(yslab(capy, 300, BACK, 99)))
        ring = ring.intersect(yslab(-300, capy))
        back_fixed = None
        flap = back.intersect(yslab(-300, hinge)).intersect(box(400, 400, FLAP, 0, 0, 0))
        flap_col, flap_name = AL, "Aluminium kickstand (whole back)"
        info = "Orange resin cap across the top: Wi-Fi antenna + camera live there. Board along the bottom (USB-C, SD), big battery in the middle."
    elif v == "B": # Spine: board strip down the left, battery right, orange top edge
        capy = H / 2 - 12.0
        hinge = capy
        board = dict(x=-PW / 2 + 14.5, y=-5.0, w=27.5, h=90)
        bat = dict(x=board["x"] + 14.5 + 16.5, y=-6.0, w=32, h=84)
        cam = (-20.0, H / 2 - 6.5); ant = (14.0, H / 2 - 7.0, 30, 5)
        sd_side, keys_y = -1, 25.0
        fixed_or = ENV.intersect(yslab(capy, 300)).cut(CAV.intersect(yslab(capy, 300, BACK, 99)))
        ring = ring.intersect(yslab(-300, capy))
        back_fixed = None
        flap = back.intersect(yslab(-300, hinge)).intersect(box(400, 400, FLAP, 0, 0, 0))
        flap_col, flap_name = AL, "Aluminium kickstand (whole back)"
        info = "Board is a long spine down the left side (module, SD, keys, camera on it). Battery fills the right. Thin orange strip on the top edge for Wi-Fi."
    else:          # C: whole back is an orange kickstand, all-aluminium frame
        capy = None
        hinge = H / 2 - 13.0
        board = dict(x=0, y=-PH / 2 + 15.5, w=PW - 1, h=30)
        bat = dict(x=0, y=board["y"] + 15 + 1.5 + 30.5, w=56, h=55)
        cam = (-20.0, H / 2 - 7.0); ant = (12.0, H / 2 - 7.0, 34, 5)
        sd_side, keys_y = -1, board["y"]
        fixed_or = None
        back_fixed = back.intersect(yslab(hinge, 300))
        flap = back.intersect(yslab(-300, hinge)).intersect(box(400, 400, FLAP, 0, 0, 0))
        flap_col, flap_name = OR, "Orange kickstand (whole back)"
        info = "Space-grey aluminium frame, and the whole back is a Claude-orange kickstand (radio-clear, so the antenna can sit anywhere behind it)."
    if back_fixed is not None: back_fixed = back_fixed.cut(ring)
    # camera window in whatever covers it
    win = cyl(9.4, 3, cam[0], cam[1], -1)
    ring = ring.cut(win)
    add("Aluminium frame", ring, AL, "body", 0, "Space-grey anodised aluminium frame around the glass." + (" Ends at the orange cap." if capy else ""), metal=True)
    if fixed_or is not None:
        add("Orange antenna cap", fixed_or.cut(win), OR, "cap", 0, "Claude-orange resin (#D97757). Radio-clear, so the Wi-Fi antenna behind it works.")
    if back_fixed is not None:
        add("Top back strip", back_fixed.cut(win), OR, "cap", -4, "Fixed orange strip above the hinge; camera window.")
    # SurPack engraving (Bagel Fat One), left side of the orange back, mirrored so it reads from behind
    ey = (H / 2 - 13.0 + H / 2 - FR) / 2 if v != "B" else (H / 2 - 12.0 + H / 2 - FR) / 2
    eng = (cq.Workplane("XY").text("SurPack", 6.5, 0.35, fontPath=FONT, halign="center", valign="center")
           .mirror("YZ").translate((16.0, ey - 0.3, -0.05)))
    for p in P:
        if p["name"] in ("Orange antenna cap", "Top back strip"):
            p["shape"] = p["shape"].cut(eng)
            p["desc"] += " 'SurPack' engraved 0.3 mm deep in Bagel Fat One on the left."
    # black inner sheet so the guts never show when the stand is open
    sheet = box(PW + 0.0, PH + 0.0, SHEET, 0, 0, FLAP, 2.0).intersect(yslab(-300, hinge - 1.4))
    add("Inner cover sheet", sheet, "#1c1d20", "body", -10, "0.2 mm black anodised aluminium sheet bonded to the frame. With the kickstand open you see this, not the board and battery.")
    # kickstand + hinge (knuckles live in a clear strip of the layer)
    fl = flap.cut(box(16, 2.0, 0.5, 0, -H / 2 + 4, -0.01, 0.8))
    fl = fl.cut(cq.Workplane("XY").text("Made by Anirudh Suresh", 3.0, 0.25, kind="bold", halign="center", valign="center").translate((0, -10, FLAP - 0.25)))
    add(flap_name, fl, flap_col, "stand", -20, "1.0 mm back that swings out ~30° on a full-width hinge. 'Made by Anirudh Suresh' engraved inside.", metal=(flap_col == AL))
    add("Hinge pin + knuckles", cyl(1.6, PW - 4, -(PW - 4) / 2, hinge, 1.0, axis="X").cut(cyl(0.8, PW, -PW / 2, hinge, 1.0, axis="X")).union(cyl(0.8, PW - 4, -(PW - 4) / 2, hinge, 1.0, axis="X")),
        "#9a9ea4", "stand", -20, "0.8 mm steel pin in 1.6 mm knuckles; they sit in a 2 mm strip kept clear inside.", metal=True)
    # panel
    add("4.3in touch panel", box(PW, PH, PT, 0, 0, ZP, 2.0), "#050607", "screen", 26,
        "Bare 4.3\" 480x800 MIPI-DSI IPS panel with GT911 touch (Focus LCDs E43GB-I-MW800-CB, 63.0 x 104.9 x 5.89 mm). No board stuck to it: our board drives it.")
    add("Screen (active area)", box(AW, AH, 0.03, 0, 0.0, T + 0.005, 0.5), "#0d1015", "screen", 26, "Lit area 56.2 x 93.6 mm.")
    add("Panel flex", box(20, 6, 0.3, -16.0 if v != "B" else -17.0, -PH / 2 + 4, ZP - 0.3), "#c08a2c", "screen", 14, "Display + touch ribbon folds behind the panel to the board.")
    # mainboard
    b = board
    pcb = box(b["w"], b["h"], 0.6, b["x"], b["y"], Z0, 1.5)
    usbx = b["x"] if v != "B" else b["x"]
    usb = box(8.94, 7.4, 2.5, usbx, -H / 2 + FR + 3.3, Z0 + 0.1, 1.1)
    pcb = pcb.cut(box(9.6, 8, 3, usbx, -H / 2 + FR + 3.3, Z0 - 1))
    add("SurVibe Mainboard (your PCB)", pcb, "#1f6f43", "board", 10,
        "Your custom computer, 0.6 mm 4-layer: ESP32-P4 module, microSD, USB-C + LiPo charger, 3.3 V regulator, backlight driver, mics + speaker amp, haptics, battery gauge, keys, camera + display connectors.")
    zt = Z0 + 0.6
    if v == "B":
        mod = (b["x"], b["y"] + 30); sd = (b["x"] - 1.0, b["y"] - 12); misc = (b["x"], b["y"] + 5)
    else:
        mod = (17.0, b["y"] + 1); sd = (b["x"] - 20, b["y"] + 3); misc = (-6.0, b["y"] + 9)
    add("ESP32-P4 module", box(25, 25, 2.2, mod[0], mod[1], zt, 0.5), "#b8bcc2", "board", 10,
        "Waveshare ESP32-P4-Module-U: P4 + C6 Wi-Fi 6 in 25 x 25 mm, IPEX antenna plug. Height not published: 2.2 mm assumed (measure!).", metal=True)
    sdx = -PW / 2 + 7.5 if v != "B" else sd[0]
    add("microSD slot", box(14.0, 15.0, 1.6, -PW / 2 + 7.3, sd[1], zt, 0.3), "#cfd3d8", "board", 10,
        "Push-push microSD socket (1.6 mm tall) at the left edge; card goes in through a slot in the frame.", metal=True)
    add("USB-C (mid-mount)", usb, "#b8bcc2", "board", 10, "Mid-mount USB-C sunk into the board so it fits the 3 mm layer. Charge + program.", metal=True)
    add("Chips (power, audio, haptics)", box(14, 8, 1.2, misc[0], misc[1], zt, 0.3), "#2a2c30", "board", 10,
        "Charger, 3.3 V buck-boost, backlight boost driver, I2S mic + amp, DRV2605L haptics, MAX17048 gauge.")
    lra = (-10.0, b["y"] - 7.0) if v != "B" else (b["x"] + 6, b["y"] - 36)
    P[[p["name"] for p in P].index("SurVibe Mainboard (your PCB)")]["shape"] = P[[p["name"] for p in P].index("SurVibe Mainboard (your PCB)")]["shape"].cut(cyl(9.0, 5, lra[0], lra[1], 0))
    add("LRA haptic", cyl(8.0, 2.5, lra[0], lra[1], Z0), "#9a9ea4", "board", 10, "8 x 2.5 mm LRA: the tap when an agent needs you.", metal=True)
    # keys (left side) + switches
    for i, (nm, dy) in enumerate([("Volume up", 9.0), ("Volume down", 0.0), ("Action", -9.0)]):
        y = keys_y + dy + (0 if v == "B" else 0)
        if v != "B": y = b["y"] + (5 - 8 * i)
        add(f"{nm} key", box(2.2, 6.0 if nm != "Action" else 4.5, 2.2, -W / 2 + 0.3, y, Z0 + 0.6, 1.0), AL, "body", 0, nm + " (side key).", metal=True)
    # battery
    add("Battery", box(bat["w"], bat["h"], 2.8, bat["x"], bat["y"], Z0 + 0.05, 1.0), "#8f9399", "battery", -8,
        f"Thin LiPo, 2.8 x {bat['w']:.0f} x {bat['h']:.0f} mm (~{int(bat['w']*bat['h']*2.8*0.11)} mAh est.).", metal=True)
    # camera + antenna
    add("Camera cover glass", cyl(9.2, 0.4, cam[0], cam[1], 0.0), "#9fc4dd", "cap", -2, "0.4 mm sapphire-coated glass disc set flush into the back: protects the lens (like a phone camera window).", op=0.45)
    add("Camera", box(8.5, 8.5, ZP - 0.3 - 1.05, cam[0], cam[1], 1.05, 1.0).union(cyl(7.0, 0.6, cam[0], cam[1], 0.45)), "#2a2c30", "board", -6,
        "Slim MIPI-CSI camera module (≤3.6 mm tall, 8.5 x 8.5 mm): lens sits in a window in the back. Ribbon to the board's CSI connector.")
    add("Wi-Fi antenna (flex)", box(ant[2], ant[3], 0.2, ant[0], ant[1], Z0 + 0.05), "#e1b23a", "board", -6,
        "Stick-on 2.4 GHz flex antenna on an IPEX cable to the module, behind orange (radio-clear) material.")
    cut = None
    for p in P:
        if p["name"].endswith(" key") or p["name"].startswith("USB-C"):
            bb = p["shape"].val().BoundingBox()
            c = box(bb.xlen + 0.6 + (6 if p["name"].endswith(" key") else 0), bb.ylen + 0.6 + (6 if p["name"].startswith("USB") else 0), bb.zlen + 0.6,
                    (bb.xmin + bb.xmax) / 2 - (3 if p["name"].endswith(" key") else 0), (bb.ymin + bb.ymax) / 2 - (3 if p["name"].startswith("USB") else 0), bb.zmin - 0.3, 0.5)
            cut = c if cut is None else cut.union(c)
    hc = cyl(1.8, 400, -200, hinge, 1.0, axis="X")
    for p in P:
        if p["layer"] in ("body", "cap", "stand") and not p["name"].endswith(" key") and not p["name"].startswith("Hinge"):
            p["shape"] = p["shape"].cut(cut).cut(hc)
    return P, dict(AXY=hinge, AXZ=1.0, info=info)

if __name__ == "__main__":
    allinfo = {}
    for v in "ABC":
        P, d = build(v)
        out = []
        for p in P:
            verts, tris = [], []
            for s in p["shape"].vals():
                vv, tt = s.tessellate(0.05, 0.3); off = len(verts)
                verts += [(round(a.x, 3), round(a.y, 3), round(a.z, 3)) for a in vv]
                tris += [(a + off, b + off, c + off) for a, b, c in tt]
            bb = cq.Compound.makeCompound(p["shape"].vals()).BoundingBox()
            out.append(dict(name=p["name"], color=p["color"], layer=p["layer"], explode=p["explode"], desc=p["desc"], opacity=p["opacity"], metal=p["metal"],
                            bbox=[bb.xmin, bb.ymin, bb.zmin, bb.xmax, bb.ymax, bb.zmax], v=[c for xyz in verts for c in xyz], t=[i for tri in tris for i in tri]))
        json.dump(out, open(f"{OUT}/viewer_board/parts_{v}.json", "w"), separators=(",", ":"))
        # quick collision check (closed)
        import itertools
        bad = []
        for a, c in itertools.combinations(P, 2):
            try: vol = a["shape"].intersect(c["shape"]).val().Volume()
            except Exception: vol = 0
            if vol > 0.01 and "active" not in a["name"] + c["name"]: bad.append((a["name"], c["name"], round(vol, 2)))
        allinfo[v] = dict(d, size=[round(W, 1), round(H, 1), T])
        print(v, "collisions:", bad)
    json.dump(allinfo, open(f"{OUT}/viewer_board/dims.json", "w"))
    print(W, H, T)
