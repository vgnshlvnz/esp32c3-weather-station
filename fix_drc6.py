#!/usr/bin/env python3
"""Fix remaining unconnected_items: Zone [GND] on B.Cu.

The I2C_SDA route forms an enclosed region (x=52-89, y=15-54) that splits
the B.Cu GND pour into two islands. Both existing GND vias (70.54,52) and
(75.62,23) sit inside that region. The outer island has no F.Cu connection.

Fix: add a GND via at (13,45), which lies on the existing F.Cu GND track
(13,30.555)→(13,55). This gives the outer B.Cu island an F.Cu anchor,
connecting both islands through F.Cu GND.
"""
import sys, os
sys.path.insert(0, '/usr/lib/kicad/lib/python3/dist-packages')
import pcbnew

PCB_PATH = os.path.join(os.path.dirname(__file__), 'esp32c3-dht22-bme280.kicad_pcb')

def mm(v):   return pcbnew.FromMM(v)
def V(x, y): return pcbnew.VECTOR2I(mm(x), mm(y))

board = pcbnew.LoadBoard(PCB_PATH)

via = pcbnew.PCB_VIA(board)
via.SetStart(V(13, 45))
via.SetEnd(V(13, 45))
via.SetWidth(mm(1.2))
via.SetDrill(mm(0.8))
net = board.FindNet('GND')
if net: via.SetNet(net)
board.Add(via)
print("✓ Added GND via at (13,45) — connects outer B.Cu zone island to F.Cu GND track")

board.BuildConnectivity()
filler = pcbnew.ZONE_FILLER(board)
filler.Fill(board.Zones())
print("✓ Connectivity rebuilt, zones filled")

board.Save(PCB_PATH)
print(f"✓ Saved: {PCB_PATH}")
