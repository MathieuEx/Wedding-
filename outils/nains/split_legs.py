"""Découpe la pose de marche en buste + jambe arrière + jambe avant.
usage: split_legs.py pose3.png out_dir"""
import sys, os, subprocess, numpy as np
from PIL import Image
from scipy import ndimage as ndi

im = np.asarray(Image.open(sys.argv[1]).convert("RGBA")).astype(np.float32) / 255
out = sys.argv[2]
r, g, b, a = (im[..., i] for i in range(4))
h, w = a.shape
yy, xx = np.mgrid[0:h, 0:w]
HIP_TOP, HEM_BOTTOM, SPLIT = 448, 506, 250

# Tunique : pixels bleutés ; on comble les trous et on garde le trait d'encre de l'ourlet.
tunic = (b - r) > 0.02
tunic = ndi.binary_closing(tunic, iterations=3)
tunic = ndi.binary_fill_holes(tunic)
tunic = ndi.binary_opening(tunic, iterations=1)
tunic = ndi.binary_dilation(tunic, structure=np.array([[0,1,0],[0,1,0],[0,1,0]]), iterations=3)  # trait d'ourlet
torso = (yy < HIP_TOP) | (tunic & (yy < HEM_BOTTOM))
torso = ndi.gaussian_filter(torso.astype(np.float32), 0.8)
legs = 1 - torso
# Terre sous les bottes (rendue semi-transparente par ground.py) : couche fixe.
soil = ((a < 0.9) & (yy > 570)).astype(np.float32)
soil = ndi.gaussian_filter(soil, 0.7) * legs
legs = legs - soil
# Séparation des deux jambes, avec un léger recouvrement pour masquer la couture.
back = np.clip((SPLIT + 5 - xx) / 6, 0, 1) * legs
front = np.clip((xx - (SPLIT - 6)) / 6, 0, 1) * legs
# Sous l'ourlet, le buste doit rester opaque même là où la jambe passe derrière.
def save(name, m):
    rgba = np.dstack([im[..., :3], a * m])
    p = os.path.join(out, name + ".png")
    Image.fromarray((rgba * 255).astype(np.uint8), "RGBA").save(p)
    subprocess.run(["cwebp", "-quiet", "-q", "82", "-alpha_q", "90", "-exact", p, "-o", p[:-4] + ".webp"], check=True)
save("walk-torso", torso)
save("walk-back", back)
save("walk-front", front)
save("walk-soil", soil)
