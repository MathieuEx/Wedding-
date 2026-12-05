#!/bin/sh
# Refabrique les nains animés du site à partir des aquarelles de sources/.
# Prérequis : Python 3 avec pillow, numpy, scipy ; cwebp (paquet webp) ; Blender 5.
#   ./fabriquer.sh            tout refaire (≈ 15 min, surtout le rendu Blender)
#   ./fabriquer.sh images     seulement détourage + étalonnage (sans Blender)
set -e
cd "$(dirname "$0")"
PY=${PY:-python3}
BLENDER=${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}
W=travail
mkdir -p $W/raw $W/g $W/poses $W/legs $W/frames

# 1. Détourage : fond blanc pour le dormeur qui s'étire (7), damier peint pour les autres.
$PY cutout_white.py sources/7.webp $W/raw/raw7.png
for n in 3 4 5 6 8 9; do $PY cutout.py sources/$n.webp $W/raw/raw$n.png; done
# 2. Plaque de terre fondue dans le sol du site.
for n in 3 4 5 6 7 8 9; do $PY ground.py $W/raw/raw$n.png $W/g/raw$n.png; done
# 3. Lumière de nuit, liseré de lune, cadre commun par personnage.
$PY night.py $W/poses $W/g/raw3.png $W/g/raw4.png $W/g/raw5.png $W/g/raw6.png
ALIGN_BOTTOM=1 PREFIX=sleep $PY night.py $W/poses $W/g/raw7.png $W/g/raw8.png $W/g/raw9.png
# 4. Pose de marche découpée en buste, jambes et terre.
$PY split_legs.py $W/poses/pose3.png $W/legs
[ "$1" = images ] && exit 0

# 5. Pantins Blender (os + courbes de Bézier) et rendu des images, 24 par seconde.
$PY make_configs.py $W
for c in walk bend kneel basket sit stretch lie; do
  "$BLENDER" --background --factory-startup --python rig.py -- $W/$c.json 2>&1 | grep -E 'CLIP|Error|Traceback' || true
done
# 6. Planches WebP pour le site : pleine taille (ordinateur) et demi-taille (téléphone).
$PY pack.py $W 0.8 ../../nains/hd nains/hd
$PY pack.py $W 0.4 ../../nains/sd nains/sd
