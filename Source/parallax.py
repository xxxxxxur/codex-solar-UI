"""Independent camera, blocking and lighting for each Horizon source shot."""

import bpy
import random
import sys
from math import cos, sin, radians, tau
from pathlib import Path
from mathutils import Matrix, Quaternion, Vector as V

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
from performance import cycles_gpu, only, rig, bones, frames, scene
from structure import X, Y, Z, object_at

name, mode, folder = sys.argv[sys.argv.index("--") + 1 :]
if mode not in ("cast", "preview", "plates", "sky") or Path(bpy.data.filepath).stem != name:
    raise ValueError("Use the matching Horizon scene and cast, preview or plates.")
cache = Path(folder) / name
cache.mkdir(parents=True, exist_ok=True)
out = Path.cwd() / "Parallax" / name
out.mkdir(parents=True, exist_ok=True)
D = bpy.data
cam = scene.camera
scene.name = name + " • Parallax"
cycles_gpu()
scene.frame_set(1)
random.seed(112)
old_cam = cam.matrix_world.copy()
original_sun = D.objects["日光"]
anchor = rig.location + Z * 0.855
# Orbit around the subject rather than changing the model scale. Pitch adjusts
# viewing height. The exterior follows the optical basis, not the room.
yaw, pitch, shift = {
    "Sol": (-20, 8, -0.021),
    "Luna": (-29, -12, 0.011),
    "Terra": (-7, -4, 0.0),
    "Astra": (30, 4, 0.024),
}[name]
orbit = Matrix.Rotation(radians(yaw), 4, "Z") @ Matrix.Rotation(radians(pitch), 4, "X")
motion = Matrix.Translation(anchor) @ orbit @ Matrix.Translation(-anchor)
cam.matrix_world = motion @ old_cam
# Translate camera parallel to the sensor to give the gesture space.
cam.location += orbit.to_3x3() @ X * (-shift * 7.92)
bpy.context.view_layer.update()
motion = cam.matrix_world @ old_cam.inverted()
basis = motion.to_3x3()
exterior = object_at(scene.collection, "Exterior • optical registration", None, (0, 0, 0))
exterior.matrix_world = motion
for group in ("01_Nebula", "02_Stars", "03_Horizon", "04_Station", "12_Rotors", "08_Signal"):
    for obj in D.collections[group].objects:
        obj.parent = exterior
original_sun.matrix_world = motion @ original_sun.matrix_world
if name == "Sol":
    for obj in D.collections["03_Horizon"].objects:
        obj.location.z -= 22
bpy.context.view_layer.update()


def axis_quat(axis, angle):
    return Quaternion(axis, radians(angle))


