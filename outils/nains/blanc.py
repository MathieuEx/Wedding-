"""Retire les cases blanches restées collées au contour quand le damier
d'origine est blanc et gris clair (image 13). La barbe, blanche elle aussi,
est épargnée : on ne touche qu'au-dessus du visage et au niveau du sol.
usage: blanc.py in.png out.png Y_HAUT Y_BAS"""
import sys, numpy as np
from PIL import Image
from scipy import ndimage as ndi

im = np.asarray(Image.open(sys.argv[1]).convert("RGBA")).copy()
y_top, y_bot = int(sys.argv[3]), int(sys.argv[4])
rgb, a = im[..., :3].astype(float), im[..., 3]
lum, ptp = rgb.mean(2), np.ptp(rgb, 2)
white = (a > 0) & (lum >= 222) & (ptp <= 14)
lab, n = ndi.label(white)
near_out = ndi.binary_dilation(a < 20, iterations=4)
gone = np.zeros(a.shape, bool)
for j in range(1, n + 1):
    s = lab == j
    if s.sum() > 3000 or not (s & near_out).any():
        continue
    yc = np.where(s)[0].mean()
    if yc < y_top or yc > y_bot:
        gone |= s
# Le liseré gris clair autour de chaque case part avec elle.
gone = ndi.binary_dilation(gone, iterations=2) & (lum > 200) & (ptp < 24)
alpha = a.astype(float) * ~gone
alpha = np.minimum(alpha, ndi.gaussian_filter(alpha, 0.8) * 1.2)
im[..., 3] = np.clip(alpha, 0, 255).astype(np.uint8)
Image.fromarray(im, "RGBA").save(sys.argv[2])
print(sys.argv[2].split("/")[-1], "cases blanches retirées :", int(gone.sum()), "px")
