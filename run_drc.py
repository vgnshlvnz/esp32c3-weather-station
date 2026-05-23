#!/usr/bin/env python3
"""Run KiCad DRC on the PCB and report all violations."""
import sys
import os

# KiCad's pcbnew module path
sys.path.insert(0, '/usr/lib/kicad/lib/python3/dist-packages')

import pcbnew

PCB_PATH = os.path.join(os.path.dirname(__file__), 'esp32c3-dht22-bme280.kicad_pcb')

REPORT_PATH = os.path.join(os.path.dirname(__file__), 'drc_report.txt')

board = pcbnew.LoadBoard(PCB_PATH)

# WriteDRCReport runs DRC and writes a report
result = pcbnew.WriteDRCReport(board, REPORT_PATH, pcbnew.EDA_UNITS_MILLIMETRES, True)
print(f"DRC completed, report written: {result}")

# Parse and display the report
with open(REPORT_PATH) as f:
    report = f.read()
print("\n=== DRC Report ===")
print(report)

# Also check board dimensions for cost estimate
bbox = board.GetBoardEdgesBoundingBox()
w_mm = pcbnew.ToMM(bbox.GetWidth())
h_mm = pcbnew.ToMM(bbox.GetHeight())
area_cm2 = (w_mm * h_mm) / 100
print(f"\n=== Board Info ===")
print(f"Dimensions: {w_mm:.1f} mm x {h_mm:.1f} mm")
print(f"Area: {area_cm2:.1f} cm²")
print(f"Layers: {len([l for l in board.GetEnabledLayers().Seq() if l in [pcbnew.F_Cu, pcbnew.B_Cu]])} copper")
