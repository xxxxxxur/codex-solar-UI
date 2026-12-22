"""Build the sleeping bay from Cabin/Terra/Terra.blend in background mode.
The cabin datum and pressure glazing remain in place. Optionally pass
-- <resolution percentage> <samples> <still filename> for a Cycles still.
"""

import sys
from pathlib import Path
from random import Random
from math import atan2, asin, cos, sin, pi, radians, exp, sqrt
import bpy
import bmesh
from mathutils import Matrix, Vector as V

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
from structure import X, Y, Z, Assembly, object_at
from performance import cycles_gpu

data = bpy.data
scene = bpy.context.scene
if Path(data.filepath).name != "Terra.blend" or "14_Glass" not in data.collections:
    raise ValueError("Start from the Terra cabin, not the exterior set.")
for name in ["04_Station", "05_Transit", "07_Astra", "08_Signal", "12_Rotors", "13_Foreground"]:
    data.collections[name].hide_viewport = True
    data.collections[name].hide_render = True

bay = data.collections.new("15 • Terra  |  星轨卧舱")
scene.collection.children.link(bay)


def section(label):
    group = data.collections.new(label)
    bay.children.link(group)
    return group


port = section("01  舷窗 · 内衬与遮光帘")
bed = section("02  床体 · 床头与储物")
linen = section("03  软装 · 枕被与搭毯")
reading = section("04  夜读 · 灯与茶")
garden = section("05  窗台 · 绿植与藏书")
floor = section("06  床边 · 地毯与拖鞋")
optics = section("07  卧舱机位与灯光")
angle = radians(18)
origin = V((0, 0.625, 0)) + 1.38 * V((cos(angle), sin(angle), 0))
root = object_at(bay, "卧舱基准 · 沿窗向右为 X", None, origin)
root.rotation_euler.z = angle
root.empty_display_size = 0.1


def rgb(code):
    return tuple((v / 255) ** 2.2 for v in bytes.fromhex(code)) + (1,)


def material(label, code, rough=0.45, metal=0, glow=0, weave=0):
    m = data.materials.new(label)
    m.diffuse_color = rgb(code)
    m.use_nodes = True
    nodes = m.node_tree.nodes
    shader = nodes.get("Principled BSDF")
    inputs = shader.inputs
    inputs["Base Color"].default_value = m.diffuse_color
    inputs["Metallic"].default_value = metal
    inputs["Roughness"].default_value = rough
    if glow:
        inputs["Emission Color"].default_value = m.diffuse_color
        inputs["Emission Strength"].default_value = glow
    if weave:
        inputs["Sheen Weight"].default_value = 0.26
        links = m.node_tree.links
        coord = nodes.new("ShaderNodeTexCoord")
        coord.location = (-910, -180)
        tex = nodes.new("ShaderNodeTexNoise")
        tex.location = (-690, -180)
        tex.inputs["Scale"].default_value = weave
        tex.inputs["Detail"].default_value = 2.5
        bump = nodes.new("ShaderNodeBump")
        bump.location = (-360, -156)
        bump.inputs["Strength"].default_value = 0.24
        bump.inputs["Distance"].default_value = 0.00085
        links.new(coord.outputs["Object"], tex.inputs["Vector"])
        links.new(tex.outputs["Fac"], bump.inputs["Height"])
        links.new(bump.outputs["Normal"], inputs["Normal"])
    return m


hull = material("月岩白 · 舱衬", "d3d5d0", 0.32, 0.16)
pearl = material("烤漆 · 奶白", "fff1d5", 0.28, 0.1)
slate = material("鲸蓝 · 隔板", "282f3c", 0.287, 0.749)
trim = material("鈦灰 · 窗框", "687183", 0.243, 0.816)
seal = material("石墨 · 密封圈", "0b111f", 0.354)
brass = material("香槟铜", "9c806b", 0.273, 0.79)
wood = material("暖樱木", "b96f48", 0.42)
tea = material("红茶", "7a3516", 0.17)
light = material("蜂蜜 · 暖灯", "ffce82", 0.28, 0, 4.5)
ice = material("荧光 · 数显", "96e6ef", 0.4, 0, 2.1)
ivory = material("洗水棉 · 燕麦", "ffefcf", 0.82, weave=760)
sage = material("柔棉 · 鼠尾草", "a6b7d4", 0.78, weave=720)
sea = material("蓬松棉被 · 海湾", "435980", 0.81, weave=610)
hem = material("织边 · 雾蓝", "a6b9e1", 0.73, weave=560)
navy = material("粗纺 · 靛青", "24425b", 0.82, weave=460)
ochre = material("羊羔绒 · 金杏", "686484", 0.86, weave=360)
rust = material("赤陶", "b64e32", 0.65)
dark = material("幕布 · 夜蓝", "213251", 0.86, weave=410)
mint = material("新叶", "88b655", 0.5)
leaf = material("绿萝", "318563", 0.42)
paper = material("书页", "f6dfac", 0.76)


def place(obj, pos, parent=root):
    obj.parent = parent
    obj.location = pos
    return obj


def bevel(obj, r):
    if r:
        mod = obj.modifiers.new("圆角", "BEVEL")
        mod.width = r
        mod.segments = 5
        mod.harden_normals = True
        obj.modifiers.new("硬表面法线", "WEIGHTED_NORMAL")
    return obj


def box(group, label, pos, size, mat, r=0.005, parent=root):
    batch = Assembly()
    batch.box(V((0, 0, 0)), size, mat)
    return bevel(place(batch.finish(group, label), pos, parent), r)


def mesh(group, label, pts, faces, mat, pos=(0, 0, 0), parent=root, smooth=True):
    shape = data.meshes.new(label)
    shape.from_pydata(pts, [], faces)
    shape.materials.append(mat)
    shape.update()
    if smooth:
        shape.polygons.foreach_set("use_smooth", [True] * len(faces))
    return place(object_at(group, label, shape, pos), pos, parent)


def tube(group, label, points, r, mat, loop=False, parent=root):
    path = data.curves.new(label, "CURVE")
    path.dimensions = "3D"
    path.bevel_depth = r
    path.bevel_resolution = 3
    path.use_fill_caps = True
    line = path.splines.new("POLY")
    line.points.add(len(points) - 1)
    for p, co in zip(line.points, points):
        p.co = (*co, 1)
    line.use_cyclic_u = loop
    path.materials.append(mat)
    return place(object_at(group, label, path, (0, 0, 0)), (0, 0, 0), parent)


def bridges(n, levels, closed=False):
    faces = []
    for i in range(levels if closed else levels - 1):
        a = i * n
        b = (i + 1) % levels * n
        for j in range(n):
            k = (j + 1) % n
            faces.append((a + j, a + k, b + k, b + j))
    return faces


def turned(group, label, pos, profile, mat, parent=root):
    n = 48
    pts = [
        (r * cos(2 * pi * j / n), r * sin(2 * pi * j / n), h) for r, h in profile for j in range(n)
    ]
    faces = bridges(n, len(profile))
    faces.extend([tuple(reversed(range(n))), tuple(range(len(pts) - n, len(pts)))])
    obj = mesh(group, label, pts, faces, mat, pos, parent)
    for f in obj.data.polygons[-2:]:
        f.use_smooth = False
    return obj


def disk(group, label, pos, r, height, mat, parent=root):
    return turned(group, label, pos, [(r, -height / 2), (r, height / 2)], mat, parent)


def oval(group, label, pos, radii, mat, parent=root):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=40, v_segments=24, radius=1)
    bmesh.ops.scale(bm, vec=V(radii), verts=bm.verts[:])
    for f in bm.faces:
        f.smooth = True
    shape = data.meshes.new(label)
    bm.to_mesh(shape)
    bm.free()
    shape.materials.append(mat)
    return place(object_at(group, label, shape, pos), pos, parent)


