"""Turn rev B into rev C: thicker body back, screws back, Switch-OLED-style half-back kickstand."""
s = open('build_monolith_revB.py').read()


def R(a, b):
    global s
    assert a in s, a[:70]
    s = s.replace(a, b)


R('rev A. CadQuery.', 'rev C. CadQuery.')
R('W, H, T = 76.0, 138.0, 13.8', 'W, H, T = 76.0, 138.0, 15.8')
R('PCB_Z0, PCB_T = 5.4, 1.0', 'PCB_Z0, PCB_T = 7.4, 1.0')
i = s.index('# kickstand pocket on the back'); j = s.index('def rrect')
s = s[:i] + '''# back: an outer "skin" 2.6 mm thick split at half height.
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


''' + s[j:]
R('POSTS = [(-30.0, -62.0), (30.0, -62.0)]\n', '')

# ---- shell: everything above the back skin
R('shell = rrect(W, H, T, R_PLAN).faces(">Z").edges().fillet(2.6).faces("<Z").edges().fillet(1.4)',
  '''ENV = rrect(W, H, T, R_PLAN).faces(">Z").edges().fillet(2.6).faces("<Z").edges().fillet(2.4)   # outer envelope


def zslab(z0, z1, y0=-200, y1=200):
    return box(300, y1 - y0, z1 - z0, 0, (y0 + y1) / 2, z0)


shell = ENV.intersect(zslab(SKIN, T + 1))''')
R('shell = shell.cut(rrect(W - 2 * WALL, H - 2 * WALL, T - FRONT_WALL, R_PLAN - WALL))           # hollow',
  'shell = shell.cut(rrect(W - 2 * WALL, H - 2 * WALL, T - FRONT_WALL - SKIN, R_PLAN - WALL, 0, 0, SKIN - 0.01))  # hollow, open at the back')
R('''for x, y in POSTS:                                                                           # solid posts that hold the board up
    shell = shell.union(cyl(5.0, PCB_Z0 - BACK_T, x, y, BACK_T))''',
  '''for x, y in SCREWS_TOP + SCREWS_BOT:                                                         # screw bosses (M2 heat-set inserts)
    top = PCB_Z0 if y < 0 else 9.2          # bottom bosses also hold the board up
    shell = shell.union(cyl(5.0, top - FLOOR_TOP, x, y, FLOOR_TOP).cut(cyl(3.2, 4.0, x, y, FLOOR_TOP)))''')
R('and two posts that hold the board. No screws: the back cover presses in and is held with hot glue.")',
  'and four screw bosses with M2 heat-set inserts (the bottom two also hold the board up).")')

# ---- battery sits on the chassis floor
R('BAT["x"], BAT["y"], BACK_T + 0.1)', 'BAT["x"], BAT["y"], FLOOR_TOP + 0.1)')

# ---- replace back cover section
i = s.index('# ======================= BACK COVER ======================='); j = s.index('# ======================= EXPORT')
s = s[:i] + '''# ======================= CHASSIS (upper back + inner floor) =======================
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

''' + s[j:]
open('build_monolith.py', 'w').write(s)
print("ok")
