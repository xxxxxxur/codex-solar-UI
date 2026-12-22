"""Refit the four Parallax ships with the same enclosed observation module.

The window, both skins of the hull and the deck use the same local axes:
X along the sill, +Y out into space, Z up. All distances are in metres.
"""

from pathlib import Path
import sys
from math import sin, cos, radians
import bpy
import bmesh
from mathutils import Vector

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
from structure import Assembly, Z, object_at
from performance import cycles_gpu, only

name, mode, folder = sys.argv[sys.argv.index("--") + 1 :]
if mode not in ("preview", "build") or Path(bpy.data.filepath).stem != name:
    raise ValueError("Open the matching Parallax scene, then use preview or build.")
out = Path.cwd() / "Cabin" / name
out.mkdir(exist_ok=True, parents=True)
scene = bpy.context.scene
data = bpy.data
deck = data.collections["06_Observatory"]
glass = data.collections["14_Glass"]
room = scene.view_layers["Window • reflection"]
cycles_gpu()
scene.frame_set(1)

angle = radians(18)
along = Vector((cos(angle), sin(angle), 0))
outward = Vector((-sin(angle), cos(angle), 0))
axes = (along, outward, Z)
datum = Vector((0, 0.625, 0))


def point(x, y, z):
    return datum + along * x + outward * y + Z * z


def box(batch, pos, size, material):
    batch.box(point(*pos), size, material, axes)


def lamp_material(label, color, power):
    mat = data.materials.new(label)
    mat.use_nodes = True
    shader = mat.node_tree.nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value = (*color, 1.0)
    shader.inputs["Emission Color"].default_value = (*color, 1.0)
    shader.inputs["Emission Strength"].default_value = power
    mat.cycles.emission_sampling = "NONE"
    return mat


carbon, rubber, steel, alloy, bronze, tile = [
    data.materials[key]
    for key in ("Obsidian", "Satin carbon", "Iridium", "Titanium", "Copper foil", "Smoked glass")
]
white = lamp_material("Recess • ivory", (1.0, 0.752, 0.469), 3.0)
cold = lamp_material("Standby • ice", (0.38, 0.691, 1.0), 2.3)
amber = lamp_material("Lock • amber", (1.0, 0.278, 0.052), 3.6)


def outline(halfwidth, bottom, top, chamfer, y):
    # Clockwise seen from the inside, beginning at the bottom right corner.
    w = halfwidth
    a = chamfer
    return [
        point(x, y, z)
        for x, z in (
            (w - a, bottom),
            (w, bottom + a),
            (w, top - a),
            (w - a, top),
            (-w + a, top),
            (-w, top - a),
            (-w, bottom + a),
            (-w + a, bottom),
        )
    ]


def loft(rings, label, material, group, closed=False):
    """Join nested profiles. End caps close solids; closed profiles form a bezel."""
    mesh = data.meshes.new(label)
    count = len(rings)
    faces = []
    for i in range(count if closed else count - 1):
        start = i * 8
        end = ((i + 1) % count) * 8
        for j in range(8):
            k = (j + 1) % 8
            faces.append((start + j, start + k, end + k, end + j))
    if not closed:
        faces.extend([tuple(reversed(range(8))), tuple(range(8 * (count - 1), 8 * count))])
    mesh.from_pydata([v for ring in rings for v in ring], [], faces)
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if not all(e.is_manifold for e in bm.edges):
        raise RuntimeError("Open seam in " + label)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(material)
    mesh.update()
    return object_at(group, label, mesh, (0, 0, 0))


def lip(y, margin):
    return outline(5.65 + margin, 0.212 - margin, 3.36 + margin, 0.49 + 0.585786 * margin, y)


def pressure_shell():
    # A single continuous hull: inside rear cap → sidewalls and overhead →
    # recessed glazing seat → outside skin → outside rear cap.
    profiles = [
        outline(6.61, -0.085, 3.845, 0.285, -8.65),
        outline(6.61, -0.085, 3.845, 0.285, -0.282),
        lip(-0.28, 0.185),
        lip(-0.118, 0.055),
        lip(-0.032, 0.024),
        lip(0.192, 0.024),
        lip(0.305, 0.148),
        outline(6.85, -0.305, 4.085, 0.389, 0.309),
        outline(6.85, -0.305, 4.085, 0.389, -8.89),
    ]
    loft(profiles, "01 • Double skin | deck, roof and bulkheads", carbon, deck)
    # Rebates, weather seals and ceramic liners are mechanically seated
    # around the full perimeter of the same aperture, including the bevels.
    for label, mat, y0, y1, inner, outer in [
        ("02 • Outboard flange", steel, 0.151, 0.255, -0.023, 0.103),
        ("03 • Outboard seal", rubber, 0.108, 0.174, -0.034, 0.045),
        ("04 • Interspace spacer", steel, 0.042, 0.083, -0.019, 0.042),
        ("05 • Inner seal", rubber, -0.034, 0.014, -0.034, 0.042),
        ("06 • Titanium retainer", alloy, -0.094, -0.021, -0.021, 0.056),
        ("07 • Matte coaming", rubber, -0.187, -0.091, 0.001, 0.093),
        ("08 • Bevel", steel, -0.243, -0.172, 0.053, 0.133),
        ("09 • Thermal break", bronze, -0.248, -0.234, 0.061, 0.074),
    ]:
        loft(
            [lip(y0, inner), lip(y0, outer), lip(y1, outer), lip(y1, inner)], label, mat, deck, True
        )


