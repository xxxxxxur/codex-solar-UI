"""Recompose the exterior in the saved Terra camera. All dimensions are in scene metres."""

from pathlib import Path
import sys
from math import pi, tau, sin, cos, radians, tan
import random
import bpy
from mathutils import Matrix, Vector as V

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
from structure import Assembly, X, Y, Z, arc
from performance import perform, cycles_gpu, only, frames, base

name, mode, folder = sys.argv[sys.argv.index("--") + 1 :][:3]
out = base / name
out.mkdir(exist_ok=True, parents=True)
cache = Path(folder) / name
cache.mkdir(exist_ok=True, parents=True)
D = bpy.data
s = bpy.context.scene
cam = s.camera
eye = cam.location.copy()
default = s.view_layers["Beauty"]
s.name = name + " • Horizon"
random.seed(305)
pick = random.choice
rand = random.uniform
cycles_gpu()
if mode != "preview":
    perform()
s.frame_set(1)
sky, stars, planet, station, traffic, deck, actor, signal, rotors, near = [
    D.collections[n]
    for n in (
        "01_Nebula",
        "02_Stars",
        "03_Horizon",
        "04_Station",
        "05_Transit",
        "06_Observatory",
        "07_Astra",
        "08_Signal",
        "12_Rotors",
        "13_Foreground",
    )
]
steel, dark, silver, alloy, gold, ion, warm, fusion, marker = [
    D.materials[n]
    for n in (
        "Iridium",
        "Obsidian",
        "Porcelain shield",
        "Titanium",
        "Copper foil",
        "Ion",
        "Habitat",
        "Fusion",
        "Marker",
    )
]
stone = D.materials["Ablative basalt"]
armour = [steel, dark, silver, alloy, stone]


def screen(x, y, d):
    scale = d * cam.data.sensor_width / cam.data.lens
    return eye + Y * d + scale * (X * (x - 0.5) + Z * ((0.5 - y) * 9 / 16 + cam.data.shift_y))


def move(ob, t):
    ob.matrix_world = Matrix.Translation(t) @ ob.matrix_world


def clear(group, leave=()):
    for o in list(group.objects):
        if not o.name.startswith(tuple(leave)):
            D.objects.remove(o, do_unlink=True)


def add_assets(key, labels, group):
    with D.libraries.load(str(Path.cwd() / key / (key + ".blend")), link=False) as (catalog, dest):
        dest.objects = [k for k in catalog.objects if k.startswith(tuple(labels))]
    for o in dest.objects:
        group.objects.link(o)
    bpy.context.view_layer.update()
    return dest.objects


def cosmos():
    if name == "Terra":
        return
    clear(planet)
    clear(sky)
    add_assets(name, ["Milky way"], sky)
    # Keep the complete source body, including both closed volume shells and surface settlements.
    world = add_assets(
        name, ["Geoid", "01 • Weather", "02 • Limb", "Tycho •", "Coronal loops"], planet
    )
    factor = {"Luna": 3.39, "Sol": 3.27, "Astra": 3.96}[name]
    rotation = {"Luna": 4, "Sol": -11, "Astra": -8}[name]
    offset = {"Luna": V((104, 96, 8)), "Sol": V((15, 100, -40)), "Astra": V((14, 67, -19))}[name]
    transform = (
        Matrix.Translation(eye + offset)
        @ Matrix.Rotation(radians(rotation), 4, "Y")
        @ Matrix.Scale(factor, 4)
        @ Matrix.Translation(-eye)
    )
    for ob in world:
        ob.matrix_world = transform @ ob.matrix_world
    if name == "Astra":
        move(sky.objects[0], screen(0.478, 0.34, 680) - screen(0.453, 0.354, 680))
    sun = D.objects["日光"]
    sun.data.color = {"Luna": (0.78, 0.883, 1), "Sol": (1, 0.47, 0.17), "Astra": (0.774, 0.723, 1)}[
        name
    ]
    ion.node_tree.nodes["Emission"].inputs[0].default_value = {
        "Luna": (0.34, 0.674, 1, 1),
        "Sol": (1, 0.41, 0.12, 1),
        "Astra": (0.64, 0.378, 1, 1),
    }[name]


