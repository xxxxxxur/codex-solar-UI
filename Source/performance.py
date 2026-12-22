"""Animate the saved Terra pose on its own Rigify controls, without replacing materials."""

from pathlib import Path
from math import sin, cos, radians, tau
import re
import sys
import bpy
from mathutils import Quaternion, Vector

D = bpy.data
scene = bpy.context.scene
rig = D.objects["rig"]
bones = rig.pose.bones
base = Path.cwd() / "Horizon"
frames = 450
duration = 15


def cycles_gpu():
    prefs = bpy.context.preferences
    prefs.filepaths.save_version = 0
    gpu = prefs.addons["cycles"].preferences
    gpu.compute_device_type = "OPTIX"
    gpu.get_devices()
    for device in gpu.devices:
        device.use = device.type == "OPTIX"
    scene.cycles.device = "GPU"
    scene.cycles.denoiser = "OPTIX"
    scene.cycles.use_denoising = True
    scene.render.use_compositing = False
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.compression = 12
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.resolution_percentage = 100


def breathe(angle):
    return 0.73 * sin(3 * angle) + 0.27 * sin(4 * angle)


def gust(t, lag):
    return 0.62 * sin(3 * t - lag) + 0.29 * sin(5 * t - 1.34 * lag) + 0.18 * cos(2 * t - lag * 0.51)


def perform():
    # The original armature has no action. Keep the user's control values as
    # the rest pose, imposing incremental rotations in armature coordinates.
    if rig.animation_data and rig.animation_data.action:
        raise ValueError("The source already contains an action. Preserve it before baking.")
    scene.frame_start = 1
    scene.frame_end = frames
    scene.render.fps = frames // duration
    scene.render.fps_base = 1
    scene.frame_set(1)
    anchors = {}
    for bone in bones:
        if bone.name in ("chest", "neck", "head", "hand_ik.L", "hand_ik.R") or bone.name.startswith(
            ("Skirt.", "Tail", "Hair.", "Wing0")
        ):
            anchors[bone.name] = (
                bone.matrix_basis.to_quaternion(),
                bone.matrix.to_quaternion(),
                bone.location.copy(),
            )
    for i in range(0, frames + 1, 5):
        t = tau * i / frames
        breath = breathe(t)
        for label, (rest, basis, position) in anchors.items():
            bone = bones[label]
            side = -1 if label.endswith(".R") else 1
            number = re.search(r"\d+", label)
            j = int(number.group()) if number else 1
            rx = ry = rz = 0
            if label.startswith("Hair."):
                extent = 0.23 if "Bang" in label or "Fringe" in label else 1
                wind = gust(t, 0.47 * j + 0.32 * side)
                rx = extent * (1.45 + 0.83 * j) * wind
                ry = extent * 1.32 * gust(t, 0.59 * j + 0.6 * side)
                rz = extent * 1.47 * sin(2 * t - j * 0.41 + side * 0.29)
            elif label.startswith("Skirt."):
                trail = "Train" in label or "Back" in label
                extent = 1 if trail else 0.54 if "Side" in label else 0.28
                rx = extent * (0.75 + 0.77 * j) * gust(t, 0.56 * j + 0.11 * side)
                ry = extent * 0.95 * gust(t, 0.48 * j + 0.5 * side)
                rz = extent * 1.08 * sin(3 * t - j * 0.68)
            elif label.startswith("Tail"):
                ry = 0.53 * sin(2 * t - 0.42 * j)
                rz = 0.76 * sin(2 * t - 0.58 * j)
                rx = 0.12 * cos(2 * t - 0.47 * j)
            elif label.startswith("Wing"):
                ry = side * 0.92 * gust(t, 0.37 * j)
                rx = 0.57 * sin(3 * t - j * 0.42)
            elif label.startswith("hand_ik"):
                bone.location = position + Vector(
                    (0.002 * side * breath, 0.003 * sin(t + side), 0.0035 * breath)
                )
                bone.keyframe_insert("location", frame=i + 1, group=label)
                rx = 1.22 * breath
                rz = 1.91 * sin(2 * t + 0.13 * side)
            elif label == "head":
                rz = 3.4 * sin(t) + 1.25 * sin(2 * t)
                rx = -2.26 * sin(t - 0.32) + 0.8 * breath
                ry = 0.91 * sin(2 * t)
            elif label == "neck":
                rx = -0.6 * sin(t)
                rz = 0.76 * sin(t - 0.44)
            else:
                rx = 0.83 * breath
                rz = 0.75 * sin(t)
            delta = (
                Quaternion((1, 0, 0), radians(rx))
                @ Quaternion((0, 1, 0), radians(ry))
                @ Quaternion((0, 0, 1), radians(rz))
            )
            pose = rest @ basis.inverted() @ delta @ basis
            if bone.rotation_mode == "QUATERNION":
                bone.rotation_quaternion = pose
                bone.keyframe_insert("rotation_quaternion", frame=i + 1, group=label)
            else:
                bone.rotation_euler = pose.to_euler(bone.rotation_mode, bone.rotation_euler)
                bone.keyframe_insert("rotation_euler", frame=i + 1, group=label)
    action = rig.animation_data.action
    action.name = "Astra • Long watch | 15 s"
    for curve in action.fcurves:
        curve.modifiers.new("CYCLES")
    scene.frame_set(1)


def only(layer):
    for v in scene.view_layers:
        v.use = v == layer
    bpy.context.window.view_layer = layer


def actor_loop(cache, first, last, samples):
    only(scene.view_layers["07_Astra"])
    D.objects["平面"].hide_render = True
    scene.render.use_persistent_data = True
    scene.cycles.samples = samples
    scene.cycles.max_bounces = 3
    scene.cycles.diffuse_bounces = 1
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.042
    scene.render.use_border = True
    scene.render.use_crop_to_border = True
    scene.render.border_min_x = 0.625
    scene.render.border_max_x = 0.875
    scene.render.border_min_y = 0.125
    scene.render.border_max_y = 0.625
    scene.render.filepath = str(cache / "Cast_")
    scene.frame_start = first
    scene.frame_end = last
    bpy.ops.render.render(animation=True)


if __name__ == "__main__":
    params = sys.argv[sys.argv.index("--") + 1 :]
    cycles_gpu()
    perform()
    actor_loop(Path(params[0]), *map(int, params[1:4]))
