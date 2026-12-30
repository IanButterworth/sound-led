#!/bin/sh
# Regenerate both boards and their fab files, run every check, and stop on any problem. macOS paths; needs KiCad 10.
set -e
cd "$(dirname "$0")/.."
K=/Applications/KiCad/KiCad.app/Contents
cli="$K/MacOS/kicad-cli"
tmp=$(mktemp -d)
# Use KiCad's stock libraries whatever the user's own settings say.
export KICAD_CONFIG_HOME="$tmp/config" KICAD10_SYMBOL_DIR="$K/SharedSupport/symbols"
export KICAD10_FOOTPRINT_DIR="$K/SharedSupport/footprints" KICAD10_3DMODEL_DIR="$K/SharedSupport/3dmodels"
mkdir -p "$KICAD_CONFIG_HOME/10.0"
cp "$K/SharedSupport/template/sym-lib-table" "$K/SharedSupport/template/fp-lib-table" "$KICAD_CONFIG_HOME/10.0/"

# board <path without extension> <schematic script> <layout module> <fab folder> <render height>
board() {
    b=$1; name=$(basename "$b"); fab=$4
    python3 "scripts/$2.py"
    "$cli" sch erc --severity-all --exit-code-violations -o "$tmp/$name-erc.rpt" "$b.kicad_sch"
    "$cli" sch export netlist -o "$tmp/$name.net" "$b.kicad_sch"
    "$K/Frameworks/Python.framework/Versions/Current/bin/python3" scripts/make_pcb.py "$tmp/$name.net" "$3"
    "$cli" pcb drc --severity-all --schematic-parity --refill-zones --exit-code-violations -o "$tmp/$name-drc.rpt" "$b.kicad_pcb"
    rm -rf "$fab"; mkdir -p "$fab/gerbers"
    "$cli" pcb export gerbers -l F.Cu,B.Cu,F.Mask,B.Mask,F.Paste,B.Paste,F.SilkS,B.SilkS,Edge.Cuts -o "$fab/gerbers" "$b.kicad_pcb"
    "$cli" pcb export drill -o "$fab/gerbers/" "$b.kicad_pcb"
    "$cli" sch export bom --group-by Value,Footprint --fields 'Value,Reference,Footprint,LCSC,${QUANTITY}' --labels 'Comment,Designator,Footprint,LCSC Part #,Quantity' --ref-range-delimiter '' -o "$fab/bom.csv" "$b.kicad_sch"
    "$cli" sch export pdf -o "$fab/schematic.pdf" "$b.kicad_sch"
    for s in top bottom; do "$cli" pcb render --side $s --zoom $6 -w 1600 --height $5 --quality high -o "$fab/render-$s.png" "$b.kicad_pcb"; done
    (cd "$fab/gerbers" && zip -qr "../$name-gerbers.zip" .)
}

(board light/sound-led make_sch node_layout light/fab 460 2.4
 "$cli" pcb export pos --format csv --units mm --side both -o "$tmp/pos.csv" light/sound-led.kicad_pcb
 sed '1s/.*/Designator,Val,Package,Mid X,Mid Y,Rotation,Layer/' "$tmp/pos.csv" > light/fab/positions.csv
 python3 scripts/simulate.py "$tmp/sound-led.net") > "$tmp/light.log" 2>&1 & light=$!
board hub/hub hub_sch hub_layout hub/fab 1200 1.2 > "$tmp/hub.log" 2>&1 & hub=$!
python3 control/test.py > "$tmp/control.log" 2>&1 & control=$!
make -s -C light/firmware test > "$tmp/firmware.log" 2>&1 & firmware=$!
ok=1
wait $light || ok=0; wait $hub || ok=0; wait $control || ok=0; wait $firmware || ok=0
for l in light hub control firmware; do echo "== $l"; grep -v Fontconfig "$tmp/$l.log"; done
[ $ok = 1 ] || { echo "FAILED, reports are in $tmp"; exit 1; }
echo "all checks passed"
