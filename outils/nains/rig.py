"""Monte une aquarelle en pantin 2D dans Blender et rend des séquences.
blender --background --factory-startup --python rig.py -- config.json
Repère du config : pixels de l'image d'origine (x à droite, y vers le bas),
angles en degrés, positifs = sens horaire à l'écran."""
import bpy, json, sys, math, os, time
from mathutils import Vector
T0 = time.time()
import numpy as np

cfg = json.load(open(sys.argv[sys.argv.index("--") + 1]))
S = 0.01
W, H = cfg["size"]
P = lambda x, y: (x * S, -y * S, 0.0)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "BLENDER_EEVEE"
sc.render.film_transparent = True
sc.render.filter_size = 0.9
sc.view_settings.view_transform = "Standard"
sc.view_settings.look = "None"
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGBA"
k = cfg.get("scale", 0.5)
sc.render.resolution_x, sc.render.resolution_y = round(W * k), round(H * k)
sc.render.resolution_percentage = 100
SUB = int(os.environ.get("SUB", "1"))      # SUB=2 : deux images par image clé de 24 i/s, donc 48 i/s
sc.render.fps = 24 * SUB
# EEVEE_SAMPLES : moins d'échantillons pour un rendu logiciel (sans carte graphique) plus rapide.
if os.environ.get("EEVEE_SAMPLES"): sc.eevee.taa_render_samples = int(os.environ["EEVEE_SAMPLES"])

cam_data = bpy.data.cameras.new("cam"); cam_data.type = "ORTHO"; cam_data.ortho_scale = max(W, H) * S
cam = bpy.data.objects.new("cam", cam_data); sc.collection.objects.link(cam)
cam.location = (W / 2 * S, -H / 2 * S, 10); sc.camera = cam

# ——— Squelette ———
arm_data = bpy.data.armatures.new("rig")
arm = bpy.data.objects.new("rig", arm_data); sc.collection.objects.link(arm)
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode="EDIT")
for b in cfg["bones"]:
    eb = arm_data.edit_bones.new(b["name"])
    eb.head, eb.tail = P(*b["head"]), P(*b["tail"])
    eb.roll = 0
    if b.get("parent"): eb.parent = arm_data.edit_bones[b["parent"]]
bpy.ops.object.mode_set(mode="OBJECT")
segs = {b["name"]: (np.array(b["head"], float), np.array(b["tail"], float)) for b in cfg["bones"]}

def seg_dist(pts, a, b):
    ab = b - a; t = np.clip(((pts - a) @ ab) / max(ab @ ab, 1e-9), 0, 1)
    return np.linalg.norm(pts - (a + t[:, None] * ab), axis=1)

# ——— Calques : grilles texturées, poids lissés par distance aux os ———
step = cfg.get("grid", 8)
for z, L in enumerate(cfg["layers"]):
    nx, ny = W // step + 1, H // step + 1
    xs = np.linspace(0, W, nx); ys = np.linspace(0, H, ny)
    gx, gy = np.meshgrid(xs, ys)
    pts = np.stack([gx.ravel(), gy.ravel()], 1)
    verts = [(x * S, -y * S, z * 0.01) for x, y in pts]
    faces = [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i) for j in range(ny - 1) for i in range(nx - 1)]
    me = bpy.data.meshes.new(L["name"]); me.from_pydata(verts, [], faces)
    uv = me.uv_layers.new()
    for poly in me.polygons:
        for li in poly.loop_indices:
            x, y = pts[me.loops[li].vertex_index]
            uv.data[li].uv = (x / W, 1 - y / H)
    ob = bpy.data.objects.new(L["name"], me); sc.collection.objects.link(ob)
    # Matériau : émission de l'image, alpha de l'image.
    mat = bpy.data.materials.new(L["name"]); mat.use_nodes = True
    mat.surface_render_method = "BLENDED"
    nt = mat.node_tree; nt.nodes.clear()
    tex = nt.nodes.new("ShaderNodeTexImage"); tex.image = bpy.data.images.load(L["image"]); tex.interpolation = "Cubic"
    tex.extension = "CLIP"
    em = nt.nodes.new("ShaderNodeEmission"); tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader"); out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(tex.outputs["Color"], em.inputs["Color"])
    nt.links.new(tex.outputs["Alpha"], mix.inputs["Fac"])
    nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    me.materials.append(mat)
    # Poids : 1/(d² + r²)², restreints aux os autorisés pour ce calque.
    bones = L["bones"]; r = L.get("soft", 18)
    w = np.stack([1 / (seg_dist(pts, *segs[b]) ** 2 + r * r) ** 2 for b in bones], 1)
    w /= w.sum(1, keepdims=True)
    for bi, b in enumerate(bones):
        vg = ob.vertex_groups.new(name=b)
        for vi in range(len(pts)):
            if w[vi, bi] > 1e-3: vg.add([vi], float(w[vi, bi]), "REPLACE")
    mod = ob.modifiers.new("arm", "ARMATURE"); mod.object = arm
    ob.parent = arm

