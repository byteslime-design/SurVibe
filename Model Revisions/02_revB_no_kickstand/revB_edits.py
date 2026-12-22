s = open('build_monolith.py').read()


def R(a, b):
    global s
    assert a in s, a[:70]
    s = s.replace(a, b)


R('W, H, T = 76.0, 138.0, 15.8', 'W, H, T = 76.0, 138.0, 13.8')
R('PCB_Z0, PCB_T = 7.4, 1.0', 'PCB_Z0, PCB_T = 5.4, 1.0')
R('SCREWS = [(-30.0, 61.0), (30.0, 61.0), (-30.0, -62.0), (30.0, -62.0)]', 'POSTS = [(-30.0, -62.0), (30.0, -62.0)]')
R('''for x, y in SCREWS:                                                                          # screw bosses
    top = PCB_Z0 if y < 0 else 9.2          # bottom posts stop under the board and hold it up
    boss = cyl(5.0, top - BACK_T, x, y, BACK_T).cut(cyl(3.2, 9, x, y, BACK_T))
    shell = shell.union(boss)''', '''for x, y in POSTS:                                                                           # solid posts that hold the board up
    shell = shell.union(cyl(5.0, PCB_Z0 - BACK_T, x, y, BACK_T))''')
R('    shell = shell.cut(cyl(12.2 if nm == "Reject" else 16.6, 5, x, KEY_Y, T - 3))           # key holes (+ LED ring)',
  '    shell = shell.cut(cyl(12.2, 5, x, KEY_Y, T - 3))                                        # key holes')
R('and four screw bosses with M2 heat-set inserts.")',
  'and two posts that hold the board. No screws: the back cover presses in and is glued.")')
R('''for x, y in SCREWS[2:]:
    pcb = pcb.cut(cyl(2.4, 3, x, y, PCB_Z0 - 1))
''', '')
R('''add("Green LED", box(1.6, 0.8, 0.6, 13.0, KEY_Y + 7.7, PCB_TOP), "#5ccf55", "board", 0,
    "0603 green LED that lights the ring around Approve when an agent is waiting on you.")
''', '')
R('mic, two key switches and the green LED.', 'mic and two key switches.')

# keys with engraved check / cross
i = s.index('for nm, x in KEY_X.items():\n    cap = cyl'); j = s.index('# ======================= BATTERY')
s = s[:i] + '''def icon(kind, x, y, z):
    if kind == "check":
        w = cq.Workplane("XY").polyline([(-2.6, 0.1), (-0.8, -1.8), (2.8, 2.0)]).offset2D(0.5, "arc")
    else:
        w = cq.Workplane("XY").polyline([(-2.1, -2.1), (2.1, 2.1)]).offset2D(0.5, "arc")
        w = w.union(cq.Workplane("XY").polyline([(-2.1, 2.1), (2.1, -2.1)]).offset2D(0.5, "arc").extrude(1))
        return w.translate((x, y, z))
    return w.extrude(1).translate((x, y, z))


for nm, x in KEY_X.items():
    zc = T - 2.8
    cap = cyl(11.6, 2.85, x, KEY_Y, zc).faces(">Z").edges().fillet(0.9)
    cap = cap.union(cyl(14.0, 0.9, x, KEY_Y, zc)).union(cyl(3.0, zc - PCB_TOP - 1.7, x, KEY_Y, PCB_TOP + 1.7))
    cap = cap.cut(icon("check" if nm == "Approve" else "cross", x, KEY_Y, T + 0.05 - 0.35))
    add(f"{nm} key", cap, "#f4f3f0", "keys", 22,
        ("Right key, engraved with a check mark: tells the agent YES. " if nm == "Approve" else "Left key, engraved with an X: tells the agent NO. ") +
        "SLA resin cap with a flange so it can't fall out, and a stem that presses the switch underneath.")

''' + s[j:]
R('rrect(BAT["w"], BAT["h"], BAT["t"], 1.0, BAT["x"], BAT["y"], POCKET_D + 1.1)', 'rrect(BAT["w"], BAT["h"], BAT["t"], 1.0, BAT["x"], BAT["y"], BACK_T + 0.1)')
i = s.index('# ======================= BACK COVER + STAND'); j = s.index('# ======================= EXPORT')
s = s[:i] + '''# ======================= BACK COVER =======================
back = rrect(W - 2 * WALL - 0.3, H - 2 * WALL - 0.3, BACK_T, R_PLAN - WALL - 0.15)
logo = cq.Workplane("XY").text("SurVibe", 8, 0.4, kind="bold", halign="center", valign="center").mirror("YZ").translate((0, 30, -0.01))
back = back.cut(logo)
add("Back cover", back, "#e4e3df", "back", -36,
    "Flat back plate (white SLA resin) with 'SurVibe' engraved. No screws: it presses into the shell and is held with a thin bead of B-7000 glue, which can be peeled open later.")

''' + s[j:]
open('build_monolith.py', 'w').write(s)
print("ok")
