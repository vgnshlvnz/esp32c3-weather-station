#!/usr/bin/env python3
"""
Build the ESP32-C3 + DHT22 + BME280 student lab board
using pcbnew Python API. Output: valid KiCad 7 .kicad_pcb
"""

import pcbnew
import math, os

# ── helpers ──────────────────────────────────────────────────
def mm(v): return pcbnew.VECTOR2I_MM(v[0], v[1])

def add_track(board, pts, layer, net, width=0.5):
    """Add a track segment between consecutive points."""
    tracks = []
    for i in range(len(pts)-1):
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(mm(pts[i]))
        t.SetEnd(mm(pts[i+1]))
        t.SetLayer(layer)
        t.SetWidth(int(width * 1e6))
        t.SetNet(net)
        board.Add(t)
        tracks.append(t)
    return tracks

def add_via(board, pt, layers, net, drill=0.8, dia=1.2):
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(mm(pt))
    v.SetLayerPair(layers[0], layers[1])
    v.SetWidth(int(dia * 1e6))
    v.SetDrill(int(drill * 1e6))
    v.SetNet(net)
    board.Add(v)
    return v

def make_fp(board, ref, value, pos, layer=pcbnew.F_Cu):
    fp = pcbnew.FOOTPRINT(board)
    fp.SetReference(ref)
    fp.SetValue(value)
    fp.SetLayer(layer)
    fp.SetPosition(mm(pos))
    board.Add(fp)
    return fp

def add_smd_pad(fp, name, pos, size, net=None, layers=None):
    pad = pcbnew.PAD(fp)
    pad.SetName(name)
    pad.SetShape(pcbnew.PAD_SHAPE_RECT)
    pad.SetAttribute(pcbnew.PAD_ATTRIB_SMD)
    pad.SetPosition(mm(pos))
    pad.SetSize(mm(size))
    if layers is not None:
        lset = pcbnew.LSET()
        for l in layers:
            lset.AddLayer(l)
        pad.SetLayerSet(lset)
    else:
        pad.SetLayerSet(pcbnew.LSET(pcbnew.F_Cu))
    if net is not None:
        pad.SetNet(net)
    fp.Add(pad)
    return pad

def add_tht_pad(fp, name, pos, size=(1.8, 1.8), drill=0.9, net=None):
    pad = pcbnew.PAD(fp)
    pad.SetName(name)
    pad.SetShape(pcbnew.PAD_SHAPE_CIRCLE)
    pad.SetAttribute(pcbnew.PAD_ATTRIB_PTH)
    pad.SetPosition(mm(pos))
    pad.SetSize(mm(size))
    pad.SetDrillSize(pcbnew.VECTOR2I(int(drill * 1e6), int(drill * 1e6)))
    lset = pcbnew.LSET()
    lset.AddLayer(pcbnew.F_Cu)
    lset.AddLayer(pcbnew.B_Cu)
    pad.SetLayerSet(lset)
    if net is not None:
        pad.SetNet(net)
    fp.Add(pad)
    return pad

def add_gr_line(board, start, end, layer, width=0.1, net=None):
    l = pcbnew.PCB_SHAPE()
    l.SetShape(pcbnew.SHAPE_T_SEGMENT)
    l.SetStart(mm(start))
    l.SetEnd(mm(end))
    l.SetLayer(layer)
    l.SetWidth(int(width * 1e6))
    if net is not None:
        l.SetNet(net)
    board.Add(l)
    return l

def add_gr_text(board, text, pos, layer, size=1.2, thickness=0.2):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(text)
    t.SetPosition(mm(pos))
    t.SetLayer(layer)
    t.SetTextSize(mm((size, size)))
    t.SetTextThickness(int(thickness * 1e6))
    board.Add(t)
    return t

# ── main ─────────────────────────────────────────────────────
board = pcbnew.BOARD()

# Nets — create via NETINFO_ITEM + board.Add()
net_items = {}
for name in ['GND', '+3V3', 'DATA', 'I2C_SDA', 'I2C_SCL']:
    ni = pcbnew.NETINFO_ITEM(board, name)
    board.Add(ni)
    net_items[name] = ni

