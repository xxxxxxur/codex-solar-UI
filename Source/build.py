"""Build with Blender 4.5 in background mode on the source Astra file."""

import bpy
import sys
import math
import random
from math import sin, cos, pi, radians, sqrt, atan2
from mathutils import Vector as V, Matrix
from pathlib import Path
from random import uniform as rand, choice, random as chance

sys.path.insert(0, str(Path(__file__).parent))
from structure import Assembly, X, Y, Z, arc, object_at

args = sys.argv[sys.argv.index("--") + 1 :]
name = args[0]
if name not in ("Terra", "Luna", "Sol", "Astra"):
    raise ValueError(name)
root = Path.cwd()
out = root / name
out.mkdir(exist_ok=True)
random.seed(317)
D = bpy.data
scene = bpy.context.scene
scene.name = name
prefs = bpy.context.preferences
prefs.filepaths.save_version = 0
devices = prefs.addons["cycles"].preferences
devices.compute_device_type = "OPTIX"
devices.get_devices()
for device in devices.devices:
    device.use = device.type == "OPTIX"
    print(device.name, device.use)
scene.use_nodes = False
scene.render.engine = "CYCLES"
scene.cycles.device = "GPU"
scene.cycles.max_bounces = 4
scene.cycles.diffuse_bounces = 1
scene.cycles.volume_bounces = 0
scene.cycles.use_denoising = True
scene.cycles.adaptive_threshold = 0.035
scene.cycles.sample_clamp_indirect = 5
scene.cycles.use_light_tree = True
scene.cycles.volume_step_rate = 1
scene.cycles.volume_max_steps = 256
scene.render.use_border = False
scene.render.use_compositing = False
scene.render.use_sequencer = False
scene.render.film_transparent = True
scene.render.resolution_percentage = 100
scene.render.pixel_aspect_x = scene.render.pixel_aspect_y = 1
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
scene.render.image_settings.color_depth = "8"
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.view_settings.exposure = 0
scene.view_settings.gamma = 1
scene.view_settings.use_curve_mapping = False
scene.view_layers.remove(scene.view_layers[1])
main = scene.view_layers[0]
main.name = "Beauty"
main.use = True
main.material_override = None

sol = name == "Sol"
luna = name == "Luna"
astra = name == "Astra"
terra = name == "Terra"
warm = {
    "Luna": (0.82, 0.9, 1),
    "Terra": (1, 0.73, 0.49),
    "Sol": (1, 0.42, 0.16),
    "Astra": (0.94, 0.81, 1),
}[name]
ice = {
    "Luna": (0.42, 0.69, 1),
    "Terra": (0.29, 0.9, 1),
    "Sol": (1, 0.71, 0.33),
    "Astra": (0.72, 0.48, 1),
}[name]
fill = {
    "Luna": (0.4, 0.56, 1),
    "Terra": (0.31, 0.42, 0.9),
    "Sol": (0.64, 0.34, 0.28),
    "Astra": (0.57, 0.34, 1),
}[name]
world = D.worlds.new("Indirect skylight")
world.use_nodes = True
world.node_tree.nodes.get("Background").inputs[0].default_value = (*fill, 1)
world.node_tree.nodes.get("Background").inputs[1].default_value = 0.28
scene.world = world


def collection(label):
    c = D.collections.new(label)
    scene.collection.children.link(c)
    return c


sky = collection("01_Nebula")
stars = collection("02_Stars")
planet = collection("03_Horizon")
station = collection("04_Station")
traffic = collection("05_Transit")
deck = collection("06_Observatory")
actor = collection("07_Astra")
glint = collection("08_Signal")
setup = collection("Optics")
rig = D.objects["rig"]
for obj in list(scene.objects):
    if obj == rig or obj.parent == rig:
        actor.objects.link(obj)
        for c in list(obj.users_collection):
            if c != actor:
                c.objects.unlink(obj)
        for mod in obj.modifiers:
            if mod.type == "SOLIDIFY" and mod.use_flip_normals:
                mod.show_render = mod.show_viewport = False
            if mod.name.startswith("月白"):
                mod.show_render = mod.show_viewport = False
    elif obj.name in ["camera", "backdrop", "key_light", "rim_light"]:
        D.objects.remove(obj, do_unlink=True)
for c in list(scene.collection.children):
    if c not in (actor, sky, stars, planet, station, deck, traffic, glint, setup):
        c.hide_render = c.hide_viewport = True


cam_pos = V((0, -5.5, 1.54))
cam = object_at(setup, "Gallery • 26 mm", D.cameras.new("Vista"), cam_pos)
scene.camera = cam
cam.rotation_euler.x = pi / 2
cam.data.lens = 26
cam.data.clip_end = 1800
cam.data.shift_y = -0.017
slope = 36 / 26


def screen(x, y, d):
    return cam_pos + V(((x - 0.5) * slope * d, d, ((0.5 - y) * 9 / 16 - 0.017) * slope * d))


def project(p):
    v = V(p) - cam_pos
    return 0.5 + v.x / (v.y * slope), 0.5 - (v.z / (v.y * slope) + 0.017) * 16 / 9


def light(label, loc, aim, color, energy, size, kind="AREA"):
    data = D.lights.new(label, kind)
    data.energy = energy
    data.color = color
    if kind == "AREA":
        data.shape = "DISK"
        data.size = size
    elif kind == "SUN":
        data.angle = size
    else:
        data.shadow_soft_size = size
    ob = object_at(setup, label, data, loc)
    ob.rotation_euler = (V(aim) - V(loc)).to_track_quat("-Z", "Y").to_euler()
    return ob


hero = V((1.43, 0, 0))
rig.rotation_euler.z = radians(-118)
rig.location = hero
bones = rig.pose.bones


def turn(bone, axis, angle):
    b = bones[bone]
    b.matrix = (
        Matrix.Translation(b.head)
        @ Matrix.Rotation(radians(angle), 4, axis)
        @ Matrix.Translation(-b.head)
        @ b.matrix
    )
    bpy.context.view_layer.update()


turn("head", "Z", 16)
turn("head", "X", -9)
for chain in ("Back", "Outer", "Inner", "Shoulder"):
    for side in [""] if chain == "Back" else [".L", ".R"]:
        for index, angle in enumerate([12, 24, 11, -10], 1):
            bone = f"Hair.{chain}{index:02}{side}"
            if bone in bones:
                turn(bone, "X", angle)
for chain in ["Train", "Back", "Side"]:
    for side in (".L", ".R"):
        for index, angle in enumerate([9, 16, 8], 1):
            turn(f"Skirt.{chain}{index:02}{side}", "X", angle)
