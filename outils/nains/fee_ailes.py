"""Ailes de la fée : détourage translucide (fond blanc), lumière de nuit, une image par aile.
usage: fee_ailes.py source dossier_sortie
Les ailes très pâles seraient trouées par un détourage par seuil : l'opacité suit la
distance au blanc, avec un minimum à l'intérieur du contour (membrane translucide)."""
import os, subprocess, sys, numpy as np
from PIL import Image
from scipy import ndimage as ndi

src, out = sys.argv[1], sys.argv[2]
a = np.asarray(Image.open(src).convert("RGB")).astype(np.float32) / 255
d = (1 - a).max(2)                                   # distance au blanc du papier
shape = ndi.binary_fill_holes(ndi.binary_closing(d > 0.05, iterations=2))
lab, n = ndi.label(shape)
sizes = ndi.sum(shape, lab, range(1, n + 1))
shape = np.isin(lab, 1 + np.where(sizes > 2000)[0])
soft = ndi.gaussian_filter(ndi.binary_erosion(shape, iterations=1).astype(np.float32), 1.0)
alpha = np.maximum(np.clip(d / 0.35, 0, 1), 0.5) * soft
# Couleur de la membrane sans le blanc du papier, puis nuit claire (les ailes captent la lune).
rgb = np.clip((a - (1 - alpha[..., None])) / np.maximum(alpha[..., None], 1e-3), 0, 1)
rgb = 0.55 * rgb + 0.45 * a                          # garde la douceur de l'aquarelle
lum = rgb @ np.array([.3, .59, .11])
rgb = lum[..., None] + (rgb - lum[..., None]) * 0.85
rgb = np.clip(rgb * np.array([0.86, 0.80, 0.90]) + np.array([0.03, 0.02, 0.05]), 0, 1)
img = np.dstack([rgb, alpha])
# Une aile de chaque côté de l'espace central.
cols = np.where(shape.any(0))[0]
gap = np.argmax(np.diff(cols))
mid = (cols[gap] + cols[gap + 1]) // 2 if np.diff(cols).max() > 1 else shape.shape[1] // 2
for name, part in (("fee-aile-g", img[:, :mid]), ("fee-aile-d", img[:, mid:])):
    ys, xs = np.where(part[..., 3] > 0.02)
    part = part[max(ys.min() - 4, 0):ys.max() + 5, max(xs.min() - 4, 0):xs.max() + 5]
    png = os.path.join(out, name + ".png")
    Image.fromarray((part * 255).astype(np.uint8), "RGBA").save(png)
    print(name, part.shape[1], "x", part.shape[0])
