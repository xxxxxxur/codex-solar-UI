"""Four cuts for the second edition. Run in Blender on the original character."""

import sys
import json
import random
from math import pi, cos, sin, tan, radians
from pathlib import Path
from mathutils import Matrix, Vector as V
import bpy

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
from build import (
    name,
    astra,
    luna,
    sol,
    terra,
    root,
    scene,
    main,
    cam,
    cam_pos,
    rig,
    bones,
    turn,
    deck,
    sky,
    planet,
    glint,
    station,
    traffic,
    passes,
    setup,
    collection,
    pass_layer,
    light,
    project,
    screen,
    Assembly,
    X,
    Y,
    Z,
    arc,
    trunk,
    hull,
    path_frame,
    graphite,
    alloy,
    steel,
    pearl,
    gold,
    black,
    tile,
    teal,
    amber,
    white,
    red,
    glow,
    surface,
    ice,
    warm,
    D,
    render,
    args,
)

out = root / "Voyage" / name
out.mkdir(exist_ok=True)
mode = args[1]
cache = Path(args[2]) / name
cache.mkdir(exist_ok=True, parents=True)
rotors = collection("12_Rotors")
foreground = collection("13_Foreground")
random.seed(541)
pick = random.choice
rand = random.uniform
# Screen centre, optical depth, radius as a fraction of frame height, yaw, roll, segment count
orbits = {
    "Terra": (0.048, 0.369, 22, 0.755, -28, 8, 48),
    "Luna": (0.853, 0.205, 21, 0.553, 43, -22, 40),
    "Sol": (0.703, 0.36, 20, 0.374, 19, 15, 32),
    "Astra": (0.5, 0.382, 21, 0.389, 0, 0, 36),
}
cx, cy, depth, size, yaw, roll, repeat = orbits[name]
centre = screen(cx, cy, depth)
radius = depth * 36 / 26 * 9 / 16 * size
orient = Matrix.Rotation(radians(roll), 3, "Y") @ Matrix.Rotation(radians(yaw), 3, "Z")
U = orient @ X
W = orient @ Z
axis = U.cross(W)
cycle = 120
scene.frame_start = 1
scene.frame_end = cycle
scene.render.fps = 8
scene.frame_set(1)


def rotor(label, batch, direction):
    ob = batch.finish(rotors, label)
    ob.location = centre
    ob.rotation_mode = "AXIS_ANGLE"
    for frame, angle in [(1, 0), (cycle + 1, direction * 2 * pi / repeat)]:
        ob.rotation_axis_angle = (angle, *axis)
        ob.keyframe_insert(data_path="rotation_axis_angle", frame=frame)
    for curve in ob.animation_data.action.fcurves:
        for k in curve.keyframe_points:
            k.interpolation = "LINEAR"
        curve.modifiers.new("CYCLES")
    return ob


def ring_point(a):
    return U * cos(a) + W * sin(a)