hand = bones["hand_ik.L"]
mat = hand.matrix.copy()
mat.translation = V((0.193, -0.322, 1.296))
hand.matrix = mat
bpy.context.view_layer.update()
turn("hand_ik.L", "X", -55)
turn("hand_ik.L", "Z", -70)
turn("hand_ik.L", hand.matrix.to_3x3().col[1], 166)
turn("hand_ik.L", "X", -91)
turn("Tail02", "X", 30)
turn("Tail04", "X", 28)
turn("Tail06", "X", -22)
bpy.context.view_layer.update()
deps = bpy.context.evaluated_depsgraph_get()


def foot_z(label):
    ob = D.objects[label].evaluated_get(deps)
    return min((ob.matrix_world @ v.co).z for v in ob.data.vertices)


rig.location.z = -0.001 - min(foot_z("shoe_trim"), foot_z("body"))
bpy.context.view_layer.update()
palm = rig.matrix_world @ bones["DEF-hand.L"].tail
print("palm", palm, project(palm), rig.location, flush=True)


def node(tree, kind, x=0, y=0):
    n = tree.nodes.new("ShaderNode" + kind)
    n.location = (x, y)
    return n


def setin(n, key, val):
    if isinstance(val, bpy.types.NodeSocket):
        n.id_data.links.new(val, n.inputs[key])
    else:
        if isinstance(val, tuple) and len(val) == 3 and n.inputs[key].type == "RGBA":
            val = (*val, 1)
        n.inputs[key].default_value = val


def fresh(label):
    m = D.materials.new(label)
    m.use_nodes = True
    m.node_tree.nodes.clear()
    return m, m.node_tree, node(m.node_tree, "OutputMaterial", 700)


def surface(label, col, metal=0.0, rough=0.45):
    m, t, target = fresh(label)
    bs = node(t, "BsdfPrincipled", 380)
    setin(bs, "Base Color", col)
    setin(bs, "Roughness", rough)
    setin(bs, "Metallic", metal)
    setin(target, 0, bs.outputs[0])
    m.diffuse_color = (*col, 1)
    return m


def glow(label, col, power):
    m, t, target = fresh(label)
    e = node(t, "Emission", 390)
    setin(e, 0, col)
    setin(e, 1, power)
    setin(target, 0, e.outputs[0])
    m.cycles.emission_sampling = "NONE"
    return m


for key in ("face", "hair", "skin", "dress", "lining", "accessories"):
    m = D.materials[key]
    t = m.node_tree
    toon = next(n for n in t.nodes if n.type == "GROUP" and "Toon" in n.label)
    albedo = toon.inputs["底色"].links[0].from_socket
    x, y = toon.location
    target = next(n for n in t.nodes if n.type == "OUTPUT_MATERIAL")
    target.location = (x + 970, y)
    bs = node(t, "BsdfPrincipled", x + 260, y)
    bs.label = "Pearl • " + key
    hair = key == "hair"
    cloth = key in ("dress", "lining")
    setin(bs, "Base Color", albedo)
    setin(bs, "Roughness", 0.32 if hair else 0.55)
    if hair or cloth:
        setin(bs, "Sheen Weight", 0.25)
        setin(bs, "Sheen Tint", (0.85, 0.71, 1))
        setin(bs, "Specular IOR Level", 0.36)
        if hair:
            setin(bs, "Anisotropic", 0.48)
    if key == "accessories":
        setin(bs, "Metallic", 0.28)
        setin(bs, "Roughness", 0.28)
    if key in ("skin", "face"):
        setin(bs, "Subsurface Weight", 0.08)
        setin(bs, "Subsurface Scale", 0.003)
    trans = node(t, "BsdfTranslucent", x + 300, y + 230)
    setin(trans, 0, albedo)
    mix = node(t, "MixShader", x + 685, y)
    setin(
        mix, 0, {"hair": 0.36, "dress": 0.23, "lining": 0.27, "accessories": 0.12}.get(key, 0.025)
    )
    setin(mix, 1, bs.outputs[0])
    setin(mix, 2, trans.outputs[0])
    setin(target, 0, mix.outputs[0])
    reachable = {target}

    def keep(n):
        for socket in n.inputs:
            for link in socket.links:
                if link.from_node not in reachable:
                    reachable.add(link.from_node)
                    keep(link.from_node)

    keep(target)
    for n in list(t.nodes):
        if n not in reachable:
            t.nodes.remove(n)

light("Solar key", (-4, 6, 2), (0, 0, 0), warm, 6, 0.08, "SUN")
light("Silk • port", (0.18, 1.8, 1.85), (1.5, 0, 1), warm, 535, 0.84)
light("Silk • starboard", (2.6, 1.6, 1.7), (1.5, 0, 1), ice, 152, 1.2)
light("Dome bounce", (2, -2.4, 2.2), (1.5, 0, 1), fill, 25, 3)
light("Pulse", palm + V((0, 0, 0.1)), hero, warm, 1.3, 0.045, "POINT")


def render(path, width, samples):
    scene.render.filepath = str(path)
    scene.render.resolution_x = width
    scene.render.resolution_y = round(width * 9 / 16)
    scene.cycles.samples = samples
    bpy.ops.render.render(write_still=True)


def bitmap(t, label, x, y):
    n = node(t, "TexImage", x, y)
    n.image = D.images.load(str(root / "Source" / "Maps" / (label + ".png")))
    n.image.pack()
    return n


def noise(t, coord, scale, detail, x, y, rough=0.59):
    n = node(t, "TexNoise", x, y)
    setin(n, "Vector", coord)
    setin(n, "Scale", scale)
    setin(n, "Detail", detail)
    setin(n, "Roughness", rough)
    return n.outputs[0]


def ramp(t, source, stops, x, y):
    n = node(t, "ValToRGB", x, y)
    setin(n, 0, source)
    r = n.color_ramp
    r.elements.remove(r.elements[-1])
    for i, (position, color) in enumerate(stops):
        e = r.elements.new(position) if i else r.elements[0]
        e.position = position
        e.color = (*color, 1)
    return n.outputs[0]


def math_node(t, op, a, b, x, y):
    n = node(t, "Math", x, y)
    n.operation = op
    setin(n, 0, a)
    setin(n, 1, b)
    return n.outputs[0]


def orb(c, label, pos, r, m, thickness=0):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=7, radius=r, location=pos)
    o = bpy.context.object
    o.name = label
    for parent in list(o.users_collection):
        parent.objects.unlink(o)
    c.objects.link(o)
    o.data.materials.append(m)
    o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons))
    if thickness:
        mod = o.modifiers.new("Shell depth", "SOLIDIFY")
        mod.thickness = thickness
        mod.offset = -1
        o.display_type = "WIRE"
    return o