def perform():
    action = rig.animation_data.action
    action.name = (
        name
        + " • "
        + {"Sol": "Veil", "Luna": "Farewell", "Terra": "Ascent", "Astra": "Invitation"}[name]
    )
    # Edit the existing 5-frame control keys. Work in armature coordinates so
    # the wrist trajectory is independent of the Rigify parent orientation.
    target = bones["hand_ik.L"]
    # The IK controller has non-local translation axes; its local rotation
    # does not change the direction of the translation channels.
    channel = target.parent.matrix.to_3x3() @ target.parent.bone.matrix_local.to_3x3().inverted()
    if target.bone.use_local_location:
        channel = target.matrix.to_3x3() @ target.matrix_basis.to_3x3().inverted()
    initial = target.matrix.translation.copy()
    hand_start = target.matrix.to_quaternion()
    hand_direction = hand_start @ Y
    controls = {}
    for label in ("head", "chest", "neck", "hand_ik.L"):
        bone = bones[label]
        controls[label] = bone.matrix.to_quaternion() @ bone.matrix_basis.to_quaternion().inverted()
    curves = {(curve.data_path, curve.array_index): curve for curve in action.fcurves}

    def channels(bone, attribute):
        path = bone.path_from_id(attribute)
        return [curves[path, k] for k in range(len(getattr(bone, attribute)))]

    wind = {"Sol": 1.26, "Luna": 0.56, "Terra": 0.78, "Astra": 1.09}[name]
    twist = {"Sol": -32, "Luna": 12, "Terra": 0, "Astra": 134}[name]
    for index, i in enumerate(range(0, frames + 1, 5)):
        t = tau * i / frames
        wave = 0.5 - 0.5 * cos(t)
        breath = sin(3 * t)
        if name == "Sol":
            # Forearm between eyes and flare, fingers above the brow.
            wrist = V((0.195, -0.241 - 0.021 * wave, 1.515 + 0.04 * wave + 0.009 * breath))
            pointing = V((-0.58, -0.39, 0.62 + 0.16 * wave))
            chin, look, turn = -4 + 5 * wave, 6 + 3 * sin(t), -5
        elif name == "Luna":
            wrist = V((0.123 + 0.011 * sin(t), -0.181, 1.238 + 0.027 * wave + 0.006 * breath))
            pointing = V((-0.73, 0.16, 0.74 + 0.08 * sin(3 * t)))
            chin, look, turn = 6 - 9 * wave, -8 + 7 * wave, -3
        elif name == "Terra":
            wrist = V((0.179 + 0.016 * wave, -0.091 - 0.086 * wave, 1.019 + 0.057 * wave))
            pointing = V((0.18, -0.3, -1.0))
            chin, look, turn = -3 - 9 * wave, 3 - 5 * wave, 1
        else:
            wrist = V(
                (0.174 + 0.05 * wave, -0.33 - 0.041 * wave, 1.326 + 0.055 * wave + 0.008 * breath)
            )
            pointing = V((-0.16, -1.0, 0.23 + 0.25 * wave))
            chin, look, turn = -6 * wave, -12 + 4 * wave, -8
        for label, parent in controls.items():
            bone = bones[label]
            if label == "hand_ik.L":
                offset = channel.inverted() @ (wrist - initial)
                for fc, value in zip(channels(bone, "location"), offset):
                    fc.keyframe_points[index].co.y += value
                delta = hand_direction.rotation_difference(pointing.normalized())
                delta = axis_quat(pointing.normalized(), twist) @ delta
            elif label == "head":
                delta = axis_quat(Z, look) @ axis_quat(X, chin)
            elif label == "chest":
                delta = axis_quat(Z, turn + 0.9 * sin(t)) @ axis_quat(X, chin * 0.17)
            elif label == "neck":
                delta = axis_quat(X, chin * 0.17)
            else:
                continue
            rotation = channels(bone, "rotation_quaternion")
            previous = Quaternion(tuple(fc.keyframe_points[index].co.y for fc in rotation))
            updated = parent.inverted() @ delta @ parent @ previous
            for fc, value in zip(rotation, updated):
                fc.keyframe_points[index].co.y = value
    for curve in action.fcurves:
        if any(prefix in curve.data_path for prefix in ("Hair.", "Skirt.", "Wing0", "Tail")):
            mean = sum(p.co.y for p in curve.keyframe_points) / len(curve.keyframe_points)
            for p in curve.keyframe_points:
                p.co.y = mean + wind * (p.co.y - mean)
        curve.update()
    scene.frame_set(1)


def area(label, offset, color, watts, size, aim=1.25):
    light = D.lights.new(label, "AREA")
    light.shape = "DISK"
    light.color = color
    light.energy = watts
    light.size = size
    target = rig.location + Z * aim
    source = object_at(scene.collection, label, light, target + basis @ V(offset))
    source.rotation_euler = (target - source.location).to_track_quat("-Z", "Y").to_euler()
    return source


