#!/usr/bin/env python3
"""Fix last 2 errors: I2C_SDA horizontal at y=15 crosses SCL vert at x=87,
and GND via at (25,5) is too close to +3V3 bus at y=4.

New I2C_SDA B.Cu route avoids all I2C_SCL by going DOWN first (y=54),
then RIGHT to x=89, then UP past y=9 at x=89 (outside SCL bus x=48-87).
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

# ── PHASE 1: Collect items to remove ─────────────────────────────────────────
def tmatch(t, x1, y1, x2, y2, net, layer):
    if t.GetClass() != 'PCB_TRACK': return False
    if t.GetNetname() != net or t.GetLayer() != layer: return False
    sx, sy = tomm(t.GetStart().x), tomm(t.GetStart().y)
    ex, ey = tomm(t.GetEnd().x),   tomm(t.GetEnd().y)
    fwd = abs(sx-x1)<TOL and abs(sy-y1)<TOL and abs(ex-x2)<TOL and abs(ey-y2)<TOL
    rev = abs(sx-x2)<TOL and abs(sy-y2)<TOL and abs(ex-x1)<TOL and abs(ey-y1)<TOL
    return fwd or rev

# The horizontal (52,15)→(89,15) crosses I2C_SCL vertical at x=87 (y=6-20).
# Replace with a route that goes DOWN first (past all SCL elements) then RIGHT.
REMOVE_SPECS = [
    (52, 15,   89, 15,    'I2C_SDA', B_Cu),  # crosses SCL vert at (87,15)
    (89, 54,   74, 54,    'I2C_SDA', B_Cu),  # restructure U3 T-junction
]

tracks_to_remove = []
for t in board.GetTracks():
    for spec in REMOVE_SPECS:
        if tmatch(t, *spec):
            tracks_to_remove.append(t)
            break

# Also remove GND via at (25,5) — too close to +3V3 bus at y=4
vias_to_remove = []
for t in board.GetTracks():
    if t.GetClass() != 'PCB_VIA': continue
    sx, sy = tomm(t.GetStart().x), tomm(t.GetStart().y)
    if abs(sx - 25.0) < TOL and abs(sy - 5.0) < TOL and t.GetNetname() == 'GND':
        vias_to_remove.append(t)

print(f"  {len(tracks_to_remove)}/{len(REMOVE_SPECS)} tracks + {len(vias_to_remove)} bad via to remove")

# ── PHASE 2: Remove ───────────────────────────────────────────────────────────
for t in tracks_to_remove + vias_to_remove:
    board.Remove(t)
print(f"✓ Removed {len(tracks_to_remove)+len(vias_to_remove)} items")

# ── PHASE 3: Add corrected I2C_SDA route ─────────────────────────────────────
def add_seg(x1, y1, x2, y2, net_name, width=0.5, layer=B_Cu):
    t = pcbnew.PCB_TRACK(board)
    t.SetStart(V(x1, y1))
    t.SetEnd(V(x2, y2))
    t.SetWidth(mm(width))
    t.SetLayer(layer)
    net = board.FindNet(net_name)
    if net: t.SetNet(net)
    board.Add(t)

# Path: (52,15) → DOWN to y=54 → RIGHT to x=89 (in 2 parts via U3 T-junction)
# → UP at x=89 to y=3 (already exists as (89,15)→(89,3) continuing to (89,54))
# → (89,3)→(75,3)→(75,6) already exist from fix_drc4
#
# The x=89 vertical already exists: (89,15)→(89,3) and (89,15)→(89,54).
# We replace the horizontal approach with a vertical descent.
add_seg(52, 15,    52, 54,    'I2C_SDA')  # down at x=52 (y=15→54, stays BELOW y=9)
add_seg(52, 54,    74, 54,    'I2C_SDA')  # right to U3 T-junction at (74,54)
add_seg(74, 54,    89, 54,    'I2C_SDA')  # right to x=89 vertical bottom endpoint
# T-junction at (74,54) → existing (74,54)→(73.08,52) diagonal to U3 pad3
# T-junction at (89,54) → existing (89,15)→(89,54) x=89 vertical
# x=89 vertical top → (89,3)→(75,3)→(75,6) already in place

print("✓ I2C_SDA B.Cu corrected: down at x=52 then right at y=54 to x=89 spine")

# ── PHASE 4: Rebuild and save ─────────────────────────────────────────────────
board.BuildConnectivity()
filler = pcbnew.ZONE_FILLER(board)
filler.Fill(board.Zones())
print("✓ Connectivity rebuilt, zones filled")

board.Save(PCB_PATH)
print(f"✓ Saved: {PCB_PATH}")