def backdrop():
    m = glow("Distant light", (0.1, 0.2, 0.35), 0.8)
    t = m.node_tree
    tex = bitmap(t, name + "_Dust", 0, 0)
    setin(t.nodes.get("Emission"), 0, tex.outputs[0])
    quad = Assembly()
    quad.add(
        [
            screen(a, b, 680)
            for a, b in [(-0.08, 1.08), (1.08, 1.08), (1.08, -0.08), (-0.08, -0.08)]
        ],
        [(0, 1, 2, 3)],
        m,
    )
    ob = quad.finish(sky, "Milky way • dust")
    if astra:
        ob.location = screen(0.453, 0.354, 680) - screen(0.527, 0.32, 680)
    uv = ob.data.uv_layers.new()
    for i, p in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]):
        uv.data[i].uv = p
    ob.visible_shadow = False
    batch = Assembly()
    colors = [
        glow("Suns " + str(i), color, energy)
        for i, (color, energy) in enumerate(
            [((0.58, 0.78, 1), 2), ((1, 0.85, 0.7), 3), ((0.54, 0.72, 1), 6), ((1, 0.88, 0.78), 11)]
        )
    ]
    for _ in range(2350):
        x, y = rand(-0.06, 1.06), rand(-0.03, 0.96)
        p = screen(x, y, 520)
        value = chance() ** 6
        size = 0.065 + 0.32 * value
        m = choice(colors[:2]) if value < 0.8 else choice(colors)
        batch.add(
            [p + size * (X * cos(i * pi / 3) + Z * sin(i * pi / 3)) for i in range(6)],
            [range(6)],
            m,
        )
        if value > 0.965:
            for d in [Z, X]:
                batch.line(p - size * d * 3.4, p + size * d * 3.4, 0.073, m)
    ob = batch.finish(stars, "Stellar catalogue")
    ob.visible_shadow = False


def horizon():
    center = V((25, 165, -402))
    radius = 389
    if astra:
        center = V((75, 133, -229))
        radius = 206
    if sol:
        center = V((11, 150, -343))
        radius = 334
    if luna:
        center = V((-23, 155, -327))
        radius = 316
    m, t, target = fresh("Strata • " + name)
    coord = node(t, "TexCoord", -1400).outputs["Object"]
    base = noise(t, coord, 0.29 if sol else 0.075, 9, -1140, 0, 0.63)
    layer = node(t, "LayerWeight", -645, -510)
    bs = node(t, "BsdfPrincipled", 350)
    setin(target, 0, bs.outputs[0])
    setin(bs, "Roughness", 0.71 if luna else 0.37)
    if luna:
        scale = node(t, "VectorMath", -1130, 470)
        scale.operation = "SCALE"
        setin(scale, 0, coord)
        setin(scale, "Scale", 1 / 325)
        offset = node(t, "VectorMath", -930, 470)
        offset.operation = "ADD"
        setin(offset, 0, scale.outputs[0])
        setin(offset, 1, (0.57, 0.58, 0))
        tex = bitmap(t, "Regolith", -710, 470)
        tex.image.colorspace_settings.name = "Non-Color"
        setin(tex, 0, offset.outputs[0])
        base = tex.outputs[0]
        stops = [(0.2, (0.085, 0.095, 0.13)), (0.54, (0.36, 0.4, 0.47)), (0.83, (0.78, 0.74, 0.7))]
    elif terra:
        stops = [
            (0.23, (0.012, 0.066, 0.22)),
            (0.52, (0.025, 0.19, 0.35)),
            (0.55, (0.04, 0.43, 0.48)),
            (0.56, (0.089, 0.23, 0.19)),
            (0.68, (0.39, 0.45, 0.31)),
        ]
    elif sol:
        stops = [
            (0.34, (0.24, 0.008, 0.001)),
            (0.46, (1, 0.086, 0.003)),
            (0.52, (1, 0.28, 0.031)),
            (0.6, (1, 0.79, 0.38)),
            (0.76, (1, 1, 0.88)),
        ]
    else:
        stops = [
            (0.2, (0.032, 0.013, 0.07)),
            (0.48, (0.083, 0.046, 0.19)),
            (0.56, (0.22, 0.14, 0.34)),
            (0.72, (0.57, 0.36, 0.58)),
        ]
    colors = ramp(t, base, stops, -323, 205)
    setin(bs, 0, colors)
    bump = node(t, "Bump", -90, -70)
    setin(bump, "Distance", 4.5 if luna else 0.072)
    setin(bump, "Strength", 1 if luna else 0.46)
    setin(bump, "Height", base)
    setin(bs, "Normal", bump.outputs[0])
    if sol:
        setin(bs, "Emission Color", colors)
        setin(bs, "Emission Strength", 2.25)
    else:
        haze = ramp(
            t,
            layer.outputs["Facing"],
            [
                (0, (0.004, 0.013, 0.055)),
                (0.82, (0.061, 0.135, 0.23) if terra else (0.08, 0.075, 0.17)),
                (1, (1, 1.4, 2.1) if terra else (0.52, 0.53, 0.81)),
            ],
            -302,
            -470,
        )
        setin(bs, "Emission Color", haze)
        setin(bs, "Emission Strength", 0.77)
    m.cycles.emission_sampling = "NONE"
    orb(planet, "Geoid", center, radius, m)
    # True participating media. Two closed shells avoid marching through the
    # empty interior; the more tenuous layer extends past the visible limb.
    m, t, target = fresh(
        "Volumetric " + ("photosphere" if sol else "exosphere" if luna else "cloud sea")
    )
    coord = node(t, "TexCoord", -1250).outputs["Object"]
    field = noise(t, coord, 0.7 if sol else 0.245, 6, -985, 0, 0.64)
    threshold = 0.501
    density = ramp(t, field, [(threshold, (0, 0, 0)), (threshold + 0.060, (1, 1, 1))], -690, 0)
    value = math_node(t, "MULTIPLY", density, 0.029 if luna else 0.52 if sol else 5.4, -340, 0)
    vol = node(t, "VolumePrincipled", 200)
    setin(vol, "Density", value)
    setin(vol, "Color", (0.99, 0.99, 1) if not sol else (1, 0.56, 0.15))
    setin(vol, "Anisotropy", 0.23)
    setin(
        vol,
        "Emission Color",
        (1, 0.3, 0.018) if sol else (0.5, 0.63, 1) if not astra else (0.73, 0.5, 1),
    )
    setin(
        vol,
        "Emission Strength",
        math_node(t, "MULTIPLY", value, 1.22 if sol else 0.082, -170, -230),
    )
    setin(target, "Volume", vol.outputs[0])
    m.cycles.volume_step_rate = 0.4
    orb(
        planet,
        "01 • Weather volume",
        center,
        radius + (0.62 if luna else 0.86),
        m,
        0.58 if luna else 0.695,
    )
    m, t, target = fresh("Volumetric limb")
    vol = node(t, "VolumePrincipled", 180)
    thickness = 1 if luna else 3.7
    setin(vol, "Color", ice)
    setin(vol, "Emission Color", (1, 0.24, 0.042) if sol else ice)
    if sol:
        distance = node(t, "VectorMath", -900)
        distance.operation = "LENGTH"
        setin(distance, 0, node(t, "TexCoord", -1110).outputs["Object"])
        falloff = node(t, "MapRange", -670)
        setin(falloff, 0, distance.outputs["Value"])
        setin(falloff, 1, radius + 0.38)
        setin(falloff, 2, radius + thickness)
        setin(falloff, 3, 1)
        setin(falloff, 4, 0)
        setin(vol, "Density", math_node(t, "MULTIPLY", falloff.outputs[0], 0.005, -170, 0))
        setin(
            vol,
            "Emission Strength",
            math_node(t, "MULTIPLY", falloff.outputs[0], 0.026, -170, -220),
        )
    else:
        setin(vol, "Density", 0.0025 if luna else 0.0038)
        setin(vol, "Emission Strength", 0.012 if terra else 0.006)
    setin(target, "Volume", vol.outputs[0])
    orb(planet, "02 • Limb volume", center, radius + thickness, m, thickness)


