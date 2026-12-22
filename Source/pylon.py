"""Meridian: orbital elevator piers, observation galleries and moving cabs."""

import bpy
from math import sin, cos, tau
from random import choice, uniform
from mathutils import Vector as V
from structure import Y, Z, Assembly


def meridian(parent):
    station = bpy.data.collections["04_Station"]
    transit = bpy.data.collections["12_Rotors"]
    for group in (station, transit):
        for obj in list(group.objects):
            bpy.data.objects.remove(obj, do_unlink=True)
    dark, steel, white, metal, ion, amber, clear, red = [
        bpy.data.materials[k]
        for k in (
            "Obsidian",
            "Iridium",
            "Porcelain shield",
            "Titanium",
            "Ion",
            "Habitat",
            "Fusion",
            "Marker",
        )
    ]
    pier = Assembly()
    # A slightly canted profile shows the upper and lower faces of each collar.
    spine = V((0.064, -0.235, 1)).normalized()
    tangent = Y.cross(spine).normalized()
    depth = spine.cross(tangent)
    frame = (tangent, depth, spine)
    origin = V((-90, 255, 32))

    def collar(center, radius, height, segments):
        for i in range(segments):
            a = tau * (i + 0.5) / segments
            n = depth * cos(a) + tangent * sin(a)
            u = tangent * cos(a) - depth * sin(a)
            span = tau * radius / segments
            axes = (u, n, spine)
            p = center + n * radius
            pier.box(p, (span * 1.02, radius * 0.248, height), steel, axes)
            for side in (-1, 1):
                rim = p + spine * side * height * 0.41
                pier.box(
                    rim, (span * 1.1, radius * 0.34, height * 0.23), white if i % 4 else metal, axes
                )
                pier.box(
                    rim + n * radius * 0.185,
                    (span * 0.892, 0.24, height * 0.057),
                    ion if i % 4 else clear,
                    axes,
                )
            if i % 4 == 0:
                pier.line(
                    center + n * radius * 0.39 + spine * height * 1.4, p, height * 0.144, white
                )
            else:
                for j in range(4):
                    q = p + n * radius * 0.129 + u * span * (j - 1.5) * 0.235
                    pier.box(
                        q,
                        (span * 0.135, 0.085, height * 0.095),
                        choice([amber, clear, metal]),
                        axes,
                    )

    def mast(center, width, floors, step):
        midpoint = center - spine * step * 0.5
        pier.box(midpoint, (width * 1.32, width, step * floors), dark, frame)
        for i in range(floors):
            level = center + spine * (i - floors // 2) * step
            taper = 1 - 0.28 * abs(i - floors * 0.52) / (floors * 0.5)
            for side in (-1, 1):
                shoulder = level + tangent * width * 0.64 * side
                pier.box(shoulder, (width * 0.58 * taper, width * 1.23, step * 0.991), steel, frame)
                flank = shoulder - depth * width * 0.66
                pier.box(
                    flank,
                    (width * 0.47 * taper, width * 0.16, step * 0.925),
                    choice([metal, white, white]),
                    frame,
                )
                pier.box(
                    flank - depth * width * 0.094,
                    (width * 0.196, width * 0.034, step * 0.88),
                    steel,
                    frame,
                )
                blade = level + tangent * side * width * 0.257 - depth * width * 0.61
                pier.box(blade, (width * 0.17, width * 0.32, step), metal, frame)
                pier.box(
                    blade - depth * width * 0.169,
                    (width * 0.078, 0.24, step * 0.93),
                    choice([white, white, metal]),
                    frame,
                )
                pier.box(
                    blade - depth * width * 0.178 - tangent * side * width * 0.062,
                    (width * 0.012, 0.25, step * 0.981),
                    ion,
                    frame,
                )
                ribs = level + tangent * width * side * taper * 1.124
                pier.box(ribs, (width * 0.087, width * 0.73, step * 1.013), metal, frame)
                pier.line(
                    ribs - spine * step * 0.46, shoulder + spine * step * 0.46, width * 0.042, white
                )
                for j in range(12):
                    p = (
                        shoulder
                        - depth * width * 0.763
                        + tangent * side * width * 0.163
                        + spine * (j - 5.5) * step * 0.074
                    )
                    pier.box(
                        p,
                        (width * uniform(0.012, 0.078), 0.097, step * 0.021),
                        choice([amber, steel, metal, clear]),
                        frame,
                    )
                if i % 3 == 0:
                    mark = ribs + tangent * side * width * 0.157
                    pier.line(ribs, mark, width * 0.037, steel)
                    pier.box(mark, (0.69, 0.68, 0.71), red, frame)
            if i % 6 == 2:
                collar(level, width * 1.192, step * 0.52, 48)
        for side in [-1, 1]:
            foot = midpoint - spine * step * floors * 0.5 + tangent * side * width * 0.45
            end = foot - spine * step * 13
            pier.line(foot, end, width * 0.049, metal)
            pier.line(foot + tangent * 1.05, end + tangent * 1.05, width * 0.018, ion)

    mast(origin, 24, 26, 11.8)
    collar(origin + spine * 8, 42, 12, 88)
    collar(origin - spine * 15, 32, 5.5, 72)
    for side in (-1, 1):
        joint = origin + tangent * side * 39
        pier.line(joint + spine * 8, origin + tangent * side * 20 - spine * 52, 3.15, metal)
        pier.line(joint + spine * 8, origin + tangent * side * 20 + spine * 67, 1.94, white)
    # Narrow sunlit shrouds on the service side. Tethers and habitation
    # lights are deliberately much smaller than the freight rails.
    for side in (-1, 1):
        for j in range(4):
            race = origin + tangent * side * (30 + j * 1.14) + depth * (4 - j)
            pier.line(
                race - spine * 158,
                race + spine * 158,
                0.31 if j == 0 else 0.15,
                white if j % 2 else metal,
            )
            for ordinal in range(-3, 4):
                point = race + spine * (ordinal * 35 + 6)
                pier.line(point, point - tangent * side * 17, 0.46, metal)
                pier.line(point, point - tangent * side * 9 + spine * 14, 0.35, white)
        for j in range(64):
            pod = (
                origin
                + spine * (j - 32) * 3.46
                + tangent * side * uniform(19, 24)
                - depth * uniform(16, 21)
            )
            length = uniform(1.7, 8.3)
            pier.box(
                pod,
                (uniform(1.8, 4.1), uniform(1, 4.3), length),
                choice([dark, metal, steel]),
                frame,
            )
            for k in range(6):
                p = (
                    pod
                    - depth * 2.23
                    + spine * uniform(-0.41, 0.41) * length
                    + tangent * uniform(-0.9, 0.9)
                )
                pier.box(p, (uniform(0.08, 0.32), 0.15, 0.11), choice([clear, amber, ion]), frame)
    # Paired vertical raceways, with physical cars travelling opposite ways.
    for side in (-1, 1):
        rail = origin + tangent * side * 3 - depth * 21
        for dx in [-1.72, 1.72]:
            p = rail + tangent * dx
            pier.line(p - spine * 176, p + spine * 176, 0.264, ion)
        cabs = Assembly()
        for i in range(-6, 7):
            p = rail + spine * i * 34
            cabs.box(p, (3, 3.26, 10), metal, frame)
            cabs.box(p - depth * 1.83, (2.83, 0.69, 7), white, frame)
            for j in range(6):
                cabs.box(p - depth * 2.2 + spine * (j - 2.5), (2, 0.13, 0.32), clear, frame)
            cabs.box(p - spine * side * 5.3, (2.69, 2.24, 0.75), ion, frame)
        car = cabs.finish(transit, "Meridian • rise" if side == 1 else "Meridian • return")
        car.parent = parent
        for f in (1, 451):
            car.location = spine * (side * 34 * (f - 1) / 450)
            car.keyframe_insert("location", frame=f)
        for fc in car.animation_data.action.fcurves:
            for k in fc.keyframe_points:
                k.interpolation = "LINEAR"
            fc.modifiers.new("CYCLES")

    # The orbital road recedes behind a pair of thinner uprights. Give the
    # pale panels a broad silhouette and the underside a fine ribbon of lights.
    def road(t):
        return origin + V((790 * t, 37 + 321 * t, 12 + 197 * t + 173 * t * t))

    for t, width, count, step in [(0.074, 11.7, 24, 12), (0.169, 6.7, 16, 15)]:
        point = road(t)
        mast(point - spine * 51, width, count, step)
        collar(point, width * 1.8, width * 0.62, 48)
    for i in range(-38, 92):
        a = road(i / 170)
        b = road((i + 1) / 170)
        pier.line(a, b, 12, steel, 22)
        pier.line(a + Z * 7, b + Z * 7, 2.34, white, 24)
        pier.line(a - Z * 6, b - Z * 6, 1.3, metal, 24)
        for height in (-4, 3.6):
            offset = -Y * 12 + Z * height
            pier.line(a + offset, b + offset, 0.36, ion if i % 4 else clear)
        if i % 5 == 0:
            pier.line(a - Z * 8, a + Z * 10, 1.26, metal, 26, up=Y)
    obj = pier.finish(station, "Meridian • three orbital piers")
    obj.visible_shadow = False
    obj.parent = parent
