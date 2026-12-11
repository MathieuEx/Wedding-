#!/bin/sh
# Refabrique les nains animés du site à partir des aquarelles de sources/.
# Prérequis : Python 3 avec pillow, numpy, scipy ; cwebp (paquet webp) ; Blender 5.
#   ./fabriquer.sh            tout refaire (≈ 5 min, surtout le rendu Blender)
#   ./fabriquer.sh images     seulement détourage + étalonnage (sans Blender)
set -e
cd "$(dirname "$0")"
PY=${PY:-python3}
BLENDER=${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}
W=travail
mkdir -p $W/raw $W/g $W/poses $W/legs $W/frames/shroom

# 1. Détourage : fond blanc pour le dormeur debout (7, 15 à 17), damier peint pour les autres.
#    Cueilleur : 3 (marche), 11 à 14 (cueillette du champignon).
#    Dormeur : 7 s'étire, 15 baisse les bras, 16 vacille, 17 tombe assis, 8 assis, 18 s'affale, 9 couché.
for n in 7 15 16 17; do $PY cutout_white.py sources/$n.webp $W/raw/raw$n.png; done
for n in 3 8 9 11 12 13 14 18; do $PY cutout.py sources/$n.webp $W/raw/raw$n.png; done
# L'image 13 était sur un damier blanc : quelques cases restent collées au contour.
$PY blanc.py $W/raw/raw13.png $W/raw/raw13.png 450 900
# Les images 11 à 14 regardent à gauche : on les retourne, comme la marche.
for n in 11 12 13 14; do
  $PY -c "import sys; from PIL import Image, ImageOps; ImageOps.mirror(Image.open(sys.argv[1])).save(sys.argv[1])" $W/raw/raw$n.png
done
# La barbe blanche de 17 et 18 touche le fond : le détourage a fui par le trait, on la rebouche.
for n in 17 18; do $PY barbe.py sources/$n.webp $W/raw/raw$n.png $W/raw/raw$n.png; done
# 8 et 17 (assis) regardent à droite, jambes à gauche : retournées pour s'enchaîner
# avec 18 et 9 (couché sur le côté, tête à gauche).
for n in 8 17; do
  $PY -c "import sys; from PIL import Image, ImageOps; ImageOps.mirror(Image.open(sys.argv[1])).save(sys.argv[1])" $W/raw/raw$n.png
done
# 2. Plaque de terre fondue dans le sol du site.
for n in 3 7 8 9 11 12 13 14 15 16 17 18; do $PY ground.py $W/raw/raw$n.png $W/g/raw$n.png; done
# 3. Lumière de nuit, liseré de lune, cadre commun par personnage
#    (cadre du cueilleur fixé : même taille de nain que la marche déjà publiée).
CROP=55,27,840,1098 $PY night.py $W/poses $W/g/raw3.png $W/g/raw11.png $W/g/raw12.png $W/g/raw13.png $W/g/raw14.png
#    Dormeur : sol et cadre fixés sur ceux des poses 7 à 9 déjà publiées.
ALIGN_BOTTOM=1091 CROP=26,31,860,1106 PREFIX=sleep $PY night.py $W/poses \
  $W/g/raw7.png $W/g/raw8.png $W/g/raw9.png $W/g/raw15.png $W/g/raw16.png $W/g/raw17.png $W/g/raw18.png
# 4. Champignon cueilli séparé de la pose à genoux ; copies dans la main.
$PY champignon.py $W/poses
# 5. Pose de marche découpée en buste, jambes et terre.
$PY split_legs.py $W/poses/pose3.png $W/legs
[ "$1" = images ] && exit 0

# 6. Pantins Blender (os + courbes de Bézier) et rendu des images, 24 par seconde.
$PY make_configs.py $W
for c in walk walkM reach crouch pick rise show sit stretch lie wobble lower plop side; do
  "$BLENDER" --background --factory-startup --python rig.py -- $W/$c.json 2>&1 | grep -E 'CLIP|Error|Traceback' || true