backdrop()
horizon()


steel = surface("Iridium", (0.115, 0.145, 0.205), 0.72, 0.31)
graphite = surface("Obsidian", (0.015, 0.023, 0.047), 0.65, 0.33)
pearl = surface("Porcelain shield", (0.75, 0.78, 0.89), 0.32, 0.28)
alloy = surface("Titanium", (0.32, 0.39, 0.54), 0.48, 0.34)
gold = surface("Copper foil", (0.74, 0.37, 0.12), 0.77, 0.29)
armour = [alloy, alloy, pearl, steel, pearl]
teal = glow("Ion", ice, 5.5)
amber = glow("Habitat", (1, 0.76, 0.43), 7)
white = glow("Fusion", (0.85, 0.93, 1) if not sol else (1, 0.86, 0.56), 13)
red = glow("Marker", (1, 0.074, 0.018), 6)
black = surface("Satin carbon", (0.012, 0.015, 0.024), 0.38, 0.255)
tile = surface("Smoked glass", (0.028, 0.036, 0.067), 0.62, 0.185)
t = tile.node_tree
coord = node(t, "TexCoord", -1100).outputs["Object"]
n = noise(t, coord, 18, 5, -840, 50)
rough = ramp(t, n, [(0.3, (0.12,) * 3), (0.66, (0.26,) * 3)], -490, 170)
setin(t.nodes.get("Principled BSDF"), "Roughness", rough)
bump = node(t, "Bump", 0, -170)
setin(bump, "Height", n)
setin(bump, "Strength", 0.16)
setin(bump, "Distance", 0.002)
setin(t.nodes.get("Principled BSDF"), "Normal", bump.outputs[0])


def gallery():
    angle = radians(18)
    u, v = V((cos(angle), sin(angle), 0)), V((-sin(angle), cos(angle), 0))
    frame = (u, v, Z)
    origin = V((0, 0.625, 0))
    floor = Assembly()
    floor.box(origin - v * 2 - Z * 0.054, (14, 4, 0.06), black, frame)
    for i in range(-8, 8):
        for j in range(5):
            p = origin + u * (i + 0.5) * 0.88 - v * (0.38 + 0.61 * j)
            floor.box(p - Z * 0.013, (0.875, 0.605, 0.026), tile, frame)
            for s in (-1, 1):
                for h in (-1, 1):
                    q = p + u * (0.424 * s) + v * (0.289 * h)
                    floor.box(q, (0.018, 0.012, 0.0008), gold, frame)
    floor.finish(deck, "Obsidian • polished tiles", 0.0016)
    arch = Assembly()
    for offset, width, height, mat in [
        (-0.044, 0.07, 0.036, graphite),
        (0.005, 0.025, 0.048, steel),
        (0.028, 0.01, 0.057, pearl),
        (-0.094, 0.012, 0.009, gold),
    ]:
        arch.box(origin + v * offset + Z * height * 0.5, (13, width, height), mat, frame)
    for i in range(-10, 11):
        arch.box(
            origin + i * u * 0.57 - v * 0.023 + Z * 0.038,
            (0.483, 0.008, 0.005),
            amber if i % 4 == 0 else alloy,
            frame,
        )
    for i, x in enumerate([-3.4, -1.32, 3.59, 4.19, 4.91, 5.71, 6.59]):
        base = origin + u * x
        goal = base + Z * 4.35 + v * 0.78 - u * (x * 0.076)
        up = (goal - base).normalized()
        k = 1.54 if i == 0 else 1 if i == 1 else 0.76
        for side in (-1, 1):
            bottom = base + u * side * 0.037 * k
            top = goal + u * side * 0.037 * k
            arch.line(bottom, top, 0.022 * k, black, 0.081 * k, v)
            arch.line(bottom - v * 0.044 * k, top - v * 0.044 * k, 0.008 * k, steel, 0.007, v)
            arch.line(
                base + u * side * 0.194 * k - v * 0.07,
                bottom + up * 0.34 * k,
                0.021 * k,
                black,
                0.039,
                v,
            )
            arch.line(
                base + u * side * 0.166 * k - v * 0.071,
                bottom + up * 0.177 * k,
                0.026 * k,
                steel,
                0.024,
                v,
            )
            arch.line(
                bottom + up * 0.064 * k, bottom + up * 0.115 * k, 0.029 * k, amber, 0.085 * k, v
            )
        arch.box(base + Z * 0.044 * k, (0.41 * k, 0.24 * k, 0.084 * k), black, frame)
        arch.box(base + Z * 0.093 * k, (0.2 * k, 0.16 * k, 0.058 * k), steel, frame)
        arch.line(base, base + up * 0.237 * k, 0.091 * k, black, 0.13 * k, v)
        for j in range(4):
            arch.line(
                base + up * (j * 1.03 + 0.39),
                base + up * (j * 1.03 + 0.45),
                0.105 * k,
                graphite,
                0.109 * k,
                v,
            )
    arch.finish(deck, "Glazing • tension frame", 0.0024)
    # Deep overhang, receding toward the far end.
    roof = Assembly()
    a = screen(0.515, -0.063, 5.48)
    b = screen(1.18, 0.32, 7.87)
    u = (b - a).normalized()
    v = Z.cross(u).normalized()
    w = u.cross(v)
    for j in range(24):
        p = a.lerp(b, j / 23)
        frame = (u, v, w)
        roof.box(p + w * 0.51, (0.364, 1.21, 1), black, frame)
        for h in range(5):
            q = p + v * (h - 2) * 0.229
            roof.box(q, (0.35, 0.212, rand(0.032, 0.118)), choice([graphite, steel, black]), frame)
            if chance() < 0.3:
                roof.box(
                    q - w * 0.061, (0.19, 0.009, 0.006), amber if chance() < 0.32 else alloy, frame
                )
    roof.line(a - v * 0.56, b - v * 0.56, 0.068, graphite)
    roof.finish(deck, "Sun shade", 0.004)


