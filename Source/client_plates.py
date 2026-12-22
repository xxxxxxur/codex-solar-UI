"""Render the edited Cabin files as-is. Never rebuild the camera, rig or room."""

from pathlib import Path
import json
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
from performance import cycles_gpu, only

source = Path(bpy.data.filepath)
name = source.stem
if source.parent.parent.name != "Cabin":
    raise ValueError("Use a saved Cabin shot")
cache = Path(sys.argv[sys.argv.index("--") + 1]).resolve() / name
cache.mkdir(parents=True, exist_ok=True)
scene = bpy.context.scene
scene.frame_set(1)
eevee_only = "--eevee" in sys.argv
if eevee_only:
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.eevee.taa_render_samples = 32
else:
    cycles_gpu()
scene.use_nodes = False
scene.cycles.adaptive_threshold = 0.022
render = scene.render
render.use_border = False
render.use_persistent_data = True
render.resolution_percentage = 100
render.image_settings.color_depth = "8"
render.image_settings.compression = 8
render.film_transparent = True
render.resolution_x = 1920
render.resolution_y = 1080
scene.cycles.max_bounces = 4
scene.cycles.diffuse_bounces = 1
pane = bpy.data.objects["10 • Inner pressure pane"]
verts = [pane.matrix_world @ v.co for v in pane.data.vertices[:8]]


def projected(point):
    p = world_to_camera_view(scene, scene.camera, point)
    return [p.x, 1 - p.y, p.z]


origin = verts[7]
right = (verts[0] - origin).normalized()
up = (verts[2] - verts[1]).normalized()
meta = dict(
    glass=[projected(p) for p in verts],
    basis=[projected(p) for p in (origin, origin + right, origin + up)],
)
meta["cadence"] = 1
meta["crop"] = {"Luna": 0.475, "Sol": 0.55, "Terra": 0.575, "Astra": 0.575}[name]
(cache / "shot.json").write_text(json.dumps(meta, indent=2))


def plate(layer, file, samples, step=0):
    only(scene.view_layers[layer])
    scene.cycles.samples = samples
    render.filepath = str(cache / file)
    if step:
        scene.frame_start = 1
        scene.frame_end = 450
        scene.frame_step = step
        render.use_overwrite = True
        bpy.ops.render.render(animation=True)
    else:
        scene.frame_set(1)
        bpy.ops.render.render(write_still=True)


def depth_reference(label, collections):
    # Measure the glass and the cabin along the very same camera rays.
    # A solid override makes the transparent window measurable in the Z pass.
    layer = scene.view_layers.new(label)
    for child in layer.layer_collection.children:
        child.exclude = child.name not in collections
    layer.material_override = bpy.data.materials.new("Range • " + label)
    layer.use_pass_z = True
    render.image_settings.file_format = "OPEN_EXR_MULTILAYER"
    render.image_settings.color_depth = "32"
    render.image_settings.exr_codec = "ZIP"
    plate(label, label + ".exr", 1)


def actor_crop():
    render.use_border = True
    render.use_crop_to_border = True
    render.border_min_x = meta["crop"]
    render.border_max_x = meta["crop"] + 0.325
    render.border_min_y = 0.10
    render.border_max_y = 0.65


if eevee_only:
    render.image_settings.file_format = "PNG"
    render.image_settings.color_mode = "RGBA"
    actor_crop()
    plate("07_Astra", "Cast_", 32, 1)
else:
    plate("Sky • volume and stars", "sky.png", 56)
    plate("04_Station", "works.png", 36)
    plate("Window • reflection", "glass.png", 52)
    plate("08_Signal", "beacon.png", 16)
    scene.cycles.max_bounces = 1
    scene.cycles.use_denoising = False
    dof = scene.camera.data.dof
    saved_focus = dof.use_dof
    dof.use_dof = False
    depth_reference("WindowZ", {"14_Glass"})
    depth_reference("CabinZ", {"06_Observatory", "13_Foreground"})
    dof.use_dof = saved_focus
    scene.cycles.use_denoising = True
    render.image_settings.file_format = "PNG"
    render.image_settings.color_depth = "8"
    render.image_settings.color_mode = "RGBA"
    scene.cycles.max_bounces = 3
    actor_crop()

    # Write the native Z pass alongside the colour crop, before colour management.
    actor = scene.view_layers["07_Astra"]
    actor.use_pass_z = True
    scene.use_nodes = True
    render.use_compositing = True
    tree = scene.node_tree
    tree.nodes.clear()
    layers = tree.nodes.new("CompositorNodeRLayers")
    layers.layer = actor.name
    depth = tree.nodes.new("CompositorNodeOutputFile")
    depth.base_path = str(cache)
    depth.format.file_format = "OPEN_EXR"
    depth.format.color_mode = "BW"
    depth.format.color_depth = "32"
    depth.format.exr_codec = "ZIP"
    depth.file_slots[0].path = "CastZ_"
    tree.links.new(layers.outputs["Depth"], depth.inputs[0])
    composite = tree.nodes.new("CompositorNodeComposite")
    tree.links.new(layers.outputs["Image"], composite.inputs["Image"])
    plate("07_Astra", "Cast_", 24, 1)
    scene.use_nodes = False
    render.use_compositing = False
    render.use_border = False
    render.use_crop_to_border = False
    scene.cycles.max_bounces = 2
    plate("12_Rotors", "Rotor_", 12, 1)
