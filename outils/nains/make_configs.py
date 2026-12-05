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

bend = rig("pose4", [469, 640], [
    B("root", [250, 625], [250, 505]),
    B("spine", [250, 505], [282, 345], "root"),
    B("head", [290, 330], [322, 270], "spine"),
    B("hat", [305, 245], [335, 60], "head"),
    B("armF", [322, 385], [392, 500], "spine"),
    B("legL", [175, 520], [160, 605], "root"),
    B("legR", [300, 520], [300, 605], "root"),
    B("shroom", [388, 602], [395, 545], "root"),
], {"bend": {"frames": 53, "keys": {
    "root":  [K(0, y=-6), K(12, y=2), K(20), K(52)],
    "spine": [K(0, r=-9), K(14, r=1.5), K(22, r=-0.5), K(30), K(52, r=0.8, sy=1.01)],
    "head":  [K(0, r=-5), K(16, r=2), K(28, r=1), K(40, r=2.5), K(52, r=1.5)],
    "hat":   [K(0, r=-3), K(10, r=-4), K(20, r=4), K(30, r=-1.5), K(40, r=1), K(52)],
    "armF":  [K(0, r=-12), K(18, r=3), K(30), K(42, r=4), K(52, r=2)],
}}})

kneel = rig("pose5", [469, 640], [
    B("root", [220, 625], [220, 520]),
    B("spine", [220, 520], [262, 385], "root"),
    B("head", [282, 355], [322, 290], "spine"),
    B("hat", [300, 255], [300, 30], "head"),
    B("armF", [340, 420], [400, 520], "spine"),
    B("armB", [185, 455], [240, 495], "spine"),
    B("legK", [130, 560], [110, 612], "root"),
    B("legF", [262, 560], [272, 612], "root"),
    B("shroomH", [385, 605], [385, 585], "root"),
    B("shroomL", [352, 600], [352, 572], "root"),
    B("shroomR", [430, 600], [430, 565], "root"),
], {"kneel": {"frames": 72, "keys": {
    "root":  [K(0, y=-14), K(9, y=3), K(15), K(71)],
    "spine": [K(0, r=-6, sy=1.02), K(9, r=1, sy=0.97), K(16), K(30), K(38, r=-3), K(46, r=-4), K(52, r=1), K(60), K(71, sy=1.01)],
    "head":  [K(0, r=-3), K(16, r=1), K(36, r=-2), K(46, r=-4), K(54, r=1), K(71)],
    "hat":   [K(0, r=-2), K(12, r=4), K(22, r=-2), K(32), K(42, r=-3), K(52, r=3), K(62, r=-1), K(71)],
    "armF":  [K(0, r=-8), K(16, r=2), K(30), K(38, r=-6), K(46, r=-10), K(52, r=-4), K(60), K(71)],
}}})

basket = rig("pose6", [469, 640], [
    B("root", [330, 625], [330, 505]),
    B("spine", [330, 505], [300, 335], "root"),
    B("head", [300, 305], [262, 240], "spine"),
    B("hat", [280, 185], [178, 18], "head"),
    B("armBk", [300, 400], [208, 440], "spine"),
    B("basket", [205, 455], [125, 575], "armBk"),
    B("armR", [385, 385], [332, 442], "spine"),
    B("legL", [300, 525], [292, 612], "root"),
    B("legR", [392, 525], [402, 612], "root"),
], {"basket": {"frames": 96, "keys": {
    "root":  [K(0), K(6, y=-12), K(11, y=1), K(14), K(19, y=-7), K(24, y=0.5), K(27), K(95)],
    "spine": [K(0), K(6, sy=1.03), K(11, sy=0.96), K(15), K(19, sy=1.02), K(24, sy=0.98), K(28), K(50, sy=1.012), K(72), K(95, sy=1.01)],
    "head":  [K(0, r=2), K(20, r=-2), K(40, r=3), K(60, r=-1), K(80, r=2), K(95, r=1)],
    "hat":   [K(0), K(8, r=-5), K(14, r=4), K(21, r=-4), K(28, r=3), K(36, r=-1.5), K(46, r=0.5), K(95)],
    "armBk": [K(0), K(40), K(52, r=6), K(64, r=4), K(76), K(95)],
    "armR":  [K(0), K(30, r=-4), K(60, r=3), K(95)],
}}})

sit_bones = [
    B("root", [330, 615], [330, 515]),
    B("spine", [330, 515], [372, 410], "root"),
    B("head", [392, 380], [410, 300], "spine"),
    B("hat", [440, 270], [565, 95], "head"),
    B("armR", [470, 420], [455, 565], "spine"),
    B("legA", [270, 545], [90, 545], "root"),
    B("legB", [330, 570], [322, 625], "root"),
]
sit = rig("sleep8", [497, 640], sit_bones, {
  "wake": {"frames": 43, "keys": {
    "spine": [K(0, r=3, sy=0.97), K(5, r=-2, sy=1.03), K(12), K(42)],
    "head":  [K(0, r=6, y=5), K(5, r=-3, y=-2), K(10), K(18, r=-5), K(28, r=5), K(38), K(42)],
    "hat":   [K(0, r=4), K(6, r=-6), K(12, r=4), K(20, r=-2), K(30, r=2), K(42)],
  }},
  "nod": {"frames": 48, "loop": True, "keys": {
    "head":  [K(0), K(34, r=5, y=6), K(40, r=-1.5, y=-1), K(44), K(48)],
    "spine": [K(0), K(34, r=2, sy=0.985), K(40, r=-0.5), K(48)],
    "hat":   [K(0), K(20, r=1), K(36, r=4), K(41, r=-4), K(45, r=1), K(48)],
  }},
})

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

json.dump(json.loads(open(os.path.join(os.path.dirname(__file__), "walk.json")).read().replace("{WORK}", WORK)), open(f"{WORK}/walk.json", "w"), indent=1)
for name, c in [("bend", bend), ("kneel", kneel), ("basket", basket), ("sit", sit), ("stretch", stretch), ("lie", lie)]:
    json.dump(c, open(f"{WORK}/{name}.json", "w"), indent=1)
print("ok")
