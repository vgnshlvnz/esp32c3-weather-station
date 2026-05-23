#!/usr/bin/env python3
"""Fix clearance error introduced by fix_drc7.

fix_drc7's F.Cu GND track at y=54 crosses +3V3 vertical at x=68 (y=52-57).
The +3V3 fence on F.Cu has a gap at x=68 between y=23 and y=52.
Route the GND track through that gap at y=40.

Remove:  (60,57)→(60,54)→(70.54,54)→(70.54,52)
Replace: (60,57)→(60,40)→(70.54,40)→(70.54,52)
  - (60,57)→(60,40): up at x=60 (no F.Cu tracks here between y=40-57)
  - (60,40)→(70.54,40): right at y=40, threads the +3V3 gap at x=68 (gap is y=23-52)
  - (70.54,40)→(70.54,52): down to U3 pad2 [GND] (nothing on F.Cu at x=70.54, y=40-52)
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
TOL  = 0.02

# Remove the 3 bad F.Cu tracks from fix_drc7
def tmatch(t, x1, y1, x2, y2, net, layer):
    if t.GetClass() != 'PCB_TRACK': return False
    if t.GetNetname() != net or t.GetLayer() != layer: return False
    sx, sy = tomm(t.GetStart().x), tomm(t.GetStart().y)
    ex, ey = tomm(t.GetEnd().x),   tomm(t.GetEnd().y)
    fwd = abs(sx-x1)<TOL and abs(sy-y1)<TOL and abs(ex-x2)<TOL and abs(ey-y2)<TOL
    rev = abs(sx-x2)<TOL and abs(sy-y2)<TOL and abs(ex-x1)<TOL and abs(ey-y1)<TOL
    return fwd or rev

BAD = [
    (60,    57,    60,    54,    'GND', F_Cu),
    (60,    54,    70.54, 54,    'GND', F_Cu),
    (70.54, 54,    70.54, 52,    'GND', F_Cu),
]
remove = []
for t in board.GetTracks():
    for spec in BAD:
        if tmatch(t, *spec):
            remove.append(t)
            break
print(f"  {len(remove)}/{len(BAD)} bad F.Cu tracks matched")
for t in remove:
    board.Remove(t)
print(f"✓ Removed {len(remove)} bad tracks")

# Add corrected route through the +3V3 fence gap at x=68, y=23-52
def add_seg(x1, y1, x2, y2, net_name, width=0.8, layer=F_Cu):
    t = pcbnew.PCB_TRACK(board)
    t.SetStart(V(x1, y1))
    t.SetEnd(V(x2, y2))
    t.SetWidth(mm(width))
    t.SetLayer(layer)
    net = board.FindNet(net_name)
    if net: t.SetNet(net)
    board.Add(t)

add_seg(60,    57,    60,    40,    'GND')          # up at x=60
add_seg(60,    40,    70.54, 40,    'GND')          # right at y=40 (threads +3V3 gap)
add_seg(70.54, 40,    70.54, 52,    'GND')          # down to U3 pad2 [GND]
print("✓ Added corrected F.Cu GND route (60,57)→(60,40)→(70.54,40)→(70.54,52)")

board.BuildConnectivity()
filler = pcbnew.ZONE_FILLER(board)
filler.Fill(board.Zones())
print("✓ Connectivity rebuilt, zones filled")

board.Save(PCB_PATH)
print(f"✓ Saved: {PCB_PATH}")
