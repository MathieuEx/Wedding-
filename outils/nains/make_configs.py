import json, os, sys
WORK = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "travail")
F3 = WORK + "/poses/"
OUT = WORK + "/frames/"
def B(name, head, tail, parent=None):
    d = {"name": name, "head": head, "tail": tail}
    if parent: d["parent"] = parent
    return d
def rig(img, size, bones, clips, soft=20):
    return {"size": size, "scale": 0.6, "grid": 8, "out": OUT + img,
            "bones": bones,
            "layers": [{"name": img, "image": F3 + img + ".png", "bones": [b["name"] for b in bones], "soft": soft}],
            "clips": clips}
K = lambda f, **kw: dict(f=f, **kw)

import math
def rot(p, c, deg):
    """Rotation d'un point de l'image (y vers le bas), degrés positifs = sens horaire."""
    a = math.radians(deg); dx, dy = p[0] - c[0], p[1] - c[1]
    return (c[0] + dx * math.cos(a) - dy * math.sin(a), c[1] + dx * math.sin(a) + dy * math.cos(a))
def ease(pts, f):
    """Courbe douce passant par les points (image, valeur)."""
    for (f0, v0), (f1, v1) in zip(pts, pts[1:]):
        if f0 <= f <= f1:
            k = (f - f0) / (f1 - f0); k = k * k * (3 - 2 * k)
            return v0 + (v1 - v0) * k
    return pts[-1][1] if f > pts[-1][0] else pts[0][1]

# Cueilleur, images 11 à 14 (retournées pour regarder à droite) : il se penche,
# s'accroupit, s'agenouille, tire le champignon, se relève et le montre.
reach = rig("pose11", [469, 640], [
    B("root", [200, 600], [200, 470]),
    B("spine", [200, 470], [240, 335], "root"),
    B("head", [250, 320], [275, 240], "spine"),
    B("hat", [272, 228], [318, 20], "head"),
    B("armF", [295, 365], [345, 465], "spine"),
    B("armB", [135, 370], [160, 445], "spine"),
], {"reach": {"frames": 36, "keys": {
    "spine": [K(0, r=-6, sy=1.02), K(22, r=0.5), K(35, r=1.5)],
    "head":  [K(0, r=-5), K(20, r=2), K(35, r=3)],
    "hat":   [K(0, r=-2), K(10, r=-4), K(22, r=3), K(35, r=1)],
    "armF":  [K(0, r=12), K(24, r=0), K(35, r=-2)],
    "armB":  [K(0, r=-6), K(24), K(35)],
}}})

crouch = rig("pose12", [469, 640], [
    B("root", [170, 600], [170, 470]),
    B("spine", [170, 470], [200, 340], "root"),
    B("head", [225, 320], [255, 240], "spine"),
    B("hat", [255, 225], [350, 50], "head"),
    B("armF", [285, 385], [360, 500], "spine"),
    B("armB", [115, 385], [165, 465], "spine"),
], {"crouch": {"frames": 30, "keys": {
    "spine": [K(0, r=-5, sy=1.04), K(18, sy=0.995), K(29, r=1, sy=0.99)],
    "head":  [K(0, r=-2), K(16, r=2), K(29, r=2)],
    "hat":   [K(0, r=-3), K(12, r=3), K(22, r=-1), K(29)],
    "armF":  [K(0, r=-4), K(20), K(29, r=2)],
    "armB":  [K(0, r=-3), K(20), K(29)],
}}})

# À genoux : la main se pose sur le chapeau du champignon, le tire et le soulève.
# Le champignon (calque à part, sous la main) suit exactement la main dès la prise.
P13, S13, G13 = (150, 480), (290, 400), (388, 542)       # tête du buste, épaule, point de prise
GRAB = 34
SP = [(0, -4), (12, -3), (GRAB - 2, 0), (GRAB + 4, 0), (64, -3), (80, -2.5), (95, -3)]
AF = [(0, -2), (14, -3), (GRAB - 2, 0), (GRAB + 2, 0), (64, -12), (80, -10), (95, -12)]
SC = [(0, 1), (GRAB, 1), (70, 0.9), (95, 0.9)]
def hand(p, f):                                          # où va un point tenu par la main
    return rot(rot(p, S13, ease(AF, f)), P13, ease(SP, f))
def unhand(p):                                           # inverse, à l'instant de la prise
    return rot(rot(p, P13, -ease(SP, GRAB)), S13, -ease(AF, GRAB))
