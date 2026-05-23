#!/usr/bin/env python3
"""Fix 2 remaining I2C_SDA/SCL crossing errors + zone disconnect.

The x=47 spine crosses I2C_SCL diagonal (40,25)→(48,17) at y≈18
and the I2C_SCL vertical (48,17)→(48,9) at y=15.
Route I2C_SDA entirely to the RIGHT (x=89), outside the SCL zone.
Also add a GND via at (25,5) to fix zone disconnect.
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

# ── PHASE 1: Collect tracks to remove ────────────────────────────────────────
def tmatch(t, x1, y1, x2, y2, net, layer):
    if t.GetClass() != 'PCB_TRACK': return False
    if t.GetNetname() != net or t.GetLayer() != layer: return False
    sx, sy = tomm(t.GetStart().x), tomm(t.GetStart().y)
    ex, ey = tomm(t.GetEnd().x),   tomm(t.GetEnd().y)
    fwd = abs(sx-x1)<TOL and abs(sy-y1)<TOL and abs(ex-x2)<TOL and abs(ey-y2)<TOL
    rev = abs(sx-x2)<TOL and abs(sy-y2)<TOL and abs(ex-x1)<TOL and abs(ey-y1)<TOL
    return fwd or rev

# Remove the x=47 spine (conflicts with I2C_SCL diagonal and vertical)
REMOVE_SPECS = [
    (52,    15,     47,    15,    'I2C_SDA', B_Cu),  # jog left (conflict)
    (47,    15,     47,    3,     'I2C_SDA', B_Cu),  # up at x=47 (conflict)
    (47,    15,     47,    50,    'I2C_SDA', B_Cu),  # down at x=47 (conflict)
    (47,    3,      75,    3,     'I2C_SDA', B_Cu),  # y=3 bus from x=47
    (75,    3,      75,    6,     'I2C_SDA', B_Cu),  # stub to via
    (47,    50,     73.08, 50,    'I2C_SDA', B_Cu),  # horizontal to U3
    (73.08, 50,     73.08, 52,    'I2C_SDA', B_Cu),  # U3 pad3 stub
]

tracks_to_remove = []
for t in board.GetTracks():
    for spec in REMOVE_SPECS:
        if tmatch(t, *spec):
            tracks_to_remove.append(t)
            break
print(f"  {len(tracks_to_remove)}/{len(REMOVE_SPECS)} I2C_SDA tracks matched for removal")

# ── PHASE 2: Remove ───────────────────────────────────────────────────────────
for t in tracks_to_remove:
    board.Remove(t)
print(f"✓ Removed {len(tracks_to_remove)} tracks")

# ── PHASE 3: Add right-side I2C_SDA B.Cu route via x=89 ──────────────────────
def add_seg(x1, y1, x2, y2, net_name, width=0.5, layer=B_Cu):
    t = pcbnew.PCB_TRACK(board)
    t.SetStart(V(x1, y1))
    t.SetEnd(V(x2, y2))
    t.SetWidth(mm(width))
    t.SetLayer(layer)
    net = board.FindNet(net_name)
    if net: t.SetNet(net)
    board.Add(t)

# Route from (52,15) right to x=89 — clears all I2C_SCL elements in x=34-87
# At x=89 go up to y=3 for via, or down to y=54 for U3 pad3
add_seg(52,    15,    89,    15,    'I2C_SDA')  # right to x=89 T-junction
add_seg(89,    15,    89,    3,     'I2C_SDA')  # up to y=3 (clears SCL at y=9, x=48-87)
add_seg(89,    3,     75,    3,     'I2C_SDA')  # left at y=3 to stub column
add_seg(75,    3,     75,    6,     'I2C_SDA')  # stub down to I2C_SDA via at (75,6)
add_seg(89,    15,    89,    54,    'I2C_SDA')  # down from T-junction at (89,15)
add_seg(89,    54,    74,    54,    'I2C_SDA')  # left at y=54, below U3 pad row
add_seg(74,    54,    73.08, 52,    'I2C_SDA')  # diagonal to U3 pad3
print("✓ I2C_SDA B.Cu rerouted via x=89 (right-side path)")

# ── PHASE 4: Add GND via to reconnect isolated zone island ────────────────────
via = pcbnew.PCB_VIA(board)
via.SetStart(V(25, 5))
via.SetEnd(V(25, 5))
via.SetWidth(mm(1.2))
via.SetDrill(mm(0.8))
net = board.FindNet('GND')
if net: via.SetNet(net)
board.Add(via)
print("✓ Added GND via at (25,5) to reconnect B.Cu zone islands")

# ── PHASE 5: Rebuild and save ─────────────────────────────────────────────────
board.BuildConnectivity()
filler = pcbnew.ZONE_FILLER(board)
filler.Fill(board.Zones())
print("✓ Connectivity rebuilt, zones filled")

board.Save(PCB_PATH)
print(f"✓ Saved: {PCB_PATH}")
