"""Retire un fond blanc uni autour d'une aquarelle cernée d'un trait d'encre.
usage: cutout_white.py src out.png"""
import sys, numpy as np
from PIL import Image
from scipy import ndimage as ndi
a = np.asarray(Image.open(sys.argv[1]).convert("RGB")).astype(np.float32)
lum = a.mean(2); ptp = np.ptp(a, 2)
paper = (lum > 236) & (ptp < 16)
lab, n = ndi.label(paper)
border = np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
bg = np.isin(lab, border[border > 0])
# Trous fermés de fond blanc (entre bras et tête…) : grands et parfaitement blancs.
idx = np.arange(1, n + 1)
area = ndi.sum(np.ones_like(lum), lab, idx); mean = ndi.mean(lum, lab, idx); sd = ndi.standard_deviation(lum, lab, idx)
for i, (ar, m, s) in enumerate(zip(area, mean, sd), start=1):
    if i not in border and ar > 1500 and m > 249 and s < 3.2:
        bg[lab == i] = True
fg = ~bg
fg = ndi.binary_opening(fg, iterations=1)
lab2, n2 = ndi.label(fg)
sizes = ndi.sum(fg, lab2, range(1, n2 + 1))
fg = np.isin(lab2, 1 + np.where(sizes >= 400)[0])
core = ndi.binary_erosion(fg, iterations=1)
alpha = ndi.gaussian_filter(core.astype(np.float32), 0.9)
alpha = np.clip((alpha - 0.15) / 0.7, 0, 1)
# Bord : on assombrit légèrement les pixels de lisière pour éviter le halo blanc.
edge = (alpha > 0) & (alpha < 1)
a[edge] *= 0.85
Image.fromarray(np.dstack([a, alpha * 255]).astype(np.uint8), "RGBA").save(sys.argv[2])
print(sys.argv[2].split('/')[-1], "fg%", round(100 * core.mean(), 1))