def build_rotors():
    # A pitch is exactly one loop. Both carriers have independently modelled
    # forward and side plating so their oblique rotation reveals real depth.
    outer = Assembly()
    inner = Assembly()
    R = radius
    frame_width = 0.237 if terra else 0.187 if luna else 0.127 if sol else 0.172
    thick = 0.248 if terra else 0.156
    accent = glow("Transit • white", (1, 0.68, 0.29) if sol else (0.59, 0.81, 1), 7.2)
    dark = surface("Ablative basalt", (0.042, 0.058, 0.102), 0.44, 0.46)
    ceramic = surface("Ivory armour", (0.89, 0.82, 0.64) if sol else (0.73, 0.8, 0.96), 0.19, 0.37)
    blade = surface("Heliostat", (0.8, 0.32, 0.043), 0.55, 0.319)
    for i in range(repeat):
        random.seed(723)
        angle = 2 * pi * i / repeat
        r = ring_point(angle)
        u = ring_point(angle + pi / 2)
        basis = (u, axis, r)
        pitch = 2 * tan(pi / repeat)

        def part(group, t, d, h, l, b, w, material):
            group.box(R * (u * t + axis * d + r * h), (l * R, b * R, w * R), material, basis)

        f = frame_width
        b = thick
        part(outer, 0, 0, 1, pitch * 1.013, b, f, dark)
        for side in [-1, 1]:
            part(outer, 0, 0, 1 + side * f * 0.437, pitch * 0.972, b * 1.16, f * 0.14, alloy)
            part(
                outer,
                0,
                0.595 * b,
                1 + side * f * 0.437,
                pitch * 0.97,
                0.029 * b,
                0.013 * f,
                accent,
            )
            part(outer, 0, -0.078 * b, 1 + side * f * 0.52, pitch * 0.98, b * 0.12, f * 0.05, steel)
            part(outer, 0, -0.078 * b, 1 + side * f * 0.553, pitch, 0.004, 0.002, amber)
            for j in range(4):
                p = (j - 1.5) * pitch * 0.24
                part(
                    outer, p, 0, 1 + side * f * 0.558, pitch * 0.224, b * 0.78, 0.024 * f, graphite
                )
                for k in range(4):
                    part(
                        outer,
                        p,
                        (k - 1.5) * b * 0.177,
                        1 + side * f * 0.581,
                        pitch * 0.214,
                        b * 0.153,
                        rand(0.003, 0.009),
                        pick([steel, alloy, ceramic, graphite]),
                    )
            # Terraces, tower clusters and ruled armour seams on the drum walls.
            for j in range(22):
                p = rand(-0.476, 0.476) * pitch
                d = rand(-0.43, 0.43) * b
                span = rand(0.003, 0.017)
                high = rand(0.009, 0.031)
                part(
                    outer,
                    p,
                    d,
                    1 + side * (f * 0.59 + high * 0.38),
                    span,
                    0.009,
                    high,
                    pick([steel, ceramic, dark]),
                )
                part(
                    outer,
                    p,
                    d,
                    1 + side * (f * 0.59 + high * 0.91),
                    span * 0.81,
                    0.006,
                    0.002,
                    alloy,
                )
            for j in range(18):
                p = (j - 8.5) * pitch * 0.054
                part(
                    outer,
                    p,
                    0,
                    1 + side * f * 0.513,
                    pitch * 0.031,
                    b * 0.91,
                    0.003,
                    pick([dark, steel, alloy]),
                )
                part(
                    outer,
                    p,
                    b * 0.582,
                    1 + side * f * 0.416,
                    pitch * 0.049,
                    0.003,
                    0.015,
                    pick([dark, steel, alloy]),
                )
            for j in range(96):
                part(
                    outer,
                    rand(-0.46, 0.46) * pitch,
                    rand(-0.477, 0.477) * b,
                    1 + side * (f * 0.629),
                    rand(0.0008, 0.0031),
                    0.0016,
                    0.0011,
                    pick([amber, amber, teal, white]),
                )
        for j in range(5):
            p = (j - 2) * pitch * 0.192
            part(outer, p, b * 0.504, 1, pitch * 0.183, 0.02, f * 0.67, graphite)
            for side in (-1, 1):
                plate = pick([ceramic, alloy, steel, alloy])
                depth = b * rand(0.58, 0.636)
                part(outer, p, depth, 1 + side * f * 0.213, pitch * 0.179, 0.019, f * 0.267, plate)
                part(outer, p, depth + 0.0106, 1 + side * f * 0.213, 0.016, 0.003, 0.017, steel)
                for k in range(5):
                    part(
                        outer,
                        p + k * 0.003 - 0.006,
                        depth + 0.0128,
                        1 + side * f * 0.217,
                        0.0014,
                        0.002,
                        0.012,
                        graphite,
                    )
                for k in range(8):
                    part(
                        outer,
                        p + (k - 3.5) * 0.0033,
                        b * 0.508 + 0.011,
                        1 + side * 0.005,
                        0.0018,
                        0.002,
                        0.002,
                        pick([amber, white, graphite]),
                    )
        part(outer, -0.37 * pitch, b * 0.669, 1, 0.019, 0.019, f * 0.747, ceramic)
        part(outer, -0.37 * pitch, b * 0.751, 1, 0.007, 0.011, 0.068, dark)
        part(outer, -0.37 * pitch, b * 0.787, 1, 0.003, 0.004, 0.034, teal)
        part(outer, 0, 0, 1 + f * 0.609, 0.058, b * 0.26, 0.034, steel)
        part(outer, 0, 0, 1 + f * 0.67, 0.018, b * 0.21, 0.044, alloy)
        part(outer, 0, 0, 1 + f * 0.766, 0.003, b * 0.067, 0.065, steel)
        part(outer, 0, 0, 1 + f * 0.766 + 0.033, 0.004, b * 0.07, 0.005, red)
        # Separate counter-rotating superconducting track.
        inner_r = 1 - f * 0.67 - 0.066
        part(inner, 0, 0.03, inner_r, pitch * inner_r * 1.012, 0.079, 0.053, graphite)
        for s in [-1, 1]:
            part(
                inner, 0, 0.035, inner_r + 0.026 * s, pitch * inner_r * 0.99, 0.081, 0.007, ceramic
            )
            part(inner, 0, 0.077, inner_r + 0.022 * s, pitch * inner_r * 0.93, 0.002, 0.003, accent)
        part(inner, 0, 0.076, inner_r, pitch * 0.51, 0.027, 0.029, alloy)
        part(inner, 0, 0.095, inner_r, pitch * 0.37, 0.012, 0.014, accent)
        part(inner, 0.044, 0.031, inner_r - 0.031, 0.018, 0.071, 0.012, amber)
        if sol:
            # Tapered overlapping vanes, split into etched cells.
            a = angle
            for j in range(9):
                lo = 1.11 + j * 0.069
                hi = lo + 0.065
                start = a + 0.19 * (lo - 1)
                end = a + 0.19 * (hi - 1)
                pts = [
                    ring_point(start) * lo,
                    ring_point(start + 0.14) * lo,
                    ring_point(end + 0.14) * hi,
                    ring_point(end) * hi,
                ]
                outer.add([R * v for v in pts], [(0, 1, 2, 3)], blade if j % 3 else gold)
                outer.line(R * pts[0], R * pts[1], R * 0.003, amber if j % 3 == 0 else steel)
                for k in range(2):
                    outer.line(R * pts[k], R * pts[3 - k], R * 0.009, ceramic)
                for k in range(1, 8):
                    outer.line(
                        R * pts[0].lerp(pts[1], k / 8),
                        R * pts[3].lerp(pts[2], k / 8),
                        R * 0.0021,
                        graphite,
                    )
        if astra:
            part(inner, 0, 0.025, 0.732, 0.048, 0.045, 0.047, steel)
            part(inner, 0, 0.025, 0.692, 0.012, 0.034, 0.067, white)
            part(inner, 0, 0.025, 0.646, 0.003, 0.019, 0.02, teal)
    for rr, depth, mat, bar in [
        (1.156, 0, teal, 0.0016),
        (0.7, -0.08, white, 0.0022),
        (0.685, -0.08, teal, 0.001),
        (0.601, -0.092, amber, 0.0007),
    ]:
        arc(inner, axis * depth * R, U * rr * R, W * rr * R, 0, 2 * pi, bar * R, mat, repeat * 9)
    rotor("Atlas • habitat drum", outer, 1)
    rotor("Nereid • induction belt", inner, -1)
    scene.frame_set(1)


