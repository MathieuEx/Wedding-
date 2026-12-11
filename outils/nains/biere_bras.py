"""Sépare le bras qui tient la chope du nain buveur, en deux morceaux qui plient au coude.
usage: biere_bras.py pose.png corps.png haut.png avant.png
Le bras sort du corps au bord droit de la barbe : tout ce qui est à droite de CUT_X,
entre Y0 et Y1, quitte le corps. Il est coupé au coude (ELB) en haut du bras et
avant-bras (main et chope comprises) ; chaque morceau garde autour du coude un disque
de manche, pour que la pliure reste ronde."""
import sys, numpy as np
from PIL import Image
CUT_X, Y0, Y1 = 268, 205, 372              # pixels de la pose (447 × 640)
ELB, R = (300, 329), 37                    # coude et demi-épaisseur de la manche
im = np.asarray(Image.open(sys.argv[1]).convert("RGBA")).copy()
h, w = im.shape[:2]
yy, xx = np.mgrid[:h, :w]
m = (xx >= CUT_X) & (yy >= Y0) & (yy <= Y1)
arm = np.zeros_like(im); arm[m] = im[m]
im[m] = 0
disc = (xx - ELB[0]) ** 2 + (yy - ELB[1]) ** 2 <= R * R
up = arm.copy(); up[(xx >= ELB[0]) & ~disc] = 0
fo = arm.copy(); fo[(xx < ELB[0]) & ~disc] = 0
Image.fromarray(im).save(sys.argv[2]); Image.fromarray(up).save(sys.argv[3]); Image.fromarray(fo).save(sys.argv[4])
print("bras", int((arm[..., 3] > 20).sum()), "px")
