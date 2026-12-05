"""Retire un damier peint (deux gris détectés dans le coin) autour d'une illustration.
usage: cutout.py src.webp out.png"""
import sys, numpy as np
from PIL import Image
from scipy import ndimage as ndi

src, dst = sys.argv[1], sys.argv[2]
a = np.asarray(Image.open(src).convert("RGB")).astype(np.float32)
lum = a.mean(axis=2)
neutral = np.ptp(a, axis=2) <= 12
# Les deux gris du damier, mesurés dans le coin haut gauche (toujours du fond).
corner = lum[:160, :160][neutral[:160, :160]]
mid0 = corner.mean()
D = float(np.median(corner[corner < mid0])); L = float(np.median(corner[corner >= mid0]))
print("damier", round(D), round(L))
dark = neutral & (np.abs(lum - D) <= 20)
light = neutral & (np.abs(lum - L) <= 20)
cand = dark | light

lab, n = ndi.label(cand)
H, W = lum.shape
border = np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
bg = np.zeros_like(cand)
idx = np.arange(1, n + 1)
area = ndi.sum(np.ones_like(lum), lab, idx)
ndark = ndi.sum(dark, lab, idx)
std = ndi.standard_deviation(lum, lab, idx)
for i, (ar, nd, sd) in enumerate(zip(area, ndark, std), start=1):
    if i in border:
        bg[lab == i] = True
        continue
    frac = nd / ar
    # Trou fermé (entre bras et corps…) : contient les deux gris du damier,
    # ou un aplat très uniforme de l'un d'eux. Les textures d'aquarelle varient.
    # Trou fermé : doit montrer le motif du damier (les deux gris).
    mean = ndi.mean(lum, lab, i)
    one_cell = 120 <= ar <= 2500 and sd < 1.6 and (abs(mean - D) < 4 or abs(mean - L) < 4)
    if (ar >= 600 and 0.2 < frac < 0.8) or one_cell:
        bg[lab == i] = True

# Cases du damier teintées par la compression (rouge du bonnet qui déteint) :
# on étend le fond vers les zones parfaitement plates proches des deux gris.
# L'aquarelle (bottes, pantalon) est texturée, donc jamais « plate ».
m = ndi.uniform_filter(lum, 5); m2 = ndi.uniform_filter(lum * lum, 5)
flat = np.sqrt(np.maximum(m2 - m * m, 0)) < 4.5
relaxed = flat & ((np.abs(lum - D) < 14) | (np.abs(lum - L) < 14)) & (np.ptp(a, axis=2) < 45)
for _ in range(60):
    grown = ndi.binary_dilation(bg) & (relaxed | bg)
    if (grown == bg).all():
        break
    bg = grown

# Les joints anticrénelés entre deux cases (gris intermédiaire) : on les absorbe.
mid = neutral & (lum > 50) & (lum < 180)
bg = bg | (mid & ndi.binary_dilation(bg, iterations=2))
# Nettoyage : petits îlots de fond isolés dans le dessin, et inversement.
fg = ~bg
fg = ndi.binary_opening(fg, iterations=1)
lab2, n2 = ndi.label(fg)
if n2:
    sizes = ndi.sum(fg, lab2, range(1, n2 + 1))
    keep = []
    ptp = np.ptp(a, axis=2)
    for j, sz in enumerate(sizes, start=1):
        if sz < 400:
            continue
        sel = lab2 == j
        # Case de damier orpheline : grise et plate. Un champignon ou une
        # touffe d'herbe détachés sont colorés ou texturés, on les garde.
        if np.median(ptp[sel]) < 15 and lum[sel].std() < 9:
            continue
        keep.append(j)
    fg = np.isin(lab2, keep)
holes = ndi.binary_fill_holes(fg) & ~fg
fg = fg | (holes & ~bg)   # rebouche les points parasites, garde les vrais trous du damier
# Dernière passe : restes de cases collés au contour, aux couleurs exactes
# du damier et parfaitement plats, grignotés depuis le fond.
m = ndi.uniform_filter(lum, 5); m2 = ndi.uniform_filter(lum * lum, 5)
vflat = np.sqrt(np.maximum(m2 - m * m, 0)) < 6
exact = (np.ptp(a, axis=2) <= 8) & ((np.abs(lum - D) <= 9) | (np.abs(lum - L) <= 9))
seam = (np.ptp(a, axis=2) <= 8) & (lum > 60) & (lum < 170)
eat = exact | seam
# Uniquement depuis le fond extérieur : on ne creuse jamais l'intérieur du dessin.
inner_holes = ndi.binary_fill_holes(fg) & ~fg
bgf = ~fg & ~inner_holes
for _ in range(80):
    grown = bgf | (ndi.binary_dilation(bgf) & fg & eat)
    if (grown == bgf).all():
        break
    bgf = grown
fg = ~bgf & ~inner_holes
# Îlots gris parfaitement uniformes (cases mal rendues par le générateur).
lab3, n3 = ndi.label(fg)
ptp_all = np.ptp(a, axis=2)
for j in range(1, n3 + 1):
    sel = lab3 == j
    if sel.sum() < 20000 and lum[sel].std() < 4 and ptp_all[sel].mean() < 4:
        fg[sel] = False

# Bord : on retire l'anneau contaminé par le gris, puis contour adouci.
core = ndi.binary_erosion(fg, iterations=1)
alpha = ndi.gaussian_filter(core.astype(np.float32), 0.9)
alpha = np.clip((alpha - 0.15) / 0.7, 0, 1)

rgba = np.dstack([a, alpha * 255]).astype(np.uint8)
ys, xs = np.where(alpha > 0.02)
box = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)
Image.fromarray(rgba, "RGBA").save(dst)
print(dst.split('/')[-1], "bbox", box, "fg%", round(100 * core.mean(), 1))
