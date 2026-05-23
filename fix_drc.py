#!/usr/bin/env python3
"""Fix all DRC violations in the ESP32-C3 weather station PCB.

Operation order matters — board.Remove() corrupts SWIG list iterators, so
Footprints() and GetDrawings() calls must come BEFORE any Remove() calls.
"""
import sys, os
sys.path.insert(0, '/usr/lib/kicad/lib/python3/dist-packages')
import pcbnew

PCB_PATH = os.path.join(os.path.dirname(__file__), 'esp32c3-dht22-bme280.kicad_pcb')

def mm(v): return pcbnew.FromMM(v)
def tomm(v): return pcbnew.ToMM(v)
def V(x, y): return pcbnew.VECTOR2I(mm(x), mm(y))

board = pcbnew.LoadBoard(PCB_PATH)

# ── STEP 1: Collect items to remove (before any Remove() calls) ───────────
# Pad positions and silkscreen must be done first (Footprints() iterator works here)

# 1a. Fix pad local positions
u1_left  = {str(i): (-9.0, -3.985 + (i-1)*1.27)  for i in range(1, 13)}
u1_right = {str(i): ( 9.0, -3.985 + (i-13)*1.27) for i in range(13, 25)}

pad_offsets = {
    'C1': {'1': (-1.0, 0.0), '2': (1.0, 0.0)},
    'C2': {'1': (-1.0, 0.0), '2': (1.0, 0.0)},
    'R1': {'1': (-1.0, 0.0), '2': (1.0, 0.0)},
    'R2': {'1': (-1.0, 0.0), '2': (1.0, 0.0)},
    'R3': {'1': (-1.0, 0.0), '2': (1.0, 0.0)},
    'U1': {**u1_left, **u1_right},
    'U2': {'1': (-4.0, -1.0), '2': (-1.46, -1.0), '3': (1.08, -1.0), '4': (3.62, -1.0)},
    'U3': {'1': (-4.0,  0.0), '2': (-1.46,  0.0), '3': (1.08,  0.0), '4': (3.62,  0.0)},
}

for fp in board.Footprints():
    ref = fp.GetReference()
    if ref not in pad_offsets:
        continue
    for pad in fp.Pads():
        pnum = pad.GetNumber()
        if pnum in pad_offsets[ref]:
            dx, dy = pad_offsets[ref][pnum]
            pad.SetPos0(V(dx, dy))
print("✓ Pad positions fixed")

# 1b. Fix silkscreen text positions (all were at (0,0) → silk_overlap on every FP)
for fp in board.Footprints():
    fp.Reference().SetPos0(V(0, -2.5))
    fp.Value().SetPos0(V(0,  2.5))
print("✓ Silkscreen texts repositioned")

# ── STEP 2: Collect Edge.Cuts drawings and tracks to remove ──────────────
# GetDrawings() and GetTracks() must be called BEFORE any Remove() calls.

edge_cuts_to_remove = [
    item for item in board.GetDrawings()
    if item.GetLayer() == pcbnew.Edge_Cuts
]

def track_matches(t, x1, y1, x2, y2, tol=0.02):
    sx, sy = tomm(t.GetStart().x), tomm(t.GetStart().y)
    ex, ey = tomm(t.GetEnd().x),   tomm(t.GetEnd().y)
    fwd = abs(sx-x1)<tol and abs(sy-y1)<tol and abs(ex-x2)<tol and abs(ey-y2)<tol
    rev = abs(sx-x2)<tol and abs(sy-y2)<tol and abs(ex-x1)<tol and abs(ey-y1)<tol
    return fwd or rev

bad_track_specs = [
    (16, 29.285, 16, 55),   # +3V3 overlap with GND on x=16 (duplicate A)
    (16, 55, 16, 29.285),   # same segment reversed (duplicate B)
    (16, 55, 11, 55),       # old C1 +3V3 branch (rerouted via x=11)
    (63,  6, 73,  6),       # +3V3 backbone through R1 DATA pad (conflict)
    (63,  6, 63, 23),       # same conflict, downward branch
    (63, 23, 68, 23),       # orphaned after above removals
    (75,  6, 75,  6),       # zero-length I2C_SDA artifact
    (87,  6, 87,  6),       # zero-length I2C_SCL artifact
]

tracks_to_remove = []
for track in board.GetTracks():
    if track.GetClass() != 'PCB_TRACK':
        continue
    for spec in bad_track_specs:
        if track_matches(track, *spec):
            tracks_to_remove.append(track)
            break

print(f"  Identified {len(edge_cuts_to_remove)} Edge.Cuts + {len(tracks_to_remove)} bad tracks to remove")

# ── STEP 3: Now perform all Remove() + Add() operations ───────────────────
# (After this point, Footprints() and GetDrawings() iterators are no longer safe)

# 3a. Remove bad items
for item in edge_cuts_to_remove:
    board.Remove(item)
for track in tracks_to_remove:
    board.Remove(track)
print(f"✓ Removed {len(edge_cuts_to_remove)} Edge.Cuts + {len(tracks_to_remove)} track segments")

# 3b. Add corrected 6-segment chamfered board outline
outline_segs = [
    (6,   0,   100, 0),    # top edge
    (100, 0,   100, 64),   # right edge
    (100, 64,  94,  70),   # bottom-right chamfer
    (94,  70,  0,   70),   # bottom edge
    (0,   70,  0,   6),    # left edge
    (0,   6,   6,   0),    # top-left chamfer
]
for (sx, sy, ex, ey) in outline_segs:
    seg = pcbnew.PCB_SHAPE(board)
    seg.SetShape(pcbnew.SHAPE_T_SEGMENT)
    seg.SetLayer(pcbnew.Edge_Cuts)
    seg.SetStart(V(sx, sy))
    seg.SetEnd(V(ex, ey))
    seg.SetWidth(mm(0.1))
    board.Add(seg)
print("✓ Board outline fixed (6-segment chamfered rectangle)")

# 3c. Add rerouted +3V3 tracks
def add_seg(x1, y1, x2, y2, net_name, width=0.8, layer=pcbnew.F_Cu):
    t = pcbnew.PCB_TRACK(board)
    t.SetStart(V(x1, y1))
    t.SetEnd(V(x2, y2))
    t.SetWidth(mm(width))
    t.SetLayer(layer)
    net = board.FindNet(net_name)
    if net:
        t.SetNet(net)
    board.Add(t)

# +3V3 bus extension (replaces conflicting (63,6)→(73,6) route)
add_seg(61, 8,  85, 8,  '+3V3')        # horizontal bus from R1 area to R3 area
add_seg(73, 6,  73, 8,  '+3V3')        # stub: R2 pad1 → bus at y=8
add_seg(68, 8,  68, 23, '+3V3')        # branch: bus → U2 pad1

# +3V3 to C1: rerouted via x=11 (replaces route that overlapped GND at x=16)
add_seg(16, 29.285, 11, 29.285, '+3V3')  # horizontal jog left
add_seg(11, 29.285, 11, 55,     '+3V3')  # vertical down to C1 pad1
print("✓ Track routing fixed")

# ── STEP 4: Rebuild connectivity and fill zones ───────────────────────────
board.BuildConnectivity()
filler = pcbnew.ZONE_FILLER(board)
filler.Fill(board.Zones())
print("✓ Connectivity rebuilt, zones filled")

# ── STEP 5: Save ──────────────────────────────────────────────────────────
board.Save(PCB_PATH)
print(f"✓ Saved: {PCB_PATH}")