gallery()


def hull(batch, p, frame, length, width, depth, detail, bright=False):
    # u: axial, v: inward depth, w: cross beam
    u, v, w = frame
    batch.box(p, (length * 0.999, depth, width), steel if bright else graphite, frame)
    for side in (-1, 1):
        q = p + w * width * 0.485 * side
        batch.box(q, (length * 0.973, depth * 1.17, width * 0.094), choice(armour), frame)
        batch.box(
            q - v * depth * 0.592,
            (length * 0.92, depth * 0.02, width * 0.014),
            choice([teal, alloy, steel]),
            frame,
        )
    if width > 0.26:
        for side in [-1, 1]:
            for row in range(3):
                q = p + side * w * width * (0.49 + 0.061 * row)
                q += v * depth * rand(-0.35, 0.34)
                batch.box(
                    q,
                    (length * rand(0.41, 1.03), depth * 0.21, width * 0.084),
                    choice(armour),
                    frame,
                )
            q = p + side * w * width * 0.51 - v * depth * 0.555
            batch.box(q, (length * 0.993, 0.055 * depth, 0.103 * width), graphite, frame)
            for i in range(46):
                a = (
                    q
                    + u * length * rand(-0.49, 0.49)
                    - v * depth * 0.033
                    + w * width * rand(-0.038, 0.038)
                )
                batch.box(
                    a,
                    (rand(0.005, 0.017) * length, 0.01 * depth, 0.013 * width),
                    choice([teal, amber, amber, alloy, steel]),
                    frame,
                )
        for i in range(3):
            q = p + u * rand(-0.43, 0.43) * length - v * depth * 0.62
            batch.box(
                q, (length * 0.028, depth * 0.081, width * rand(0.6, 0.98)), choice(armour), frame
            )
    for i in range(detail):
        along = (i + 0.5) / detail - 0.5
        span = length / detail
        q = p + u * length * along - v * depth * 0.5
        scale = rand(0.68, 1.04)
        plate = choice(armour if bright else [steel, alloy, graphite, steel])
        for s in (-1, 1):
            r = q + s * w * width * 0.274
            lift = depth * rand(0.08, 0.26)
            batch.box(r, (span * 0.97, lift, width * 0.322 * scale), plate, frame)
            batch.box(
                r - v * lift * 0.52,
                (span * 0.61, depth * 0.02, width * 0.18 * scale),
                choice([plate, plate, alloy, steel]),
                frame,
            )
            if chance() < 0.65:
                batch.box(
                    r - v * lift * 0.55 + w * width * 0.08,
                    (span * 0.54, depth * 0.015, width * 0.012),
                    choice([gold, steel, pearl]),
                    frame,
                )
        if chance() < 0.71:
            batch.box(
                q - v * depth * 0.035, (span * 0.93, depth * 0.1, width * 0.15), graphite, frame
            )
            for j in range(6):
                if chance() < 0.65:
                    batch.box(
                        q + u * span * ((j - 2.5) / 7) - v * depth * 0.09,
                        (span * 0.065, depth * 0.02, width * 0.023),
                        choice([amber, amber, teal, white]),
                        frame,
                    )
        if chance() < 0.16:
            high = rand(0.25, 0.85) * width
            q += w * width * 0.5
            batch.line(q, q + w * high, width * 0.013, alloy)
            batch.line(q + w * high, q + w * (high + width * 0.036), width * 0.021, red)
            batch.line(
                q - w * width * 0.037 + u * span * 0.35, q + w * high * 0.54, width * 0.012, steel
            )


def wheel(label, center, u, v, r, width, depth, n, details=3, gaps=()):
    batch = Assembly()
    axis = u.cross(v).normalized()
    for i in range(n):
        if i in gaps:
            continue
        a = 2 * pi * (i + 0.5) / n
        radial = u * cos(a) + v * sin(a)
        along = -u * sin(a) + v * cos(a)
        p = center + radial * r
        frame = (along, axis, radial)
        hull(batch, p, frame, r * 2 * math.tan(pi / n), width, depth, details, i % 4 != 0)
        if i % 3 == 0:
            batch.box(
                p + radial * width * 0.59, (width * 0.4, depth * 1.26, width * 0.22), steel, frame
            )
            batch.box(
                p + radial * width * 0.72,
                (width * 0.27, depth * 1.22, width * 0.035),
                choice([white, teal]),
                frame,
            )
        if width > 0.55:
            for j in range(84):
                q = p + axis * depth * rand(-0.44, 0.44) + along * rand(-3, 3) * r / n
                q += radial * width * choice([-0.572, 0.572])
                batch.box(
                    q,
                    (width * 0.008, width * 0.008, width * 0.012),
                    choice([amber, amber, teal, white]),
                    frame,
                )
            for s in (-1, 1):
                face = p + radial * s * width * 0.55
                for j in range(5):
                    q = face + axis * depth * (j - 2) * 0.192
                    height = width * rand(0.02, 0.163)
                    batch.box(q, (r * 6.21 / n, 0.174 * depth, height), choice(armour), frame)
                    q += radial * s * height * 0.51
                    batch.box(
                        q,
                        (r * rand(2, 6) / n, 0.118 * depth, width * 0.013),
                        choice([pearl, alloy, steel]),
                        frame,
                    )
                    if j == 2:
                        batch.box(
                            q + radial * s * width * 0.009,
                            (r * 5.91 / n, 0.036 * depth, width * 0.012),
                            choice([white, teal, pearl]),
                            frame,
                        )
    for s in (-1, 1):
        radius = r + s * width * 0.617
        arc(
            batch,
            center - axis * depth * 0.444,
            u * radius,
            v * radius,
            0,
            2 * pi,
            width * 0.012,
            teal if s == 1 else amber,
            256,
        )
    batch.finish(station, label)


def path_frame(a, b):
    u = (b - a).normalized()
    w = u.cross(Y).normalized()
    return (u, w.cross(u), w)


def trunk(label, a, b, width, depth, count):
    batch = Assembly()
    frame = path_frame(a, b)
    span = (b - a).length / count
    for j in range(count):
        q = a.lerp(b, (j + 0.5) / count)
        scale = 1.18 if j % 5 == 0 else 0.97
        hull(batch, q, frame, span, width * scale, depth * scale, 5, j % 3 != 1)
    batch.finish(station, label)