pick_keys = {"spine": [], "armF": [], "shroom": [],
    "root":  [K(0, y=-5), K(12), K(95)],
    "head":  [K(0, r=-2), K(18, r=3), K(GRAB, r=4), K(56, r=-3), K(72, r=-4), K(95, r=-3)],
    "hat":   [K(0, r=-3), K(10, r=3), K(20, r=-1), K(GRAB), K(50, r=-4), K(62, r=3), K(74, r=-1), K(95)],
    "armB":  [K(0, r=-3), K(16), K(95)],
}
for f in range(96):
    pick_keys["spine"].append(K(f, r=round(ease(SP, f), 3), sy=round(ease([(0, 1.03), (12, 1), (95, 1)], f), 4)))
    pick_keys["armF"].append(K(f, r=round(ease(AF, f), 3)))
    if f <= GRAB:
        pick_keys["shroom"].append(K(f))
    else:
        h = hand(unhand(G13), f)
        th = ease(AF, f) + ease(SP, f) - ease(AF, GRAB) - ease(SP, GRAB)
        k = ease(SC, f)
        pick_keys["shroom"].append(K(f, x=round(h[0] - G13[0], 2), y=round(h[1] - G13[1], 2), r=round(th, 3), sx=round(k, 4), sy=round(k, 4)))
pick_bones = [
    B("root", [150, 600], [150, 480]),
    B("spine", [150, 480], [190, 350], "root"),
    B("head", [235, 320], [270, 250], "spine"),
    B("hat", [270, 235], [340, 20], "head"),
    B("armF", [290, 400], [385, 545], "spine"),
    B("armB", [190, 400], [220, 465], "spine"),
    B("shroom", list(G13), [G13[0], G13[1] - 40]),
]
pick = {"size": [469, 640], "scale": 0.6, "grid": 8, "out": OUT + "pose13", "bones": pick_bones,
    "layers": [
        {"name": "shroom", "image": F3 + "shroom.png", "bones": ["shroom"]},
        {"name": "body", "image": F3 + "pose13-corps.png", "bones": [b["name"] for b in pick_bones[:-1]], "soft": 20},
    ],
    "clips": {"pick": {"frames": 96, "keys": pick_keys}}}

# Il se relève (pose accroupie), le champignon sous les doigts.
rise_bones = crouch["bones"]
rise = {"size": [469, 640], "scale": 0.6, "grid": 8, "out": OUT + "rise", "bones": rise_bones,
    "layers": [
        {"name": "shroom", "image": F3 + "shroom-rise.png", "bones": ["armF"]},
        {"name": "body", "image": F3 + "pose12.png", "bones": [b["name"] for b in rise_bones], "soft": 20},
    ],
    "clips": {"rise": {"frames": 30, "keys": {
        "spine": [K(0, r=2, sy=0.97), K(16, r=-2, sy=1.03), K(29, r=-4, sy=1.05)],
        "head":  [K(0, r=-3), K(14, r=-2), K(29, r=-4)],
        "hat":   [K(0, r=2), K(10, r=-3), K(20, r=2), K(29)],
        "armF":  [K(0, r=-8), K(29, r=-24)],
        "armB":  [K(0), K(29, r=-4)],
    }}}}

show = rig("pose14", [469, 640], [
    B("root", [200, 600], [200, 470]),
    B("spine", [200, 470], [235, 345], "root"),
    B("head", [255, 320], [275, 240], "spine"),
    B("hat", [285, 230], [330, 15], "head"),
    B("armF", [290, 390], [335, 415], "spine"),
    B("shroomH", [348, 405], [350, 360], "armF"),
    B("armB", [130, 380], [150, 450], "spine"),
], {"show": {"frames": 84, "keys": {
    "spine": [K(0, r=2, sy=0.95), K(10, r=-1, sy=1.025), K(18, sy=1), K(50, r=-0.5, sy=1.01), K(83, sy=1)],
    "head":  [K(0, r=-3), K(16, r=2), K(32, r=4), K(50, r=1), K(66, r=-2), K(83)],
    "hat":   [K(0, r=-4), K(8, r=4), K(16, r=-3), K(26, r=2), K(38, r=-1), K(52, r=1), K(83)],
    "armF":  [K(0, r=6), K(14, r=-4), K(30, r=-8), K(46, r=-6), K(64, r=-2), K(83, r=8)],
    "armB":  [K(0, r=-4), K(20), K(83, r=3)],
}}})