build_rotors()
spin = pass_layer(rotors, "12_Rotors")
apron = pass_layer(foreground, "13_Foreground")


def select(layer):
    for entry in scene.view_layers:
        entry.use = entry == layer
    bpy.context.window.view_layer = layer


def animate(count):
    select(spin)
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.render.use_persistent_data = True
    scene.cycles.use_denoising = False
    scene.cycles.samples = 14
    scene.cycles.max_bounces = 1
    scene.cycles.sample_clamp_indirect = 1
    scene.cycles.sample_clamp_direct = 6
    scene.cycles.use_light_tree = False
    for lamp in setup.objects:
        if lamp.type == "LIGHT" and lamp.data.type != "SUN":
            lamp.hide_render = True
    scene.cycles.use_adaptive_sampling = False
    scene.render.image_settings.compression = 10
    scene.render.filepath = str(cache / "Rotor_")
    scene.frame_end = count
    bpy.ops.render.render(animation=True)


if mode == "spin":
    animate(cycle)
    sys.exit(0)


# Frame placement is per cut. Keep the eye line and the arm reaching into
# the clear sector of each mechanism, rather than translating a flat cutout.
shot = {
    "Luna": (0.259, 1.83, 104, -44),
    "Terra": (0.716, 5.72, -119, 1),
    "Sol": (0.284, 4.83, 141, -28),
    "Astra": (0.5, 4.62, -165, -6),
}
xpos, distance, heading, head_turn = shot[name]
rig.rotation_euler.z = radians(heading)
rig.location.x = screen(xpos, 0.5, distance).x
rig.location.y = distance + cam_pos.y
bpy.context.view_layer.update()
turn("head", "Z", head_turn)
if luna:
    turn("head", "X", 6)
    turn("Hair.Back02", "X", 6)