def orbital_rail():
    batch = Assembly()
    c = screen(0.47, 0.872, 29)
    for r, m, w in [
        (18.36, white, 0.017),
        (18.395, teal, 0.008),
        (16.98, alloy, 0.018),
        (17.03, pearl, 0.008),
    ]:
        arc(batch, c, X * r, Z * r, 0.05, pi - 0.03, w, m, 210)
    for i in range(240):
        a = rand(0.15, 3.07)
        if i % 7:
            r = 18.36
        else:
            r = 17.03
        p = c + r * (X * cos(a) + Z * sin(a))
        batch.line(
            p,
            p + (X * cos(a) + Z * sin(a)) * rand(0.026, 0.18),
            0.012,
            choice([teal, pearl, steel]),
        )
    batch.finish(station, "Orbital rail • transfer loop")


def elevator():
    orbital_rail()
    # Foreshortened wheel turns edge-on above the terminus.
    c = screen(0.251, 0.337, 16.6)
    u = V((0.52, 0.853, -0.16)).normalized()
    v = V((0.19, 0.03, 1))
    v = (v - u * v.dot(u)).normalized()
    wheel("Kepler • equatorial belt", c, u, v, 7.68, 1.44, 1.43, 80, 4)
    hub = screen(0.378, 0.436, 14.7)
    trunk(
        "Meridian • elevator", screen(0.218, 1.22, 24), screen(0.344, -0.31, 13.8), 0.491, 0.58, 21
    )
    trunk("Dock • east", hub, screen(1.09, 0.124, 9.7), 0.714, 0.81, 14)
    trunk("Dock • west", screen(-0.11, 0.368, 10), hub, 0.596, 0.731, 11)
    batch = Assembly()
    for i in range(7):
        start = screen(0.218, 1.22, 24) + X * (i - 3) * 0.171
        finish = screen(0.344, -0.31, 13.8) + X * (i - 3) * 0.171
        batch.line(start, finish, 0.029 if i % 2 else 0.012, steel if i % 2 else pearl)
    for j in range(3):
        a = hub + Z * (j - 1) * 0.679
        b = a + V((-2.7, -0.18, 0.16))
        hull(batch, (a + b) * 0.5, path_frame(b, a), 2.7, 0.41, 0.62, 9, True)
    batch.finish(station, "Tethers • Skyhook")
    for radius in [1.27, 1.61]:
        wheel(
            "Lagrange bearing",
            screen(0.545, 0.338, 12),
            V((0.71, 0.69, 0.12)).normalized(),
            V((-0.17, 0, 0.986)),
            radius,
            0.096,
            0.13,
            48,
            2,
        )


if terra:
    elevator()


def courier(batch, x, y, d, size, dir):
    p = screen(x, y, d)
    u = V((cos(dir), -0.22, sin(dir))).normalized()
    w = u.cross(Y).normalized()
    v = w.cross(u)
    frame = (u, v, w)
    hull(batch, p, frame, size, 0.129 * size, 0.18 * size, 6, True)
    for s in (-1, 1):
        q = p + size * (w * s * 0.117 - u * 0.156)
        batch.line(q, q + size * (w * s * 0.165 - u * 0.21), size * 0.031, pearl)
        batch.box(q, (0.474 * size, 0.126 * size, 0.092 * size), alloy, frame)
        batch.line(q - u * size * 0.235, q - u * size * 0.316, size * 0.042, white)
        for i, mat in enumerate([teal, alloy, steel]):
            batch.line(
                q - u * size * (0.32 + 0.29 * i),
                q - u * size * (0.61 + 0.29 * i),
                size * (0.014 - 0.004 * i),
                mat,
            )
    batch.line(p + u * size * 0.4, p + u * size * 0.83, size * 0.017, alloy)
    batch.line(p + u * size * 0.8, p + u * size * 0.88, size * 0.011, amber)


def signals():
    fleet = Assembly()
    for x, y, size in [(0.198, 0.226, 0.71), (0.154, 0.213, 0.32), (0.14, 0.262, 0.393)]:
        courier(fleet, x, y, 12, size, 0.28)
    fleet.finish(traffic, "Convoy • eastbound")
    batch = Assembly()
    pos = palm + V((-0.028, 0, 0.137))
    print("Pulse", project(pos), flush=True)
    for i in range(4):
        a = i * pi / 2
        u = cos(a) * X + sin(a) * Z
        v = -sin(a) * X + cos(a) * Z
        length = 0.069 if i % 2 else 0.045
        batch.add(
            [pos + 0.015 * v, pos + u * length, pos - 0.015 * v, pos - u * 0.006],
            [(0, 1, 2, 3)],
            white,
        )
    for i in range(40):
        r = rand(0.054, 0.22)
        a = rand(0, 2 * pi)
        q = pos + X * r * cos(a) + Z * r * sin(a)
        batch.line(q, q + Z * rand(0.002, 0.009), rand(0.001, 0.004), choice([white, amber, teal]))
    for r in [0.085, 0.095]:
        arc(
            batch,
            pos,
            (X - Z * 0.3) * r,
            (Z + X * 0.3) * r * 0.36,
            0,
            pi * 1.69,
            0.0017,
            amber if r < 0.09 else teal,
            50,
        )
    batch.finish(glint, "Polaris • guide star")


signals()