# ——— Dormeur ———
# Boucle : couché (9) → se redresse (18) → assis, se réveille (8) → se lève (16)
# → s'étire (7) → baisse les bras (15) → vacille (16) → tombe assis (17)
# → pique du nez (8) → s'affale sur le côté (18) → se recouche (9).
# 8 et 17 sont retournées (jambes à droite, comme 18 et 9).
sit = rig("sleep8", [497, 640], [
    B("root", [265, 610], [265, 520]),
    B("spine", [265, 520], [235, 390], "root"),
    B("head", [235, 360], [225, 270], "spine"),
    B("hat", [225, 230], [130, 85], "head"),
    B("armL", [165, 400], [80, 570], "spine"),
    B("legA", [300, 530], [440, 520], "root"),
    B("legB", [280, 560], [280, 612], "root"),
], {
  "wake": {"frames": 43, "keys": {
    "spine": [K(0, r=-3, sy=0.97), K(5, r=2, sy=1.03), K(12), K(42)],
    "head":  [K(0, r=-6, y=5), K(5, r=3, y=-2), K(10), K(18, r=5), K(28, r=-5), K(38), K(42)],
    "hat":   [K(0, r=-4), K(6, r=6), K(12, r=-4), K(20, r=2), K(30, r=-2), K(42)],
  }},
  "nod": {"frames": 48, "loop": True, "keys": {
    "head":  [K(0), K(34, r=-5, y=6), K(40, r=1.5, y=-1), K(44), K(48)],
    "spine": [K(0), K(34, r=-2, sy=0.985), K(40, r=0.5), K(48)],
    "hat":   [K(0), K(20, r=-1), K(36, r=-4), K(41, r=4), K(45, r=-1), K(48)],
  }},
}, soft=18)

# 16 : genoux pliés, bras ballants. Sert à se relever (getup) et à vaciller (sway).
wobble = rig("sleep16", [497, 640], [
    B("root", [265, 612], [265, 485]),
    B("spine", [265, 485], [265, 330], "root"),
    B("head", [272, 300], [278, 210], "spine"),
    B("hat", [245, 160], [145, 45], "head"),
    B("armL", [150, 320], [120, 480], "spine"),
    B("armR", [380, 320], [425, 465], "spine"),
    B("legL", [225, 505], [200, 605], "root"),
    B("legR", [320, 505], [330, 605], "root"),
], {
  "getup": {"frames": 30, "keys": {
    "spine": [K(0, y=14, sy=0.93), K(18, y=-2, sy=1.02), K(29, sy=1)],
    "head":  [K(0, r=5, y=4), K(16, r=-2), K(29, r=1)],
    "hat":   [K(0, r=4), K(10, r=-4), K(20, r=2), K(29)],
    "armL":  [K(0, r=6), K(14, r=-5), K(29, r=-2)],
    "armR":  [K(0, r=-6), K(14, r=5), K(29, r=2)],
  }},
  "sway": {"frames": 60, "keys": {
    "root":  [K(0), K(14, r=2.5), K(30, r=-2.5), K(44, r=1.5), K(59, r=-1)],
    "spine": [K(0), K(40, y=2), K(52, r=-3, y=10, sy=0.95), K(59, r=-5, y=18, sy=0.92)],
    "head":  [K(0, r=1), K(12, r=-4), K(26, r=5), K(40, r=-3, y=2), K(59, r=-6, y=4)],
    "hat":   [K(0), K(8, r=3), K(20, r=-4), K(34, r=4), K(48, r=-2), K(59, r=3)],
    "armL":  [K(0, r=-2), K(16, r=-6), K(32, r=5), K(46, r=-3), K(59, r=8)],
    "armR":  [K(0, r=2), K(16, r=-5), K(32, r=6), K(46, r=-2), K(59, r=-8)],
  }},
}, soft=16)