# Look up nets by name after adding
def net(name): return board.FindNet(name)

net_gnd  = net('GND')
net_3v3  = net('+3V3')
net_data = net('DATA')
net_sda  = net('I2C_SDA')
net_scl  = net('I2C_SCL')

# ── Board outline (Edge.Cuts) ───────────────────────────────
board_outline = [
    (0,0), (100,0), (100,70), (0,70), (0,0),
    # corner clips
    (0,6), (6,0),
    (100,64), (94,70),
]
for i in range(len(board_outline)-1):
    add_gr_line(board, board_outline[i], board_outline[i+1], pcbnew.Edge_Cuts, 0.1)

# ── Decorative frame (F.SilkS) ──────────────────────────────
frame = [(1,1), (93,1), (93,66), (1,66), (1,1)]
for i in range(len(frame)-1):
    e = frame[i]; f = frame[i+1]
    add_gr_line(board, e, f, pcbnew.F_SilkS, 0.15)
add_gr_line(board, (1,7), (7,1), pcbnew.F_SilkS, 0.15)
add_gr_line(board, (93,60), (87,66), pcbnew.F_SilkS, 0.15)

# ── Silkscreen labels ───────────────────────────────────────
labels = [
    ("MCU",              (25, 16)),
    ("TEMP/HUMIDITY",    (72, 10)),
    ("PRESSURE/TEMP/HUMID", (72, 42)),
    ("PULL-UPS",         (80, 4)),
    ("DECOUPLING",       (12, 52)),
    ("ESP32-C3 | DHT22 | BME280  —  Student Lab Board v1.0", (50, 67)),
]
for text, pos in labels:
    add_gr_text(board, text, pos, pcbnew.F_SilkS, 1.2, 0.2)

# ── Signal-flow arrows ──────────────────────────────────────
add_gr_line(board, (37,28), (44,28), pcbnew.F_SilkS, 0.2)
add_gr_line(board, (44,26), (47,28), pcbnew.F_SilkS, 0.2)
add_gr_line(board, (44,30), (47,28), pcbnew.F_SilkS, 0.2)
add_gr_line(board, (37,30), (44,30), pcbnew.F_SilkS, 0.2)
add_gr_line(board, (44,28), (44,32), pcbnew.F_SilkS, 0.2)
add_gr_line(board, (37,34), (44,34), pcbnew.F_SilkS, 0.2)

# ══════════════════════════════════════════════════════════════
# U1  —  ESP32-C3 SuperMini
# Module center: (25, 32). 2 rows × 12 pads, 1.27 mm pitch.
# Left row X=16, Right row X=34.  Y offsets from center: ±6.985..0.635 step 1.27
# ══════════════════════════════════════════════════════════════
u1 = make_fp(board, 'U1', 'ESP32-C3', (25, 32))

y_ofs = [-6.985, -5.715, -4.445, -3.175, -1.905, -0.635, 0.635, 1.905, 3.175, 4.445, 5.715, 6.985]
# Pin map: pad_number -> (x_rel, y_rel, net)
pins_left = {
    '1':  (16, y_ofs[0], None),    # 5V
    '2':  (16, y_ofs[1], net_3v3), # 3V3
    '3':  (16, y_ofs[2], net_gnd), # GND
    '4':  (16, y_ofs[3], None),
    '5':  (16, y_ofs[4], None),
    '6':  (16, y_ofs[5], None),
    '7':  (16, y_ofs[6], None),
    '8':  (16, y_ofs[7], None),
    '9':  (16, y_ofs[8], None),
    '10': (16, y_ofs[9], None),
    '11': (16, y_ofs[10], None),
    '12': (16, y_ofs[11], None),
}
pins_right = {
    '13': (34, y_ofs[0], None),
    '14': (34, y_ofs[1], net_data),  # GPIO8 → DATA
    '15': (34, y_ofs[2], net_scl),   # GPIO7 → I2C_SCL
    '16': (34, y_ofs[3], net_sda),   # GPIO6 → I2C_SDA
    '17': (34, y_ofs[4], None),
    '18': (34, y_ofs[5], None),
    '19': (34, y_ofs[6], None),
    '20': (34, y_ofs[7], None),
    '21': (34, y_ofs[8], None),
    '22': (34, y_ofs[9], None),
    '23': (34, y_ofs[10], None),
    '24': (34, y_ofs[11], None),
}
pad_size_sm = (1.2, 0.7)
for pin_id, (x, y, net) in pins_left.items():
    add_smd_pad(u1, pin_id, (x, y), pad_size_sm, net)