def corners(w, h, r):
    points = []
    for i, (x, y) in enumerate(
        [(w - r, h - r), (-w + r, h - r), (-w + r, -h + r), (w - r, -h + r)]
    ):
        for j in range(17):
            a = pi / 2 * (i + j / 16)
            points.append((x + r * cos(a), y + r * sin(a)))
    return points


def grid(group, label, n, m, fn, mat, parent=root):
    pts = [fn(i / n, j / m) for j in range(m + 1) for i in range(n + 1)]
    faces = []
    for j in range(m):
        for i in range(n):
            k = j * (n + 1) + i
            faces.append((k, k + 1, k + n + 2, k + n + 1))
    return mesh(group, label, pts, faces, mat, parent=parent)


def thickness(obj, depth):
    mod = obj.modifiers.new("织物厚度", "SOLIDIFY")
    mod.thickness = depth
    mod.offset = 0
    return obj


cx, cz = -0.14, 1.565
radius = 0.685

# The rectangular bulkhead and the circular reveal share one set of radial spokes.
angles = [i * pi / 128 for i in range(256)]
for x in (-2.83, 2.83):
    for z in (0, 3.5):
        angles.append(atan2(z - cz, x - cx) % (2 * pi))
angles.sort()


def ring_point(a, r, y):
    return (cx + r * cos(a), y, cz + r * sin(a))


def port_frame(label, profiles, mat, r=0.002):
    pts = []
    for y, offset in profiles:
        for a in angles:
            if offset is None:
                dx = 2.83 - cx if cos(a) > 0 else -2.83 - cx
                dz = 3.5 - cz if sin(a) > 0 else -cz
                length = min(abs(dx) / (abs(cos(a)) + 1e-12), abs(dz) / (abs(sin(a)) + 1e-12))
            else:
                length = radius + offset
            pts.append(ring_point(a, length, y))
    faces = [tuple(reversed(f)) for f in bridges(len(angles), len(profiles), True)]
    obj = mesh(port, label, pts, faces, mat, smooth=False)
    return bevel(obj, r)


port_frame(
    "一体式圆窗舱壁", [(-0.455, 0.153), (-0.455, None), (-0.3, None), (-0.3, 0.153)], slate, 0
)
for label, inner, outer, front, back, mat in [
    ("舷窗隧道", 0, 0.057, -0.342, -0.005, slate),
    ("玻璃压圈", -0.018, 0.025, -0.062, -0.006, seal),
    ("反光带", -0.007, 0.009, -0.104, -0.082, trim),
    ("缓冲垫圈", 0.036, 0.081, -0.428, -0.31, seal),
    ("厚壁压框", 0.068, 0.158, -0.486, -0.292, trim),
    ("止水嵌条", 0.126, 0.132, -0.493, -0.485, seal),
    ("外沿暗缝", 0.154, 0.18, -0.467, -0.449, seal),
    ("外侧钛环", 0.181, 0.216, -0.473, -0.45, trim),
]:
    port_frame(label, [(front, inner), (front, outer), (back, outer), (back, inner)], mat)
port_frame("抛光斜面采光口", [(-0.34, 0), (-0.438, 0.061), (-0.438, 0.072), (-0.321, 0.024)], trim)
for i in range(24):
    a = (i + 0.5) * pi / 12
    for y, r, h, m in [(-0.488, 0.018, 0.006, seal), (-0.493, 0.012, 0.007, trim)]:
        disk(port, "锁钉", ring_point(a, radius + 0.097, y), r, h, m).rotation_euler.x = pi / 2
    box(
        port, "螺丝槽", ring_point(a, radius + 0.097, -0.497), (0.014, 0.002, 0.0032), seal, 0.0009
    ).rotation_euler.y = -a
for sign in [-1, 1]:
    box(port, "舱侧护板", (sign * 2.108, -1.38, 1.39), (0.152, 1.87, 2.78), slate, 0.058)
    for j in range(3):
        box(
            port,
            "吸音板",
            (sign * 2.016, -0.776 - j * 0.595, 1.32),
            (0.065, 0.572, 2.42),
            hull,
            0.03,
        )
    box(port, "窗侧暗槽", (sign * 1.954, -0.465, 1.37), (0.044, 0.035, 2.5), slate)
    box(port, "壁洗灯带", (sign * 2.024, -0.487, 1.37), (0.014, 0.013, 2.46), light)
box(port, "樱木窗台", (0, -0.478, 0.682), (3.68, 0.433, 0.055), wood, 0.02)
box(port, "窗台下沿", (0, -0.495, 0.646), (3.635, 0.21, 0.027), slate, 0.009)
box(port, "间接照明", (0, -0.60, 0.644), (3.55, 0.009, 0.009), light, 0.003)


box(port, "帘盒", (0, -0.558, 2.48), (3.96, 0.25, 0.148), slate, 0.04)
for sign in [-1, 1]:

    def curtain(u, v):
        folds = 10 * pi * u + 0.42 * sin(8 * v + u)
        tie = exp(-(((v - 0.31) / 0.16) ** 2))
        width = 0.38 - 0.18 * tie + 0.065 * v
        x = sign * (1.88 - width * (1 - u))
        y = -0.59 + (0.062 - 0.035 * tie) * cos(folds) - 0.082 * sin(pi * v)
        return (x, y, 0.742 + 1.69 * v + 0.023 * sin(folds) * (1 - v))

    thickness(grid(port, "束起的遮光帘", 110, 66, curtain, dark), 0.007)
    for u in [0.018, 0.046]:
        tube(port, "帘边金线", [curtain(u, i / 86) for i in range(87)], 0.003, ochre)
    band = box(port, "皮质束带", (sign * 1.78, -0.711, 1.187), (0.25, 0.043, 0.076), wood, 0.019)
    band.rotation_euler.y = sign * 0.095
    disk(port, "束带扣", (sign * 1.775, -0.734, 1.188), 0.021, 0.01, brass).rotation_euler.x = (
        pi / 2
    )


# Pinned snapshots made from thin layers of cut paper, not external picture planes.
def caption(group, label, pos, size, mat, parent=root):
    font = data.curves.new(label, "FONT")
    font.body = label
    font.align_x = "CENTER"
    font.align_y = "CENTER"
    font.size = size
    font.space_character = 1.16
    font.extrude = 0.00025
    font.materials.append(mat)
    obj = place(object_at(group, label, font, pos), pos, parent)
    obj.rotation_euler.x = pi / 2
    return obj


def snapshot(x, z, tilt, evening):
    pin = place(object_at(reading, "故乡照片", None, (0, 0, 0)), (x, -0.47, z))
    pin.rotation_euler.y = tilt
    pin.empty_display_size = 0.022
    box(reading, "相纸", (0, 0, 0), (0.235, 0.005, 0.271), ivory, 0.002, pin)
    box(
        reading,
        "天色",
        (0, -0.003, 0.015),
        (0.205, 0.002, 0.208),
        rust if evening else sea,
        0.0008,
        pin,
    )
    disk(
        reading,
        "天体",
        (0.039, -0.005, 0.058),
        0.039 if evening else 0.026,
        0.001,
        ochre if evening else ivory,
        pin,
    ).rotation_euler.x = pi / 2
    for j, mat in enumerate([wood if evening else hem, navy if evening else slate, seal]):
        depth = -0.006 - 0.001 * j
        path = [(-0.102, depth, -0.089), (0.102, depth, -0.089)]
        profile = [0.05, 0.039, 0.068, 0.023, 0.026, 0.048, 0.044, 0.021, 0.03, 0.04, 0.01]
        for i in range(11):
            index = (i + j * 3 + int(evening)) % 11
            path.append((0.102 - 0.0204 * i, depth, profile[index] - 0.045 * j - 0.013))
        mesh(reading, "山峦剪影", path, [tuple(range(len(path)))], mat, parent=pin, smooth=False)
    caption(reading, "JUL  18" if evening else "MAY  02", (0, -0.004, -0.112), 0.016, wood, pin)
    disk(reading, "图钉", (0, -0.013, 0.122), 0.014, 0.026, brass, pin).rotation_euler.x = pi / 2


