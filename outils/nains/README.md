# Nains aquarelle animés

Fabrique les animations des deux nains du site (`nains/hd`, `nains/sd`), jouées
par `nains.js`.

## Étapes (`fabriquer.sh`)

1. **Détourage** des aquarelles de `sources/` :
   - `7`, `15`, `16`, `17` (le dormeur debout et qui tombe assis) sont sur fond blanc : `cutout_white.py` ;
   - dans `17` et `18`, la barbe blanche touche le fond et le détourage fuit par les
     trous du trait : `barbe.py` la rebouche ;
   - les autres sont sur un damier peint : `cutout.py` ;
   - `13.webp` avait un damier blanc : `blanc.py` retire les cases restées au bord ;
   - `11` à `14` (la cueillette) regardent à gauche et sont retournées.
   Cueilleur : `3` marche, `11` se penche, `12` s'accroupit, `13` à genoux,
   `14` montre le champignon. `4` à `6` sont les anciennes poses (panier), plus utilisées.
   Dormeur : `18` se redresse sur le coude, `8` assis se réveille, `16` se lève, `7` s'étire,
   `15` baisse les bras, `16` vacille, `17` tombe assis, `8` pique du nez, `18` s'affale,
   `9` couché. `8` et `17` sont retournées pour avoir les jambes du même côté que `18` et `9`.
2. **Sol** (`ground.py`) : la plaque de terre claire sous les pieds est assombrie
   vers la couleur du sol du site, et ses bords deviennent transparents.
3. **Nuit** (`night.py`) : désaturation, teinte prune, pieds dans l'ombre,
   liseré de lune côté droit, cadre commun à toutes les poses d'un personnage
   (`CROP=…` impose le cadre du cueilleur pour garder la taille de la marche ;
   `ALIGN_BOTTOM=1091` et `CROP=…` gardent le sol et la taille des poses du dormeur déjà publiées).
   **Champignon** (`champignon.py`) : le champignon de la pose à genoux devient
   un calque à part qui monte avec la main ; des copies sont glissées sous les
   doigts de la pose accroupie et dans le poing de la marche du retour.
4. **Marche** (`split_legs.py`) : la pose de marche est découpée en buste, jambe
   arrière, jambe avant et terre, pour que les jambes puissent bouger séparément.
5. **Blender** (`rig.py`, configurations écrites par `make_configs.py` et `walk.json`) :
   - chaque pose devient une grille texturée avec un squelette 2D (hanches,
     genoux, buste, tête, bonnet, bras) ;
   - les mouvements sont des clés lissées en courbes de Bézier ;
   - pendant la cueillette, les clés du champignon sont calculées image par
     image pour qu'il suive exactement la main (`TRACK=os:x,y` affiche où passe
     un point pendant le rendu) ;
   - le rendu se fait à 24 images par seconde.
   Les articulations sont en pixels de l'image de pose (469 × 640 ou 497 × 640),
   angles en degrés, positifs dans le sens horaire.
6. **Planches** (`pack.py`) : les images sont rangées en grilles WebP avec un
   `manifest.json`. Le filtre de nuit des bosquets y est déjà appliqué. Deux tailles :
   - `hd` : pour les écrans où le nain est affiché grand ;
   - `sd` : demi-taille, pour les téléphones.

## Lancer

Prérequis :
- Python 3 avec `pillow`, `numpy` et `scipy` ;
- `cwebp` (paquet `webp` de Homebrew) ;
- Blender 5.

```sh
python3 -m venv /tmp/venv-nains && /tmp/venv-nains/bin/pip install pillow numpy scipy
PY=/tmp/venv-nains/bin/python ./fabriquer.sh          # tout (≈ 5 min de rendu Blender)
PY=/tmp/venv-nains/bin/python ./fabriquer.sh images   # sans Blender, pour vérifier les détourages
```

Sans Blender installé (Linux sans carte graphique, par exemple), le module Python
`bpy` (`pip install bpy`, même version de Python que celle qu'il demande) et Mesa
(`libegl1 libegl-mesa0 libgl1-mesa-dri`) suffisent : un petit script `blender` qui lance
`python3 rig.py -- config.json` fait l'affaire (`BLENDER=…/blender`). Le rendu logiciel est
lent ; `EEVEE_SAMPLES=8` le rend 6 fois plus rapide pour un résultat identique à l'œil.
Pour ne refaire que certaines planches : `CLIPS=up,wake $PY pack.py travail 0.8 ../../nains/hd nains/hd`.

Les fichiers intermédiaires vont dans `travail/` (ignoré par git).

Note : la marche et les poses du dormeur publiées ont été détourées avec une
version un peu plus ancienne de `cutout.py`. Un nouveau détourage diffère de
moins de 0,25 % des pixels.

Vérifier une étape sur le site : `index.html?nains=7.5` fige la scène à 7,5 s.