for pin_id, (x, y, net) in pins_right.items():
    add_smd_pad(u1, pin_id, (x, y), pad_size_sm, net)

# ══════════════════════════════════════════════════════════════
# U2  —  DHT22  (4-pin THT, 2.54 mm pitch)
# Center: (72, 24), pins at Y=23
# ══════════════════════════════════════════════════════════════
u2 = make_fp(board, 'U2', 'DHT22', (72, 24))
add_tht_pad(u2, '1', (68,   23), net=net_3v3)  # VCC
add_tht_pad(u2, '2', (70.54, 23), net=net_data) # DATA
add_tht_pad(u2, '3', (73.08, 23))               # NC
add_tht_pad(u2, '4', (75.62, 23), net=net_gnd)  # GND

# ══════════════════════════════════════════════════════════════
# U3  —  BME280  (4-pin THT, 2.54 mm pitch)
# Center: (72, 52), pins at Y=52
# ══════════════════════════════════════════════════════════════
u3 = make_fp(board, 'U3', 'BME280', (72, 52))
add_tht_pad(u3, '1', (68,   52), net=net_3v3)  # VCC
add_tht_pad(u3, '2', (70.54, 52), net=net_gnd) # GND
add_tht_pad(u3, '3', (73.08, 52), net=net_sda) # SDA
add_tht_pad(u3, '4', (75.62, 52), net=net_scl) # SCL

# ══════════════════════════════════════════════════════════════
# R1  —  10k DATA pull-up  (1206 SMD)
# Center: (62, 6)
# ══════════════════════════════════════════════════════════════
r1 = make_fp(board, 'R1', '10k', (62, 6))
add_smd_pad(r1, '1', (61, 6), (1.0, 0.9), net_3v3)
add_smd_pad(r1, '2', (63, 6), (1.0, 0.9), net_data)

# ══════════════════════════════════════════════════════════════
# R2  —  4k7 I2C_SDA pull-up  (1206 SMD)
# Center: (74, 6)
# ══════════════════════════════════════════════════════════════
r2 = make_fp(board, 'R2', '4k7', (74, 6))
add_smd_pad(r2, '1', (73, 6), (1.0, 0.9), net_3v3)
add_smd_pad(r2, '2', (75, 6), (1.0, 0.9), net_sda)

# ══════════════════════════════════════════════════════════════
# R3  —  4k7 I2C_SCL pull-up  (1206 SMD)
# Center: (86, 6)
# ══════════════════════════════════════════════════════════════
r3 = make_fp(board, 'R3', '4k7', (86, 6))
add_smd_pad(r3, '1', (85, 6), (1.0, 0.9), net_3v3)
add_smd_pad(r3, '2', (87, 6), (1.0, 0.9), net_scl)

# ══════════════════════════════════════════════════════════════
# C1  —  100 nF ESP32 decoupling  (1206 SMD)
# Center: (12, 55)
# ══════════════════════════════════════════════════════════════
c1 = make_fp(board, 'C1', '100nF', (12, 55))
add_smd_pad(c1, '1', (11, 55), (1.0, 0.9), net_3v3)
add_smd_pad(c1, '2', (13, 55), (1.0, 0.9), net_gnd)