snapshot(-1.34, 1.788, 0.119, True)
snapshot(-1.402, 1.403, -0.155, False)
# A small brass mobile hung from the curtain rail.
for x, z, scale in [(-1.192, 2.113, 0.037), (-0.434, 1.686, 0.022), (-0.908, 2.215, 0.03)]:
    tube(reading, "吊线", [(x, -0.648, 2.425), (x, -0.648, z + scale * 0.76)], 0.0015, brass)
    for offset in [0.026, 0.063]:
        oval(reading, "挂珠", (x, -0.648, z + scale + offset), (0.009, 0.009, 0.011), brass)
    pts = []
    for j in range(8):
        a = j * pi / 4
        r = scale * (0.315 if j % 2 else 1)
        pts.append((x + r * sin(a), -0.648, z + r * cos(a)))
    star = mesh(reading, "星形挂件", pts, [tuple(range(8))], brass, smooth=False)
    thickness(star, 0.009)
    bevel(star, 0.002)
    tube(reading, "星缘", pts, 0.0019, light, True)
# Riveted maintenance panel, slotted vent and mechanical lock indicators.
box(port, "检修板暗缝", (1.104, -0.459, 1.852), (0.658, 0.024, 0.96), seal, 0.011)
box(port, "检修板", (1.104, -0.477, 1.852), (0.637, 0.03, 0.94), slate, 0.014)
for sign in [-1, 1]:
    for other in [-1, 1]:
        disk(
            port,
            "面板螺钉",
            (1.104 + 0.289 * sign, -0.494, 1.852 + 0.434 * other),
            0.009,
            0.006,
            trim,
        ).rotation_euler.x = pi / 2
for i in range(7):
    box(port, "换气孔", (1.106, -0.495, 2.08 - i * 0.036), (0.447, 0.012, 0.017), seal, 0.005)
    box(port, "百叶", (1.106, -0.501, 2.087 - i * 0.036), (0.424, 0.006, 0.004), trim, 0.001)
box(port, "门锁面板", (1.102, -0.501, 1.616), (0.466, 0.026, 0.206), seal, 0.012)
box(port, "锁定指示灯", (0.93, -0.523, 1.617), (0.015, 0.018, 0.117), ice, 0.005)
caption(port, "TERRA   /   07", (1.14, -0.516, 1.647), 0.0395, pearl)
caption(port, "CABIN   /   LOCKED", (1.14, -0.516, 1.576), 0.0186, hem)
for sign in [-1, 1]:
    for direction in [-1, 1]:
        a = atan2(0.63 * sign, 0.71 * direction)
        p = V(ring_point(a, radius + 0.173, -0.488))
        fastener = box(port, "快拆压扣", p, (0.123, 0.056, 0.122), trim, 0.017)
        fastener.rotation_euler.y = -a
        lever = box(port, "锁舌", p - 0.035 * Y, (0.134, 0.03, 0.053), brass, 0.01)
        lever.rotation_euler.y = -a
        disk(port, "轴盖", p - 0.052 * Y, 0.015, 0.01, seal).rotation_euler.x = pi / 2
hardware = section("08  机械锁止 · 窗框与支臂")
nickel = material("镍 · 高光倒边", "bcc4d2", 0.184, 0.89)
gunmetal = material("磷化钢 · 窗扇", "3e4a5a", 0.285, 0.81)
amber = material("分段引导灯", "ffba83", 0.19, 0.14, 5.1)
engraving = material("蚀刻 · 角度分线", "ffefda", 0.32, 0.24, 1.22)
for mat in (trim, gunmetal, slate, nickel):
    tree = mat.node_tree
    noise = tree.nodes.new("ShaderNodeTexNoise")
    noise.location = (-625, 392)
    noise.inputs["Detail"].default_value = 5
    noise.inputs["Scale"].default_value = 37
    adjust = tree.nodes.new("ShaderNodeMapRange")
    adjust.location = (-365, 376)
    adjust.inputs[3].default_value = 0.114
    adjust.inputs[4].default_value = 0.365
    tree.links.new(noise.outputs[0], adjust.inputs[0])
    tree.links.new(adjust.outputs[0], tree.nodes["Principled BSDF"].inputs["Roughness"])


def arc_plate(label, a, span, r1, r2, front, depth, mat):
    n = max(4, int(span * 96))
    vertices = []
    for i in range(n + 1):
        t = a + span * (i / n - 0.5)
        for r, y in [(r1, front), (r1, front + depth), (r2, front + depth), (r2, front)]:
            vertices.append(ring_point(t, r, y))
    faces = bridges(4, n + 1)
    faces.extend([(3, 2, 1, 0), tuple(range(n * 4, n * 4 + 4))])
    obj = mesh(hardware, label, vertices, [tuple(reversed(f)) for f in faces], mat, smooth=False)
    bevel(obj, min(0.002, depth * 0.24))
    return obj


for y, r, depth, mat in [
    (-0.324, -0.007, 0.006, nickel),
    (-0.204, -0.009, 0.004, nickel),
    (-0.371, 0.012, 0.008, seal),
    (-0.411, 0.041, 0.004, nickel),
    (-0.486, 0.074, 0.004, nickel),
    (-0.491, 0.147, 0.003, gunmetal),
    (-0.474, 0.185, 0.003, nickel),
]:
    tube(hardware, "同心压环", [ring_point(a, radius + r, y) for a in angles], depth, mat, True)
for i in range(32):
    a = i * pi / 16
    arc_plate(
        "分段隔热板",
        a,
        0.189,
        radius + 0.172,
        radius + 0.26,
        -0.503,
        0.044,
        gunmetal if i % 5 else trim,
    )
    arc_plate("压框导轨", a, 0.178, radius + 0.042, radius + 0.061, -0.449, 0.019, slate)
    arc_plate(
        "内圈反光片",
        a,
        0.13,
        radius - 0.003,
        radius + 0.009,
        -0.294,
        0.023,
        trim if i % 4 else nickel,
    )
    for j in [-1, 1]:
        disk(
            hardware,
            "盖板紧固件",
            ring_point(a + 0.071 * j, radius + 0.216, -0.504),
            0.006,
            0.006,
            nickel,
        ).rotation_euler.x = pi / 2
    if i % 4 in (1, 3):
        arc_plate("走线井", a, 0.15, radius + 0.198, radius + 0.231, -0.518, 0.02, seal)
        for j in range(-3, 4):
            marker = amber if i in (3, 13, 19, 29) and j not in (-3, 3) else trim
            arc_plate(
                "指示格",
                a + j * 0.019,
                0.014,
                radius + 0.204,
                radius + 0.224,
                -0.522,
                0.009,
                marker,
            )
    else:
        arc_plate("散热槽", a, 0.108, radius + 0.236, radius + 0.241, -0.506, 0.008, seal)
        arc_plate("隔热搭边", a - 0.04, 0.038, radius + 0.181, radius + 0.234, -0.51, 0.009, slate)
for side in [0, pi]:
    for j in range(-19, 20):
        t = side + j * 0.019
        radius_in = radius - 0.033 - (0.013 if j % 5 == 0 else 0)
        tube(
            hardware,
            "玻璃分划线",
            [ring_point(t, radius_in, 0.003), ring_point(t, radius - 0.019, 0.003)],
            0.0009,
            engraving,
        )
    tube(
        hardware,
        "光学蚀刻",
        [ring_point(side + j * 0.009, radius - 0.061, 0.003) for j in range(-60, 61)],
        0.00064,
        engraving,
    )


