"""Rebouche la barbe blanche quand le détourage a fui par les trous du trait d'encre.
usage: barbe.py src.webp cut.png out.png [RAYON]
Les zones refermées par une fermeture morphologique de RAYON px reprennent
les couleurs de l'aquarelle d'origine ; les encoches du contour restent vides."""
import sys, numpy as np
from PIL import Image
from scipy import ndimage as ndi
src = np.asarray(Image.open(sys.argv[1]).convert("RGB"))
cut = np.asarray(Image.open(sys.argv[2]).convert("RGBA")).copy()
R = int(sys.argv[4]) if len(sys.argv) > 4 else 7
fg = cut[..., 3] > 128
disk = np.hypot(*np.mgrid[-R:R + 1, -R:R + 1]) <= R
closed = ndi.binary_closing(np.pad(fg, R), disk)[R:-R, R:-R]
holes = ndi.binary_fill_holes(closed) & ~closed            # intérieur refermé (la barbe)
lab, n = ndi.label(holes)
sizes = ndi.sum(holes, lab, range(1, n + 1))
holes = np.isin(lab, 1 + np.where(sizes >= 80)[0])
gaps = ndi.binary_dilation(holes, disk) & closed & ~fg     # les brèches par où le fond est entré
add = holes | gaps
add = ndi.gaussian_filter(add.astype(np.float32), 0.8)
alpha = np.maximum(cut[..., 3] / 255.0, np.clip(add * 1.6, 0, 1))
new = alpha > cut[..., 3] / 255.0 + 1e-3
cut[new, :3] = src[new]
cut[..., 3] = (alpha * 255).round().astype(np.uint8)
Image.fromarray(cut, "RGBA").save(sys.argv[3])
print(sys.argv[3].split("/")[-1], "barbe rebouchée :", int(new.sum()), "px")