# ══════════════════════════════════════════════════════════════
# C2  —  100 nF BME280 decoupling  (1206 SMD)
# Center: (82, 51)
# ══════════════════════════════════════════════════════════════
c2 = make_fp(board, 'C2', '100nF', (82, 51))
add_smd_pad(c2, '1', (81, 51), (1.0, 0.9), net_3v3)
add_smd_pad(c2, '2', (83, 51), (1.0, 0.9), net_gnd)

# ══════════════════════════════════════════════════════════════
# ROUTING
# ══════════════════════════════════════════════════════════════

F_Cu = pcbnew.F_Cu
B_Cu = pcbnew.B_Cu

# ── +3V3 (net_3v3) on F.Cu, 0.8mm ─────────────────────────
# U1 pad 2 (16, 29.285) → C1 pin1 (11, 55) → rail to R1-R3 → DHT22 VCC → BME280 VCC → C2
add_track(board, [(16, 29.285), (16, 55), (11, 55)], F_Cu, net_3v3, 0.8)
add_track(board, [(16, 29.285), (16, 8), (61, 8), (61, 6)], F_Cu, net_3v3, 0.8)
add_track(board, [(63, 6), (73, 6), (85, 6)], F_Cu, net_3v3, 0.8)
add_track(board, [(63, 6), (63, 23), (68, 23)], F_Cu, net_3v3, 0.8)
add_track(board, [(73, 6), (73, 25), (68, 30), (68, 52)], F_Cu, net_3v3, 0.8)
add_track(board, [(68, 52), (81, 51)], F_Cu, net_3v3, 0.8)

# ── GND (net_gnd) on F.Cu, 0.8mm (plus B.Cu pour) ─────────
add_track(board, [(16, 30.555), (16, 55), (13, 55)], F_Cu, net_gnd, 0.8)
# Vias for GND components to B.Cu pour
add_via(board, (75.62, 23), (F_Cu, B_Cu), net_gnd)
add_via(board, (70.54, 52), (F_Cu, B_Cu), net_gnd)
add_via(board, (83, 51), (F_Cu, B_Cu), net_gnd)
# ESP32 GND via
add_via(board, (16, 30.555), (F_Cu, B_Cu), net_gnd)
# C1 GND via
add_via(board, (13, 55), (F_Cu, B_Cu), net_gnd)

# ── DATA (net_data) on F.Cu, 0.5mm, 45° ───────────────────
add_track(board, [(34, 29.285), (42, 21), (52, 11)], F_Cu, net_data)
# Branch to R1 pin2
add_track(board, [(52, 11), (52, 6), (63, 6)], F_Cu, net_data)
# Branch to DHT22 DATA
add_track(board, [(52, 11), (52, 23), (70.54, 23)], F_Cu, net_data)

# ── I2C_SDA (net_sda) on B.Cu, 0.5mm, via at U1 ──────────
add_via(board, (34, 31.825), (F_Cu, B_Cu), net_sda)
add_track(board, [(34, 31.825), (42, 25), (52, 15)], B_Cu, net_sda)
add_track(board, [(52, 15), (52, 6), (75, 6)], B_Cu, net_sda)
add_track(board, [(75, 6), (75, 20), (73.08, 30), (73.08, 52)], B_Cu, net_sda)
# Via at R2 pin2 to connect SMD pad to B.Cu
add_via(board, (75, 6), (F_Cu, B_Cu), net_sda)
add_track(board, [(75, 6), (75, 6)], F_Cu, net_sda)  # stub to via

# ── I2C_SCL (net_scl) on B.Cu, 0.5mm, via at U1 ──────────
add_via(board, (34, 30.555), (F_Cu, B_Cu), net_scl)
add_track(board, [(34, 30.555), (40, 25), (48, 17)], B_Cu, net_scl)
add_track(board, [(48, 17), (48, 6), (87, 6)], B_Cu, net_scl)
add_track(board, [(87, 6), (87, 20), (82, 25), (80, 27), (80, 52), (75.62, 52)], B_Cu, net_scl)
# Via at R3 pin2
add_via(board, (87, 6), (F_Cu, B_Cu), net_scl)
add_track(board, [(87, 6), (87, 6)], F_Cu, net_scl)