# Two pinned folding arms, each with a telescopic ram and a latch handle.
def strut(start, end, r, mat):
    axis = V(end) - V(start)
    obj = disk(hardware, "套筒", (V(start) + V(end)) / 2, r, axis.length, mat)
    obj.rotation_euler = axis.to_track_quat("Z", "Y").to_euler()
    return bevel(obj, 0.0015)


for sign in [-1, 1]:
    shoulder = V((cx + sign * 0.793, -0.568, 1.49))
    pivot = V((cx + sign * 0.923, -0.762, 1.563))
    anchor = V((cx + sign * 1.211, -0.502, 1.592))
    box(hardware, "锁座", shoulder + 0.046 * Y, (0.132, 0.107, 0.244), slate, 0.026)
    for center in [shoulder, pivot, anchor]:
        for r, y, d, mat in [
            (0.065, 0, 0.078, gunmetal),
            (0.042, -0.046, 0.02, seal),
            (0.032, -0.059, 0.012, trim),
            (0.013, -0.068, 0.009, nickel),
        ]:
            disk(hardware, "锁扣转轴", center + y * Y, r, d, mat).rotation_euler.x = pi / 2
    strut(shoulder, pivot, 0.032, nickel)
    strut(pivot, anchor, 0.044, slate)
    for u in [0.22, 0.26, 0.72]:
        strut(pivot.lerp(anchor, u), pivot.lerp(anchor, u + 0.026), 0.05, trim)
    for i in range(3):
        x = cx + sign * (0.976 + 0.042 * i)
        tube(
            hardware,
            "编织导线",
            [
                (x, -0.485, 1.922),
                (x, -0.52, 1.813),
                (x - sign * 0.056, -0.593, 1.64),
                (pivot.x, -0.71, 1.59),
            ],
            0.011 if i else 0.017,
            seal if i else trim,
        )
    for z in [1.21, 1.30, 1.37, 1.704, 1.781]:
        offset = cx + sign * (1.012 + 0.013 * sin(z * 41))
        box(hardware, "侧板光槽", (offset, -0.49, z), (0.144, 0.055, 0.049), seal, 0.008)
        box(hardware, "暖光指示", (offset, -0.521, z), (0.085, 0.008, 0.018), amber, 0.003)
        box(
            hardware,
            "副灯",
            (offset + sign * 0.058, -0.521, z),
            (0.012, 0.009, 0.018),
            amber,
            0.002,
        )

# Curved overhead track for the privacy screen at the foot of the alcove.
rail = section("10  近景 · 隐私帘滑轨")
arch = V((-0.11, -2.048, 1.385))


def rail_pos(a, r, y=0):
    return arch + V((r * cos(a), y, r * sin(a)))


for r, y, width, mat in [
    (0.525, 0, 0.04, gunmetal),
    (0.519, -0.032, 0.018, seal),
    (0.515, 0.028, 0.008, nickel),
    (0.573, 0, 0.034, slate),
]:
    tube(
        rail,
        "帘轨",
        [rail_pos(-0.34 + (pi + 0.68) * i / 150, r, y) for i in range(151)],
        width,
        mat,
    )
for sign in [-1, 1]:
    strut(arch + X * sign * 0.42 + Z * 0.397, arch + X * sign * 0.42 + Z * 1.13, 0.034, trim)
    strut(arch + X * sign * 0.554, arch + X * sign * 1.97, 0.034, slate)
    for z in [1.293, 1.488]:
        p = V((arch.x + sign * 0.557, arch.y, z))
        box(rail, "导向滑块", p, (0.143, 0.148, 0.095), slate, 0.021)
        for j in range(3):
            box(
                rail,
                "夜间定位",
                p + V((-sign * 0.055 + j * 0.023, -0.075, 0.004)),
                (0.012, 0.005, 0.013),
                amber,
                0.002,
            )
        for j in [-1, 1]:
            disk(
                rail, "滚轮", p + V((-0.072 * sign, 0, 0.031 * j)), 0.022, 0.043, trim
            ).rotation_euler.x = pi / 2
    cap = rail_pos(-0.34 if sign == 1 else pi + 0.34, 0.544)
    strut(cap, cap + X * sign * 0.588 - Z * 0.149, 0.046, gunmetal)
    box(rail, "导轨封头", cap, (0.143, 0.125, 0.075), slate, 0.014)
    disk(rail, "止动销", cap - 0.067 * Y, 0.021, 0.019, nickel).rotation_euler.x = pi / 2
    box(rail, "侧向支座", cap + X * sign * 0.588 - Z * 0.149, (0.16, 0.2, 0.132), slate, 0.025)
    strut(cap + X * sign * 0.588 - Z * 0.149, cap + X * sign * 1.419 - Z * 0.149, 0.046, trim)
mid = -1.208
box(bed, "悬浮底座", (0, mid, 0.119), (2.086, 1.075, 0.236), seal, 0.048)
box(bed, "下沿地灯", (0, mid, 0.078), (2.089, 1.081, 0.016), light, 0.006)
box(bed, "储物床箱", (0, mid, 0.225), (2.26, 1.215, 0.274), hull, 0.052)
box(bed, "床沿包边", (0, mid, 0.356), (2.287, 1.238, 0.052), wood, 0.019)
for x in [-0.539, 0.539]:
    box(bed, "抽屉密封条", (x, -1.815, 0.218), (1.058, 0.018, 0.211), slate, 0.008)
    box(bed, "圆角抽屉", (x, -1.831, 0.218), (1.048, 0.025, 0.20), pearl, 0.012)
    box(bed, "暗拉手", (x, -1.846, 0.196), (0.24, 0.015, 0.037), seal, 0.007)
    box(bed, "黄铜扣条", (x, -1.855, 0.207), (0.225, 0.008, 0.012), brass, 0.003)
box(bed, "床头外壳", (-1.104, mid, 0.625), (0.117, 1.255, 0.71), wood, 0.05)
for i in range(4):
    box(
        bed,
        "软包床头",
        (-1.029, mid + (i - 1.5) * 0.295, 0.681),
        (0.116, 0.292, 0.536),
        navy,
        0.056,
    )
box(linen, "床垫 · 暖白床笠", (0.026, mid, 0.46), (2.095, 1.176, 0.198), ivory, 0.081)
for z in [0.408, 0.517]:
    tube(
        linen,
        "滚绳",
        [(x + 0.026, mid + y, z) for x, y in corners(1.04, 0.579, 0.098)],
        0.004,
        paper,
        True,
    )


def pillow(label, center, width, height, depth, mat, lean, yaw):
    pivot = place(object_at(linen, label, None, center), center)
    pivot.rotation_euler = (0, lean, yaw)
    pivot.empty_display_size = 0.048

    def point(u, v, side):
        a, b = 2 * u - 1, 2 * v - 1
        fill = max(0, (1 - a * a) * (1 - b * b)) ** 0.43
        edge = 1 - max(abs(a), abs(b))
        creases = 0.015 * sin(23 * a + 4 * b) * exp(-10 * edge)
        folds = 0.003 * cos(6 * b + 3 * a) + 0.002 * sin(13 * a + 5 * b)
        x = side * depth * 0.5 * fill + fill * (folds + creases) + 0.006 * sin(4 * a + 5 * b)
        return (x, a * width * 0.5 * (1 - 0.103 * b * b), b * height * 0.5 * (1 - 0.098 * a * a))

    n = 64
    obj = grid(linen, label, n, n, lambda u, v: point(u, v, 1), mat, pivot)
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.verts.ensure_lookup_table()
    front = bm.verts[:]
    back = []
    for j in range(n + 1):
        for i in range(n + 1):
            k = j * (n + 1) + i
            if i in (0, n) or j in (0, n):
                back.append(front[k])
            else:
                back.append(bm.verts.new(point(i / n, j / n, -1)))
            if i and j:
                face = bm.faces.new([back[k], back[k - 1 - n], back[k - 2 - n], back[k - 1]])
                face.smooth = True
    bm.to_mesh(obj.data)
    bm.free()
    seam = []
    for i in range(n):
        seam.append(point(i / n, 0, 1))
    for i in range(n):
        seam.append(point(1, i / n, 1))
    for i in range(n):
        seam.append(point(1 - i / n, 1, 1))
    for i in range(n):
        seam.append(point(0, 1 - i / n, 1))
    tube(linen, "枕套嵌线", seam, 0.004, ivory, True, pivot)
    if mat == sage:
        for v in [0.833, 0.857, 0.881]:
            tube(
                linen,
                "枕套织带",
                [point(i / n, v, 1) for i in range(n + 1)],
                0.0021,
                ivory,
                False,
                pivot,
            )


