from math import sin, cos
from mathutils import Vector as V
import bpy

D = bpy.data


def object_at(c, label, data, loc):
    o = D.objects.new(label, data)
    c.objects.link(o)
    o.location = loc
    return o


# Geometry is batched per assembly, so even thousands of illuminated windows
# remain inexpensive to navigate in the outliner.
X, Y, Z = V((1, 0, 0)), V((0, 1, 0)), V((0, 0, 1))
axes = (X, Y, Z)


class Assembly:
    def __init__(self):
        self.vertices = []
        self.faces = []
        self.indices = []
        self.materials = {}

    def add(self, points, faces, m):
        start = len(self.vertices)
        self.vertices.extend(points)
        index = self.materials.setdefault(m, len(self.materials))
        for face in faces:
            self.faces.append(tuple(start + i for i in face))
            self.indices.append(index)

    def box(self, pos, dims, m, frame=axes):
        u, v, w = [axis * size * 0.5 for axis, size in zip(frame, dims)]
        pts = [pos + i * u + j * v + k * w for k in (-1, 1) for j in (-1, 1) for i in (-1, 1)]
        faces = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (1, 3, 7, 5), (3, 2, 6, 7), (2, 0, 4, 6)]
        self.add(pts, faces, m)

    def line(self, a, b, width, m, depth=None, up=Y):
        u = (b - a).normalized()
        w = u.cross(up).normalized()
        if w.length < 0.01:
            w = u.cross(Z).normalized()
        self.box((a + b) * 0.5, ((b - a).length, depth or width, width), m, (u, w.cross(u), w))

    def finish(self, c, label, bevel=0):
        mesh = D.meshes.new(label)
        mesh.from_pydata(self.vertices, [], self.faces)
        for m in self.materials:
            mesh.materials.append(m)
        mesh.polygons.foreach_set("material_index", self.indices)
        mesh.update()
        obj = object_at(c, label, mesh, (0, 0, 0))
        if bevel:
            mod = obj.modifiers.new("Chamfers", "BEVEL")
            mod.width = bevel
            mod.segments = 2
            mod.use_clamp_overlap = False
        return obj


def arc(batch, center, u, v, start, end, width, m, steps=128):
    a = center + cos(start) * u + sin(start) * v
    for i in range(1, steps + 1):
        t = start + (end - start) * i / steps
        b = center + cos(t) * u + sin(t) * v
        batch.line(a, b, width, m)
        a = b