# 15 : fin du bâillement, poings près des oreilles ; les bras retombent.
lower = rig("sleep15", [497, 640], [
    B("root", [265, 615], [265, 490]),
    B("spine", [265, 490], [265, 330], "root"),
    B("head", [275, 300], [280, 210], "spine"),
    B("hat", [240, 160], [150, 15], "head"),
    B("armL", [195, 295], [110, 305], "spine"),
    B("foreL", [110, 305], [160, 230], "armL"),
    B("armR", [345, 295], [420, 300], "spine"),
    B("foreR", [420, 300], [375, 205], "armR"),
    B("legL", [230, 520], [205, 610], "root"),
    B("legR", [320, 520], [330, 610], "root"),
], {"lower": {"frames": 36, "keys": {
    "spine": [K(0, sy=1.02), K(14, sy=1.01), K(35, y=4, sy=0.97)],
    "head":  [K(0, r=-3), K(16, r=2), K(35, r=6, y=3)],
    "hat":   [K(0, r=-3), K(10, r=3), K(22, r=-2), K(35, r=2)],
    "armL":  [K(0, r=8), K(12, r=4), K(35, r=-12)],
    "foreL": [K(0, r=-4), K(35, r=-8)],
    "armR":  [K(0, r=-8), K(12, r=-4), K(35, r=12)],
    "foreR": [K(0, r=4), K(35, r=8)],
}}}, soft=12)

# 17 : il tombe assis, se rattrape d'une main, rebondit et se redresse un peu.
plop = rig("sleep17", [497, 640], [
    B("root", [300, 612], [300, 525]),
    B("spine", [300, 525], [245, 370], "root"),
    B("head", [240, 345], [220, 260], "spine"),
    B("hat", [200, 230], [75, 75], "head"),
    B("armL", [175, 400], [75, 565], "spine"),
    B("legA", [330, 540], [445, 520], "root"),
    B("legB", [290, 570], [290, 615], "root"),
], {"plop": {"frames": 40, "keys": {
    "spine": [K(0, r=2, y=-12, sy=1.03), K(6, r=-3, y=3, sy=0.95), K(13, r=-5, sy=1.01), K(24, r=-2, sy=0.995), K(39, r=2, sy=1)],
    "head":  [K(0, r=-4), K(7, r=6, y=3), K(16, r=-4), K(28, r=2), K(39)],
    "hat":   [K(0, r=-5), K(8, r=7), K(17, r=-5), K(27, r=3), K(39)],
    "legA":  [K(0, r=-6), K(7, r=2), K(14), K(39)],
    "armL":  [K(0, r=-4), K(6, r=2), K(39)],
}}}, soft=18)

# 18 : appuyé sur le coude, entre assis et couché. Il s'affale (slump) ou se redresse (up).
side_bones = [
    B("root", [370, 600], [370, 555]),
    B("chest", [370, 555], [230, 470], "root"),
    B("head", [215, 460], [140, 410], "chest"),
    B("hat", [130, 390], [35, 195], "head"),
    B("hand", [205, 520], [175, 600], "root"),
    B("legs", [400, 560], [490, 565], "root"),
]
side = rig("sleep18", [497, 640], side_bones, {
  "slump": {"frames": 44, "keys": {
    "chest": [K(0, r=12, sy=1.02), K(26, r=-1), K(34, r=1), K(43, r=-4, sy=0.98)],
    "head":  [K(0, r=-8), K(24, r=3), K(32, r=-1), K(43, r=-5, y=4)],
    "hat":   [K(0, r=-4), K(14, r=4), K(28, r=-3), K(43, r=2)],
  }},
  "up": {"frames": 36, "keys": {
    "chest": [K(0, r=-4, sy=0.98), K(8, r=-5), K(26, r=10, sy=1.02), K(35, r=13, sy=1.02)],
    "head":  [K(0, r=-5, y=4), K(14, r=-2), K(28, r=-9), K(35, r=-8)],
    "hat":   [K(0, r=2), K(12, r=-3), K(24, r=4), K(35, r=-2)],
  }},
}, soft=18)

stretch = rig("sleep7", [497, 640], [
    B("root", [330, 615], [330, 505]),
    B("spine", [330, 505], [322, 360], "root"),
    B("head", [332, 330], [322, 232], "spine"),
    B("hat", [292, 192], [150, 18], "head"),
    B("armL", [245, 300], [75, 220], "spine"),
    B("armR", [375, 295], [405, 150], "spine"),
    B("legL", [225, 540], [205, 620], "root"),
    B("legR", [335, 540], [345, 620], "root"),
], {"stretch": {"frames": 86, "keys": {
    "root":  [K(0, y=10), K(14), K(85)],
    "spine": [K(0, sy=0.95), K(16, sy=1.04), K(40, sy=1.05), K(60), K(85, sy=0.97)],
    "head":  [K(0, r=4), K(20, r=-4), K(45, r=-5), K(65, r=2), K(85, r=4)],
    "hat":   [K(0, r=3), K(12, r=-3), K(24, r=4), K(36, r=-2), K(50, r=1), K(70, r=-2), K(85)],
    "armL":  [K(0, r=-24), K(18, r=4), K(30), K(40, r=3), K(50), K(66, r=-8), K(85, r=-22)],
    "armR":  [K(0, r=24), K(18, r=-4), K(30), K(40, r=-3), K(50), K(66, r=8), K(85, r=22)],
}}}, soft=16)

