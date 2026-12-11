"""Sépare la lanterne de la fée (sous la main droite) pour qu'elle se balance seule.
usage: fee_lanterne.py pose.png corps.png lanterne.png
Tout ce qui est sous la ligne CUT_Y et à droite de CUT_X va sur le calque de la lanterne.
Les deux calques reçoivent une marge de PAD pixels : la main et les pieds sortent de la pose
d'origine quand ils bougent."""
import sys, numpy as np
from PIL import Image
CUT_X, CUT_Y = 335, 352                    # pixels de la pose (394 × 640), juste sous les doigts
PAD = 40
im = np.asarray(Image.open(sys.argv[1]).convert("RGBA")).copy()
h, w = im.shape[:2]
yy, xx = np.mgrid[:h, :w]
m = (xx >= CUT_X) & (yy >= CUT_Y)
lan = np.zeros_like(im); lan[m] = im[m]
im[m] = 0
pad = lambda a: np.pad(a, ((PAD, PAD), (PAD, PAD), (0, 0)))
Image.fromarray(pad(im)).save(sys.argv[2]); Image.fromarray(pad(lan)).save(sys.argv[3])
print("lanterne", int((lan[..., 3] > 20).sum()), "px")