pillow("靠枕 · 月白", (-0.829, -0.966, 0.777), 0.622, 0.519, 0.211, sage, -0.33, -0.19)
pillow("靠枕 · 燕麦", (-0.84, -1.484, 0.742), 0.578, 0.45, 0.232, ivory, -0.46, 0.152)
pillow("小腰枕", (-0.64, -1.157, 0.711), 0.466, 0.303, 0.194, ochre, -0.46, -0.19)


# Arc-length in metres on the mattress; both free edges roll over the bed rail.
def drop(distance, r):
    angle = min(max(0, distance) / r, pi / 2)
    return min(0, distance) + r * sin(angle), r * (1 - cos(angle)) + max(0, distance - pi * r / 2)


def blanket(x, s, loft=0):
    edge = s - 0.28 + 0.064 * sin(s * 4 + x * 3)
    dx = x - 0.995 + 0.024 * sin(5 * s)
    dy = s - 1.087 + 0.018 * cos(8 * x)
    u, hx = drop(dx, 0.184 + loft)
    v, hy = drop(dy, 0.168 + loft)
    ripple = 0.014 * sin(12 * x + 6 * s) + 0.009 * cos(14 * s - 5 * x) + 0.012 * cos(15 * x - 8 * s)
    gathers = 0.004 * sin(30 * x + 4 * sin(5 * s)) + 0.005 * sin(26 * s + 9 * x)
    ripple += gathers * (0.34 + min(1, abs(x - 0.26) + abs(s - 0.5)))
    ripple += 0.043 * exp(-(((edge + 0.17 * x) / 0.095) ** 2)) + 0.026 * exp(
        -(((s - 0.91 + 0.22 * x) / 0.072) ** 2)
    )
    if not loft:
        channel = sin((x + 0.3 + 0.025 * sin(5 * s)) * pi / 0.304)
        ripple -= 0.009 * exp(-16 * channel**2)
    px = 0.995 + u + 0.021 * sin(11 * s) * min(1, hx * 7)
    py = -1.756 - v - 0.019 * sin(19 * x + 6 * s) * min(1, hy * 6)
    z = 0.607 + loft - sqrt(hx * hx + hy * hy) + ripple
    return (px, py, z)


def cover(u, v):
    s = (1 - v) * (1.46 + 0.068 * sin(4 * u * pi) + 0.027 * sin(15 * u))
    left = -0.526 + 0.06 * cos(4 * s)
    return blanket(left + (1.32 - left) * u, s)


def sewn(label, fn, mat, seam, n, m, depth):
    obj = thickness(grid(linen, label, n, m, fn, mat), depth)
    sub = obj.modifiers.new("蓬松包边", "SUBSURF")
    sub.levels = sub.render_levels = 1
    outline = [fn(i / n, 0) for i in range(n)] + [fn(1, j / m) for j in range(m)]
    outline.extend(fn(1 - i / n, 1) for i in range(n))
    outline.extend(fn(0, 1 - j / m) for j in range(m))
    tube(linen, label + " · 缝线", outline, 0.0055, seam, True)
    return obj


sewn("绗缝棉被", cover, sea, hem, 180, 136, 0.076)


def fold(u, v):
    s = (1 - v) * (1.429 + 0.045 * cos(5 * u))
    x = -0.542 + 0.064 * cos(4 * s) + u * (0.238 + 0.053 * cos(6 * s))
    p = V(blanket(x, s, 0.056))
    p.z += 0.013 * sin(pi * u) + 0.007 * sin(15 * s + 3 * u)
    return p


sewn("翻起的被头", fold, hem, ivory, 34, 108, 0.041)


def throw(u, v):
    s = (1 - v) * (1.643 + 0.025 * sin(7 * u))
    x = 0.426 + 0.556 * u + 0.045 * cos(s * 3.4) - 0.04 * s
    p = V(blanket(x, s, 0.067))
    pleat = 0.013 * sin(22 * u + 4 * s) + 0.006 * cos(39 * u - 5 * s)
    p.z += pleat
    p.y -= pleat * min(1, max(0, (s - 1.08) * 7))
    return p


wrap = sewn("落日条纹搭毯", throw, ochre, paper, 96, 160, 0.026)
wrap.data.materials.append(ivory)
wrap.data.materials.append(rust)
for face in wrap.data.polygons:
    row, col = divmod(face.index, 96)
    if row in (6, 9, 15, 146, 152) or col in (5, 90):
        face.material_index = 2
    elif 10 <= row <= 13 or row in (4, 17, 144, 149, 150) or col in (3, 92):
        face.material_index = 1
for i in range(48):
    p = throw((i + 0.5) / 48, 0)
    tube(
        linen,
        "毯穗",
        [
            p,
            p + V((0.003 * sin(i), -0.005, -0.022)),
            p + V((0.008 * cos(i), -0.008, -0.049 + 0.007 * cos(i))),
        ],
        0.0038,
        ivory,
    )


# A reading nook along the headboard, with an open shelf below the table.
box(reading, "床头柜底座", (-1.544, -1.47, 0.073), (0.62, 0.669, 0.146), seal, 0.043)
box(reading, "床头柜", (-1.544, -1.47, 0.205), (0.696, 0.748, 0.254), hull, 0.045)
box(reading, "柜门", (-1.544, -1.848, 0.22), (0.616, 0.027, 0.16), slate, 0.012)
box(reading, "拉扣", (-1.544, -1.873, 0.234), (0.151, 0.027, 0.022), brass)
for x in [-1.859, -1.229]:
    box(reading, "侧撑", (x, -1.47, 0.467), (0.062, 0.69, 0.329), pearl, 0.024)
box(reading, "背衬", (-1.544, -1.139, 0.45), (0.62, 0.049, 0.33), slate)
box(reading, "夜读桌面", (-1.544, -1.487, 0.611), (0.742, 0.83, 0.064), wood, 0.029)
box(reading, "嵌入软木垫", (-1.544, -1.496, 0.644), (0.672, 0.752, 0.006), navy, 0.003)

# The spine and the leaf blocks follow the same arch.
book = place(object_at(reading, "读到一半", None, (0, 0, 0)), (-1.528, -1.68, 0.65))
book.rotation_euler.z = -0.128
book.empty_display_size = 0.04
for sign in [-1, 1]:
    box(reading, "精装封皮", (0.092 * sign, 0, 0), (0.183, 0.235, 0.006), rust, 0.002, book)

    def page(u, v):
        x = 0.006 + 0.169 * u
        z = 0.016 + 0.014 * sin(pi * u) ** 0.65 + 0.006 * u
        return (x * sign, (v - 0.5) * 0.217, z)

    pages = thickness(grid(reading, "纸页", 36, 4, page, paper, book), 0.016)
    for j in range(13):
        start = 0.13 if j else 0.34
        end = 0.86 if j % 5 else 0.61
        pts = [
            V(page(start + (end - start) * i / 28, 0.13 + 0.058 * j)) + 0.0083 * Z
            for i in range(29)
        ]
        tube(reading, "印刷行", pts, 0.00056, wood if j else rust, parent=book)