def hair_transmission(factor, tint):
    # Preserve the original shadow-ray alpha ramp, mixing light scattered
    # through individual hair cards inside that ramp (not an emission glow).
    tree = D.objects["hair"].active_material.node_tree
    base = tree.nodes["Principled BSDF"]
    alpha = tree.nodes["Mix Shader.001"]
    back = tree.nodes.new("ShaderNodeBsdfTranslucent")
    back.label = "Through light • strands"
    back.inputs["Color"].default_value = (*tint, 1.0)
    mix = tree.nodes.new("ShaderNodeMixShader")
    mix.label = "Silk • transmission"
    mix.inputs[0].default_value = factor
    back.location = base.location + V((0.0, 235.0))
    mix.location = base.location + V((335.0, 12.0))
    for node in (alpha, tree.nodes["Material Output"]):
        node.location.x += 351
    tree.links.new(base.outputs[0], mix.inputs[1])
    tree.links.new(back.outputs[0], mix.inputs[2])
    tree.links.new(mix.outputs[0], alpha.inputs[1])


def lighting():
    D.objects["面光"].hide_render = True
    if name == "Sol":
        original_sun.data.energy = 2.35
        hair_transmission(0.46, (1, 0.57, 0.232))
        area("Corona • backlight", (0.97, 2.05, 0.39), (1, 0.58, 0.22), 480, 1.34, 1.4)
        area("Solar limb • underlight", (-1.7, 1.62, -0.47), (1, 0.31, 0.065), 122, 1.86, 0.93)
        area("Cabin • violet bounce", (0.92, -1.42, 0.56), (0.43, 0.38, 0.86), 6, 2.3)
    elif name == "Luna":
        original_sun.data.energy = 4.3
        hair_transmission(0.15, (0.52, 0.73, 1))
        area("Lunar albedo", (-1.73, 0.62, -0.62), (0.39, 0.68, 1), 64, 2.3)
        area("Dock • top wash", (0.45, 0.82, 2.25), (0.72, 0.89, 1), 112, 1.1)
        area("Port • amber", (0.83, -0.7, 0.21), (1, 0.46, 0.19), 5, 0.7)
    elif name == "Terra":
        original_sun.data.energy = 8.9
        hair_transmission(0.19, (0.8, 0.959, 1))
        area("Earthshine", (-0.45, 1.39, -0.67), (0.18, 0.84, 1), 51, 1.86)
        area("Glass bounce", (0.73, -1.51, 1.31), (0.53, 0.8, 1), 16, 1.43)
    else:
        original_sun.data.energy = 2.54
        hair_transmission(0.32, (0.79, 0.49, 1))
        area("Gate • violet", (-1.84, 2.16, 0.77), (0.71, 0.37, 1), 214, 1.49)
        area("Gate • silver", (0.84, 1.06, 1.3), (0.48, 0.64, 1), 83, 1.23)
        area("Reflected starlight", (-0.84, -1.61, 1.27), (1, 0.54, 0.81), 11, 1.9)


D.objects["Near • defocus"].hide_render = True
window = D.objects["Glazing • tension frame"]
window.location += (X + Y * 0.32) * {"Sol": 0.84, "Luna": 1.42, "Astra": -1.54, "Terra": 0.61}[name]
if name == "Sol":
    for vertex in window.data.vertices:
        if -4.18 < vertex.co.x < -2.65:
            vertex.co -= (X + Y * 0.32) * 0.98
if name == "Terra":
    for vertex in window.data.vertices:
        if -4.18 < vertex.co.x < -0.72:
            vertex.co -= (X + Y * 0.32) * 0.56
signal = D.objects["Polaris • guide star"]
signal.location.x += {"Sol": -0.49, "Luna": -0.38, "Astra": 0, "Terra": 0}[name]
from atmosphere import cloud_banks

if name == "Terra":
    from pylon import meridian

    meridian(exterior)
    # After enlarging Earth the original star sheet intersected the planet.
    # Push it beyond the tangent point and give the atmospheric shell a
    # small overlap with the geoid instead of two coincident boundaries.
    stars = D.objects["Stellar catalogue"]
    stars.scale *= 2.39
    stars.location = old_cam.translation * (1.0 - 2.39)
    D.objects["Milky way • dust"].scale.x *= 1.04
    D.objects["02 • Limb volume"].modifiers["Shell depth"].thickness = 3.98
    ground = D.objects["Geoid"].active_material.node_tree.nodes
    ground['Principled BSDF'].inputs["Roughness"].default_value = .53
    cloud_banks(D.objects["01 • Weather volume"], 389, 0.23, 2.72, 0.707, 0.518)
