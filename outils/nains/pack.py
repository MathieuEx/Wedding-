"""Assemble chaque clip en une planche WebP horizontale + manifeste JSON."""
import glob, json, os, re, subprocess
from PIL import Image, ImageEnhance
import sys
# usage: pack.py DOSSIER_TRAVAIL ÉCHELLE DOSSIER_SORTIE PRÉFIXE_URL
WORK, SCALE, DST, URL = sys.argv[1], float(sys.argv[2]), sys.argv[3], sys.argv[4]
os.makedirs(DST, exist_ok=True)
FPS = int(os.environ.get("FPS", "24"))
FRAMES = os.environ.get("FRAMES", f"{WORK}/frames")
# CLIPS=a,b : ne refaire que ces planches, les autres restent celles déjà publiées.
ONLY = [c for c in os.environ.get("CLIPS", "").split(",") if c]
man = json.load(open(f"{DST}/manifest.json")) if ONLY and os.path.exists(f"{DST}/manifest.json") else {}
for d in sorted(glob.glob(f"{FRAMES}/*/")):
    clips = {}
    for p in sorted(glob.glob(d + "*.png")):
        clip = re.match(r"(.+)_\d+\.png", os.path.basename(p)).group(1)
        clips.setdefault(clip, []).append(p)
    for clip, ps in clips.items():
        if ONLY and clip not in ONLY: continue
        fr = [Image.open(p) for p in ps]
        w, h = fr[0].size
        W, H = round(w * SCALE), round(h * SCALE)
        cols = min(len(fr), max(1, round((len(fr) * H / W) ** 0.5)))   # grille presque carrée : textures plus légères
        rows = -(-len(fr) // cols)
        sheet = Image.new("RGBA", (W * cols, H * rows))
        for i, f in enumerate(fr):
            g = f.resize((W, H), Image.LANCZOS)
            # Filtre de nuit des bosquets (brightness .86, saturate .92) appliqué une fois pour toutes.
            a = g.getchannel("A")
            rgb = ImageEnhance.Color(ImageEnhance.Brightness(g.convert("RGB")).enhance(0.86)).enhance(0.92)
            g = rgb.convert("RGBA"); g.putalpha(a)
            sheet.paste(g, ((i % cols) * W, (i // cols) * H))
        png = f"{WORK}/{clip}.sheet.png"; sheet.save(png)
        out = f"{DST}/{clip}.webp"
        subprocess.run(["cwebp", "-quiet", "-q", "75", "-alpha_q", "80", "-m", "6", png, "-o", out], check=True)
        man[clip] = {"file": f"{URL}/{clip}.webp", "n": len(fr), "fw": W, "fh": H, "cols": cols, "fps": FPS}
        print(clip, len(fr), W, H, os.path.getsize(out) // 1024, "KB")
json.dump(man, open(f"{DST}/manifest.json", "w"), separators=(",", ":"))
total = sum(os.path.getsize(f"{DST}/{c}.webp") for c in man)
print("TOTAL", total // 1024, "KB")