def laminated_glass():
    # Parallel faces: transmitted rays leave in the incident direction.
    # Use a thin pane approximation to preserve the alpha of the exterior
    # plates. A grazing-angle lobe reflects actual lights and cabin geometry.
    mat = data.materials.new("Quartz • laminated AR")
    mat.use_nodes = True
    mat.diffuse_color = (0.38, 0.63, 0.74, 0.07)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()

    def node(kind, x, y):
        n = nodes.new("ShaderNode" + kind)
        n.location = (x, y)
        return n

    fresnel = node("Fresnel", -740, 370)
    fresnel.inputs["IOR"].default_value = 1.46
    coat = node("Math", -520, 370)
    coat.operation = "MULTIPLY"
    coat.inputs[1].default_value = 0.061
    links.new(fresnel.outputs[0], coat.inputs[0])
    transparent = node("BsdfTransparent", -490, 140)
    reflective = node("BsdfAnisotropic", -494, -50)
    reflective.inputs["Color"].default_value = (0.73, 0.88, 1, 1)
    reflective.inputs["Roughness"].default_value = 0.046
    mix = node("MixShader", -165, 162)
    links.new(coat.outputs[0], mix.inputs[0])
    links.new(transparent.outputs[0], mix.inputs[1])
    links.new(reflective.outputs[0], mix.inputs[2])
    output = node("OutputMaterial", 108, 164)
    links.new(mix.outputs[0], output.inputs["Surface"])
    for label, start, end in [
        ("10 • Inner pressure pane", 0.008, 0.049),
        ("11 • Outer shield", 0.074, 0.12),
    ]:
        pane = loft([lip(start, 0.029), lip(end, 0.029)], label, mat, glass)
        pane.display_type = "WIRE"
    # Keep the on-set softboxes out of the glass. The cabin, practical
    # strips and floor remain visible in reflection.
    direct = data.collections.new("AR • omit studio lights")
    direct.children.link(glass)
    direct.collection_children[0].light_linking.link_state = "EXCLUDE"
    for lamp in scene.objects:
        if lamp.type == "LIGHT":
            lamp.light_linking.receiver_collection = direct
    room.layer_collection.children[glass.name].exclude = False
    scene.cycles.transparent_max_bounces = max(12, scene.cycles.transparent_max_bounces)


def mullions():
    posts = Assembly()
    # Keep the central picture window unbroken across all four camera angles.
    for position, width in [(-3.196, 0.168), (-1.52, 0.082), (4.46, 0.16)]:
        box(posts, (position, 0.064, 1.8), (width * 0.76, 0.214, 3.36), rubber)
        box(posts, (position, -0.068, 1.8), (width, 0.119, 3.36), steel)
        box(posts, (position, -0.146, 1.8), (width * 0.667, 0.084, 3.36), carbon)
        for side in (-1, 1):
            box(posts, (position + side * width * 0.304, -0.19, 1.8), (0.006, 0.009, 3.25), alloy)
        for sign, base in [(1, 0.116), (-1, 3.459)]:

            def pos(dx, y, dz):
                return point(position + dx, y, base + sign * dz)

            for offset, length, w, depth, mat in [
                (0.045, 0.177, 3.84, 0.382, carbon),
                (0.149, 0.046, 3.16, 0.306, steel),
                (0.247, 0.189, 1.36, 0.246, carbon),
                (0.37, 0.056, 1.16, 0.205, steel),
            ]:
                posts.box(pos(0, -0.111, offset), (width * w, depth, length), mat, axes)
            for side in (-1, 1):
                posts.line(
                    pos(side * width * 1.45, -0.226, 0.125),
                    pos(side * width * 0.42, -0.145, 0.43),
                    0.035,
                    steel,
                    0.049,
                    outward,
                )
                posts.box(
                    pos(side * width * 0.36, -0.243, 0.222), (0.012, 0.014, 0.052), amber, axes
                )
                posts.box(
                    pos(side * width * 1.21, -0.308, 0.042), (0.024, 0.009, 0.024), alloy, axes
                )
    posts.finish(deck, "12 • Load posts and socket braces", 0.0024)