elif name == "Astra":
    cloud_banks(D.objects["01 • Weather volume"], 206, 0.17, 1.21, 0.71, 0.546)
perform()
lighting()
scene.frame_set(1)
scene.render.use_border = False
scene.use_nodes = False
scene.cycles.max_bounces = 3
scene.cycles.diffuse_bounces = 1
scene.cycles.adaptive_threshold = 0.042
scene.render.use_persistent_data = True
scene.render.resolution_x = 3840
scene.render.resolution_y = 2160


def render(layer, label, samples, percent=100):
    only(scene.view_layers[layer])
    scene.render.resolution_percentage = percent
    scene.render.filepath = str(label) + ".png"
    scene.cycles.samples = samples
    bpy.ops.render.render(write_still=True)


if mode == "preview":
    D.objects["平面"].hide_render = True
    render("Beauty", cache / "preview", 12, 35)
    sys.exit(0)


if mode == "cast":
    only(scene.view_layers["07_Astra"])
    D.objects["平面"].hide_render = True
    scene.cycles.samples = 26 if name == "Sol" else 20
    scene.render.use_border = True
    scene.render.use_crop_to_border = True
    scene.render.border_min_x = 0.6 if name == "Sol" else 0.625
    scene.render.border_max_x = scene.render.border_min_x + 0.25
    scene.render.border_min_y = 0.125
    scene.render.border_max_y = 0.625
    scene.render.filepath = str(cache / "Cast_")
    bpy.ops.render.render(animation=True)
    sys.exit(0)

# Match the shot in the beauty view. The original pane remains editable;
# direct glass reflections are excluded from the transparent composite.
only(scene.view_layers["Beauty"])
D.objects["平面"].hide_render = True
scene.render.filepath = "//Frames/" + name + "_"
scene.cycles.samples = 48
scene.render.use_persistent_data = False
scene.use_nodes = True
scene.render.use_compositing = True
scene.render.image_settings.compression = 28
scene.render.resolution_percentage = 100
scene.cycles.denoiser = "OPENIMAGEDENOISE"
scene.cycles.denoising_use_gpu = True
if name == "Terra":
    track_layer = scene.view_layers["12_Rotors"].layer_collection.children["04_Station"]
    track_layer.exclude = False
    track_layer.holdout = True
bpy.ops.wm.save_as_mainfile(filepath=str(out / (name + ".blend")), compress=True)
scene.use_nodes = False
scene.render.use_compositing = False
scene.render.use_persistent_data = True
scene.cycles.denoiser = "OPTIX"
scene.cycles.adaptive_threshold = 0.024
render("Sky • volume and stars", out / "01_Sky", 64 if name == "Terra" else 40)
if mode == "sky":
    sys.exit(0)
render("04_Station", out / "02_Station", 36)
render("Window • reflection", out / "04_Gallery", 44)
render("08_Signal", out / "06_Polaris", 12)
if name == "Terra":
    only(scene.view_layers["12_Rotors"])
    scene.render.resolution_x = 2560
    scene.render.resolution_y = 1440
    scene.cycles.samples = 10
    scene.cycles.max_bounces = 1
    scene.render.image_settings.compression = 14
    scene.frame_step = 3
    scene.render.filepath = str(cache / "Motion_")
    bpy.ops.render.render(animation=True)
else:
    # The exterior parent keeps these moving assemblies registered to their
    # existing camera-space plates. Relight the room and the actor separately.
    from shutil import copyfile

    copyfile(Path("Horizon") / name / "03_Motion.mov", out / "03_Motion.mov")