tube(
    reading,
    "丝带书签",
    [(0.002, 0.104, 0.026), (0.002, -0.103, 0.024), (0.015, -0.115, 0.007), (0.019, -0.15, 0.003)],
    0.004,
    rust,
    parent=book,
)

cup = V((-1.69, -1.355, 0.647))
disk(reading, "杯垫", cup + 0.006 * Z, 0.092, 0.012, wood)
turned(
    reading,
    "搪瓷杯",
    cup,
    [
        (0.049, 0.012),
        (0.058, 0.021),
        (0.062, 0.136),
        (0.063, 0.14),
        (0.06, 0.145),
        (0.056, 0.14),
        (0.051, 0.024),
    ],
    pearl,
)
disk(reading, "红茶", cup + 0.124 * Z, 0.056, 0.003, tea)


def circle(center, r, axis1=X, axis2=Y):
    return [
        V(center) + r * (axis1 * cos(2 * pi * i / 64) + axis2 * sin(2 * pi * i / 64))
        for i in range(64)
    ]


tube(reading, "釉色杯沿", circle(cup + 0.143 * Z, 0.06), 0.003, navy, True)
tube(
    reading,
    "杯耳",
    [
        cup + V((-0.058 - 0.046 * sin(i * pi / 36), 0, 0.081 + 0.044 * cos(i * pi / 36)))
        for i in range(37)
    ],
    0.009,
    pearl,
)
tube(
    reading,
    "茶包线",
    [cup + V((0, -0.027, 0.121)), cup + V((0.008, -0.058, 0.148)), cup + V((0.016, -0.065, 0.081))],
    0.0012,
    paper,
)
box(reading, "茶包签", cup + V((0.016, -0.065, 0.08)), (0.024, 0.003, 0.03), ochre, 0.001)
# Swivel lamp: wall socket, articulated arms, enamel bell and diffuser.
arms = [(-1.974, -1.249, 1.033), (-1.764, -1.241, 1.411), (-1.259, -1.231, 1.326)]
disk(reading, "壁灯底盘", arms[0], 0.105, 0.04, brass).rotation_euler.y = pi / 2
for a, b in zip(arms, arms[1:]):
    for offset in [-0.021, 0.021]:
        tube(reading, "阅读灯连杆", [V(a) + offset * Y, V(b) + offset * Y], 0.012, trim)
for p in arms:
    disk(reading, "转轴", p, 0.04, 0.086, brass).rotation_euler.x = pi / 2
shade = place(object_at(reading, "灯罩支点", None, (0, 0, 0)), arms[-1])
shade.empty_display_size = 0.03
shade.rotation_euler.y = -0.39
disk(reading, "灯头", (0, 0, -0.06), 0.047, 0.078, wood, shade)
turned(
    reading,
    "珐琅灯罩",
    (0, 0, 0),
    [(0.161, -0.215), (0.154, -0.193), (0.12, -0.133), (0.084, -0.091), (0.054, -0.083)],
    ochre,
    shade,
)
disk(reading, "柔光片", (0, 0, -0.216), 0.154, 0.005, light, shade)
tube(reading, "包铜下缘", circle((0, 0, -0.214), 0.159), 0.005, brass, True, shade)


def closed_book(group, pos, size, color, yaw=0):
    w, d, h = size
    pivot = place(object_at(group, "装帧", None, (0, 0, 0)), pos)
    pivot.rotation_euler.z = yaw
    pivot.empty_display_size = 0.024
    box(group, "书芯", (0, 0, 0), (w - 0.012, d - 0.012, h - 0.008), paper, 0.003, pivot)
    for sign in [-1, 1]:
        box(group, "封面", (0, 0, sign * (h / 2 - 0.002)), (w, d, 0.004), color, 0.0015, pivot)
    box(group, "书脊", (0, -d / 2, 0), (w, 0.011, h), color, 0.005, pivot)
    for scale in [-0.42, -0.39, 0.4]:
        box(
            group,
            "书脊金箔",
            (scale * w, -d / 2 - 0.006, 0),
            (0.004, 0.002, h * 0.85),
            brass,
            0.0006,
            pivot,
        )


for i, mat in enumerate([sage, rust, ochre]):
    closed_book(
        reading,
        (-1.585, -1.612, 0.358 + 0.052 * i),
        (0.327 - 0.017 * i, 0.244, 0.052),
        mat,
        0.083 * cos(4 * i),
    )
for i, mat in enumerate([rust, navy]):
    closed_book(
        garden,
        (0.69, -0.555, 0.732 + 0.045 * i),
        (0.314 - 0.022 * i, 0.216, 0.045),
        mat,
        0.092 * cos(3 * i),
    )

# Small clock with individual illuminated seven-segment numerals.
box(garden, "床头钟", (0.687, -0.572, 0.87), (0.281, 0.126, 0.142), pearl, 0.032)
box(garden, "熄屏玻璃", (0.687, -0.634, 0.87), (0.259, 0.019, 0.113), seal, 0.009)
digits = Assembly()
for x, segments in [(-0.087, "abcdef"), (-0.035, "abc"), (0.035, "abdeg"), (0.087, "acdefg")]:
    for code, dx, dz in zip("abcdefg", [0, 1, 1, 0, -1, -1, 0], [2, 1, -1, -2, -1, 1, 0]):
        if code in segments:
            dims = (0.027, 0.003, 0.004) if dx == 0 else (0.004, 0.003, 0.027)
            digits.box(V((0.687 + x + 0.017 * dx, -0.645, 0.87 + 0.017 * dz)), dims, ice)
for z in [0.857, 0.883]:
    digits.box(V((0.687, -0.645, z)), (0.005, 0.003, 0.005), ice)
place(digits.finish(garden, "07:26", 0.0008), (0, 0, 0))

pot = V((1.064, -0.607, 0.7095))
turned(
    garden,
    "陶盆",
    pot,
    [
        (0.082, 0),
        (0.097, 0.019),
        (0.118, 0.154),
        (0.124, 0.163),
        (0.124, 0.179),
        (0.113, 0.183),
        (0.106, 0.157),
        (0.085, 0.035),
    ],
    rust,
)
disk(garden, "盆土", pot + 0.16 * Z, 0.109, 0.009, tea)
for z in [0.131, 0.145]:
    tube(garden, "白釉线", circle(pot + z * Z, 0.116), 0.003, ivory, True)
for i in range(23):
    a = 2.4 * i
    radial = V((0.85 * cos(a), min(0.28 * sin(a), sin(a)), 0))
    tangent = Z.cross(radial).normalized()
    spread = 0.066 + 0.025 * (i % 6)
    base = pot + 0.16 * Z + 0.038 * radial
    tip = pot + (0.51 - 0.014 * i + 0.037 * sin(4 * i)) * Z + spread * radial
    control = (base + tip) / 2 + 0.058 * Z
    tube(
        garden,
        "叶柄",
        [
            (1 - t) ** 2 * base + 2 * t * (1 - t) * control + t * t * tip
            for t in [j / 16 for j in range(17)]
        ],
        0.0028,
        leaf,
    )

    def blade(u, v):
        s = u * 2 - 1
        span = (sin(pi * v) ** 0.52) * (0.088 - 0.048 * v)
        return (
            tip
            + radial * (v * 0.135)
            + tangent * (span * s)
            + Z
            * (
                (0.025 + 0.021 * cos(i * 5)) * sin(pi * v)
                - (0.095 + 0.035 * cos(i * 7)) * v * v
                + 0.009 * s * s * sin(pi * v)
                + 0.52 * s * span * sin(13 * i + v)
            )
        )

    thickness(grid(garden, "心形绿萝", 8, 18, blade, leaf if i % 3 else mint), 0.001)
    tube(garden, "主脉", [blade(0.5, j / 12) for j in range(13)], 0.0011, mint)


