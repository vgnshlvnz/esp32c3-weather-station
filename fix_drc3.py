#!/usr/bin/env python3
"""Fix the 4 remaining DRC errors after fix_drc2.py.

Error 1: +3V3 bus at y=8 crosses DATA stub at x=63 → move bus to y=4
Error 2: +3V3 U2 branch (68,8→23) crosses DATA horizontal at y=21 → move DATA to y=25
Error 3: I2C_SDA B.Cu (52,15→3) crosses I2C_SCL at y=9 → spine at x=47
Error 4: I2C_SDA B.Cu (65,3→50) crosses I2C_SCL at y=9 → spine at x=47
"""
import sys, os
sys.path.insert(0, '/usr/lib/kicad/lib/python3/dist-packages')
import pcbnew

PCB_PATH = os.path.join(os.path.dirname(__file__), 'esp32c3-dht22-bme280.kicad_pcb')

def mm(v):   return pcbnew.FromMM(v)
def tomm(v): return pcbnew.ToMM(v)
def V(x, y): return pcbnew.VECTOR2I(mm(x), mm(y))

board = pcbnew.LoadBoard(PCB_PATH)
F_Cu = pcbnew.F_Cu
B_Cu = pcbnew.B_Cu
TOL  = 0.02

# ── PHASE 1: Collect tracks to remove ───────────────────────────────────────
def tmatch(t, x1, y1, x2, y2, net, layer):
    if t.GetClass() != 'PCB_TRACK': return False
    if t.GetNetname() != net or t.GetLayer() != layer: return False
    sx, sy = tomm(t.GetStart().x), tomm(t.GetStart().y)
    ex, ey = tomm(t.GetEnd().x),   tomm(t.GetEnd().y)
    fwd = abs(sx-x1)<TOL and abs(sy-y1)<TOL and abs(ex-x2)<TOL and abs(ey-y2)<TOL
    rev = abs(sx-x2)<TOL and abs(sy-y2)<TOL and abs(ex-x1)<TOL and abs(ey-y1)<TOL
    return fwd or rev

REMOVE_SPECS = [
    # +3V3 bus at y=8: crosses DATA stub at x=63 (moves to y=4)
    (11,    8,      61,    8,      '+3V3',    F_Cu),
    (61,    8,      85,    8,      '+3V3',    F_Cu),
    (85,    8,      90,    8,      '+3V3',    F_Cu),
    (61,    8,      61,    6,      '+3V3',    F_Cu),   # R1 stub
    (73,    6,      73,    8,      '+3V3',    F_Cu),   # R2 stub
    (85,    6,      85,    8,      '+3V3',    F_Cu),   # R3 stub
    (68,    8,      68,    23,     '+3V3',    F_Cu),   # U2 branch
    (11,    8,      11,    29.285, '+3V3',    F_Cu),   # vertical for C1/pad2
    (90,    8,      90,    57,     '+3V3',    F_Cu),   # right branch
    # DATA horizontal at y=21: crosses +3V3 U2 branch at (68,21) (moves to y=25)
    (52,    23,     52,    21,     'DATA',    F_Cu),
    (52,    21,     70.54, 21,     'DATA',    F_Cu),
    (70.54, 21,     70.54, 23,     'DATA',    F_Cu),
    # I2C_SDA B.Cu: vertical at x=52 and x=65 both cross I2C_SCL at y=9 (spine → x=47)
    (52,    15,     52,    3,      'I2C_SDA', B_Cu),
    (52,    3,      65,    3,      'I2C_SDA', B_Cu),
    (65,    3,      75,    3,      'I2C_SDA', B_Cu),
    (75,    3,      75,    6,      'I2C_SDA', B_Cu),
    (65,    3,      65,    50,     'I2C_SDA', B_Cu),
    (65,    50,     73.08, 50,     'I2C_SDA', B_Cu),
    (73.08, 50,     73.08, 52,     'I2C_SDA', B_Cu),
]

tracks_to_remove = []
for t in board.GetTracks():
    for spec in REMOVE_SPECS:
        if tmatch(t, *spec):
            tracks_to_remove.append(t)
            break
print(f"  {len(tracks_to_remove)}/{len(REMOVE_SPECS)} tracks matched for removal")

# ── PHASE 2: Remove ──────────────────────────────────────────────────────────
for t in tracks_to_remove:
    board.Remove(t)
print(f"✓ Removed {len(tracks_to_remove)} tracks")

# ── PHASE 3: Add replacement tracks ─────────────────────────────────────────
def add_seg(x1, y1, x2, y2, net_name, width=0.8, layer=F_Cu):
    t = pcbnew.PCB_TRACK(board)
    t.SetStart(V(x1, y1))
    t.SetEnd(V(x2, y2))
    t.SetWidth(mm(width))
    t.SetLayer(layer)
    net = board.FindNet(net_name)
    if net: t.SetNet(net)
    board.Add(t)

# +3V3: bus moved to y=4 — now DATA stub at x=63 (y=6→11) clears the bus
add_seg(11,    4,      61,    4,      '+3V3')        # bus left
add_seg(61,    4,      85,    4,      '+3V3')        # bus right
add_seg(85,    4,      90,    4,      '+3V3')        # bus extension
add_seg(61,    6,      61,    4,      '+3V3')        # R1 stub
add_seg(73,    6,      73,    4,      '+3V3')        # R2 stub
add_seg(85,    6,      85,    4,      '+3V3')        # R3 stub
add_seg(68,    4,      68,    23,     '+3V3')        # U2 branch
add_seg(11,    4,      11,    29.285, '+3V3')        # vertical for C1/pad2
add_seg(90,    4,      90,    57,     '+3V3')        # right branch

# DATA: route at y=25 — clears +3V3 U2 branch which ends at y=23
add_seg(52,    23,     52,    25,     'DATA', 0.5)
add_seg(52,    25,     70.54, 25,     'DATA', 0.5)
add_seg(70.54, 25,     70.54, 23,     'DATA', 0.5)

# I2C_SDA B.Cu: spine at x=47 — stays left of I2C_SCL which starts at x=48
add_seg(52,    15,     47,    15,     'I2C_SDA', 0.5, B_Cu)  # jog left
add_seg(47,    15,     47,    3,      'I2C_SDA', 0.5, B_Cu)  # up to y=3 at x=47
add_seg(47,    15,     47,    50,     'I2C_SDA', 0.5, B_Cu)  # down to y=50 at x=47
add_seg(47,    3,      75,    3,      'I2C_SDA', 0.5, B_Cu)  # horizontal bus at y=3
add_seg(75,    3,      75,    6,      'I2C_SDA', 0.5, B_Cu)  # stub to I2C_SDA via
add_seg(47,    50,     73.08, 50,     'I2C_SDA', 0.5, B_Cu)  # horizontal to U3
add_seg(73.08, 50,     73.08, 52,     'I2C_SDA', 0.5, B_Cu)  # stub to U3 pad3

print("✓ Replacement tracks added")

# ── PHASE 4: Rebuild and save ─────────────────────────────────────────────────
board.BuildConnectivity()
filler = pcbnew.ZONE_FILLER(board)
filler.Fill(board.Zones())
print("✓ Connectivity rebuilt, zones filled")

board.Save(PCB_PATH)
print(f"✓ Saved: {PCB_PATH}")