if astra or sol:
    for side, sign in [("L", 1), ("R", -1)]:
        turn("Wing01." + side, "Y", -sign * (27 if astra else 12))
        turn("Wing02." + side, "Y", -sign * 10)
    turn("Tail02", "Z", -34)
palm = rig.matrix_world @ bones["DEF-hand.L"].tail
pulse = palm + V((0.023 if luna or sol else -0.028, 0, 0.137))
if astra:
    pulse = screen(0.5, 0.38, 4.6)
else:
    marker = glint.objects[0]
    marker.location = pulse - D.objects["Pulse"].location + V((0.028, 0, -0.037))
D.objects["Pulse"].location = pulse
for label, offset, power in [
    ("Silk • port", (-1.22, 1.6, 1.82), 543),
    ("Silk • starboard", (1.21, 1.56, 1.84), 231),
    ("Dome bounce", (0.41, -2.4, 2.4), 27),
]:
    o = D.objects[label]
    o.location = rig.location + V(offset)
    o.rotation_euler = (rig.location + Z * 1.2 - o.location).to_track_quat("-Z", "Y").to_euler()
    o.data.energy = power
if luna or sol:
    D.objects["Silk • starboard"].data.energy = 548
    D.objects["Silk • starboard"].data.color = warm
    D.objects["Silk • port"].data.energy = 184
    D.objects["Silk • port"].data.color = ice
if luna:
    D.objects["Dome bounce"].data.energy = 56

cam.data.dof.use_dof = True
cam.data.dof.focus_distance = distance
cam.data.dof.aperture_fstop = 1.45 if luna else 0.95
cam.data.dof.aperture_blades = 7
cam.data.dof.aperture_ratio = 1.22
scene.cycles.sample_clamp_indirect = 2
scene.cycles.adaptive_threshold = 0.026
scene.cycles.use_light_tree = True
scene.cycles.max_bounces = 3
scene.render.fps = 8


def remove_except(group, labels):
    for ob in list(group.objects):
        if not ob.name.startswith(tuple(labels)):
            D.objects.remove(ob, do_unlink=True)


def bridge(a, b, width, height, number, label):
    # Ribbed structural beam with under-slung gantries, recessed galleries and bridges.
    basis = path_frame(a, b)
    u, v, w = basis
    batch = Assembly()
    span = (a - b).length / number
    for i in range(number):
        p = a.lerp(b, (i + 0.5) / number)
        hull(batch, p, basis, span, width, height, 6, i % 5 < 2)
        for k in range(24):
            q = p + u * rand(-0.46, 0.46) * span - v * height * 0.57
            rise = rand(0.07, 0.47) * width
            q += w * pick([1, -1]) * width * 0.476
            batch.box(
                q,
                (span * rand(0.025, 0.13), height * rand(0.076, 0.27), rise),
                pick([graphite, pearl, alloy, steel]),
                basis,
            )
        if i % 4 == 0:
            q = p - v * height * 0.62
            batch.line(q - w * width * 0.613, q + w * width * 0.613, width * 0.06, alloy)
            batch.line(
                q - w * width * 0.41 - v * 0.06,
                q + w * width * 0.41 - v * 0.06,
                width * 0.012,
                amber,
            )
    for h in [-0.77, 0.72]:
        aa = a + w * width * h
        bb = b + w * width * h
        batch.line(aa, bb, 0.037 * width, pearl)
        batch.line(aa - v * 0.023, bb - v * 0.023, 0.007 * width, teal)
        for j in range(number * 3):
            q = aa.lerp(bb, (j + 0.5) / (number * 3))
            batch.line(q, q - w * h * width * 0.4 + u * span * 0.19, 0.014 * width, steel)
            batch.line(q, q - w * h * width * 0.4 - u * span * 0.19, 0.014 * width, alloy)
    batch.finish(station, label)


