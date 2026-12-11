"""Sépare le bras qui tient la chope du nain buveur, pour qu'il passe devant la barbe en buvant.
usage: biere_bras.py pose.png corps.png bras.png
Le bras sort du corps au bord droit de la barbe : tout ce qui est à droite de CUT_X,
entre Y0 et Y1, va sur le calque du bras."""
import sys, numpy as np
from PIL import Image
CUT_X, Y0, Y1 = 268, 205, 372              # pixels de la pose (447 × 640)
im = np.asarray(Image.open(sys.argv[1]).convert("RGBA")).copy()
h, w = im.shape[:2]
yy, xx = np.mgrid[:h, :w]
m = (xx >= CUT_X) & (yy >= Y0) & (yy <= Y1)
arm = np.zeros_like(im); arm[m] = im[m]
im[m] = 0
Image.fromarray(im).save(sys.argv[2]); Image.fromarray(arm).save(sys.argv[3])
print("bras", int((arm[..., 3] > 20).sum()), "px")