mat_center = V((0.03, -2.185, 0.014))
outline = corners(1.271, 0.428, 0.196)
rug = mesh(
    floor,
    "编织地垫",
    [(x, y, 0) for x, y in outline],
    [tuple(range(len(outline)))],
    navy,
    mat_center,
    smooth=False,
)
thickness(rug, 0.024)
bevel(rug, 0.008)
for i in range(10):
    d = 0.016 + i * 0.013
    path = [mat_center + V((x, y, 0.012)) for x, y in corners(1.271 - d, 0.428 - d, 0.196 - d)]
    tube(floor, "地垫织线", path, 0.0035, ochre if i in [2, 4] else sea, True)
for i in range(2):
    slipper = place(
        object_at(floor, "家居鞋", None, (0, 0, 0)), (0.208 + i * 0.186, -2.019 - 0.051 * i, 0.028)
    )
    slipper.rotation_euler.z = (-0.18, 0.122)[i]
    slipper.empty_display_size = 0.04
    for z, mat in [(0.011, wood), (0.029, ivory)]:
        shape = corners(0.069, 0.146, 0.066)
        sole = mesh(
            floor,
            "软底",
            [(x, y, z) for x, y in shape],
            [tuple(range(len(shape)))],
            mat,
            parent=slipper,
            smooth=False,
        )
        thickness(sole, 0.02)
        bevel(sole, 0.007)

    def toe(u, v):
        a = (1 - u) * pi
        return (0.064 * cos(a), -0.028 + 0.148 * v, 0.038 + 0.074 * sin(a) * (1 - 0.58 * v * v))

    thickness(grid(floor, "毛绒鞋面", 28, 18, toe, ochre, slipper), 0.012)
    for v in [0, 0.19, 0.28]:
        tube(floor, "鞋面包边", [toe(j / 34, v) for j in range(35)], 0.007, ivory, False, slipper)

# A stitched band wraps around the pot.
for i in range(32):
    a = i * pi / 16
    path = [
        pot + (0.109 + t * 0.004) * V((cos(a), sin(a), 0)) + Z * (0.088 + t * 0.026)
        for t in (0, 0.5, 1)
    ]
    tube(garden, "陶盆刻纹", path, 0.0018, ochre)
for i in range(18):
    a = i * pi / 9
    oval(
        reading,
        "灯罩散热孔",
        (0.106 * cos(a), 0.106 * sin(a), -0.116),
        (0.006, 0.006, 0.009),
        light,
        shade,
    )
tube(reading, "灯颈", circle((0, 0, -0.088), 0.074), 0.004, brass, True, shade)

# The exterior is a linked spatial assembly; re-aim the sky with the new lens.
old = scene.camera.matrix_world.copy()
lens = data.cameras.new("卧舱 · 48 mm")
cam = place(object_at(optics, "近地晨曦", lens, (0, 0, 0)), (-0.066, -3.475, 1.246))
cam.rotation_euler = (V((-0.144, -0.455, 1.279)) - cam.location).to_track_quat("-Z", "Y").to_euler()
lens.lens = 48
lens.clip_end = 2500
lens.passepartout_alpha = 1
scene.camera = cam
bpy.context.view_layer.update()
exterior = data.objects["Exterior • optical registration"]
exterior.matrix_world = cam.matrix_world @ old.inverted() @ exterior.matrix_world
bpy.context.view_layer.update()
globe = data.objects["Geoid"]
target = cam.matrix_world @ V((-104, -536, -640))
ratio = 575 / (globe.data.vertices[0].co.length * globe.matrix_world.to_scale().x)
transform = (
    Matrix.Translation(target)
    @ Matrix.Scale(ratio, 4)
    @ Matrix.Translation(-globe.matrix_world.translation)
)
for obj in data.collections["03_Horizon"].objects:
    obj.matrix_world = transform @ obj.matrix_world
    if obj != globe:
        obj.display_type = "WIRE"

# Fine background stars occupy the new, narrower angle of view.
rng = Random(27)
catalogue = Assembly()
sky = data.collections["02_Stars"]
for i in range(1900):
    px = rng.uniform(-0.242, 0.242)
    py = rng.uniform(-0.16, 0.22)
    center = cam.matrix_world @ V((px * 930, py * 930, -930))
    size = 0.047 + 0.23 * rng.random() ** 5
    coords = [
        center + cam.matrix_world.to_3x3() @ V((size * cos(j * pi / 3), size * sin(j * pi / 3), 0))
        for j in range(6)
    ]
    catalogue.add(coords, [range(6)], data.materials["Suns " + str(rng.choice([0, 0, 1, 2]))])
catalogue.finish(sky, "远星 · 低轨").visible_shadow = False
star = material("晨星 · 掠光", "ffe1d9", 0.24, 0, 1830)
source = oval(sky, "晨星 · 星核", (0.167 * 780, 0.161 * 780, -780), (2.19, 2.19, 2.19), star, cam)
# Narrow sunlit edges on the high orbital tether; viewed almost end-on.
tether = section("09  轨道缆索 · 远景")
cable = material("受光面 · 碳纤维带", "deeaff", 0.28, 0.52, 0.19)
edge_glint = material("受光面 · 日耀", "fff3e2", 0.15, 0.35, 3.24)
# Twin elevator cables. The highlight tapers into the atmosphere instead of
# ending in a hard cut halfway down the span.
start = V((-0.225, -0.17, -1)) * 420
end = V((0.167, 0.161, -1)) * 184
normal = (end - start).cross(Z).normalized()
for side in (-1, 1):
    offset = normal * side * 0.386

    glint = tube(
        tether,
        "轨道高光",
        [start.lerp(end, i / 64) + offset for i in range(65)],
        0.060,
        edge_glint,
        parent=cam,
    )
    for i, pt in enumerate(glint.data.splines[0].points):
        pt.radius = 0.034 + 0.966 * (i / 64) ** 4.65
for i in range(19):
    p = start.lerp(end, 0.43 + 0.03 * i)
    tube(tether, "张紧器", [p - normal * 0.386, p + normal * 0.386], 0.026, trim, parent=cam)
# A second, more distant orbital arc passes above the elevator.
tube(
    tether,
    "高轨道",
    [
        V((0.09 + 0.31 * t - 0.017 * t * t, 0.176 + 0.217 * t, -1)) * 584
        for t in [i / 40 for i in range(-40, 20)]
    ],
    0.042,
    cable,
    parent=cam,
)
# Freeze the alignment in world space so that translating the lens gives real parallax.
bpy.context.view_layer.update()
for obj in [source, *tether.objects]:
    basis = obj.matrix_world.copy()
    obj.parent = None
    obj.matrix_world = basis
source.visible_shadow = False
source.visible_diffuse = False
source.visible_glossy = False
star.cycles.emission_sampling = "NONE"
# Spherical UVs: center on the western Pacific. Split the date line per face.
# Blue Marble: Next Generation, July 2004. NASA Earth Observatory / Reto Stöckli.
# https://science.nasa.gov/earth/earth-observatory/blue-marble-next-generation/base-topography/
earth_map = Path(__file__).parent / "Maps" / "world.topo.200407.3x5400x2700.jpg"
image = data.images.load(str(earth_map))
image.pack()
image.name = "NASA Earth Observatory · Blue Marble NG 2004-07"
uv = globe.data.uv_layers.new(name="Blue Marble")
globe.data.uv_layers.active = uv
uv.active_render = True
orientation = (
    Matrix.Rotation(radians(27), 3, "X")
    @ cam.matrix_world.to_3x3().inverted()
    @ globe.matrix_world.to_3x3()
)
coords = []
for vertex in globe.data.vertices:
    n = (orientation @ vertex.co).normalized()
    coords.append(((0.5 + 145 / 360 + atan2(n.x, n.z) / (2 * pi)) % 1, 0.5 + asin(n.y) / pi))
