#!/usr/bin/env python3
"""
kicad_gerber_export.py

Export Gerber files and NC drill files from the ESP32-C3 DHT22 BME280
KiCad PCB project using the pcbnew Python API.

Usage:
    python kicad_gerber_export.py

Output:
    ./gerbers/  — directory containing all Gerber layers and drill file
"""

import os
import sys

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
PCB_FILE = os.path.join(PROJECT_DIR, "esp32c3-dht22-bme280.kicad_pcb")
GERBER_DIR = os.path.join(PROJECT_DIR, "gerbers")


def main() -> None:
    import pcbnew

    os.makedirs(GERBER_DIR, exist_ok=True)

    board = pcbnew.LoadBoard(PCB_FILE)
    print(f"Loading board: {PCB_FILE}")
    print(f"Footprints: {len(board.GetFootprints())}, "
          f"Nets: {len(board.GetNetsByName())}")
    print()

    # ── Gerber layers ──────────────────────────────────────────
    plot_ctrl = pcbnew.PLOT_CONTROLLER(board)
    plot_opts = plot_ctrl.GetPlotOptions()

    plot_opts.SetOutputDirectory(GERBER_DIR)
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

    layers = [
        (pcbnew.F_Cu, "F_Cu"),
        (pcbnew.B_Cu, "B_Cu"),
        (pcbnew.F_SilkS, "F_SilkS"),
        (pcbnew.B_SilkS, "B_SilkS"),
        (pcbnew.F_Mask, "F_Mask"),
        (pcbnew.B_Mask, "B_Mask"),
        (pcbnew.Edge_Cuts, "Edge_Cuts"),
    ]

    print("Exporting Gerber layers...")
    for layer, name in layers:
        plot_ctrl.SetLayer(layer)
        plot_ctrl.OpenPlotfile(name, pcbnew.PLOT_FORMAT_GERBER, "gerber")
        plot_ctrl.PlotLayer()
        print(f"  {name:12s}  OK")

    # ── NC drill file ──────────────────────────────────────────
    print()
    print("Exporting NC drill file...")
    drill_writer = pcbnew.EXCELLON_WRITER(board)
    drill_writer.SetFormat(True)
    drill_writer.SetOptions(True, True, pcbnew.VECTOR2I(0, 0), True)
    drill_writer.SetMergeOption(False)
    drill_writer.CreateDrillandMapFilesSet(GERBER_DIR, True, True)
    print("  Drill         OK")

    print()
    print(f"Done! {len(os.listdir(GERBER_DIR))} files written to {GERBER_DIR}/")
    print()
    print("Generated files:")
    for f in sorted(os.listdir(GERBER_DIR)):
        fpath = os.path.join(GERBER_DIR, f)
        size = os.path.getsize(fpath)
        print(f"  {f:45s}  {size:>8,d} bytes")

    print()
    print("You can send these files to a PCB manufacturer (JLCPCB, PCBWay, etc.).")


if __name__ == "__main__":
    main()