def cycle(ob, axis, count, direction):
    ob.rotation_mode = "AXIS_ANGLE"
    for frame, angle in [(1, 0), (frames + 1, tau * direction / count)]:
        ob.rotation_axis_angle = (angle, *axis)
        ob.keyframe_insert(data_path="rotation_axis_angle", frame=frame)
    for f in ob.animation_data.action.fcurves:
        for p in f.keyframe_points:
            p.interpolation = "LINEAR"
        f.modifiers.new("CYCLES")


def translate_loop(ob, amount):
    start = ob.location.copy()
    for i in range(31):
        ob.location = start + amount * sin(tau * i / 30)
        ob.keyframe_insert(data_path="location", frame=1 + i * frames // 30)
    for f in ob.animation_data.action.fcurves:
        f.modifiers.new("CYCLES")


def lattice(batch, a, b, width, height, count, light=False):
    u = (b - a).normalized()
    w = u.cross(Y).normalized()
    v = w.cross(u)
    basis = (u, v, w)
    span = (b - a).length / count
    for i in range(count):
        p = a.lerp(b, (i + 0.5) / count)
        batch.box(p, (span * 1.004, height, width * 0.71), dark, basis)
        for side in [-1, 1]:
            q = p + w * side * width * 0.412
            batch.box(
                q,
                (span * 0.972, height * 1.078, width * 0.122),
                pick([steel, silver, alloy]),
                basis,
            )
            batch.box(
                q - v * height * 0.548,
                (span * 0.846, height * 0.016, width * 0.013),
                pick([ion, alloy, warm]),
                basis,
            )
            for j in range(5):
                q = p + u * span * (j - 2) * 0.195 + w * width * side * 0.199 - v * height * 0.521
                panel = pick([silver, alloy, silver] if light else armour)
                batch.box(q, (span * 0.19, rand(0.041, 0.18) * height, width * 0.308), panel, basis)
                batch.box(
                    q - v * height * 0.091,
                    (span * 0.123, height * 0.023, width * 0.136),
                    pick([panel, steel, alloy]),
                    basis,
                )
            for j in range(34):
                q = (
                    p
                    + w * width * side * rand(0.021, 0.046)
                    + u * rand(-0.479, 0.479) * span
                    - v * height * 0.573
                )
                batch.box(
                    q,
                    (span * rand(0.004, 0.018), height * 0.016, width * 0.012),
                    pick([warm, ion, silver, fusion]),
                    basis,
                )
            for j in range(4):
                q = p + w * side * width * 0.503 + u * rand(-0.48, 0.48) * span
                batch.box(
                    q,
                    (span * rand(0.026, 0.16), height * rand(0.38, 0.93), width * rand(0.04, 0.24)),
                    pick(armour),
                    basis,
                )
        if i % 4 == 1:
            q = p + w * 0.481 * width
            tip = q + w * rand(0.37, 1.16) * width
            batch.line(q, tip, 0.018 * width, silver)
            batch.line(tip, tip + w * 0.048 * width, 0.029 * width, marker)
    return basis


def flightline(batch, c, u, v, radius, thickness, mat):
    arc(batch, c, u * radius, v * radius, 0, tau, thickness, mat, 360)


def earth():
    # The new ship no longer masks the route from Astra to the elevator.
    clear(traffic)
    clear(
        station,
        [
            "Meridian • elevator",
            "Meridian • navigation",
            "Tethers •",
            "Terminal • zenith",
            "Radio spire",
        ],
    )
    for ob in rotors.objects:
        for f in ob.animation_data.action.fcurves:
            for p in f.keyframe_points:
                p.co[0] = 1 + (p.co[0] - 1) * frames / 120
            f.update()
        move(ob, V((14, 0, -16)))
    backbone = Assembly()
    hub = screen(0.259, 0.446, 435)
    end = screen(1.1, 0.036, 287)
    u, v, w = lattice(backbone, hub, end, 24, 32, 21, True)
    lattice(backbone, screen(-0.093, 0.347, 363), hub, 32, 28, 10)
    for side in [-1, 1]:
        offset = w * side * 19
        backbone.line(hub + offset, end + offset, 0.664, alloy)
        for j in range(64):
            p = hub.lerp(end, (j + 0.5) / 64)
            backbone.line(p + offset, p + w * side * 12 + u * 4, 0.273, silver)
            backbone.line(p + offset, p + w * side * 12 - u * 4, 0.273, silver)
    for j in range(5):
        a = screen(0.176 + j * 0.012, 1.16, 414)
        b = screen(0.277 + j * 0.012, -0.116, 411)
        backbone.line(a, b, 0.24 if j else 0.45, alloy if j % 2 else warm)
    # A cascade of elevator cars on the shaded side.
    for j in range(7):
        p = screen(0.197 + j * 0.004, 0.914 - j * 0.053, 412)
        backbone.box(p, (5, 5, 12), pick(armour))
        backbone.box(p, (5.3, 5.3, 0.63), ion)
    for j in range(3):
        c = hub.lerp(end, 0.332 + j * 0.057)
        r = [34, 40, 27][j]
        for rr, mat, thickness in [(r, alloy, 2.7), (r - 2, steel, 1.4), (r + 1.82, ion, 0.27)]:
            flightline(backbone, c, v, w, rr, thickness, mat)
        for i in range(48):
            a = tau * i / 48
            p = c + (v * cos(a) + w * sin(a)) * r
            backbone.box(p, (2.8, 2.8, 2.8), pick([silver, steel, ion]))
    backbone.finish(station, "Tharsis • accelerator and skyhook")


def lunar():
    # Open, tapering dry dock. An asymmetric double cantilever and service
    # cranes give the colony liner a readable silhouette against the limb.
    dock = Assembly()
    a = screen(-0.063, 0.064, 248)
    b = screen(0.639, 0.226, 406)
    u, v, w = lattice(dock, a, b, 36, 45, 18, True)
    lattice(dock, a + Z * 42 + Y * 34, b + Z * 14 + Y * 34, 18, 26, 21)
    for j in range(5):
        p = a.lerp(b, 0.138 + j * 0.136)
        q = p + Z * 110 + X * (46 - 9 * j)
        lattice(dock, p, q, 11, 15, 5)
        for side in [-1, 1]:
            dock.line(p + u * side * 38, q - Z * 23, 2.4, alloy)
            dock.line(p + u * side * 37 + v * 3, q - Z * 24 + v * 3, 0.89, warm)
        q = p - Z * (47 - j * 3.7) - v * 17
        dock.line(p, q, 5.7, steel, 9.7)
        dock.line(q, q - u * 14, 4.6, silver)
        for k in range(4):
            dock.line(q + Z * (k * 3.6), q + Z * (k * 3.6 + 0.58), 6, ion, 10)
    # Sunshield ribs projected behind the hull.
    last_tip = None
    for j in range(6):
        p = a.lerp(b, 0.086 + j * 0.089) + v * 36
        tip = p - Z * (116 - j * 5.2) + X * 17
        lattice(dock, p, tip, 6.5, 7, 12)
        end = tip - Y * 42 + Z * 6
        lattice(dock, tip, end, 4.3, 6, 6)
        dock.line(p - u * 21, tip + Z * 21, 1.65, alloy)
        dock.line(p + u * 17, tip + Z * 11, 0.61, silver)
        dock.line(tip, end + Z * 5, 0.71, alloy)
        for k in (-1, 1):
            q = end + X * k * 2.2
            dock.line(q, q + Z * 9, 1.4, alloy)
            dock.line(q + Z * 9, q + Z * 10, 0.82, warm)
        if last_tip is not None:
            dock.line(last_tip, tip, 2.9, steel)
            dock.line(last_tip + Z * 4, tip + Z * 4, 0.44, warm)
            dock.line(last_tip, tip + Z * 11, 0.83, silver)
        last_tip = tip
    dock.finish(station, "Tycho • shipyard")
    ark = Assembly()
    aft = screen(0.037, 0.431, 193)
    nose = screen(0.632, 0.368, 282)
    u, v, w = lattice(ark, aft, nose, 18, 20, 17, True)
    for side in [-1, 1]:
        p = aft + side * w * 12
        q = aft.lerp(nose, 0.456) + side * w * 8.5
        lattice(ark, p, q, 8.7, 18, 8)
        ark.line(p - u * 14, p, 5.6, steel, 15)
        ark.line(p - u * 16, p - u * 14, 5.1, ion, 13)
        ark.line(nose - w * side * 3, nose - u * 29 - w * side * 9, 3, silver)
        ark.line(nose + u * 14 + w * side * 3, nose - u * 44 + w * side * 5, 1.7, alloy)
        ark.line(nose + u * 14 + w * side * 3, nose + u * 16 + w * side * 3, 1.5, warm)
    for j in range(3):
        p = aft.lerp(nose, 0.263) + w * (12 + j * 3)
        lattice(ark, p, p + u * (38 - j * 8), 5, 14, 4)
    for j in range(17):
        p = aft.lerp(nose, 0.28 + j * 0.038) - w * 9
        ark.line(p, p - w * rand(3, 12), 0.49, steel)
    # A layered beak and longitudinal windows distinguish the liner from the crane.
    for j in range(6):
        q = nose + u * (j * 4)
        ark.box(q, (4.2, 16 - j * 1.75, 14 - j * 2.2), pick([alloy, silver]), (u, v, w))
        ark.box(q - v * (8.3 - 0.875 * j), (4, 0.9, 0.75), ion, (u, v, w))
    for k in (-1, 1):
        p = aft.lerp(nose, 0.56) + w * k * 7 - v * 12
        ark.line(p, p + u * 72 - w * k * 4.2, 2, silver)
        ark.line(p + w * 1.4, p + u * 69 - w * k * 4.2 + w * 1.4, 0.43, warm)
    # Faceted white thermal shields sweep into a narrow prow. A recessed
    # observation ribbon separates the two halves from the industrial dock.
    sections = [
        (0.038, 11, 18),
        (0.133, 17, 23),
        (0.32, 18, 24),
        (0.52, 13, 16),
        (0.83, 11, 13),
        (1.01, 8, 9),
        (1.109, 2, 2),
    ]
    for start, end in zip(sections, sections[1:]):

        def hull_point(f, height):
            t, r, depth = [a + (b - a) * f for a, b in zip(start, end)]
            return aft.lerp(nose, t) - v * (depth * (1 - 0.36 * abs(height))) + w * (r * height)

        for k in (-1, 1):
            for row, (lo, hi) in enumerate(((0.148, 0.56), (0.56, 1.0))):
                for j in range(6):
                    p = j / 6
                    q = (j + 0.97) / 6
                    corners = [
                        hull_point(f, h * k) for f, h in [(p, lo), (q, lo), (q, hi), (p, hi)]
                    ]
                    ark.add(corners, [(0, 1, 2, 3)], silver if row == 0 or j % 3 else alloy)
                    ark.line(corners[0] - v * 0.1, corners[1] - v * 0.1, 0.19, steel)
            ark.line(hull_point(0, 0.145 * k), hull_point(1, 0.145 * k), 0.49, alloy)
        ark.line(hull_point(0, 0) + v * 1.12, hull_point(1, 0) + v * 1.12, 4, dark)
        for j in range(23):
            p = hull_point((j + 0.5) / 23, 0) - v * 1.22
            ark.box(p, (0.49, 0.32, 0.37), pick([warm, ion, steel]), (u, v, w))
    for k in (-1, 1):
        root = aft.lerp(nose, 0.38) - v * 19 + w * 9 * k
        tip = root - u * 36 + w * k * 14 - v * 7
        ark.add([root + u * 21, tip, tip - u * 9, root - u * 14], [(0, 1, 2, 3)], alloy)
        ark.line(root + u * 21, tip, 0.52, silver)
        ark.line(tip, tip - u * 9, 0.65, ion)
    ship = ark.finish(rotors, "Argo • first generation ark")
    translate_loop(ship, u * 5.7 + Z * 1.54)


def solar():
    # Each blade runs from a solid busbar into articulated panels of gold.
    # Tilt the whole sail so the edge fans out towards the top of the window.
    c = screen(0.186, 0.506, 335)
    u = V((0.76, 0.42, -0.49)).normalized()
    w = V((0.52, 0.15, 0.84)).normalized()
    w = (w - u * w.dot(u)).normalized()
    normal = u.cross(w)
    count = 28
    petals = Assembly()
    for i in range(count):
        a = tau * i / count
        radial = u * cos(a) + w * sin(a)
        tangent = -u * sin(a) + w * cos(a)

        def blade(r, k):
            return (
                radial * r
                + tangent * (0.00124 * r * r + k * r * 0.091)
                + normal * (k * 5 - r * 0.09)
            )

        for j in range(10):
            lo = 58 + j * 15
            hi = lo + 14.55
            points = [blade(lo, -1), blade(hi, -1), blade(hi, 1), blade(lo, 1)]
            petals.add(points, [(0, 1, 2, 3)], gold if j % 3 else steel)
            for side in (-1, 1):
                petals.line(blade(lo, side), blade(hi, side), 1.16, alloy)
            for k in range(11):
                p = -0.917 + k * 0.183
                petals.line(blade(lo, p), blade(hi, p), 0.162, dark)
            for k in range(3):
                r = lo + k * 4.91
                petals.line(blade(r, -1), blade(r, 1), 0.238, warm if k == 0 else stone)
        for k in (-1, 1):
            petals.line(blade(58, k), radial * 34, 1.8, steel)
        petals.line(blade(58, 0), blade(195, 0), 1.61, alloy)
        petals.line(blade(206, -1), blade(206, 1), 0.621, fusion)
        p = radial * 43
        petals.box(p, (9.55, 19, 26), stone, (tangent, normal, radial))
        petals.box(p + normal * 10, (9.21, 3, 19), silver, (tangent, normal, radial))
        petals.box(p + normal * 12, (6.9, 1, 8), warm, (tangent, normal, radial))
    for r in [28, 31, 54, 56]:
        flightline(petals, normal * 6, u, w, r, 0.7, fusion if r % 2 else warm)
    ob = petals.finish(rotors, "Helianthus • photovoltaic crown")
    ob.location = c
    cycle(ob, normal, count, 1)
    mirrors = Assembly()
    for k in range(3):
        for j in range(65):
            x = rand(0.32, 1.19)
            y = 0.103 + k * 0.06 - 0.067 * sin(x * 7.8) + rand(-0.057, 0.057)
            p = screen(x, y, 547)
            rx = rand(1.4, 9.63)
            ry = rx * rand(0.24, 0.6)
            vertices = [
                p + (X + Z * 0.52) * rx * cos(tau * i / 6) + (Z - X * 0.24) * ry * sin(tau * i / 6)
                for i in range(6)
            ]
            mirrors.add(vertices, [range(6)], pick([gold, dark, steel]))
            for i, pt in enumerate(vertices):
                mirrors.line(pt, vertices[i - 1], 0.25, warm if i < 3 else alloy)
    mirrors.finish(station, "Perihelion • Dyson flight")


def interstellar():
    c = screen(0.477, 0.337, 364)
    u = V((0.668, 0.729, 0.158)).normalized()
    w = V((-0.16, -0.043, 0.987))
    w = (w - u * w.dot(u)).normalized()
    normal = u.cross(w)

    def ray(a):
        return u * cos(a) + w * sin(a)

    # Paired iris vanes. Each sector repeats exactly, including the running lights.
    for j, (count, r, depth, thickness) in enumerate([(24, 110, 17, 16), (48, 78, 9, 7)]):
        wheel = Assembly()
        for i in range(count):
            a = tau * i / count
            d = ray(a)
            along = ray(a + pi / 2)
            span = 2 * r * tan(pi / count)
            frame = (along, normal, d)
            p = d * r + normal * (j * 11)
            wheel.box(p, (span * 1.01, depth, thickness * 0.88), stone, frame)
            for side in [-1, 1]:
                q = p + d * thickness * 0.462 * side
                wheel.box(q, (span * 0.951, depth * 1.18, thickness * 0.116), alloy, frame)
                wheel.box(q + normal * depth * 0.61, (span * 0.817, 1, 0.45), ion, frame)
            for k in range(4):
                q = p + along * span * 0.25 * (k - 1.5) + normal * depth * 0.561
                wheel.box(
                    q,
                    (span * 0.236, depth * 0.21, thickness * 0.72),
                    silver if k % 2 else steel,
                    frame,
                )
                wheel.box(
                    q + normal * depth * 0.137, (span * 0.204, 1, thickness * 0.26), dark, frame
                )
                wheel.box(q + normal * depth * 0.17, (span * 0.145, 0.45, 0.53), warm, frame)
            if j == 0:
                q = p + normal * 5
                wheel.box(q, (6, 24, 28), dark, frame)
                wheel.box(q + normal * 13, (5.4, 3, 25), silver, frame)
                wheel.line(q + normal * 15 - d * 13, q + normal * 15 + d * 11, 1, ion)
                wheel.line(q + d * 10, q + d * 39, 2.12, alloy)
                wheel.line(q + d * 39, q + d * 42, 0.97, fusion)
            else:
                wheel.line(p - d * 4, p - d * 12, 0.74, fusion)
        for rr, mat in [
            (r - thickness * 0.76, ion),
            (r + thickness * 0.72, alloy),
            (r + thickness * 0.83, fusion),
        ]:
            flightline(wheel, normal * 6, u, w, rr, 0.397, mat)
        rotor = wheel.finish(rotors, "Janus • outer keys" if not j else "Janus • iris")
        rotor.location = c
        cycle(rotor, normal, count, 1 if not j else -1)
    temple = Assembly()
    for j in range(4):
        a = pi * 0.25 + j * pi * 0.5
        d = ray(a)
        p = c + d * 118
        q = screen([0.903, 0.086, -0.206, 1.18][j], [-0.612, -0.54, 1.14, 1.328][j], 483)
        lattice(temple, p, q, 29, 38, 11)
        parallel = ray(a + pi / 2) * 26
        lattice(temple, p + parallel, q + parallel, 6, 12, 12)
    for r in [28, 51, 57, 137, 157]:
        flightline(temple, c - normal * 18, u, w, r, 0.262, ion if r < 100 else silver)
    temple.finish(station, "Janus • four buttresses")
    # Distant ringworld. A tilted band follows a long diagonal behind the gate.
    world = Assembly()
    p = screen(0.458, 0.224, 667)
    u2 = (X + Z * 0.181).normalized()
    w2 = V((-0.15, 0.981, 0.125)).normalized()
    for i in range(88):
        a = -pi * i / 88
        b = -pi * (i + 1) / 88
        start = p + u2 * 563 * cos(a) + w2 * 110 * sin(a)
        end = p + u2 * 563 * cos(b) + w2 * 110 * sin(b)
        world.line(start, end, 22, alloy)
        world.line(start - Y * 11.6, end - Y * 11.6, 0.82, ion)
        for j in range(11):
            mark = start.lerp(end, rand(0.025, 0.975)) - Y * 12 + Z * rand(-8, 9)
            world.box(mark, (rand(0.39, 1.1), 0.47, 0.48), pick([ion, fusion, warm]))
        if i % 4 == 0:
            world.box(start, (5, 32, 29), steel)
        world.line(start + Z * 11, end + Z * 11, 1.4, silver)
        world.line(start - Z * 11, end - Z * 11, 0.57, ion)
    world.finish(station, "Oikoumene • stellar belt")


cosmos()
if name != "Terra":
    for group in (rotors, station, traffic):
        clear(group)
{"Terra": earth, "Luna": lunar, "Sol": solar, "Astra": interstellar}[name]()
# Avoid a distant hull eclipsing the character's key. The sky light still
# creates local shading on the superstructure.
if name != "Terra":
    for obj in list(station.objects) + list(rotors.objects):
        obj.visible_shadow = False
s.frame_set(1)
only(default)
s.cycles.samples = 48
s.render.use_border = False
s.render.filepath = "//Beauty.png"
# Keep the artist's compositor in the file. The transparent passes bypass it.
s.render.use_compositing = True
if mode == "preview":
    s.render.use_compositing = False
    s.render.resolution_percentage = 35
    s.render.filepath = str(cache / "view.png")
    s.cycles.samples = 12
    bpy.ops.render.render(write_still=True)
    sys.exit(0)


def render_pass(layer, label, samples, width):
    only(layer)
    s.cycles.samples = samples
    s.render.resolution_x = width
    s.render.resolution_y = width * 9 // 16
    s.render.filepath = str(out / (label + ".png"))
    bpy.ops.render.render(write_still=True)


def group_pass(label, included):
    layer = s.view_layers.new(label)
    layer.use = False
    for entry in layer.layer_collection.children:
        entry.exclude = entry.collection not in included
    return layer


# Keep the authored window in the Beauty view. Its real glass is an opaque
# transmission surface to Cycles, so omit it from the straight-alpha plates.
panes = D.collections.new("14_Glass")
s.collection.children.link(panes)
glass = D.objects["平面"]
s.collection.objects.unlink(glass)
panes.objects.link(glass)
for layer in s.view_layers:
    if layer != default:
        layer.layer_collection.children[panes.name].exclude = True
celestial = group_pass("Sky • volume and stars", (sky, stars, planet, D.collections["Optics"]))
interior = group_pass(
    "Window • reflection",
    (deck, near, station, rotors, sky, planet, actor, D.collections["Optics"]),
)
for entry in interior.layer_collection.children:
    if entry.collection in (station, rotors, sky, planet, actor):
        entry.indirect_only = True
        for child in entry.children:
            child.indirect_only = True
s.render.image_settings.compression = 32
s.cycles.denoiser = "OPENIMAGEDENOISE"
s.cycles.denoising_use_gpu = True
s.render.resolution_percentage = 100
s.use_nodes = True
bpy.ops.wm.save_as_mainfile(filepath=str(out / (name + ".blend")), compress=True)
s.render.use_compositing = False
s.use_nodes = False
s.render.use_persistent_data = True
s.cycles.denoiser = "OPTIX"
s.cycles.max_bounces = 3
s.cycles.adaptive_threshold = 0.026
s.cycles.use_denoising = True
if mode == "gallery":
    render_pass(interior, "04_Gallery", 40, 3840)
    sys.exit(0)
render_pass(celestial, "01_Sky", 48, 3840)
render_pass(s.view_layers["04_Station"], "02_Station", 36, 3840)
render_pass(interior, "04_Gallery", 40, 3840)
render_pass(s.view_layers["08_Signal"], "06_Polaris", 12, 3840)
only(s.view_layers["12_Rotors"])
s.render.filepath = str(cache / "Motion_")
s.render.resolution_x = 2560
s.render.resolution_y = 1440
s.cycles.use_denoising = name == "Luna"
s.cycles.max_bounces = 1
s.cycles.sample_clamp_indirect = 1.5
s.cycles.samples = 12
s.render.image_settings.compression = 15
s.frame_step = 3
bpy.ops.render.render(animation=True)