def moon_yard():
    # Locate the south port on a ray/sphere intersection, then build in its
    # tangent plane rather than placing the domes in front of the planet.
    center = V((-23, 155, -327))
    ray = (screen(0.203, 0.743, 1) - cam_pos).normalized()
    offset = center - cam_pos
    dist = offset.dot(ray) - sqrt(offset.dot(ray) ** 2 - offset.length_squared + 316**2)
    port = cam_pos + ray * dist
    normal = (port - center).normalized()
    u = Y.cross(normal).normalized()
    v = normal.cross(u)
    frame = (u, v, normal)
    city = Assembly()
    for i, j, r in [(0, 0, 1.38), (-4, 2, 0.91), (3, 1, 0.61), (-2, 5, 0.79)]:
        p = port + u * i + v * j
        dome = orb(planet, "Tycho • habitat", p, r, alloy)
        for k in range(6):
            d = u * cos(k * pi / 6) + v * sin(k * pi / 6)
            arc(city, p, d * r * 1.012, normal * r * 1.012, 0, pi, 0.045, pearl, 26)
        arc(city, p + normal * 0.16, u * r * 1.06, v * r * 1.06, 0, pi * 2, 0.078, teal, 48)
    for j in range(95):
        i = rand(-7, 8)
        a = rand(-2, 5)
        p = port + u * i + v * a
        h = rand(0.17, 0.67)
        if j % 12 == 0:
            h *= 4
            city.line(p, p + normal * (h + 0.8), 0.051, steel)
            city.line(p + normal * (h + 0.77), p + normal * (h + 0.91), 0.065, red)
        city.box(p + normal * h * 0.34, (0.41, 0.54, h), choice(armour), frame)
        city.box(p + normal * h * 0.7, (0.42, 0.55, 0.04), choice([amber, teal]), frame)
    for j in range(89):
        for y in (-3.2, -4):
            p = port + u * (j - 44) * 0.38 + v * y
            p -= normal * ((port - p).length_squared / 632)
            city.box(p + normal * 0.08, (0.085, 0.045, 0.075), white if j % 4 else amber, frame)
    city.finish(planet, "Tycho • runway and towers")

    a = screen(-0.074, 0.448, 11)
    b = screen(0.598, 0.234, 16)
    basis = path_frame(a, b)
    axis, deep, up = basis
    trunk("Ferry port • dorsal spine", a, b, 0.76, 0.83, 17)
    rigging = Assembly()
    for j in range(6):
        p = a.lerp(b, 0.16 + j * 0.15)
        direction = up * (-1 if j % 2 else 1)
        for s in (-1, 1):
            root = p + axis * s * 0.14
            tip = root + direction * rand(1.38, 2.51)
            rigging.line(root, tip, 0.106, alloy, 0.251)
            for f in (0.35, 0.48, 0.73, 0.88):
                mark = root.lerp(tip, f)
                rigging.box(mark, (0.14, 0.29, 0.138), graphite, basis)
                rigging.box(
                    mark + direction * 0.047,
                    (0.147, 0.301, 0.018),
                    choice([teal, pearl, amber]),
                    basis,
                )
            rigging.line(root - deep * 0.13, tip - deep * 0.13, 0.021, steel)
            rigging.line(root + axis * s * 0.32, tip.lerp(root, 0.49), 0.065, steel)
            rigging.line(tip, tip + direction * 0.14, 0.079, amber)
        for s in [-1, 1]:
            q = p + deep * s * 0.72
            hull(rigging, q, basis, 0.72, 0.87, 0.51, 4, True)
    for k in range(3):
        p = a.lerp(b, 0.735 + k * 0.046)
        wheel("Docking collar", p, deep, up, 1.38, 0.172, 0.185, 48, 2)
    rigging.finish(station, "Docking jibs")
    # Suspended transport with twin propulsion nacelles and a raised bridge.
    ship = Assembly()
    p = screen(0.407, 0.492, 11)
    for s in [-1, 1]:
        q = p + deep * 0.32 * s - up * 0.145
        hull(ship, q, basis, 3.61, 0.226, 0.33, 12, True)
        q -= axis * 1.89
        ship.line(q, q - axis * 0.072, 0.151, teal)
    hull(ship, p, basis, 4.035, 0.39, 0.37, 13, True)
    hull(ship, p + axis * 2.14, basis, 0.97, 0.188, 0.29, 6, True)
    hull(ship, p - axis * 0.93 + up * 0.23, basis, 0.94, 0.23, 0.315, 4, True)
    for j in range(4):
        q = p - axis * (1.34 - 0.15 * j)
        ship.line(q, q + up * rand(0.43, 0.68), 0.029, pearl)
    ship.finish(station, "Cislunar freighter")
    orbital_rail()


def solar_array():
    # Hexagonal mirror sails and articulated energy receivers.
    bronze = surface("Scandium • foil", (0.58, 0.215, 0.042), 0.78, 0.27)
    panel = surface("Molten mirror", (0.97, 0.53, 0.102), 0.63, 0.22)
    furnace = glow("Stellar reflection", (1, 0.48, 0.092), 2.7)
    batch = Assembly()

    def sail(p, r, angle, tilt, rich):
        u = V((cos(angle), 0, sin(angle)))
        v = V((-sin(angle) * cos(tilt), sin(tilt), cos(angle) * cos(tilt)))
        normal = u.cross(v)
        edges = [r * (cos(i * pi / 3) * u + sin(i * pi / 3) * v) for i in range(6)]
        for i, d in enumerate(edges):
            e = edges[i - 1]
            batch.add(
                [p + 0.108 * d, p + d * 0.96, p + e * 0.96, p + 0.108 * e],
                [(0, 1, 2, 3)],
                choice([bronze, panel, gold, bronze, steel]),
            )
            batch.line(p + d, p + e, r * 0.032, pearl if i % 2 else amber)
            if rich:
                batch.line(p, p + d, 0.022 * r, steel)
                for j in range(1, 7):
                    f = j / 7
                    batch.line(
                        p + d * f + normal * r * 0.004,
                        p + e * f + normal * r * 0.004,
                        r * 0.009,
                        graphite if j % 4 else furnace,
                    )
        batch.line(p, p + normal * r * 0.33, r * 0.133, steel)
        batch.line(p + normal * r * 0.33, p + normal * r * 0.38, r * 0.069, white)

    for i in range(178):
        x = rand(-0.12, 1.1)
        y = 0.195 + (x - 0.476) ** 2 * 1.48 + rand(-0.113, 0.122)
        sail(screen(x, y, 32), rand(0.078, 0.464), 0.29 + x * 0.4, rand(0.6, 1.38), False)
    for i in range(29):
        x = rand(-0.1, 1.12)
        y = 0.348 - 0.29 * (x - 0.5) + rand(-0.056, 0.046)
        sail(screen(x, y, 23), rand(0.22, 0.54), -0.19, 0.91, True)
    batch.finish(station, "Dyson swarm • heliostats")
    rack = Assembly()
    batch = rack
    for j in range(3):
        a = screen(0.12 + j * 0.14, 0.67 - 0.094 * j, 13)
        b = screen(-0.072 + j * 0.155, 0.02 - 0.13 * j, 12)
        u, v, w = path_frame(a, b)
        trunk("Concentrator • spine", a, b, 0.223, 0.24, 8)
        for i in range(5):
            p = a.lerp(b, 0.124 + 0.19 * i)
            for s in [-1, 1]:
                q = p + w * s * 0.821
                rack.line(p, q, 0.079, steel)
                sail(q, 0.561, atan2(u.z, u.x) + pi / 6, 0.51, True)
        for s in [-1, 1]:
            rack.line(a + w * 0.075 * s, b + w * 0.075 * s, 0.023, amber)
    rack.finish(station, "Collector • primary")
    ring_u = V((0.36, 0.88, 0.31)).normalized()
    ring_v = V((-0.39, -0.18, 0.9)).normalized()
    wheel("Corona lens", screen(0.505, 0.28, 17), ring_u, ring_v, 2.35, 0.148, 0.223, 56, 2)
    # A chain of magnetic arches emerging through the emitting shell.
    arcs = Assembly()
    plasma = glow("Flare", (1, 0.096, 0.007), 1.7)
    for x, z, radius in [(0.827, 0.584, 6.2), (0.414, 0.544, 3.78), (0.56, 0.547, 1.73)]:
        for i in range(19):
            foot = screen(x + rand(-0.004, 0.004), z, 154)
            r = radius * rand(0.78, 1.24)
            arc(
                arcs,
                foot,
                X * r,
                (Z - X * 0.51) * r * rand(1.14, 1.59),
                -0.61,
                pi + 0.61,
                rand(0.018, 0.112),
                choice([furnace, plasma, plasma]),
                48,
            )
    arcs.finish(planet, "Coronal loops")


