#!/usr/bin/env python3
"""Fix GND zone disconnect by bridging outer and inner B.Cu zone islands through F.Cu.

The I2C_SDA tracks form a closed U shape (x=52-89, y=15-54) on B.Cu that splits the
GND copper pour into:
  - INNER island: x=52-89, y=15-54 — has vias (70.54,52), (75.62,23), (83,51) to F.Cu
  - OUTER island: rest of board — has vias (13,45), (16,30.555), (13,55) to F.Cu

But F.Cu GND only has a track at x=13 (the left cluster). The right cluster vias at
(70.54,52) etc. have no F.Cu path to the left cluster.

Fix: add a GND via at (60,57) — outside the rectangle because y=57 > y=54 — then
route an F.Cu GND track (60,57)→(60,54)→(70.54,54)→(70.54,52) to U3 GND pad.
The detour at y=54 avoids U3 pad1 [+3V3] at (68,52).
Path: outer B.Cu zone → (60,57) via → F.Cu → U3 pad2 (70.54,52) via → inner B.Cu zone.
"""
import sys, os
sys.path.insert(0, '/usr/lib/kicad/lib/python3/dist-packages')
import pcbnew

PCB_PATH = os.path.join(os.path.dirname(__file__), 'esp32c3-dht22-bme280.kicad_pcb')

def mm(v):   return pcbnew.FromMM(v)
def V(x, y): return pcbnew.VECTOR2I(mm(x), mm(y))

board = pcbnew.LoadBoard(PCB_PATH)
F_Cu = pcbnew.F_Cu

def add_seg(x1, y1, x2, y2, net_name, width=0.8, layer=F_Cu):
    t = pcbnew.PCB_TRACK(board)
    t.SetStart(V(x1, y1))
    t.SetEnd(V(x2, y2))
    t.SetWidth(mm(width))
    t.SetLayer(layer)
    net = board.FindNet(net_name)
    if net: t.SetNet(net)
    board.Add(t)

via = pcbnew.PCB_VIA(board)
via.SetStart(V(60, 57))
via.SetEnd(V(60, 57))
via.SetWidth(mm(1.2))
via.SetDrill(mm(0.8))
net = board.FindNet('GND')
if net: via.SetNet(net)
board.Add(via)
print("✓ Added GND via at (60,57) — outer B.Cu zone, below I2C_SDA rectangle")

add_seg(60, 57,    60,    54,    'GND', 0.8, F_Cu)  # down to y=54 level
add_seg(60, 54,    70.54, 54,    'GND', 0.8, F_Cu)  # right to U3 column (skips pad1 at x=68,y=52)
add_seg(70.54, 54, 70.54, 52,   'GND', 0.8, F_Cu)  # up to U3 pad2 [GND]
print("✓ Added F.Cu GND tracks (60,57)→(60,54)→(70.54,54)→(70.54,52)")

board.BuildConnectivity()
filler = pcbnew.ZONE_FILLER(board)
filler.Fill(board.Zones())
print("✓ Connectivity rebuilt, zones filled")

board.Save(PCB_PATH)
print(f"✓ Saved: {PCB_PATH}")
