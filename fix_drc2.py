#!/usr/bin/env python3
"""Fix remaining 52 DRC errors in the ESP32-C3 weather station PCB.

SWIG-safe order: all reads first, then mutations.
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

# ── PHASE 1: Collect items (read-only, before any Remove) ────────────────────

# 1a. Non-GND pads of U2/U3 → need zone isolation (too close to B.Cu GND zone)
pads_to_isolate = []
for fp in board.Footprints():
    if fp.GetReference() in ('U2', 'U3'):
        for pad in fp.Pads():
            if pad.GetNetname() != 'GND':
                pads_to_isolate.append(pad)
print(f"  {len(pads_to_isolate)} non-GND pads on U2/U3 to zone-isolate")

# 1b. I2C vias at (34,30.555) and (34,31.825) → too close, need downsizing
vias_to_resize = []
for t in board.GetTracks():
    if t.GetClass() != 'PCB_VIA':
        continue
    sx, sy = tomm(t.GetStart().x), tomm(t.GetStart().y)
    if abs(sx - 34.0) < TOL and (abs(sy - 30.555) < TOL or abs(sy - 31.825) < TOL):
        vias_to_resize.append(t)
print(f"  {len(vias_to_resize)} I2C vias to downsize to 0.8/0.4mm")

# 1c. Tracks to remove
def tmatch(t, x1, y1, x2, y2, net, layer):
    if t.GetClass() != 'PCB_TRACK':
        return False
    if t.GetNetname() != net or t.GetLayer() != layer:
        return False
    sx, sy = tomm(t.GetStart().x), tomm(t.GetStart().y)
    ex, ey = tomm(t.GetEnd().x),   tomm(t.GetEnd().y)
    fwd = abs(sx-x1)<TOL and abs(sy-y1)<TOL and abs(ex-x2)<TOL and abs(ey-y2)<TOL
    rev = abs(sx-x2)<TOL and abs(sy-y2)<TOL and abs(ex-x1)<TOL and abs(ey-y1)<TOL
    return fwd or rev

REMOVE_SPECS = [
    # GND F.Cu: runs through U1 left-side pads 4-12 (all no-net) at x=16
    (16,     30.555, 16,    55,    'GND',     F_Cu),
    (16,     55,     13,    55,    'GND',     F_Cu),
    # +3V3 F.Cu: vertical at x=16 hits U1 pad1 (no-net) at (16,28.015)
    (16,     29.285, 16,    8,     '+3V3',    F_Cu),
    # +3V3 F.Cu: fix_drc.py jog replaced by new jog at x=11
    (16,     29.285, 11,    29.285,'+3V3',    F_Cu),
    # +3V3 F.Cu: bus left segment replaced with longer (11,8)→(61,8)
    (16,     8,      61,    8,     '+3V3',    F_Cu),
    # +3V3 F.Cu: (73,6)→(85,6) runs through I2C_SDA via at (75,6)
    (73,     6,      85,    6,     '+3V3',    F_Cu),
    # +3V3 F.Cu: (73,6)→(73,25) passes through U2 pad3 at (73.08,23)
    (73,     6,      73,    25,    '+3V3',    F_Cu),
    # +3V3 F.Cu: old U3/C2 route (replaced by right-side route via x=90,y=57)
    (73,     25,     68,    30,    '+3V3',    F_Cu),
    (68,     30,     68,    52,    '+3V3',    F_Cu),
    (68,     52,     81,    51,    '+3V3',    F_Cu),
    # DATA F.Cu: (52,6)→(63,6) runs through R1 pad1[+3V3] at (61,6)
    (52,     6,      63,    6,     'DATA',    F_Cu),
    # DATA F.Cu: (52,11)→(52,6) crosses +3V3 bus at y=8 and hits R1 pad1
    (52,     11,     52,    6,     'DATA',    F_Cu),
    # DATA F.Cu: (52,23)→(70.54,23) passes through U2 pad1[+3V3] at (68,23)
    (52,     23,     70.54, 23,    'DATA',    F_Cu),
    # DATA F.Cu: starts too close to U1 pad13 (no-net); rerouted to start right
    (34,     29.285, 42,    21,    'DATA',    F_Cu),
    # I2C_SDA B.Cu: y=6 horizontal overlaps I2C_SCL at y=6
    (52,     6,      75,    6,     'I2C_SDA', B_Cu),
    (52,     15,     52,    6,     'I2C_SDA', B_Cu),
    (75,     6,      75,    20,    'I2C_SDA', B_Cu),
    # I2C_SDA B.Cu: diagonal passes too close to U2 pads at (75.62,23) and (73.08,23)
    (75,     20,     73.08, 30,    'I2C_SDA', B_Cu),
    (73.08,  30,     73.08, 52,    'I2C_SDA', B_Cu),
    # I2C_SDA B.Cu: diagonal start too close to I2C_SCL via at (34,30.555)
    (34,     31.825, 42,    25,    'I2C_SDA', B_Cu),
    # I2C_SCL B.Cu: y=6 horizontal runs through I2C_SDA via at (75,6)
    (48,     6,      87,    6,     'I2C_SCL', B_Cu),
    (48,     17,     48,    6,     'I2C_SCL', B_Cu),
]

tracks_to_remove = []
for t in board.GetTracks():
    for spec in REMOVE_SPECS:
        if tmatch(t, *spec):
            tracks_to_remove.append(t)
            break
print(f"  {len(tracks_to_remove)}/{len(REMOVE_SPECS)} tracks matched for removal")

# ── PHASE 2: Zone connections ────────────────────────────────────────────────
for pad in pads_to_isolate:
    pad.SetZoneConnection(1)   # 1 = NONE: zone respects clearance around pad
print(f"✓ Zone connections set to NONE for {len(pads_to_isolate)} pads")

# ── PHASE 3: Downsize I2C vias ───────────────────────────────────────────────
for via in vias_to_resize:
    via.SetWidth(mm(0.8))
    via.SetDrill(mm(0.4))
print(f"✓ Resized {len(vias_to_resize)} vias → 0.8mm / 0.4mm drill")

# ── PHASE 4: Remove tracks ───────────────────────────────────────────────────
for t in tracks_to_remove:
    board.Remove(t)
print(f"✓ Removed {len(tracks_to_remove)} tracks")

# ── PHASE 5: Add replacement tracks ─────────────────────────────────────────
def add_seg(x1, y1, x2, y2, net_name, width=0.8, layer=F_Cu):
    t = pcbnew.PCB_TRACK(board)
    t.SetStart(V(x1, y1))
    t.SetEnd(V(x2, y2))
    t.SetWidth(mm(width))
    t.SetLayer(layer)
    net = board.FindNet(net_name)
    if net:
        t.SetNet(net)
    board.Add(t)

# GND: jog to x=13 immediately from pad3, run vertical to C1 pad2 and GND via
add_seg(16,    30.555, 13,    30.555, 'GND')
add_seg(13,    30.555, 13,    55,     'GND')

# +3V3: extend bus left to x=11, feed pad2 and C1 via x=11 vertical
add_seg(11,    8,      61,    8,      '+3V3')        # bus left (replaces 16→61)
add_seg(11,    8,      11,    29.285, '+3V3')        # vertical down to jog level
add_seg(11,    29.285, 16,    29.285, '+3V3')        # jog right to U1 pad2
# +3V3: right-side route to R3, U3 pad1, C2 pad1 (avoids all pads via y=57 detour)
add_seg(85,    6,      85,    8,      '+3V3')        # R3 stub to bus
add_seg(85,    8,      90,    8,      '+3V3')        # bus extension right
add_seg(90,    8,      90,    57,     '+3V3')        # right branch down
add_seg(90,    57,     81,    57,     '+3V3')        # horizontal toward U3
add_seg(81,    57,     68,    57,     '+3V3')        # continue left to U3 pad1 x
add_seg(68,    57,     68,    52,     '+3V3')        # up to U3 pad1
add_seg(81,    57,     81,    51,     '+3V3')        # C2 pad1 branch at T-junction

# DATA: avoid R1 pad1 by dropping below y=6; avoid U2 pad1 by routing at y=21
add_seg(63,    6,      63,    11,     'DATA', 0.5)   # R1 pad2 stub down
add_seg(63,    11,     52,    11,     'DATA', 0.5)   # connect to main vertical
add_seg(52,    23,     52,    21,     'DATA', 0.5)   # turn up before U2
add_seg(52,    21,     70.54, 21,     'DATA', 0.5)   # run above U2 pad row
add_seg(70.54, 21,     70.54, 23,     'DATA', 0.5)   # stub down to U2 pad2
add_seg(34,    29.285, 38,    29.285, 'DATA', 0.5)   # go right from U1 pad14
add_seg(38,    29.285, 42,    21,     'DATA', 0.5)   # diagonal to existing junction

# I2C_SDA B.Cu: reroute to y=3 horizontal, branch to U3 via x=65 (clear of U2)
add_seg(52,    15,     52,    3,      'I2C_SDA', 0.5, B_Cu)
add_seg(52,    3,      65,    3,      'I2C_SDA', 0.5, B_Cu)  # split at T-junction
add_seg(65,    3,      75,    3,      'I2C_SDA', 0.5, B_Cu)
add_seg(75,    3,      75,    6,      'I2C_SDA', 0.5, B_Cu)  # stub to via at (75,6)
add_seg(65,    3,      65,    50,     'I2C_SDA', 0.5, B_Cu)  # branch for U3 pad3
add_seg(65,    50,     73.08, 50,     'I2C_SDA', 0.5, B_Cu)
add_seg(73.08, 50,     73.08, 52,     'I2C_SDA', 0.5, B_Cu)  # to U3 pad3
add_seg(34,    31.825, 38,    31.825, 'I2C_SDA', 0.5, B_Cu)  # go right from pad16
add_seg(38,    31.825, 42,    25,     'I2C_SDA', 0.5, B_Cu)  # diagonal to chain

# I2C_SCL B.Cu: reroute to y=9 horizontal, clear of I2C_SDA via at (75,6)
add_seg(48,    17,     48,    9,      'I2C_SCL', 0.5, B_Cu)
add_seg(48,    9,      87,    9,      'I2C_SCL', 0.5, B_Cu)
add_seg(87,    9,      87,    6,      'I2C_SCL', 0.5, B_Cu)  # stub to via at (87,6)

print("✓ Replacement tracks added")

# ── PHASE 6: Rebuild connectivity, fill zones, save ──────────────────────────
board.BuildConnectivity()
filler = pcbnew.ZONE_FILLER(board)
filler.Fill(board.Zones())
print("✓ Connectivity rebuilt, zones filled")

board.Save(PCB_PATH)
print(f"✓ Saved: {PCB_PATH}")