def deep_space():
    # Distant annulus and foreground gate share a vanishing direction.
    c = screen(0.439, 0.389, 31)
    u = V((0.91, 0.24, 0.33)).normalized()
    v = V((-0.293, 0.84, 0.214)).normalized()
    v = (v - u * u.dot(v)).normalized()
    wheel("Oikoumene • ringworld", c, u, v, 22.7, 1.79, 1.37, 160, 3)
    center = screen(0.453, 0.354, 14.3)
    u = V((0.745, 0.645, 0.174)).normalized()
    v = V((-0.16, -0.058, 0.988)).normalized()
    v = (v - u * u.dot(v)).normalized()
    axis = u.cross(v)
    wheel(
        "Gate • external",
        center,
        u,
        v,
        3.14,
        0.372,
        0.42,
        72,
        3,
        [j for j in range(72) if j % 12 in (0, 1)],
    )
    wheel("Gate • bearing", center + axis * 0.32, u, v, 2.73, 0.163, 0.184, 64, 2)
    wheel("Gate • throat", center + axis * 0.68, u, v, 2.28, 0.074, 0.119, 56, 2)
    iris = Assembly()
    for j in range(12):
        a = 2 * pi * j / 12 + 0.084
        ray = u * cos(a) + v * sin(a)
        tangent = -u * sin(a) + v * cos(a)
        p = center + ray * 3.07
        scale = 1.22 if j % 3 == 0 else 0.56
        hull(iris, p, (ray, axis, -tangent), scale, 0.23, 0.61, 4, True)
        q = p + axis * 0.37
        iris.line(q, q - ray * 0.419, 0.054, white)
        iris.line(q, q + ray * scale * 0.85, 0.032, teal)
    for radius in [1.41, 1.96, 2.05, 2.55, 3.57, 4.13]:
        arc(
            iris,
            center,
            u * radius,
            v * radius,
            0,
            pi * 2,
            0.012 if radius != 1.96 else 0.028,
            teal if radius > 2 else white,
            180,
        )
    for i in range(340):
        a = rand(0, 2 * pi)
        r = rand(0.08, 1.93)
        q = center + (u * cos(a) + v * sin(a)) * r
        iris.line(
            q,
            q + (u * cos(a) + v * sin(a)) * rand(0.011, 0.096),
            rand(0.003, 0.012),
            choice([white, teal, amber]),
        )
    iris.finish(station, "Gate • aperture")
    trunk("Gate • control tower", screen(-0.03, 0.657, 9), screen(0.325, 0.452, 13), 0.41, 0.51, 11)


if luna:
    moon_yard()
if sol:
    solar_array()
if astra:
    deep_space()


def subassembly(label, names):
    group = D.collections.new(label)
    actor.children.link(group)
    for objname in names:
        obj = D.objects[objname]
        actor.objects.unlink(obj)
        group.objects.link(obj)
    return group


hair_group = subassembly("Silk", ["hair"])
wing_group = subassembly("Flight", ["wings", "tail"])
costume = subassembly("Costume", [ob.name for ob in actor.objects if ob.type == "MESH"])


def pass_layer(group, label, indirect=(), matte=(), omit=()):
    layer = scene.view_layers.new(label)
    for c in layer.layer_collection.children:
        if c.collection in indirect:
            c.indirect_only = True
        elif c.collection not in (group, setup):
            c.exclude = True
        elif c.collection == actor:
            for child in c.children:
                child.holdout = child.collection in matte
                child.exclude = child.collection in omit
    layer.use = False
    return layer


passes = []
for group, samples in [
    (sky, 1),
    (stars, 10),
    (planet, 40),
    (station, 24),
    (traffic, 20),
    (deck, 32),
    (actor, 48),
    (glint, 20),
]:
    indirect = ()
    if group == deck:
        indirect = (planet, sky, station, actor)
    elif group == actor:
        indirect = (deck,)
    layer = pass_layer(group, group.name, indirect)
    passes.append((layer, samples))
passes.extend(
    [
        (pass_layer(actor, "09_Costume", (deck,), omit=(hair_group, wing_group)), 32),
        (pass_layer(actor, "10_Flight", (deck,), matte=(costume,), omit=(hair_group,)), 32),
        (pass_layer(actor, "11_Silk", (deck,), matte=(costume, wing_group)), 40),
    ]
)

for area in bpy.context.screen.areas:
    if area.type == "VIEW_3D":
        space = area.spaces.active
        space.region_3d.view_perspective = "CAMERA"
        space.region_3d.view_camera_zoom = 6
        space.overlay.show_overlays = False
        space.shading.type = "SOLID"
        space.shading.color_type = "MATERIAL"
        space.clip_end = 2000
        space.use_local_camera = False
        space.camera = cam
scene.render.resolution_x = 3840
scene.render.resolution_y = 2160
scene.cycles.samples = 48
scene.render.use_border = False
scene.render.use_single_layer = False
scene.render.filepath = "//Beauty.png"
scene.render.use_persistent_data = False
scene.render.use_freestyle = False
scene.use_nodes = False
if scene.node_tree:
    scene.node_tree.nodes.clear()
bpy.context.view_layer.objects.active = cam
if __name__ == "__main__":
    bpy.ops.wm.save_as_mainfile(filepath=str(out / (name + ".blend")), compress=True)

if __name__ == "__main__" and "layers" in args:
    folder = out / "Layers"
    folder.mkdir(exist_ok=True)
    scene.render.use_persistent_data = True
    main.use = False
    for layer, samples in passes:
        if len(args) > 2 and layer.name[:2] not in args[2:]:
            continue
        layer.use = True
        partial = layer.name[:2] in ("05", "07", "08", "09", "10", "11")
        scene.render.use_border = partial
        if partial:
            scene.render.use_crop_to_border = False
            if layer.name.startswith("05"):
                bounds = (0, 0.33, 0.57, 0.91)
            else:
                bounds = (0.56, 0.86, 0.088, 0.62)
            (
                scene.render.border_min_x,
                scene.render.border_max_x,
                scene.render.border_min_y,
                scene.render.border_max_y,
            ) = bounds
        scene.cycles.use_denoising = layer.name[:2] not in ("01", "02", "08")
        render(folder / (layer.name + ".png"), 3840, samples)
        layer.use = False