def forward_trim():
    rail = Assembly()
    box(rail, (0, -0.247, 0.061), (11.84, 0.24, 0.181), carbon)
    box(rail, (0, -0.312, 0.102), (11.05, 0.132, 0.072), steel)
    box(rail, (0, -0.374, 0.072), (10.94, 0.011, 0.034), rubber)
    box(rail, (0, -0.353, 0.144), (10.77, 0.064, 0.018), alloy)
    box(rail, (0, -0.336, 0.165), (10.54, 0.034, 0.02), rubber)
    for i in range(-10, 11):
        x = i * 0.488
        box(rail, (x, -0.381, 0.072), (0.409, 0.009, 0.009), white if i % 3 else amber)
        for side in (-1, 1):
            box(rail, (x + side * 0.217, -0.382, 0.118), (0.012, 0.012, 0.012), bronze)
    for x in (-4.55, -2.52, -0.63, 0.46, 2.97, 3.87, 4.98):
        box(rail, (x, -0.283, 0.15), (0.28, 0.164, 0.046), carbon)
        for stripe in range(3):
            box(rail, (x - 0.06 + 0.06 * stripe, -0.335, 0.175), (0.023, 0.049, 0.004), bronze)
    rail.finish(deck, "13 • Recessed footlights and sill", 0.002)

    overhead = Assembly()
    box(overhead, (0, -0.534, 3.643), (12.36, 0.62, 0.401), carbon)
    for i in range(-10, 11):
        x = 0.553 * i
        box(overhead, (x, -0.532, 3.455), (0.543, 0.611, 0.072), steel)
        box(overhead, (x, -0.567, 3.411), (0.506, 0.376, 0.028), carbon)
        box(overhead, (x, -0.585, 3.393), (0.448, 0.038, 0.013), rubber)
        if i % 3 != 0:
            box(overhead, (x, -0.585, 3.385), (0.395, 0.015, 0.008), white)
        else:
            for j in range(8):
                box(overhead, (x + (j - 3.5) * 0.049, -0.595, 3.39), (0.026, 0.225, 0.016), rubber)
        for side in (-1, 1):
            box(overhead, (x + side * 0.227, -0.426, 3.394), (0.018, 0.018, 0.014), alloy)
    box(overhead, (0, -0.844, 3.447), (11.66, 0.044, 0.081), rubber)
    box(overhead, (0, -0.868, 3.466), (11.62, 0.019, 0.013), bronze)
    overhead.finish(deck, "14 • Air returns and overhead task lights", 0.002)