def orbit_lines():
    net = Assembly()
    p = screen(0.534, 0.97, 39)
    for r, mat, wd in [
        (28, white, 0.018),
        (28.17, teal, 0.008),
        (26.93, steel, 0.048),
        (26.85, amber, 0.011),
    ]:
        arc(net, p, X * r, Z * r, 0, pi, wd, mat, 280)
    net.finish(station, "Meridian • navigation arcs")


if terra:
    remove_except(station, ["Lagrange bearing", "Meridian", "Tethers"])
    orbit_lines()
    bridge(
        screen(-0.14, 0.633, 32),
        screen(1.12, 0.045, 16),
        1.48,
        1.26,
        19,
        "Meridian • city backbone",
    )
    bridge(screen(0.26, 0.497, 28), screen(0.32, -0.14, 20), 1.78, 1.98, 11, "Terminal • zenith")
    for j in range(3):
        a = screen(0.6 + j * 0.021, 0.292, 21)
        b = screen(0.535 + j * 0.033, 0.022 + rand(-0.09, 0.11), 19)
        trunk("Radio spire", a, b, 0.079, 0.12, 5)

if luna:
    remove_except(station, ["Cislunar freighter"])
    ob = next(iter(station.objects))
    ob.data.transform(Matrix.Translation(screen(0.723, 0.264, 12) - screen(0.407, 0.492, 11)))
    orbit_lines()
    bridge(screen(0.36, -0.16, 24), screen(1.11, 0.477, 19), 2.4, 2.46, 16, "Shipwright • crane")
    bridge(
        screen(0.663, 0.226, 22), screen(1.05, 0.589, 16), 0.81, 0.934, 12, "Shipwright • drydock"
    )
    for j in range(5):
        a = screen(0.48 + j * 0.068, 0.009 + j * 0.049, 24)
        b = screen(0.48 + j * 0.068, 0.156 + j * 0.042, 24)
        trunk("Launch umbilical", a, b, 0.21, 0.21, 4)
    for ob in planet.objects:
        ob.matrix_world = Matrix.Diagonal((-1, 1, 1, 1)) @ ob.matrix_world
if sol:
    remove_except(station, ["Dyson swarm"])
    around_camera = (
        Matrix.Translation(cam_pos)
        @ Matrix.Rotation(radians(-16), 4, "Y")
        @ Matrix.Translation(-cam_pos)
    )
    for ob in planet.objects:
        ob.matrix_world = around_camera @ ob.matrix_world
    bridge(
        screen(0.93, -0.18, 29), screen(1.085, 0.63, 19), 1.26, 1.71, 16, "Solar sail • east boom"
    )