for poly in globe.data.polygons:
    points = [coords[i] for i in poly.vertices]
    seam = max(p[0] for p in points) - min(p[0] for p in points) > 0.5
    for k, (u, v) in zip(poly.loop_indices, points):
        uv.data[k].uv = (u + 1 if seam and u < 0.5 else u, v)
tree = globe.active_material.node_tree
shader = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED")
tex = tree.nodes.new("ShaderNodeTexImage")
tex.image = image
tex.location = (-755, 610)
tex.label = "NASA · Blue Marble / July"
mix = tree.nodes.new("ShaderNodeMixRGB")
mix.location = (-218, 568)
mix.inputs[0].default_value = 0.82
tree.links.new(shader.inputs[0].links[0].from_socket, mix.inputs[1])
tree.links.new(tex.outputs[0], mix.inputs[2])
tree.links.new(mix.outputs[0], shader.inputs[0])
tree.nodes.active = tex
data.materials["Distant light"].diffuse_color = rgb("091126")
for i in range(4):
    data.materials["Suns " + str(i)].diffuse_color = rgb("effcff")


def area(label, pos, target, color, power, w, h):
    lamp = data.lights.new(label, "AREA")
    lamp.color = color
    lamp.energy = power
    lamp.shape = "RECTANGLE"
    lamp.size = w
    lamp.size_y = h
    obj = place(object_at(optics, label, lamp, pos), pos)
    obj.rotation_euler = (V(target) - V(pos)).to_track_quat("-Z", "Y").to_euler()
    obj.light_linking.receiver_collection = data.collections.get("AR • omit studio lights")
    obj.visible_glossy = label.startswith(("回光", "上方"))


area("回光 · 侧沿", (0.721, -0.93, 1.977), (0.46, -0.405, 1.508), (0.62, 0.74, 1), 4.4, 0.075, 0.98)
area(
    "回光 · 下沿",
    (-0.838, -0.955, 0.75),
    (-0.62, -0.405, 1.31),
    (1, 0.532, 0.317),
    4.1,
    0.511,
    0.042,
)
area("窗外蓝光", (-0.14, -0.34, 1.49), (0, -1.32, 0.486), (0.46, 0.625, 1), 14, 0.85, 0.85)
area(
    "枕边暖灯", (-1.16, -1.232, 1.095), (-1.176, -1.446, 0.615), (1, 0.439, 0.14), 3.8, 0.247, 0.247
)
area("室内漫射", (0.71, -2.696, 2.45), (0, -1.2, 0.37), (1, 0.806, 0.64), 14, 2.2, 1.7)
area("柜下灯", (-1.51, -1.628, 0.563), (-1.53, -1.68, 0.349), (1, 0.55, 0.185), 0.72, 0.46, 0.05)
bpy.context.view_layer.update()
scene.name = "Terra · 星轨卧舱"
data.texts["rig_ui.py"].use_module = False
cycles_gpu()
scene.cycles.volume_bounces = 2
sun = data.objects["日光"]
sun.data.energy = 11.2
sun.data.color = (1, 0.871, 0.839)
sun.rotation_euler = (
    (cam.matrix_world.to_3x3() @ V((0.63, 0.81, -0.287))).to_track_quat("Z", "Y").to_euler()
)
for name in ["Ceiling bounce", "Starboard return", "Port return"]:
    data.objects[name].data.energy *= 0.34
for node in scene.node_tree.nodes:
    if node.type == "LENSDIST":
        node.inputs["Dispersion"].default_value = 0.002
        node.inputs["Jitter"].default_value = False
scene.cycles.volume_max_steps = 640
# Fine diagonal diffraction in addition to the cabin's existing horizontal flare.
tree = scene.node_tree
output = next(n for n in tree.nodes if n.type == "COMPOSITE")
last = output.inputs["Image"].links[0].from_socket
rays = tree.nodes.new("CompositorNodeGlare")
rays.location = output.location.copy()
rays.glare_type = "STREAKS"
rays.quality = "HIGH"
rays.inputs["Threshold"].default_value = 12
rays.inputs["Strength"].default_value = 0.006
rays.inputs["Streaks"].default_value = 4
rays.inputs["Streaks Angle"].default_value = 0.692
rays.inputs["Fade"].default_value = 0.88
output.location.x += 274
tree.links.new(last, rays.inputs["Image"])
tree.links.new(rays.outputs["Image"], output.inputs["Image"])
lens.dof.use_dof = True
lens.dof.focus_distance = 5.25
lens.dof.aperture_fstop = 11.6
lens.dof.aperture_blades = 9
scene.view_settings.exposure = -0.16
haze = data.materials["Volumetric limb"].node_tree.nodes["Principled Volume"]
haze.inputs["Emission Strength"].default_value = 0.0125
haze.inputs["Emission Color"].default_value = (0.12, 0.35, 1, 1)
dust = data.materials["Distant light"].node_tree.nodes["Emission"]
dust.inputs["Strength"].default_value = 0.238
area("回光 · 琥珀", (-1.63, -1.287, 1.61), (-1.1, -0.455, 1.72), (1, 0.415, 0.132), 7.9, 0.55, 0.85)
area("回光 · 晨蓝", (1.69, -1.52, 1.955), (0.884, -0.456, 1.28), (0.36, 0.657, 1), 12.8, 0.59, 0.7)
area(
    "晨光 · 轮缘",
    (0.332, -0.084, 1.842),
    (-0.634, -0.608, 1.057),
    (1, 0.74, 0.57),
    31,
    0.102,
    0.102,
)
area("上方轮廓光", (-0.28, -0.865, 2.57), (-0.26, -0.432, 1.82), (0.52, 0.723, 1), 9.8, 1.81, 0.15)
scene.cycles.max_bounces = 6
scene.cycles.samples = 96
scene.cycles.denoiser = "OPENIMAGEDENOISE"
scene.render.use_compositing = True
scene.render.film_transparent = False
scene.render.image_settings.color_depth = "16"
scene.cycles.adaptive_threshold = 0.011
scene.render.filepath = "//Frames/Orbit_"
scene.render.use_border = False
for layer in scene.view_layers:
    layer.layer_collection.children[bay.name].exclude = layer.name not in (
        "Beauty",
        "06_Observatory",
        "Window • reflection",
    )
for screen in data.screens:
    for space_area in screen.areas:
        if space_area.type != "VIEW_3D":
            continue
        space = space_area.spaces.active
        space.camera = cam
        space.clip_end = 2500
        space.show_region_ui = False
        space.overlay.show_overlays = False
        space.shading.type = "SOLID"
        space.shading.light = "STUDIO"
        space.shading.color_type = "TEXTURE"
        space.shading.show_cavity = True
        space.shading.cavity_type = "BOTH"
        space.shading.cavity_ridge_factor = 0.62
        space.shading.cavity_valley_factor = 1.45
        space.shading.curvature_ridge_factor = 0.6
        space.shading.curvature_valley_factor = 1.18
        region = space.region_3d
        region.view_location = root.matrix_world @ V((0, -1.1, 0.9))
        region.view_distance = 4.6
        region.view_perspective = "CAMERA"
        region.view_camera_zoom = 16
        region.view_camera_offset = (0, 0)
for obj in bpy.context.selected_objects:
    obj.select_set(False)
bpy.context.view_layer.objects.active = cam
prefs = bpy.context.preferences.filepaths
prefs.file_preview_type = "NONE"
out = Path(__file__).resolve().parents[1] / "Berth" / "Terra_Orbit.blend"
out.parent.mkdir(exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)

if "--" in sys.argv:
    percent, samples, dest = sys.argv[sys.argv.index("--") + 1 :]
    scene.render.resolution_percentage = int(percent)
    scene.cycles.samples = int(samples)
    scene.render.filepath = str(Path(dest).resolve())
    bpy.ops.render.render(write_still=True)