done
# Champignon posé au sol (une seule image, à la taille des rendus).
$PY -c "
import sys; from PIL import Image
w, h = Image.open(sys.argv[1]).size
Image.open(sys.argv[2]).resize((w, h), Image.LANCZOS).save(sys.argv[3])" \
  $W/frames/walk/walk_000.png $W/poses/shroom.png $W/frames/shroom/shroom_000.png
# 7. Planches WebP pour le site : pleine taille (ordinateur) et demi-taille (téléphone).
#    CLIPS=up,wake,… devant pack.py : ne refaire que ces planches.
$PY pack.py $W 0.8 ../../nains/hd nains/hd
$PY pack.py $W 0.4 ../../nains/sd nains/sd

# 8. Fée (sources/fee.webp et fee-ailes.webp, fond blanc) : corps de nuit, lanterne sur un
#    calque à part, ailes translucides ; boucle de vol rendue à 48 images par seconde.
#    Les ailes battent dans le navigateur (fee.js), elles ne passent pas par Blender.
$PY cutout_white.py sources/fee.webp $W/raw/rawfee.png
$PY fee_ailes.py sources/fee-ailes.webp $W/poses
PREFIX=pose $PY night.py $W/poses $W/raw/rawfee.png
$PY fee_lanterne.py $W/poses/posefee.png $W/poses/fee-corps.png $W/poses/fee-lanterne.png
SUB=2 FRAMES=$W/frames-fee "$BLENDER" --background --factory-startup --python rig.py -- $W/fee.json 2>&1 | grep -E 'CLIP|Error|Traceback' || true
FPS=48 FRAMES=$W/frames-fee $PY pack.py $W 0.6 ../../nains/fee/hd nains/fee/hd
FPS=48 FRAMES=$W/frames-fee $PY pack.py $W 0.35 ../../nains/fee/sd nains/fee/sd
for q in "hd 0.42" "sd 0.25"; do set -- $q
  for s in g d; do
    $PY -c "import sys; from PIL import Image; im = Image.open(sys.argv[1]); im.resize((round(im.width * float(sys.argv[3])), round(im.height * float(sys.argv[3]))), Image.LANCZOS).save(sys.argv[2])" \
      $W/poses/fee-aile-$s.png $W/aile-$s-$1.png $2
    cwebp -quiet -q 80 -alpha_q 90 -exact $W/aile-$s-$1.png -o ../../nains/fee/$1/aile-$s.webp
  done
done

# 9. Buveur (sources/biere.webp, fond blanc) : remplace le cueilleur. Une seule aquarelle ;
#    le bras à la chope est en deux calques (haut du bras, avant-bras) qui plient au coude. Boucle de 6 s à 24 et 48 i/s,
#    ajoutée aux planches et aux manifestes existants.
$PY cutout_white.py sources/biere.webp $W/raw/rawbiere.png
$PY ground.py $W/raw/rawbiere.png $W/g/rawbiere.png
PREFIX=pose $PY night.py $W/poses $W/g/rawbiere.png
$PY biere_bras.py $W/poses/posebiere.png $W/poses/biere-corps.png $W/poses/biere-haut.png $W/poses/biere-avant.png
FRAMES=$W/frames-biere "$BLENDER" --background --factory-startup --python rig.py -- $W/biere.json 2>&1 | grep -E 'CLIP|Error|Traceback' || true
SUB=2 FRAMES=$W/frames48-biere "$BLENDER" --background --factory-startup --python rig.py -- $W/biere.json 2>&1 | grep -E 'CLIP|Error|Traceback' || true
for q in "frames-biere 0.8 hd 24" "frames-biere 0.4 sd 24" "frames48-biere 0.8 hd48 48" "frames48-biere 0.4 sd48 48"; do set -- $q
  FPS=$4 FRAMES=$W/$1 $PY pack.py $W $2 $W/pack-$3 nains/$3
  cp $W/pack-$3/drink.webp ../../nains/$3/drink.webp
  $PY -c "import json, sys; m = json.load(open(sys.argv[1])); m.update(json.load(open(sys.argv[2]))); json.dump(m, open(sys.argv[1], 'w'), separators=(',', ':'))" \
    ../../nains/$3/manifest.json $W/pack-$3/manifest.json
done
