#!/bin/sh
# Regenerate the schematic, board and fab files, and stop on any ERC or DRC problem. macOS paths; needs KiCad 10.
set -e
cd "$(dirname "$0")"
K=/Applications/KiCad/KiCad.app/Contents
cli="$K/MacOS/kicad-cli"
tmp=$(mktemp -d)
# Use KiCad's stock libraries whatever the user's own settings say.
export KICAD_CONFIG_HOME="$tmp/config" KICAD10_SYMBOL_DIR="$K/SharedSupport/symbols"
export KICAD10_FOOTPRINT_DIR="$K/SharedSupport/footprints" KICAD10_3DMODEL_DIR="$K/SharedSupport/3dmodels"
mkdir -p "$KICAD_CONFIG_HOME/10.0"
cp "$K/SharedSupport/template/sym-lib-table" "$K/SharedSupport/template/fp-lib-table" "$KICAD_CONFIG_HOME/10.0/"
python3 scripts/make_sch.py
"$cli" sch erc --severity-all --exit-code-violations -o "$tmp/erc.rpt" sound-led.kicad_sch
"$cli" sch export netlist -o "$tmp/sound-led.net" sound-led.kicad_sch
"$K/Frameworks/Python.framework/Versions/Current/bin/python3" scripts/make_pcb.py "$tmp/sound-led.net"
"$cli" pcb drc --severity-all --schematic-parity --refill-zones --exit-code-violations -o "$tmp/drc.rpt" sound-led.kicad_pcb
python3 scripts/simulate.py "$tmp/sound-led.net"
rm -rf fab; mkdir -p fab/gerbers
"$cli" pcb export gerbers -l F.Cu,B.Cu,F.Mask,B.Mask,F.Paste,B.Paste,F.SilkS,B.SilkS,Edge.Cuts -o fab/gerbers sound-led.kicad_pcb
"$cli" pcb export drill -o fab/gerbers/ sound-led.kicad_pcb
"$cli" pcb export pos --format csv --units mm --side both -o "$tmp/pos.csv" sound-led.kicad_pcb
sed '1s/.*/Designator,Val,Package,Mid X,Mid Y,Rotation,Layer/' "$tmp/pos.csv" > fab/positions.csv
"$cli" sch export bom --group-by Value,Footprint --fields 'Value,Reference,Footprint,LCSC,${QUANTITY}' --labels 'Comment,Designator,Footprint,LCSC Part #,Quantity' --ref-range-delimiter '' -o fab/bom.csv sound-led.kicad_sch
"$cli" sch export pdf -o fab/schematic.pdf sound-led.kicad_sch
for s in top bottom; do "$cli" pcb render --side $s --zoom 2.4 -w 1600 --height 460 --quality high -o fab/render-$s.png sound-led.kicad_pcb; done
(cd fab/gerbers && zip -qr ../sound-led-gerbers.zip .)
echo "all checks passed"
