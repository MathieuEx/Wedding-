"""Fond la plaque de sol aquarelle dans le décor : assombrit et estompe les
pixels de terre claire du bas, adoucit les bords de la plaque.
usage: ground.py in.png out.png"""
import sys, numpy as np
from PIL import Image
from scipy import ndimage as ndi

im = np.asarray(Image.open(sys.argv[1]).convert("RGBA")).astype(np.float32) / 255
rgb, a = im[..., :3], im[..., 3].copy()
ys, xs = np.where(a > .05)
y1 = ys.max()
band = 75                                    # épaisseur de la plaque (px, à 1200 px de haut)
yy = np.arange(a.shape[0])[:, None].astype(np.float32)
# Bas local de chaque colonne : la plaque n'est pas toujours à la même hauteur.
opaque = a > .3
H = a.shape[0]
yb = np.where(opaque.any(0), H - 1 - np.argmax(opaque[::-1], 0), y1).astype(np.float32)
yb = np.maximum(ndi.maximum_filter1d(yb, 41), y1 - 90)
yb = ndi.uniform_filter1d(yb, 61)[None, :]
depth = np.clip((yy - (yb - band)) / band, 0, 1)          # 0 en haut de la bande, 1 tout en bas
lum = rgb @ np.array([.3, .59, .11], np.float32)
sat = rgb.max(-1) - rgb.min(-1)
# Terre : claire et peu colorée. Les bottes (sombres) ne sont pas touchées.
soil = np.clip((lum - .26) / .12, 0, 1) * np.clip((.16 - sat) / .06, 0, 1)
soil = ndi.gaussian_filter(soil, 1.5) * depth ** 0.7
# Couleur du sol du site, avec un peu de la texture d'origine.
ground = np.array([.11, .055, .07], np.float32)
tex = (lum - lum.mean())[..., None] * .25
rgb = rgb * (1 - soil[..., None] * .85) + (ground + tex) * soil[..., None] * .85
# Ombre de contact : tout ce qui touche le sol s'assombrit doucement.
rgb *= (1 - depth[..., None] ** 1.5 * .35)
# La terre devient en partie transparente, surtout vers les bords de la plaque.
xc = (xs.min() + xs.max()) / 2; hw = (xs.max() - xs.min()) / 2
xx = np.abs(np.arange(a.shape[1]) - xc)[None, :] / hw
edge = np.clip((xx - .55) / .45, 0, 1)
a = a * (1 - soil * (.45 + .55 * edge))
# Bord bas tout doux plutôt qu'une coupe nette.
a *= 1 - np.clip((yy - (y1 - 10)) / 10, 0, 1) * .8
Image.fromarray((np.dstack([np.clip(rgb, 0, 1), a]) * 255).astype(np.uint8), "RGBA").save(sys.argv[2])