lie = rig("sleep9", [497, 640], [
    B("root", [470, 615], [470, 540]),
    B("chest", [430, 585], [255, 585], "root"),
    B("head", [240, 545], [160, 500], "chest"),
    B("hat", [180, 470], [15, 420], "head"),
    B("legs", [430, 560], [480, 520], "root"),
], {"lie": {"frames": 72, "loop": True, "keys": {
    "chest": [K(0), K(30, sx=1.06), K(72)],
    "head":  [K(0), K(34, r=1.2), K(72)],
    "hat":   [K(0), K(40, r=1.8), K(72)],
}}}, soft=18)

# Buveur (une seule aquarelle, sources/biere.webp) : il lève sa chope jusqu'à la bouche, boit
# à longs traits en basculant la tête, la redescend, se tapote le ventre. Le bras à la chope
# est en deux calques au-dessus du corps (biere_bras.py), haut du bras et avant-bras, qui
# plient au coude : le coude descend le long du flanc, la main monte devant la barbe.
# Boucle de 144 images (6 s).
biere_bones = [
    B("root", [220, 600], [220, 470]),
    B("spine", [220, 470], [222, 335], "root"),
    B("head", [215, 330], [200, 215], "spine"),
    B("hat", [210, 200], [62, 12], "head"),
    B("armN", [110, 360], [150, 425], "spine"),
    B("armA", [264, 316], [300, 329], "spine"),          # haut du bras, de l'épaule au coude
    B("armF", [300, 329], [352, 290], "armA"),           # avant-bras, du coude à la main
    B("mug", [352, 290], [398, 288], "armF"),
]
UP, DR, DN, END = 24, 48, 90, 114                         # il lève, boit, redescend, finit de reposer
# En buvant : le haut du bras descend de 50°, l'avant-bras remonte de 135°, la chope
# bascule de 70° vers la bouche (puis un peu plus à la fin de la gorgée).
DRINK = dict(a=50, f=-135, m=70)
biere = {"size": [447, 640], "scale": 0.6, "grid": 8, "out": OUT + "biere", "bones": biere_bones,
    "layers": [
        {"name": "body", "image": F3 + "biere-corps.png", "bones": ["root", "spine", "head", "hat", "armN"], "soft": 20},
        {"name": "armA", "image": F3 + "biere-haut.png", "bones": ["armA"], "soft": 12},
        {"name": "armF", "image": F3 + "biere-avant.png", "bones": ["armF", "mug"], "soft": 12},
    ],
    "clips": {"drink": {"frames": 144, "loop": True, "keys": {
        "spine": [K(0), K(12, sy=1.015), K(UP), K(DR, r=-2, sy=1.02), K(60, r=-2.5, sy=1.005), K(70, r=-2.5, sy=1.02),
                  K(80, r=-3, sy=1.005), K(DN, r=-2, sy=1.01), K(END, r=1, sy=0.99), K(126, sy=1.02), K(144)],
        "head":  [K(0), K(16, r=2), K(UP + 6, r=-2), K(DR, r=-4), K(60, r=-5), K(70, r=-4), K(80, r=-6), K(DN, r=-4),
                  K(END, r=3), K(124, r=5), K(134, r=2), K(144)],
        "hat":   [K(0), K(10, r=2), K(UP + 8, r=-3), K(DR + 4, r=3), K(DN - 4, r=1), K(DN + 8, r=-4), K(END + 4, r=4),
                  K(128, r=-2), K(144)],
        "armA":  [K(0), K(14, r=-2), K(UP), K(DR, r=DRINK["a"]), K(80, r=DRINK["a"] - 3), K(DN, r=DRINK["a"]),
                  K(END, r=-1), K(144)],
        "armF":  [K(0), K(UP), K(DR, r=DRINK["f"]), K(80, r=DRINK["f"] - 6), K(DN, r=DRINK["f"] - 3), K(END), K(144)],
        "mug":   [K(0), K(UP, r=-3), K(DR, r=DRINK["m"]), K(80, r=DRINK["m"] + 8), K(DN, r=DRINK["m"] + 4),
                  K(END - 6, r=3), K(END), K(144)],
        "armN":  [K(0), K(UP), K(DN), K(END), K(119, r=-6), K(124), K(129, r=-6), K(134), K(144)],
    }}}}