# ══════════════════════════════════════════════════════════════
# COPPER POURS  —  added via post-processing (avoids segfaulty zone API)
# ══════════════════════════════════════════════════════════════

# ══════════════════════════════════════════════════════════════
# SAVE
# ══════════════════════════════════════════════════════════════
output = '/home/vgnshlvnz/Documents/vgnshlvnzAI/weather-station/esp32c3-dht22-bme280.kicad_pcb'
board.Save(output)
print(f'Board saved to {output}')
print(f'Size: {__import__("os").path.getsize(output)} bytes')

# ── Post-process: add zone definitions as raw S‑expressions ──
with open(output, 'r') as f:
    data = f.read()

# Insert zones before the final closing paren
zone_gnd = """  (zone (net 1) (net_name "GND")
    (layer "B.Cu") (tstamp 00000000-0000-0000-0000-000000000001)
    (priority 1)
    (connect_pads (clearance 0.3))
    (min_thickness 0.25)
    (fill (mode polygon))
    (polygon
      (pts
        (xy 0 0) (xy 100 0) (xy 100 70) (xy 0 70)
      )
    )
  )
"""

zone_3v3 = """  (zone (net 2) (net_name "+3V3")
    (layer "F.Cu") (tstamp 00000000-0000-0000-0000-000000000002)
    (priority 2)
    (connect_pads (clearance 0.3))
    (min_thickness 0.25)
    (fill (mode polygon))
    (polygon
      (pts
        (xy 2 2) (xy 20 2) (xy 20 20) (xy 2 20)
      )
    )
  )
"""

data = data.rstrip()
if data.endswith(')'):
    data = data[:-1].rstrip() + '\n' + zone_gnd + zone_3v3 + ')\n'

with open(output, 'w') as f:
    f.write(data)

# Reload board to include zone definitions for export
board = pcbnew.LoadBoard(output)

# Verify export works via pcbnew API (kicad-cli has compatibility issues with this format)
plot_ctrl = pcbnew.PLOT_CONTROLLER(board)
plot_opts = plot_ctrl.GetPlotOptions()
gerber_dir = '/tmp/pcbnew_gen'
os.makedirs(gerber_dir, exist_ok=True)
plot_opts.SetOutputDirectory(gerber_dir)
plot_opts.SetPlotFrameRef(False)
plot_opts.SetAutoScale(False)
plot_opts.SetScale(1)
plot_opts.SetMirror(False)
plot_opts.SetUseGerberAttributes(True)
plot_opts.SetUseGerberX2format(True)
plot_opts.SetIncludeGerberNetlistInfo(True)
plot_opts.SetCreateGerberJobFile(True)
plot_opts.SetSubtractMaskFromSilk(False)
plot_opts.SetDrillMarksType(pcbnew.DRILL_MARKS_NO_DRILL_SHAPE)

for layer, name in [(pcbnew.F_Cu, 'F_Cu'), (pcbnew.B_Cu, 'B_Cu'),
                      (pcbnew.F_SilkS, 'F_SilkS'), (pcbnew.B_SilkS, 'B_SilkS'),
                      (pcbnew.F_Mask, 'F_Mask'), (pcbnew.B_Mask, 'B_Mask'),
                      (pcbnew.Edge_Cuts, 'Edge_Cuts')]:
    plot_ctrl.SetLayer(layer)
    plot_ctrl.OpenPlotfile(name, pcbnew.PLOT_FORMAT_GERBER, 'build_pcb')
    plot_ctrl.PlotLayer()

# Drill
drill_writer = pcbnew.EXCELLON_WRITER(board)
drill_writer.SetFormat(True)
drill_writer.SetOptions(True, True, pcbnew.VECTOR2I(0, 0), True)
drill_writer.SetMergeOption(False)
drill_writer.CreateDrillandMapFilesSet(gerber_dir, True, True)

print(f'GERBER EXPORT: OK ({len(os.listdir(gerber_dir))} files)')