# ——— Clips : clés par os, courbes de Bézier lissées ———
def render_clip(name, clip, outdir):
    arm.animation_data_clear()
    for pb in arm.pose.bones:
        pb.rotation_mode = "XYZ"; pb.rotation_euler = (0, 0, 0); pb.location = (0, 0, 0); pb.scale = (1, 1, 1)
    n = clip["frames"]
    for bname, keys in clip["keys"].items():
        pb = arm.pose.bones[bname]
        for kf in keys:
            f = kf["f"]
            pb.rotation_euler = (0, 0, -math.radians(kf.get("r", 0)))
            # déplacement exprimé dans l'image (y vers le bas) ; os racine vertical vers le haut
            pb.location = (kf.get("x", 0) * S, -kf.get("y", 0) * S, 0)
            pb.scale = (kf.get("sx", 1), kf.get("sy", 1), 1)
            for path in ("rotation_euler", "location", "scale"):
                pb.keyframe_insert(path, frame=f)
    if arm.animation_data and arm.animation_data.action:
        act = arm.animation_data.action
        fcs = []
        try: fcs = list(act.fcurves)
        except AttributeError:
            for layer in act.layers:
                for strip in layer.strips:
                    for cb in strip.channelbags: fcs += list(cb.fcurves)
        for fc in fcs:
            for kp in fc.keyframe_points:
                kp.interpolation = "BEZIER"; kp.handle_left_type = kp.handle_right_type = clip.get("handles", "AUTO_CLAMPED")
            if clip.get("loop"): fc.modifiers.new("CYCLES")
            fc.update()
    os.makedirs(outdir, exist_ok=True)
    frames = clip.get("render", list(range(n * SUB)))
    for f in frames:
        sc.frame_set(f // SUB, subframe=(f % SUB) / SUB)   # les clés restent exprimées à 24 i/s
        sc.render.filepath = os.path.join(outdir, f"{name}_{f:03d}.png")
        import time; t = time.time()
        bpy.ops.render.render(write_still=True)
        print("FRAME", f, round(time.time() - t, 2))
        # TRACK="os:x,y;os:x,y" : où passe un point de l'image d'origine attaché à un os.
        for tr in filter(None, os.environ.get("TRACK", "").split(";")):
            bn, xy = tr.split(":"); x, y = map(float, xy.split(","))
            pb = arm.pose.bones[bn]
            v = arm.matrix_world @ pb.matrix @ pb.bone.matrix_local.inverted() @ Vector(P(x, y))
            print("TRACK", name, f, bn, round(v.x / S, 1), round(-v.y / S, 1))
    print("CLIP", name, len(frames))

print("SETUP", round(time.time() - T0, 2))
if os.environ.get("AXES"):
    for pb in arm.pose.bones:
        z = pb.bone.matrix_local.to_3x3().col[2]
        print("AXIS", pb.name, [round(v, 2) for v in z])
only = os.environ.get("CLIPS")
for name, clip in cfg["clips"].items():
    if only and name not in only.split(","): continue
    out = cfg["out"]
    if os.environ.get("FRAMES"): out = os.path.join(os.environ["FRAMES"], os.path.basename(out))
    render_clip(name, clip, out)