# Fée (vue de face) : seuls la tête, les bras, la lanterne et les jambes bougent ; le buste
# reste fixe pour que les ailes, posées et battues dans le navigateur, restent accrochées au dos.
# Boucle de 48 images (2 s) ; le flottement et le roulis du corps entier sont faits au moment de l'affichage.
FP = 40                                                  # marge ajoutée par fee_lanterne.py
def BF(name, head, tail, parent=None):
    return B(name, [head[0] + FP, head[1] + FP], [tail[0] + FP, tail[1] + FP], parent)
fee_bones = [
    BF("root", [200, 377], [200, 330]),
    BF("spine", [200, 330], [217, 205], "root"),
    BF("head", [217, 183], [240, 21], "spine"),
    BF("armLu", [153, 230], [106, 290], "spine"),
    BF("armLl", [106, 290], [36, 340], "armLu"),
    BF("armRu", [281, 230], [311, 293], "spine"),
    BF("armRl", [311, 293], [358, 336], "armRu"),
    BF("lantern", [358, 344], [358, 431], "armRl"),
    BF("thighL", [180, 404], [150, 492], "root"),
    BF("shinL", [150, 492], [83, 576], "thighL"),
    BF("thighR", [217, 414], [193, 498], "root"),
    BF("shinR", [193, 498], [143, 626], "thighR"),
]
fee = {"size": [394 + 2 * FP, 640 + 2 * FP], "scale": 0.6, "grid": 8, "out": OUT + "fee", "bones": fee_bones,
    "layers": [
        {"name": "lantern", "image": F3 + "fee-lanterne.png", "bones": ["lantern"]},
        {"name": "body", "image": F3 + "fee-corps.png", "bones": [b["name"] for b in fee_bones if b["name"] != "lantern"], "soft": 16},
    ],
    "clips": {"fly": {"frames": 48, "loop": True, "keys": {
        "head":   [K(0, r=-2), K(14, r=2.5), K(30, r=-1), K(40, r=-3), K(48, r=-2)],
        "armLu":  [K(0, r=4), K(24, r=-5), K(48, r=4)],
        "armLl":  [K(0, r=5), K(8, r=8), K(32, r=-9), K(48, r=5)],
        "armRu":  [K(0, r=-2), K(24, r=3), K(48, r=-2)],
        "armRl":  [K(0, r=-1), K(28, r=3), K(48, r=-1)],
        "lantern": [K(0, r=7), K(12, r=1), K(24, r=-7), K(36, r=-1), K(48, r=7)],
        "thighL": [K(0, r=-3), K(24, r=3), K(48, r=-3)],
        "shinL":  [K(0, r=-6), K(10, r=-9), K(34, r=7), K(48, r=-6)],
        "thighR": [K(0, r=3), K(24, r=-3), K(48, r=3)],
        "shinR":  [K(0, r=7), K(10, r=9), K(34, r=-7), K(48, r=7)],
    }}}}

walk = json.loads(open(os.path.join(os.path.dirname(__file__), "walk.json")).read().replace("{WORK}", WORK))
# Retour avec le champignon dans le poing : calque glissé sous le buste.
walkM = json.loads(json.dumps(walk))
walkM["out"] = OUT + "walkM"
walkM["layers"].insert(3, {"name": "shroom", "image": F3 + "shroom-walk.png", "bones": ["armF"]})
walkM["clips"] = {"walkM": walkM["clips"]["walk"]}
for name, c in [("walk", walk), ("walkM", walkM), ("reach", reach), ("crouch", crouch), ("pick", pick), ("rise", rise),
                ("show", show), ("sit", sit), ("stretch", stretch), ("lie", lie),
                ("wobble", wobble), ("lower", lower), ("plop", plop), ("side", side), ("fee", fee), ("biere", biere)]:
    json.dump(c, open(f"{WORK}/{name}.json", "w"), indent=1)
print("ok")
