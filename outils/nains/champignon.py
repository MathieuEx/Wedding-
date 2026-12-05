"""Sépare le champignon cueilli de la pose à genoux (pose13) pour qu'il puisse
monter avec la main, et prépare sa copie tenue dans la main de la marche.
usage: champignon.py DOSSIER_POSES
  lit   pose13.png
  écrit pose13-corps.png  (pose sans le champignon)
        shroom.png        (le champignon seul, même cadre que la pose)
        shroom-rise.png   (champignon sous les doigts de la pose accroupie pose12)
        shroom-walk.png   (champignon réduit, placé dans le poing de pose3)"""
import sys, os, numpy as np
from PIL import Image
from scipy import ndimage as ndi

d = sys.argv[1]
im = np.asarray(Image.open(os.path.join(d, "pose13.png")).convert("RGBA")).astype(np.float32)
h, w = im.shape[:2]
yy, xx = np.mgrid[0:h, 0:w]
# Chapeau puis pied, en pixels du cadre de pose (469 × 640).
cap = (xx >= 395) & (xx <= 456) & (yy >= 544) & (yy <= 590)
stem = (xx >= 414) & (xx <= 431) & (yy >= 586) & (yy <= 609)
m = ndi.gaussian_filter((cap | stem).astype(np.float32), 0.6)
a = im[..., 3]
body = im.copy(); body[..., 3] = a * (1 - m)
shroom = im.copy(); shroom[..., 3] = a * m
Image.fromarray(body.astype(np.uint8), "RGBA").save(os.path.join(d, "pose13-corps.png"))
sh = Image.fromarray(shroom.astype(np.uint8), "RGBA")
# Rapproché de la main (le bras du pantin ne s'allonge pas) : le bout des doigts
# au repos touche le haut du chapeau.
SHIFT = (-35, -8)
near = Image.new("RGBA", sh.size); near.paste(sh, SHIFT, sh)
near.save(os.path.join(d, "shroom.png"))

def place(k, grip, at, name):
    """Champignon réduit de k, son point (grip) posé sur le point (at) d'une autre pose."""
    crop = sh.crop((390, 540, 462, 614))
    crop = crop.resize((round(crop.width * k), round(crop.height * k)), Image.LANCZOS)
    out = Image.new("RGBA", (469, 640))
    out.paste(crop, (round(at[0] - (grip[0] - 390) * k), round(at[1] - (grip[1] - 540) * k)), crop)
    out.save(os.path.join(d, name))

# Accroupi : le haut du chapeau sous le bout des doigts.
place(0.82, (425, 549), (358, 504), "shroom-rise.png")

# Dans la main de la marche : même taille que dans l'image 14 (≈ 0,7), le pied
# caché dans le poing (calque placé sous le buste).
K = 0.7
crop = sh.crop((390, 540, 462, 614))                     # champignon seul
crop = crop.resize((round(crop.width * K), round(crop.height * K)), Image.LANCZOS)
walk = Image.new("RGBA", (469, 640))
# Point du pied (423, 600) → haut du poing (375, 390) : le chapeau dépasse.
px, py = (423 - 390) * K, (600 - 540) * K
walk.paste(crop, (round(375 - px), round(390 - py)), crop)
walk.save(os.path.join(d, "shroom-walk.png"))
print("champignon séparé")