if astra:
    remove_except(station, ["Oikoumene"])
    for ob in sky.objects:
        ob.location += screen(0.5, 0.382, 680) - screen(0.453, 0.354, 680)
    for side in [-1, 1]:
        bridge(
            screen(0.5 + side * 0.117, 0.438, 36),
            screen(0.5 + side * 0.654, 0.736, 12),
            1.44,
            2.31,
            18,
            "Pioneer • gate approach",
        )
        bridge(
            screen(0.5 + side * 0.155, 0.316, 32),
            screen(0.5 + side * 0.587, -0.186, 12),
            1.29,
            2,
            15,
            "Pioneer • gate crown",
        )
    portal = Assembly()
    for rr, mat in [
        (0.414, white),
        (0.421, teal),
        (0.549, teal),
        (0.924, alloy),
        (1.271, teal),
        (1.392, pearl),
    ]:
        arc(portal, centre - Y * 0.42, U * radius * rr, W * radius * rr, 0, 2 * pi, 0.011, mat, 240)
    for j in range(800):
        r = rand(0.031, 0.53)
        d = ring_point(rand(0, 2 * pi))
        p = centre + d * radius * r
        portal.line(p, p + d * rand(0.014, 0.099), rand(0.004, 0.014), pick([white, teal, pearl]))
    portal.finish(station, "Far side • caustic")

# A different observation platform for each destination.
if luna:
    remove_except(deck, [])
elif astra or sol:
    remove_except(deck, [])
    platform = Assembly()
    origin = rig.location.copy()
    origin.z = 0
    half = 2.62 if astra else 4.3
    for j in range(-6, 7):
        u = half / 6
        for i in range(5):
            q = origin + X * j * u + Y * (0.444 - i * 0.698)
            platform.box(q - Z * 0.042, (u - 0.008, 0.69, 0.084), tile)
            if abs(j) == 5:
                platform.box(q + Z * 0.001, (0.019, 0.62, 0.003), amber)
    platform.box(origin - Y * 0.86 - Z * 0.123, (half * 2.19, 3.28, 0.076), black)
    for j in range(3):
        platform.box(
            origin + Y * (0.8 - j * 0.047) + Z * 0.017,
            (half * 2.19, 0.027, 0.017),
            [graphite, teal, steel][j],
        )
    for j in (-1, 1):
        p = origin + X * half * 0.94 * j
        platform.box(p, (0.27, 2.15, 0.264), black)
        platform.line(p + Z * 0.135 - Y * 0.91, p + Z * 0.135 + Y * 0.91, 0.016, white)
    platform.finish(deck, "Pilothouse • causeway", 0.002)
else:
    for ob in deck.objects:
        if ob.name.startswith("Glazing"):
            ob.location.x += 0.23


def aperture():
    # Near defocused mullions and small, practical indicator lights.
    batch = Assembly()
    for side in (-1, 1):
        if terra and side == 1:
            continue
        if sol and side == -1:
            continue
        x = 0.5 + side * (0.551 if astra else 0.527)
        a = screen(x, 0.995, 0.669)
        b = screen(x - side * (0.077 if astra else 0.065), -0.12, 0.825)
        for off, thick, mat in [
            (0, 0.056, black),
            (-0.029, 0.006, black),
            (-0.041, 0.003, graphite),
            (0.037, 0.023, graphite),
        ]:
            offset = X * off * side
            batch.line(a + offset, b + offset, thick, mat, 0.083)
        for y in [0.158, 0.37, 0.649, 0.891]:
            q = a.lerp(b, y) - X * 0.034 * side - Y * 0.044
            batch.box(q, (0.043, 0.03, 0.033), black)
            batch.box(q - Y * 0.016, (0.013, 0.002, 0.003), pick([amber, teal, red]))
    batch.finish(foreground, "Near • defocus")


aperture()

for layer, samples in passes:
    for group in [rotors, foreground]:
        layer.layer_collection.children[group.name].exclude = True
if luna:
    for layer, samples in passes:
        if layer.name.startswith(("09", "10", "11")):
            layer.layer_collection.children[deck.name].exclude = True
scene.frame_set(1)
bpy.context.view_layer.update()
print("Guide", name, project(pulse), flush=True)

for obj in foreground.objects:
    obj.visible_shadow = False
if luna:
    turn("head", "Z", 11)
    turn("head", "X", -7)
    D.objects["Solar key"].data.angle = 0.36
    eye = rig.matrix_world @ bones["head"].head + Z * 0.065
    light("Reflected earthshine", eye + V((0.56, -0.51, 0.081)), eye, (1, 0.731, 0.578), 6.5, 0.42)
    D.objects["Silk • starboard"].data.energy = 364
    D.objects["Dome bounce"].data.energy = 31


