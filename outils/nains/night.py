"""Éclairage de nuit + liseré de lune, recadrage commun, export WebP.
usage: night.py out_dir in1.png in2.png ..."""
import sys, os, subprocess, numpy as np
from PIL import Image
from scipy import ndimage as ndi

out = sys.argv[1]; ins = sys.argv[2:]
ims = [np.asarray(Image.open(p).convert("RGBA")).astype(np.float32) / 255 for p in ins]
# Option ALIGN_BOTTOM : poses posées sur la même ligne de sol
# (ALIGN_BOTTOM=1 : la plus basse ; ALIGN_BOTTOM=y : cette ligne, en pixels de l'aquarelle).
if os.environ.get("ALIGN_BOTTOM"):
    bottoms = [np.where(im[..., 3] > 0.05)[0].max() for im in ims]
    ref = int(os.environ["ALIGN_BOTTOM"]) if os.environ["ALIGN_BOTTOM"] != "1" else max(bottoms)
    ims = [np.roll(im, ref - b, axis=0) for im, b in zip(ims, bottoms)]
# Cadre commun : mêmes pieds, mêmes proportions d'une pose à l'autre.
union = np.zeros(ims[0].shape[:2], bool)
for im in ims: union |= im[..., 3] > 0.02
ys, xs = np.where(union)
pad = 14
x0, y0 = max(xs.min() - pad, 0), max(ys.min() - pad, 0)
x1, y1 = min(xs.max() + pad, union.shape[1]), min(ys.max() + pad, union.shape[0])
# Option CROP=x0,y0,x1,y1 : imposer le cadre d'une autre série (même taille de nain).
if os.environ.get("CROP"):
    x0, y0, x1, y1 = map(int, os.environ["CROP"].split(","))
print("crop", x0, y0, x1, y1)
for p, im in zip(ins, ims):
    rgb, a = im[..., :3], im[..., 3]
    lum = rgb @ np.array([.3, .59, .11])
    h, w = a.shape
    ys_, xs_ = np.where(a > .05)
    top, bot = ys_.min(), ys_.max()
    v = np.clip((np.arange(h) - top) / max(bot - top, 1), 0, 1)[:, None]   # 0 = haut, 1 = pieds
    # Nuit : désaturé, assombri, ambiance prune du décor (ombres violettes, pas bleues).
    rgb = lum[..., None] + (rgb - lum[..., None]) * 0.72
    rgb = rgb * np.array([0.66, 0.58, 0.68]) + np.array([0.035, 0.012, 0.03])
    # La lune éclaire le haut (bonnet, visage) ; les pieds restent dans l'ombre du sous-bois.
    rgb = rgb * (1.16 - 0.32 * v ** 1.6)[..., None]
    # Liseré de lune : bords exposés en haut à droite, plus marqué en haut.
    shifted = ndi.shift(a, (4, -4), order=1)
    rim = np.clip(a - shifted, 0, 1)
    rim = ndi.gaussian_filter(rim, 1.6) * a * (1 - 0.7 * v)
    rgb = rgb + rim[..., None] * np.array([0.62, 0.55, 0.5]) * 0.75
    # Lumière douce venant de la droite (côté lune) sur toute la silhouette.
    xr = np.clip((np.arange(w) - w * .35) / (w * .65), 0, 1)[None, :]
    rgb = rgb * (0.92 + 0.12 * xr)[..., None]
    # Reflet chaud du sol (lanterne, lucioles) en bas de la silhouette.
    warm = np.clip((v - 0.72) / 0.28, 0, 1) * 0.05
    rgb = rgb + warm[..., None] * np.array([1.0, 0.55, 0.2])
    rgb = np.clip(rgb, 0, 1)
    res = np.dstack([rgb, a])[y0:y1, x0:x1]
    img = Image.fromarray((res * 255).astype(np.uint8), "RGBA")
    H = 640
    img = img.resize((round(img.width * H / img.height), H), Image.LANCZOS)
    name = os.environ.get("PREFIX", "pose") + os.path.splitext(os.path.basename(p))[0].replace("raw", "")
    png = os.path.join(out, name + ".png"); img.save(png)
    webp = os.path.join(out, name + ".webp")
    subprocess.run(["cwebp", "-quiet", "-q", "82", "-alpha_q", "90", "-exact", png, "-o", webp], check=True)
    print(name, img.size, os.path.getsize(webp) // 1024, "KB")