def interior():
    walls = Assembly()
    for sign in (-1, 1):
        x = 6.51 * sign
        for j in range(9):
            y = -0.746 - j * 0.91
            box(walls, (x, y, 1.82), (0.233, 0.896, 3.44), steel)
            box(walls, (x - sign * 0.129, y, 1.71), (0.051, 0.843, 2.97), carbon)
            box(walls, (x - sign * 0.165, y, 1.88), (0.053, 0.792, 1.61), rubber)
            box(walls, (x - sign * 0.191, y, 1.912), (0.018, 0.735, 1.46), carbon)
            box(walls, (x - sign * 0.173, y, 0.64), (0.092, 0.815, 0.449), steel)
            for k in range(7):
                box(walls, (x - sign * 0.224, y, 0.51 + 0.042 * k), (0.024, 0.621, 0.019), rubber)
            box(walls, (x - sign * 0.166, y, 2.97), (0.067, 0.662, 0.054), rubber)
            box(walls, (x - sign * 0.201, y, 2.97), (0.009, 0.609, 0.022), cold)
            box(
                walls,
                (x - sign * 0.164, y, 0.209),
                (0.075, 0.738, 0.023),
                white if j % 2 == 0 else bronze,
            )
        # A ribbed structural return closes the end of the window.
        for i in range(3):
            xx = sign * (5.96 + i * 0.136)
            box(walls, (xx, -0.335, 1.82), (0.126, 0.197, 3.6), steel if i == 0 else rubber)
            box(walls, (xx, -0.445, 1.82), (0.102, 0.04, 3.284), carbon)
            box(walls, (xx, -0.469, 1.82), (0.021, 0.017, 2.82), white if i == 1 else alloy)
        for base, direction in [(0.387, 1), (3.168, -1)]:
            for k in range(6):
                box(
                    walls,
                    (sign * 5.864, -0.32, base + direction * k * 0.051),
                    (0.103, 0.104, 0.027),
                    bronze,
                )
        # Corner bracing is tied to both the side shell and the header.
        walls.line(
            point(sign * 5.09, -0.375, 3.542),
            point(sign * 6.323, -0.7, 2.523),
            0.213,
            steel,
            0.264,
            outward,
        )
        walls.line(
            point(sign * 5.09, -0.375, 0.062),
            point(sign * 6.323, -0.7, 1.081),
            0.186,
            steel,
            0.207,
            outward,
        )
    walls.finish(deck, "15 • End bulkheads and reinforced knees", 0.004)

    ceiling = Assembly()
    floor = Assembly()
    for i in range(-8, 8):
        x = 0.88 * (i + 0.5) if abs(i + 0.5) < 7 else (6.32 if i > 0 else -6.32)
        for j in range(5, 14):
            box(
                floor,
                (x, -0.38 - 0.61 * j, -0.013),
                (0.875 if abs(i + 0.5) < 7 else 0.31, 0.605, 0.026),
                tile,
            )
    for j in range(8):
        y = -1.327 - 0.95 * j
        for i in range(-8, 8):
            x = 0.789 * (i + 0.5)
            box(ceiling, (x, y, 3.802), (0.779, 0.941, 0.108), carbon)
            box(ceiling, (x, y, 3.754), (0.752, 0.891, 0.051), steel if j % 4 == 3 else rubber)
            if i % 4 == 1:
                box(ceiling, (x, y, 3.719), (0.027, 0.792, 0.024), cold)
        box(ceiling, (0, y + 0.463, 3.728), (12.69, 0.071, 0.131), carbon)
    floor.finish(deck, "16 • Aft deck extension", 0.0016)
    ceiling.finish(deck, "17 • Ceiling liners and recessed lighting", 0.005)

    hatch = Assembly()
    # Interior access hatch, fixed in the closed position.
    box(hatch, (0, -8.58, 1.37), (2.47, 0.219, 2.78), steel)
    for side in (-1, 1):
        box(hatch, (side * 0.51, -8.451, 1.239), (1.005, 0.117, 2.49), carbon)
        box(hatch, (side * 0.923, -8.377, 1.66), (0.034, 0.039, 1.08), cold)
        box(hatch, (side * 0.141, -8.38, 1.256), (0.048, 0.092, 0.46), alloy)
    hatch.finish(deck, "18 • Aft hatch", 0.009)


def fill_light(label, pos, aim, power, span):
    lamp = data.lights.new(label, "AREA")
    lamp.color = (0.58, 0.72, 1)
    lamp.energy = power
    lamp.shape = "DISK"
    lamp.size = span
    obj = object_at(deck, label, lamp, point(*pos))
    obj.visible_glossy = False
    obj.rotation_euler = (point(*aim) - obj.location).to_track_quat("-Z", "Y").to_euler()


# Retain the artist's original deck tiles, camera, animation and exterior.
for key in ("Glazing • tension frame", "Sun shade", "平面", "Near • defocus"):
    data.objects.remove(data.objects[key], do_unlink=True)
# Shorten only the edge tiles that originally protruded beyond the end walls.
for vertex in data.objects["Obsidian • polished tiles"].data.vertices:
    x = (vertex.co - datum).dot(along)
    if abs(x) > 6.48:
        vertex.co += along * ((6.48 if x > 0 else -6.48) - x)
pressure_shell()
mullions()
forward_trim()
interior()
fill_light("Ceiling bounce", (0, -3.03, 2.66), (0, 0, 2.1), 52, 4.32)
fill_light("Port return", (-3.2, -1.81, 2.7), (-5.8, -0.506, 1.55), 28, 2.5)
fill_light("Starboard return", (4.1, -2.1, 2.49), (6.2, -0.51, 1.58), 39, 2.68)
laminated_glass()
scene.name = name + " • Cabin"
scene.render.use_border = False
scene.render.filepath = "//Frames/" + name + "_"
scene.render.resolution_percentage = 100
scene.cycles.samples = 48
only(scene.view_layers["Beauty"])

if mode == "build":
    scene.use_nodes = True
    scene.render.use_compositing = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    bpy.ops.wm.save_as_mainfile(filepath=str(out / (name + ".blend")), compress=True)
    only(room)
    scene.render.filepath = str(out / "04_Gallery.png")
    scene.cycles.samples = 52
    scene.cycles.adaptive_threshold = 0.022
    scene.cycles.max_bounces = 4
else:
    scene.render.filepath = str(Path(folder) / (name + ".png"))
    scene.render.resolution_percentage = 35
    scene.cycles.samples = 14
scene.use_nodes = False
scene.render.use_compositing = False
scene.cycles.denoiser = "OPTIX"
bpy.ops.render.render(write_still=True)