# Reusable vessel plate, lit to match each cut.
remove_except(traffic, [])
ark = Assembly()
u = V((0.813, 0.582, 0)).normalized()
v = Z.cross(u)
basis = (u, v, Z)
p = screen(0.5, 0.5, 13)
hull(ark, p, basis, 3.1, 0.249, 0.54, 14, True)
for i in (-1, 1):
    for j in (-1, 1):
        q = p - u * 0.61 + v * i * 0.402 + Z * j * 0.169
        hull(ark, q, basis, 1.8, 0.138, 0.238, 9, True)
        ark.line(q - u * 0.87, q - u * 0.992, 0.118, teal)
        ark.line(q - u * 0.993, q - u * 1.013, 0.087, white)
    ark.line(p + u * 0.44, p + v * i * 0.84 - u * 1.08, 0.06, alloy)
    ark.line(p - u * 0.902, p + v * i * 0.84 - u * 1.08, 0.08, steel)
    ark.line(p + u * 0.74 + v * i * 0.134, p + u * 1.995 + v * i * 0.134, 0.075, pearl)
    ark.line(p + u * 1.986 + v * i * 0.134, p + u * 2.11 + v * i * 0.134, 0.043, amber)
hull(ark, p - u * 0.462 + Z * 0.19, basis, 1.427, 0.127, 0.32, 9)
for i in range(6):
    q = p - u * (0.33 + i * 0.128)
    ark.line(q, q + Z * rand(0.306, 0.51), 0.024, pearl)
ark.line(p - u * 1.552, p - u * 1.647, 0.191, white)
ark.finish(traffic, "Wayfarer • colony ark")

if astra:
    glint.objects[0].location = (
        pulse - D.objects["Pulse"].location + screen(0.5, 0.382, 4.6) - V((1.006, 0, 1.453))
    )
for layer, samples in passes:
    if layer.name.startswith("06"):
        c = layer.layer_collection.children[rotors.name]
        c.exclude = False
        c.indirect_only = True

metadata = {
    "hand": list(project(pulse)),
    "ring": [cx, cy],
    "depth": distance,
    "head": list(project(rig.matrix_world @ bones["head"].head)),
    "feet": list(project(rig.location)),
    "frames": cycle,
}
print(metadata, flush=True)
(out / "shot.json").write_text(json.dumps(metadata, indent=2))
select(main)

scene.render.filepath = "//Beauty.png"
scene.cycles.samples = 48
scene.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(out / (name + " • Voyage.blend")), compress=True)

if mode == "plates":
    folder = out / "Plates"
    folder.mkdir(exist_ok=True)
    scene.render.use_persistent_data = True
    scene.render.image_settings.compression = 42
    # Rotor passes are generated independently; background media are shared with Four Orbits.
    for layer, samples in [*passes, (apron, 44)]:
        index = layer.name[:2]
        if index not in ("04", "05", "06", "09", "10", "11", "13") or (index == "06" and luna):
            continue
        if len(args) > 3 and index not in args[3:]:
            continue
        select(layer)
        scene.render.use_border = index in ("05", "09", "10", "11")
        scene.render.use_crop_to_border = False
        width = 2560
        scene.cycles.use_denoising = True
        if index == "05":
            bounds = (0.32, 0.68, 0.28, 0.69)
            samples = 20
            width = 3840
        elif index in ("09", "10", "11"):
            bounds = {
                "Luna": (0, 0.54, 0, 0.84),
                "Sol": (0.083, 0.448, 0.05, 0.67),
                "Terra": (0.576, 0.892, 0.091, 0.618),
                "Astra": (0.34, 0.66, 0.035, 0.641),
            }[name]
            width = 3840
            samples = 34
        elif index == "13":
            width = 1600
            samples = 42
        elif index == "04":
            samples = 20
        if scene.render.use_border:
            (
                scene.render.border_min_x,
                scene.render.border_max_x,
                scene.render.border_min_y,
                scene.render.border_max_y,
            ) = bounds
        render(folder / (layer.name + ".png"), width, samples)
