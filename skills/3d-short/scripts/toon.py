"""toon — the cartoon look for s3d shorts: black ink outlines, two-tone paint, hand-drawn textures, pastel colours,
a camera that never stands still, a red cross for "don't" and a green check for "do". Blender 4.2+ / 5.x, EEVEE.

    import s3d, toon
    toon.new_toon(seconds=25)                                    # s3d.new_short() + flat colours, one sharp sun
    wall = toon.tex("Wall", toon.pattern("wall", "#cfdcf5", "#b4c7ec", "star"), tile=1.6)
    toon.plane("Wall", (6, 4), (0, 2.3, 2), wall, rot=(90, 0, 0))
    toon.box("Table", (0.9, 0.5, 0.05), (0, 0, 0.7), toon.mat("Honey", "#e8b878"))
    body = toon.blob("Body", [((0, 0, .2), (.25, .32, .2))], toon.mat("Fur", "#e79a4c"))   # melted-together ellipsoids
    toon.shot("Hook", 1, 90, [((1.6, -3.4, 2.4), (0, 0, .5)), ((.9, -2.6, 1.7), (0, 0, .5))])
    toon.badge("no", 70)                                         # red cross on the shot of frame 70, with its sound
    toon.fit_ink()                                               # last call: the same ink width in every shot

Everything animates with the usual s3d calls (drop_in, pop_in, slide_in, shake, hide_at, marker...). Same coordinates
as s3d: metres, Z up, the camera looks along +Y. Rotations here are in DEGREES. Colours are "#rrggbb", as you see them.
"""
from __future__ import annotations

import math
import os
import random

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector
from mathutils.bvhtree import BVHTree

import s3d

FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "fonts", "Fredoka-Bold.ttf")
INK = "#241a1c"
LINE = 0.011                  # ink width in metres until fit_ink() sets it for every shot
_shots: list[dict] = []
_pins: list[dict] = []

PAL = {  # pastel starting points: pick 5-6 for a story and stay with them
    "cream": "#fffdf6", "wall": "#c7dbee", "floor": "#dee6e2", "wood": "#e8be7e", "cloth": "#7aabe2",
    "mint": "#bfe6dc", "lavender": "#c9c3ee", "coral": "#f2a093", "skin": "#f0bd92", "grass": "#a9d18e",
    "dark": "#3a2a2c", "yellow": "#ffc93c", "red": "#e0463a", "green": "#4fae62", "white": "#ffffff",
}


# ---------------------------------------------------------------- scene
def new_toon(seconds=None, res=(1080, 1920), backdrop="#cfe0f2", sun_elev=48, sun_azim=50, sun=3.1, ambient=0.35):
    """Fresh scene in the cartoon look. `backdrop` is the flat colour the camera sees where nothing is built.
    The sun comes from the front right by default; its shadows are hard-edged, like cut paper."""
    sc = s3d.new_short(res=res, seconds=seconds, sky=None, sun_elev=sun_elev, sun_azim=sun_azim)
    _shots.clear()
    _pins.clear()
    fill = bpy.data.objects.get("Fill")
    if fill:
        bpy.data.objects.remove(fill, do_unlink=True)
    lamp = bpy.data.objects["Sun"].data
    lamp.energy, lamp.angle, lamp.color = sun, 0.01, (1, 1, 1)
    vs = sc.view_settings                     # colours must come out exactly as painted
    vs.view_transform, vs.exposure, vs.gamma = "Standard", 0.0, 1.0
    try:
        vs.look = "None"
    except TypeError:
        pass
    sc.render.use_motion_blur = False         # it would smear the ink lines
    for attr, val in (("use_raytracing", False), ("taa_render_samples", 24)):
        if hasattr(sc.eevee, attr):
            setattr(sc.eevee, attr, val)
    nt = sc.world.node_tree
    nt.nodes.clear()
    out, mix = nt.nodes.new("ShaderNodeOutputWorld"), nt.nodes.new("ShaderNodeMixShader")
    light, back, path = (nt.nodes.new(t) for t in ("ShaderNodeBackground", "ShaderNodeBackground", "ShaderNodeLightPath"))
    light.inputs[0].default_value, light.inputs[1].default_value = (1, 1, 1, 1), ambient
    back.inputs[0].default_value = rgb(backdrop)
    nt.links.new(path.outputs["Is Camera Ray"], mix.inputs[0])
    nt.links.new(light.outputs[0], mix.inputs[1])
    nt.links.new(back.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs[0])
    return sc


# ---------------------------------------------------------------- colours and materials
def _srgb(c):
    c = c.lstrip("#")
    return tuple(int(c[i:i + 2], 16) / 255 for i in (0, 2, 4))


def rgb(c):
    """"#rrggbb" as you see it -> the linear RGBA Blender wants."""
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in _srgb(c)) + (1.0,)


def _tree(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.node_tree.nodes.clear()
    return m, m.node_tree


def _painted(name, dark):
    """Light -> two flat tones (Shader to RGB + a stepped ramp), multiplied by the paint colour. Returns its socket."""
    m, nt = _tree(name)
    new, link = nt.nodes.new, nt.links.new
    dif, s2r, ramp = new("ShaderNodeBsdfDiffuse"), new("ShaderNodeShaderToRGB"), new("ShaderNodeValToRGB")
    dif.inputs[0].default_value = (1, 1, 1, 1)
    ramp.color_ramp.interpolation = "CONSTANT"
    e = ramp.color_ramp.elements
    e[0].position, e[0].color = 0.0, (dark * 0.93, dark * 0.95, min(1, dark * 1.08), 1)     # shadows lean to blue
    e[1].position, e[1].color = 0.52, (1, 1, 1, 1)
    mul = new("ShaderNodeMix")
    mul.name, mul.data_type, mul.blend_type = "Paint", "RGBA", "MULTIPLY"
    mul.inputs[0].default_value = 1.0
    em, out = new("ShaderNodeEmission"), new("ShaderNodeOutputMaterial")
    link(dif.outputs[0], s2r.inputs[0])
    link(s2r.outputs[0], ramp.inputs[0])
    link(ramp.outputs[0], mul.inputs[6])
    link(mul.outputs[2], em.inputs[0])
    link(em.outputs[0], out.inputs[0])
    return m, nt, mul.inputs[7]


def mat(name, color, dark=0.72):
    """Flat paint with one hard shadow step. `dark` = how bright the shadow side stays (0.7 fur, 0.85 white things)."""
    m, _, paint = _painted(name, dark)
    paint.default_value = rgb(color)
    return m


def tex(name, image, tile=1.0, dark=0.78, rot=0.0):
    """Paint with a drawn texture (tiles(), planks(), pattern(), Canvas(...).image()). `tile` = metres per repeat.
    Mapped by the object's own axes, upright on every side: boards run along X (rot=90 turns them), it never swims.
    The middle of the tile sits in the middle of the object: tile = the object's width puts one label on every side."""
    m, nt, paint = _painted(name, dark)
    new, link = nt.nodes.new, nt.links.new

    def calc(op, a, b):
        n = new("ShaderNodeMath")
        n.operation = op
        for i, v in enumerate((a, b)):
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                link(v, n.inputs[i])
        return n.outputs[0]

    def pick(where, a, b):                                 # a, or b where `where` is 1
        n = new("ShaderNodeMix")
        for i, v in ((0, where), (2, a), (3, b)):
            link(v, n.inputs[i])
        return n.outputs[0]
    co, ab, pos, nor = (new(t) for t in ("ShaderNodeTexCoord", "ShaderNodeVectorMath", "ShaderNodeSeparateXYZ", "ShaderNodeSeparateXYZ"))
    ab.operation = "ABSOLUTE"
    link(co.outputs["Object"], pos.inputs[0])
    link(co.outputs["Normal"], ab.inputs[0])
    link(ab.outputs[0], nor.inputs[0])
    (x, y, z), (nx, ny, nz) = pos.outputs[:3], nor.outputs[:3]
    top = calc("GREATER_THAN", nz, calc("MAXIMUM", nx, ny))
    side = calc("MULTIPLY", calc("GREATER_THAN", nx, ny), calc("SUBTRACT", 1, top))
    uv, mp, im = (new(t) for t in ("ShaderNodeCombineXYZ", "ShaderNodeMapping", "ShaderNodeTexImage"))
    link(pick(side, x, y), uv.inputs[0])
    link(pick(top, z, y), uv.inputs[1])
    mp.inputs["Scale"].default_value = (1 / tile,) * 3
    mp.inputs["Rotation"].default_value = (0, 0, math.radians(rot))
    mp.inputs["Location"].default_value = (0.5, 0.5, 0)
    im.image = image
    link(uv.outputs[0], mp.inputs[0])
    link(mp.outputs[0], im.inputs[0])
    link(im.outputs[0], paint)
    return m


def flat(name, color):
    """No shading at all: screens, lamps, flames, signs, everything pinned to the frame."""
    m, nt = _tree(name)
    em, out = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeOutputMaterial")
    em.name = "Paint"
    em.inputs[0].default_value = rgb(color)
    nt.links.new(em.outputs[0], out.inputs[0])
    return m


def ink():
    """The outline material: near-black, front faces culled away, casts no shadow."""
    m = bpy.data.materials.get("ToonInk")
    if not m:
        m = flat("ToonInk", INK)
        m.use_backface_culling = True
        if hasattr(m, "use_backface_culling_shadow"):
            m.use_backface_culling_shadow = True
    return m


def pen():
    """The same near-black for drawn lines (mouths, lids, edges)."""
    return bpy.data.materials.get("ToonPen") or flat("ToonPen", INK)


def color_to(m, color, frame, dur=20):
    """Animate the colour of a mat() or flat() material (metal heating up, a face going green)."""
    n = m.node_tree.nodes["Paint"]
    s = n.inputs[7] if n.type == "MIX" else n.inputs[0]
    s.keyframe_insert("default_value", frame=frame)
    s.default_value = rgb(color)
    s.keyframe_insert("default_value", frame=frame + dur)


# ---------------------------------------------------------------- hand-drawn textures (numpy: nothing to download)
class Canvas:
    """One tile of a drawn texture. Coordinates are fractions of the tile (0..1, y up); whatever leaves one side comes
    back on the other, so it repeats without a seam. Draw on it, then give .image() to tex()."""

    def __init__(self, name, color, size=1024, seed=1):
        self.name, self.n, self.rng = name, size, random.Random(seed)
        self.px = np.empty((size, size, 3), np.float32)
        self.px[:] = _srgb(color)

    def _lay(self, x0, y0, x1, y1, dist, color):
        """Blend in a shape given by its signed distance in pixels (negative = inside), wrapped around the tile."""
        n = self.n
        x0, y0, x1, y1 = math.floor(x0) - 2, math.floor(y0) - 2, math.ceil(x1) + 2, math.ceil(y1) + 2
        gx, gy = np.arange(x0, x1) + 0.5, np.arange(y0, y1) + 0.5
        cov = np.clip(0.5 - dist(gx[None, :], gy[:, None]), 0, 1).astype(np.float32)[..., None]
        col = np.array(_srgb(color), np.float32)
        for ty in range(y0 // n, (y1 - 1) // n + 1):
            for tx in range(x0 // n, (x1 - 1) // n + 1):
                ya, yb, xa, xb = max(y0, ty * n), min(y1, ty * n + n), max(x0, tx * n), min(x1, tx * n + n)
                c = cov[ya - y0:yb - y0, xa - x0:xb - x0]
                part = self.px[ya - ty * n:yb - ty * n, xa - tx * n:xb - tx * n]
                part += (col - part) * c

    def line(self, pts, width, color, wobble=0.0, gap=0.0):
        """Pen line through `pts`. `wobble` shakes the hand, `gap` = chance to lift the pen on a piece of it."""
        r, n, path = self.rng, self.n, []
        for p, q in zip(pts, pts[1:]):
            k = max(1, round(math.dist(p, q) / 0.06)) if wobble or gap else 1
            path += [(p[0] + (q[0] - p[0]) * i / k, p[1] + (q[1] - p[1]) * i / k) for i in range(k)]
        path.append(pts[-1])
        shake = [(r.uniform(-wobble, wobble), r.uniform(-wobble, wobble)) for _ in path]
        if all(abs(b - a - round(b - a)) < 1e-6 for a, b in zip(pts[0], pts[-1])):
            shake[-1] = shake[0]                           # an edge-to-edge line meets itself in the next tile
        path = [((x + dx) * n, (y + dy) * n) for (x, y), (dx, dy) in zip(path, shake)]
        for (ax, ay), (bx, by) in zip(path, path[1:]):
            if r.random() < gap:
                continue
            w = width * n / 2 * (r.uniform(0.82, 1.15) if wobble else 1)
            dx, dy = bx - ax, by - ay
            ll = dx * dx + dy * dy or 1e-9

            def dist(gx, gy):
                t = np.clip(((gx - ax) * dx + (gy - ay) * dy) / ll, 0, 1)
                return np.hypot(gx - ax - t * dx, gy - ay - t * dy) - w
            self._lay(min(ax, bx) - w, min(ay, by) - w, max(ax, bx) + w, max(ay, by) + w, dist, color)
        return self

    def dot(self, x, y, r, color, squash=1.0, rot=0.0):
        """Filled ellipse: half-width r, half-height r * squash."""
        n, a, b, c, s = self.n, r * self.n, r * squash * self.n, math.cos(math.radians(rot)), math.sin(math.radians(rot))
        cx, cy, m = x * n, y * n, max(a, b)

        def dist(gx, gy):
            u, v = (gx - cx) * c + (gy - cy) * s, (gy - cy) * c - (gx - cx) * s
            return (np.hypot(u / a, v / b) - 1) * min(a, b)
        self._lay(cx - m, cy - m, cx + m, cy + m, dist, color)
        return self

    def poly(self, pts, color):
        """Filled polygon."""
        P = [(x * self.n, y * self.n) for x, y in pts]

        def dist(gx, gy):
            d, inside = np.full(np.broadcast(gx, gy).shape, 1e9), np.zeros(np.broadcast(gx, gy).shape, bool)
            for (ax, ay), (bx, by) in zip(P, P[1:] + P[:1]):
                dx, dy = bx - ax, by - ay
                t = np.clip(((gx - ax) * dx + (gy - ay) * dy) / (dx * dx + dy * dy or 1e-9), 0, 1)
                d = np.minimum(d, np.hypot(gx - ax - t * dx, gy - ay - t * dy))
                if ay != by:
                    inside ^= ((ay > gy) != (by > gy)) & (gx < (gy - ay) * dx / dy + ax)
            return np.where(inside, -d, d)
        xs, ys = zip(*P)
        self._lay(min(xs), min(ys), max(xs), max(ys), dist, color)
        return self

    def motif(self, kind, x, y, r, color, rot=0.0):
        """A small ornament of radius r: dot, star, heart, moon, paw, leaf, plus, square (outlined) or curl (wool)."""
        a = math.radians(rot)

        def at(u, v):
            return x + (u * math.cos(a) - v * math.sin(a)) * r, y + (u * math.sin(a) + v * math.cos(a)) * r
        if kind == "star":
            self.poly([at(math.sin(i * math.pi / 5) * q, math.cos(i * math.pi / 5) * q)
                       for i in range(10) for q in ((1.0, 0.5)[i % 2],)], color)
        elif kind == "heart":
            T = [i * math.tau / 40 for i in range(40)]
            self.poly([at(math.sin(t) ** 3, (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)) / 16)
                       for t in T], color)
        elif kind == "moon":
            A = [math.radians(d) for d in range(50, 311, 10)]
            self.poly([at(math.cos(t), math.sin(t)) for t in A] +
                      [at(0.36 + 0.82 * math.cos(t), 0.82 * math.sin(t)) for t in reversed(A)], color)
        elif kind == "leaf":
            S = [i / 10 for i in range(11)]
            self.poly([at(math.sin(math.pi * s) * 0.42, 2 * s - 1) for s in S] +
                      [at(-math.sin(math.pi * s) * 0.42, 2 * s - 1) for s in reversed(S[1:-1])], color)
        elif kind == "paw":
            self.dot(*at(0, -0.25), r * 0.55, color, 0.8, rot)
            for u, v in ((-0.72, 0.2), (-0.27, 0.58), (0.27, 0.58), (0.72, 0.2)):
                self.dot(*at(u, v), r * 0.21, color, 1.3, rot)
        elif kind == "plus":
            self.line([at(-1, 0), at(1, 0)], r * 0.55, color).line([at(0, -1), at(0, 1)], r * 0.55, color)
        elif kind == "square":
            self.line([at(-1, -1), at(1, -1), at(1, 1), at(-1, 1), at(-1, -1)], r * 0.28, color)
        elif kind == "curl":
            self.line([at(math.cos(i * 0.42) * (1 - i / 18), math.sin(i * 0.42) * (1 - i / 18)) for i in range(15)], r * 0.22, color)
        else:
            self.dot(x, y, r, color, 1.35, rot)
        return self

    def image(self):
        im = bpy.data.images.new(self.name, self.n, self.n, alpha=False)
        px = np.ones((self.n, self.n, 4), np.float32)
        px[..., :3] = np.clip(self.px, 0, 1)
        im.pixels.foreach_set(px.ravel())
        im.update()
        im.pack()                                          # travels inside the .blend
        return im


def tiles(name="tiles", color=PAL["floor"], line="#8c989c", mark="#b2c0c2", n=4, seed=3):
    """Floor tiles with wobbly joints and small doodles."""
    c = Canvas(name, color, seed=seed)
    r = c.rng
    for i in range(n):
        for j in range(n):
            for _ in range(5):
                x, y, q = (i + r.uniform(0.12, 0.88)) / n, (j + r.uniform(0.12, 0.88)) / n, r.uniform(0.024, 0.044) / n
                if r.random() < 0.45:
                    c.motif("square", x, y, q, mark, r.uniform(-8, 8))
                else:
                    c.dot(x, y, q, mark, 0.7, r.uniform(-20, 20))
    for i in range(n):
        c.line([(i / n, 0), (i / n, 1)], 0.0032, line, 0.0016)
        c.line([(0, i / n), (1, i / n)], 0.0032, line, 0.0016)
    return c.image()


def planks(name="planks", color=PAL["wood"], grain="#c89a5c", n=4, seed=5):
    """Boards along X with broken grain lines and ink joints."""
    c = Canvas(name, color, seed=seed)
    r, base = c.rng, _srgb(color)
    for j in range(n):
        k = r.uniform(-0.022, 0.022)
        shade = "#" + "".join(f"{int(255 * min(1, max(0, v + k))):02x}" for v in base)
        c.poly([(0, j / n), (1, j / n), (1, (j + 1) / n), (0, (j + 1) / n)], shade)
        for q in range(6):
            y, x = (j + 0.14 + q * 0.145) / n, r.uniform(0, 1)
            c.line([(x, y), (x + r.uniform(0.35, 0.8), y + r.uniform(-0.03, 0.03) / n)], 0.0022, grain, 0.0024, gap=0.15)
    for j in range(n):
        c.line([(0, j / n), (1, j / n)], 0.0045, INK, 0.0014)
    return c.image()


def pattern(name="pattern", color=PAL["wall"], mark="#aac3de", kind="dot", n=5, size=0.018, seed=7):
    """Wallpaper or cloth: rows of a small motif (see Canvas.motif), each a little off, like printed by hand.
    n = motifs per tile side, size = motif radius in tiles. Small and pale for walls, bigger for blankets."""
    c = Canvas(name, color, seed=seed)
    r, rows = c.rng, n + n % 2                             # an even number of rows, so the stagger repeats
    for j in range(rows):
        for i in range(n):
            x, y = (i + 0.25 + 0.5 * (j % 2) + r.uniform(-0.07, 0.07)) / n, (j + 0.5 + r.uniform(-0.09, 0.09)) / rows
            c.motif(kind, x, y, size, mark, r.uniform(-14, 14))
    return c.image()


# ---------------------------------------------------------------- shapes (every one gets its ink outline)
def outline(o, line=1.0, even=False):
    """Ink contour for any mesh (s3d props too): an inside-out shell that shows only around the silhouette.
    `line` = weight: 1 main shapes, 0.5-0.7 small details."""
    o.data.materials.append(ink())
    s = o.modifiers.new("ink", "SOLIDIFY")
    s.thickness, s.offset, s.use_flip_normals, s.use_rim, s.use_even_offset = LINE * line, 1, True, False, even
    s.material_offset = len(o.data.materials) - 1
    o["ink"] = float(line)
    return o


def _finish(o, m, line, smooth=True):
    o.data.materials.clear()
    o.data.materials.append(m)
    if smooth:
        o.data.polygons.foreach_set("use_smooth", np.ones(len(o.data.polygons), bool))
    o.visible_shadow = m.name != "ToonPen"
    return outline(o, line) if line else o


def _object(name, data, loc=(0, 0, 0), rot=(0, 0, 0)):
    o = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(o)
    o.location, o.rotation_euler = loc, [math.radians(a) for a in rot]
    return o


def _baked(o):
    """Real mesh of a metaball / curve / modified object; the source is removed."""
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(o, do_unlink=True)
    return me


def blob(name, parts, m, line=1.0, res=None, melt=True):
    """Soft body: ellipsoids melted into one skin (animals, dough). parts = [(centre, radii[, rot]), ...].
    melt=False keeps them as separate balls with ink between them: smoke, clouds, bushes, curly hair.
    Build a character around the world origin (feet on z = 0, facing -Y), then tie the parts together with pivot()."""
    if not melt:
        bm = bmesh.new()
        for p in parts:
            turn = Euler([math.radians(a) for a in (p[2] if len(p) > 2 else (0, 0, 0))]).to_matrix().to_4x4()
            bmesh.ops.create_uvsphere(bm, u_segments=28, v_segments=14, radius=1.0,
                                      matrix=Matrix.Translation(p[0]) @ turn @ Matrix.Diagonal((*p[1], 1)))
        me = bpy.data.meshes.new(name)
        bm.to_mesh(me)
        bm.free()
        return _finish(_object(name, me), m, line)
    mb = bpy.data.metaballs.new(name)
    mb.resolution = mb.render_resolution = res or max(0.006, min(min(p[1]) for p in parts) / 3.5)
    mb.threshold = 0.35
    for p in parts:
        loc, rad, rot = p[0], p[1], p[2] if len(p) > 2 else (0, 0, 0)
        e, r = mb.elements.new(type="ELLIPSOID"), max(rad)
        e.co, e.radius, e.stiffness = loc, r * 1.47, 3.2   # 1.47: the threshold eats into the radius, measured
        e.size_x, e.size_y, e.size_z = (x / r for x in rad)
        e.rotation = Euler([math.radians(a) for a in rot]).to_quaternion()
    o = _object(name, _baked(_object(name, mb)))
    o.modifiers.new("smooth", "SMOOTH").iterations = 6
    o.modifiers.new("fine", "SUBSURF").levels = 1          # no facets in a close-up
    return _finish(_object(name, _baked(o)), m, line)


def ell(name, loc, radii, m, rot=(0, 0, 0), line=1.0, seg=40):
    """Ellipsoid (balls, noses, tags, kibble)."""
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg // 2, location=loc, rotation=[math.radians(a) for a in rot])
    o = bpy.context.active_object
    o.name, o.scale = name, radii
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return _finish(o, m, line)


def tube(name, pts, radii, m, line=0.9, closed=False, res=10):
    """Tapered tube through points: tails, horns, cables, legs, cups, lampshades. One radius or one per point;
    end with a tiny radius for a pointed tip."""
    radii = [radii] * len(pts) if isinstance(radii, (int, float)) else radii
    if len(radii) != len(pts):
        raise ValueError(f"tube {name!r}: {len(pts)} points but {len(radii)} radii")
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions, cu.bevel_depth, cu.resolution_u, cu.use_fill_caps = "3D", 1.0, res, True
    cu.bevel_resolution = 6 if max(radii) < 0.06 else 14
    sp = cu.splines.new("BEZIER")
    sp.bezier_points.add(len(pts) - 1)
    sp.use_cyclic_u, sp.radius_interpolation = closed, "CARDINAL"
    for b, p, r in zip(sp.bezier_points, pts, radii):
        b.co, b.radius, b.handle_left_type, b.handle_right_type = p, r, "AUTO", "AUTO"
    o = _finish(_object(name, _baked(_object(name, cu))), m, line)
    bm = bmesh.new()                                       # weld the end caps on, or the outline tears there
    bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bm.to_mesh(o.data)
    bm.free()
    o.data.set_sharp_from_angle(angle=math.radians(40))
    return o


def box(name, size, loc, m, bevel=0.015, rot=(0, 0, 0), line=1.0, edges=0.6):
    """Box with an outline and pen lines along its edges (`edges` = their weight, 0 = none)."""
    o = s3d.box(name, size, loc, m, bevel=bevel, rot=[math.radians(a) for a in rot])
    if edges:
        k = bevel * 0.29                                   # where a rounded edge has its ridge
        hx, hy, hz = (s / 2 - k for s in size)
        segs = [((-hx, y, z), (hx, y, z)) for y in (-hy, hy) for z in (-hz, hz)]
        segs += [((x, -hy, z), (x, hy, z)) for x in (-hx, hx) for z in (-hz, hz)]
        segs += [((x, y, -hz), (x, y, hz)) for x in (-hx, hx) for y in (-hy, hy)]
        _pen(name + "_edges", segs, edges, pen()).parent = o
    return outline(o, line, even=True) if line else o


def slab(name, size, loc, m, radius=0.03, rot=(0, 0, 0), line=1.0, edges=0.6):
    """Plate with round corners seen from above: phones, table tops, cards, signs, plates (radius = half the side)."""
    hx, hy, hz = (s / 2 for s in size)
    radius = min(radius, hx, hy)
    ring = [(sx * (hx - radius) + math.cos(a) * radius, sy * (hy - radius) + math.sin(a) * radius)
            for k, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1)))
            for a in (math.pi / 2 * (k + i / 8) for i in range(9))]
    n = len(ring)
    me = bpy.data.meshes.new(name)
    me.from_pydata([(x, y, z) for z in (-hz, hz) for x, y in ring], [],
                   [tuple(reversed(range(n))), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)])
    me.materials.append(m)
    o = _object(name, me, loc, rot)
    if edges:
        _pen(name + "_edges", [[(x, y, z) for x, y in ring + ring[:1]] for z in (-hz, hz)], edges, pen()).parent = o
    return outline(o, line, even=True) if line else o


def plane(name, size, loc, m, rot=(0, 0, 0)):
    """Flat sheet, no outline: floors, walls, sky."""
    x, y = size[0] / 2, size[1] / 2
    me = bpy.data.meshes.new(name)
    me.from_pydata([(-x, -y, 0), (x, -y, 0), (x, y, 0), (-x, y, 0)], [], [(0, 1, 2, 3)])
    me.materials.append(m)
    return _object(name, me, loc, rot)


def cushion(name, size, loc, m, rot=(0, 0, 0), line=1.0, pinch=0.07, seg=36):
    """Pillow: fat in the middle, thin along the seam, sides pulled in, pointy corners. Sofas, bread, sacks too."""
    t = np.sin(np.linspace(-1, 1, seg + 1) * math.pi / 2)  # more points near the seam, where it curves most
    u, v = np.meshgrid(t, t, indexing="ij")
    h = np.sqrt(np.clip((1 - u ** 4) * (1 - v ** 4), 0, 1)) * size[2] / 2
    x, y = u * size[0] / 2 * (1 - pinch * (1 - v ** 2)), v * size[1] / 2 * (1 - pinch * (1 - u ** 2))
    k = seg + 1
    verts = np.concatenate([np.stack([x, y, h], -1).reshape(-1, 3), np.stack([x, y, -h], -1).reshape(-1, 3)])
    rim = {i * k + j for i in range(k) for j in range(k) if i in (0, seg) or j in (0, seg)}
    under = [i if i in rim else i + k * k for i in range(k * k)]                # both sheets share the seam
    quads = [(i * k + j, (i + 1) * k + j, (i + 1) * k + j + 1, i * k + j + 1) for i in range(seg) for j in range(seg)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts.tolist(), [], quads + [tuple(under[i] for i in reversed(q)) for q in quads])
    me.validate()
    return _finish(_object(name, me, loc, rot), m, line)


def pivot(name, parts, at=(0, 0, 0)):
    """Parent `parts` to an empty standing at `at`: the point they move, turn and swell around (feet, neck, a lid's edge).
    s3d.group() takes the middle of the parts instead, which sinks things that should stand on something."""
    e = _object(name, None, at)
    bpy.context.view_layer.update()
    for o in parts:
        o.parent, o.matrix_parent_inverse = e, e.matrix_world.inverted()
    return e


# ---------------------------------------------------------------- pen lines
def _pen(name, lines, weight, m, width=None, taper=None):
    """Curve object made of polylines. Without `width` it is ink: fit_ink() keeps it `weight` lines wide."""
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions, cu.bevel_resolution, cu.use_fill_caps = "3D", 2, True
    cu.bevel_depth = (width or LINE * weight) / 2
    for pts in lines:
        sp = cu.splines.new("POLY")
        sp.points.add(len(pts) - 1)
        for i, (sp_p, p) in enumerate(zip(sp.points, pts)):
            sp_p.co = (*p, 1)
            if taper:
                a, b, c = taper
                t = i / (len(pts) - 1)
                sp_p.radius = b + (a - b) * max(0, 1 - 3 * t) + (c - b) * max(0, 3 * t - 2)
    cu.materials.append(m)
    o = _object(name, cu)
    o.visible_shadow = False
    if not width:
        o["pen"] = float(weight)
    return o


def _spline(pts, n):
    """n points of a smooth curve through pts (Catmull-Rom)."""
    P = [Vector(p) for p in pts]
    if len(P) == 2:
        return [P[0].lerp(P[1], i / (n - 1)) for i in range(n)]
    P = [2 * P[0] - P[1]] + P + [2 * P[-1] - P[-2]]
    out = []
    for i in range(n):
        s = i / (n - 1) * (len(P) - 3)
        k = min(int(s), len(P) - 4)
        t, (a, b, c, d) = s - k, P[k:k + 4]
        out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    return out


def snap(on, p):
    """Nearest point of a mesh's own skin (without its outline shell) and the normal there, in the object's space."""
    bpy.context.view_layer.update()
    me = on.data
    tree = BVHTree.FromPolygons([v.co for v in me.vertices], [f.vertices for f in me.polygons])
    q, n, _, _ = tree.find_nearest(on.matrix_world.inverted() @ Vector(p))
    return q, n


def stroke(name, on, pts, m=None, width=None, line=0.8, taper=(0.35, 1.0, 0.35), lift=None):
    """A line drawn ON an object: mouth, closed eyelid, toes, folds in cloth. Rough scene coordinates are enough, the
    points snap to the surface. Ink by default; with m= and width= (metres) it is a painted stripe (tabby fur)."""
    lift = lift if lift is not None else (-0.36 if width else 0.2)          # paint lies in the skin, ink on top of it
    bpy.context.view_layer.update()
    me, inv = on.data, on.matrix_world.inverted()
    tree = BVHTree.FromPolygons([v.co for v in me.vertices], [f.vertices for f in me.polygons])
    out = []
    for p in _spline(pts, max(9, 6 * (len(pts) - 1) + 1)):
        q, n, _, _ = tree.find_nearest(inv @ p)
        out.append(q + n * (width or LINE * line) * lift)
    o = _pen(name, [out], line, m or pen(), width, taper)
    o.parent = on
    return o


# ---------------------------------------------------------------- acting
class Eyes:
    """Cartoon eyes that swap like replacement animation: "open", "shut", "wide" (shock), "glad" (happy arcs).
    `spots` = rough eye positions on the head mesh `on`; everything snaps to it and follows it."""

    def __init__(self, on, spots, size=0.045, color=PAL["dark"], white=PAL["cream"], start="open"):
        dark, light = mat("EyeDark", color, 0.85), flat("EyeLight", white)
        self.sets = {"open": [], "shut": [], "wide": [], "glad": []}
        self.frames = []
        for i, p in enumerate(spots):
            q, n = snap(on, p)
            face = n.to_track_quat("-Y", "Z").to_matrix().to_4x4()

            def put(o, u=0.0, w=0.0, out=0.0, turn=face, base=q):       # u right, w up, out of the head (eye sizes)
                o.parent = on
                o.matrix_parent_inverse = Matrix.Identity(4)
                o.matrix_basis = Matrix.Translation(base) @ turn @ Matrix.Translation(Vector((u, -out, w)) * size)
                return o
            s = size
            self.sets["open"] += [put(ell(f"Eye{i}", (0, 0, 0), (s * 0.82, s * 0.42, s), dark, line=0.5, seg=28)),
                                  put(ell(f"Glint{i}", (0, 0, 0), (s * 0.27, s * 0.12, s * 0.30), light, line=0, seg=16), -0.26, 0.38, 0.40)]
            self.sets["wide"] += [put(ell(f"White{i}", (0, 0, 0), (s * 1.18, s * 0.45, s * 1.38), light, line=0.7, seg=32), 0, 0.15),
                                  put(ell(f"Pupil{i}", (0, 0, 0), (s * 0.34, s * 0.16, s * 0.40), dark, line=0, seg=20), 0, 0.15, 0.42)]
            m = Matrix.Translation(q) @ face
            for key, dip in (("shut", -0.42), ("glad", 0.55)):
                pts = [on.matrix_world @ (m @ Vector((x * s, -0.4 * s, dip * s * (1 - x * x)))) for x in (-1, -0.5, 0, 0.5, 1)]
                self.sets[key].append(stroke(f"Lid{i}_{key}", on, pts, line=1.1, lift=0.4, taper=(0.5, 1.0, 0.5)))
        self.rest = {o: o.scale.copy() for g in self.sets.values() for o in g}
        self.set(1, start)

    def set(self, frame, state):
        """Swap the eyes on this frame (instantly, like a drawn cartoon)."""
        self.frames = [x for x in self.frames if x[0] != frame] + [(frame, state)]
        for key, objs in self.sets.items():
            for o in objs:
                o.scale = self.rest[o] if key == state else (1e-4,) * 3
                o.keyframe_insert("scale", frame=frame)
                for fc in s3d.fcurves(o):
                    if fc.data_path == "scale":
                        for k in fc.keyframe_points:
                            k.interpolation = "CONSTANT"
        return self

    def blink(self, *frames):
        """Three frames shut, then back to what they were."""
        for f in frames:
            before = [s for g, s in sorted(self.frames) if g <= f] or ["open"]
            self.set(f, "shut").set(f + 3, before[-1])
        return self


def breathe(o, start, end, amount=0.035, period=70):
    """Slow swelling from the object's origin (characters: feet at z = 0). Sleep: period 80, awake: 55, panic: 16."""
    s = o.scale.copy()
    f, up = start, False
    while f <= end + period:
        o.scale = (s.x * (1 + amount * 0.4 * up), s.y * (1 + amount * 0.4 * up), s.z * (1 + amount * up))
        o.keyframe_insert("scale", frame=round(f))
        f, up = f + period / 2, not up
    o.scale = s
    _soft(o, "scale", start, end + period)


def sway(o, start, end, deg=12, period=26, axis="Z"):
    """Swing around the object's origin: wagging tail, hanging lamp, twitching ear (deg=25, period=6, 12 frames)."""
    i, base, f, k = "XYZ".index(axis), o.rotation_euler["XYZ".index(axis)], start, 0
    while f < end:
        o.rotation_euler[i] = base + math.radians(deg) * (0, 1, 0, -1)[k % 4]
        o.keyframe_insert("rotation_euler", index=i, frame=round(f))
        f, k = f + period / 4, k + 1
    o.rotation_euler[i] = base
    o.keyframe_insert("rotation_euler", index=i, frame=end)
    _soft(o, "rotation_euler", start, end)


def _soft(o, path, start, end):
    for fc in s3d.fcurves(o):
        if fc.data_path == path:
            for k in fc.keyframe_points:
                if start - 1 <= k.co.x <= end + 1:
                    k.interpolation, k.easing = "SINE", "EASE_IN_OUT"


# ---------------------------------------------------------------- camera
def shot(name, start, end, path, lens=46, ease="LINEAR"):
    """One camera from `start` to `end`, bound to the timeline (the next shot = a hard cut). path = [(camera, look at),
    ...] spread evenly over the shot, or [(frame, camera, look at), ...]. Give at least two: the camera always moves."""
    sc = bpy.context.scene
    cd = bpy.data.cameras.new(name)
    cd.lens, cd.clip_start, cd.clip_end = lens, 0.02, 200
    cam, aim = _object(name, cd), _object(name + "_aim", None)
    c = cam.constraints.new("TRACK_TO")
    c.target, c.track_axis, c.up_axis = aim, "TRACK_NEGATIVE_Z", "UP_Y"
    for k, p in enumerate(path):
        f = p[0] if len(p) == 3 else round(start + (end - start) * k / max(1, len(path) - 1))
        cam.location, aim.location = p[-2], p[-1]
        cam.keyframe_insert("location", frame=f)
        aim.keyframe_insert("location", frame=f)
    for o in (cam, aim):
        for fc in s3d.fcurves(o):
            for k in fc.keyframe_points:
                k.interpolation = ease if len(path) == 2 else "BEZIER"
                k.handle_left_type = k.handle_right_type = "AUTO_CLAMPED"
    sc.timeline_markers.new(name, frame=start).camera = cam
    if not _shots:
        sc.camera = cam
    _shots.append({"name": name, "start": start, "end": end, "cam": cam, "aim": aim, "moves": len(path) > 1})
    return cam


def bump(cam, frame, amp=0.03, dur=12):
    """Short camera shake on an impact (a slam, a bang)."""
    for i, fc in enumerate(c for c in s3d.fcurves(cam) if c.data_path == "location"):
        n = fc.modifiers.new("NOISE")
        n.strength, n.scale, n.phase = amp * 2, 2.2, 7.3 * (i + 1)
        n.use_restricted_range, n.frame_start, n.frame_end, n.blend_in, n.blend_out = True, frame, frame + dur, 1, dur * 0.7


def _shot_at(frame):
    hit = [s for s in _shots if s["start"] <= frame <= s["end"]]
    if not hit:
        raise SystemExit(f"toon: no shot covers frame {frame}; call shot() before badge()/callout()")
    return hit[-1]


def _window(cam, depth):
    """Width and height of what the camera sees at `depth` metres."""
    r = bpy.context.scene.render
    long = depth * cam.data.sensor_width / cam.data.lens
    k = max(r.resolution_x, r.resolution_y)
    return long * r.resolution_x / k, long * r.resolution_y / k


def show(o, *spans):
    """Render an object (with its children) only in these (first, last) frame spans: set changes behind a hard cut."""
    for x in [o] + list(o.children_recursive):
        for f, hidden in [(0, True)] + [k for a, b in spans for k in ((a, False), (b + 1, True))]:
            x.hide_render = hidden
            x.keyframe_insert("hide_render", frame=f)
        x.hide_render = False
    return o


# ---------------------------------------------------------------- things pinned to the frame
def pin(o, frame, at=(0.5, 0.4), size=0.2, depth=0.6):
    """Hang an object (or group) in front of the camera of the shot at `frame`. at = place in the picture (0..1 from the
    top left), size = its unit length as a fraction of the frame width."""
    cam = _shot_at(frame)["cam"]
    w, h = _window(cam, depth)
    o.parent, o.matrix_parent_inverse = cam, Matrix.Identity(4)
    o.location = ((at[0] - 0.5) * w, (0.5 - at[1]) * h, -depth)
    o.scale = (size * w,) * 3
    for x in [o] + list(o.children_recursive):
        x.visible_shadow = False
        x["pinned"] = 1
    return o


def _shape(name, pts, z, m, parent):
    """Flat polygon in the XY plane of a pinned group."""
    me = bpy.data.meshes.new(name)
    me.from_pydata([(x, y, z) for x, y in pts], [], [tuple(range(len(pts)))])
    me.materials.append(m)
    o = _object(name, me)
    o.parent = parent
    return o


def _bar(p, q, w):
    """Outline of a round-ended bar from p to q."""
    a = math.atan2(q[1] - p[1], q[0] - p[0])
    arc = [math.radians(d) for d in range(-90, 91, 15)]
    return [(q[0] + math.cos(a + t) * w / 2, q[1] + math.sin(a + t) * w / 2) for t in arc] + \
           [(p[0] - math.cos(a + t) * w / 2, p[1] - math.sin(a + t) * w / 2) for t in arc]


def _until(frame, hold):
    end = _shot_at(frame)["end"]
    return min(end, frame + hold) if hold else end


def badge(kind, frame, at=(0.76, 0.25), size=0.24, hold=None, sfx=True):
    """The verdict: "no" = red disc with a cross, stamped on; "yes" = green disc with a check, popped in.
    Lands on `frame`, stays to the end of the shot (or `hold` frames), brings its own sound cue."""
    g = _object("Badge_" + kind, None)
    disc = [(math.cos(i * math.tau / 64), math.sin(i * math.tau / 64)) for i in range(64)]
    _shape("rim", [(x * 0.5, y * 0.5) for x, y in disc], 0.0, pen(), g)
    _shape("disc", [(x * 0.445, y * 0.445) for x, y in disc], 0.002, flat("Badge_" + kind, PAL["red" if kind == "no" else "green"]), g)
    white = flat("BadgeWhite", PAL["white"])
    bars = [((-0.17, -0.17), (0.17, 0.17)), ((-0.17, 0.17), (0.17, -0.17))] if kind == "no" else \
           [((-0.21, -0.01), (-0.06, -0.17)), ((-0.06, -0.17), (0.21, 0.16))]
    for i, (p, q) in enumerate(bars):
        _shape(f"bar{i}", _bar(p, q, 0.125), 0.004 + i * 0.0005, white, g)
    pin(g, frame, at, size)
    s, last = g.scale.copy(), _until(frame, hold)
    steps = ((-4, 2.1), (0, 0.9), (3, 1.05), (6, 1.0)) if kind == "no" else ((-5, 0.0), (0, 1.22), (4, 0.94), (7, 1.0))
    for df, k in steps:
        g.scale = s * max(k, 1e-3)
        g.keyframe_insert("scale", frame=frame + df)
    g.scale = s
    s3d._hide_before(g, frame + steps[0][0])
    if last < _shot_at(frame)["end"]:
        s3d.shrink_out(g, last - 6, dur=6)
    else:
        s3d.hide_at(g, last + 1)
    if sfx and kind == "no":
        s3d.marker("thud", frame, prompt="short soft wrong-answer buzz with a rubber stamp thump, cartoon, dry, no music", gain=-3)
    elif sfx:
        s3d.marker("ding", frame, gain=-4)
    _pins.append({"what": f"badge {kind}", "frame": frame, "at": at, "half": (size / 2, size / 2)})
    return g


def _in_fredoka(text):
    """Fredoka draws Western European letters only: no Cyrillic, Polish, Czech or Turkish ones."""
    return all(" " <= c <= "~" or "\xa0" <= c <= "\xff" or c in "\nıŁłŒœŠšŸŽž–—‘’“”…•€" for c in text)


def callout(text, frame, at=(0.3, 0.3), arrow=None, hold=None, color=PAL["yellow"], size=0.085, tilt=-4, sfx=True):
    """One or two words in fat letters with an ink outline, popped in on `frame`. arrow=(x, y): a bent arrow from the
    text to that place in the picture. size = letter height as a fraction of the frame width."""
    g = _object("Callout_" + text, None)
    paint = flat("Callout_" + color.lstrip("#"), color)
    ring = [(math.cos(i * math.tau / 16) * 0.11, math.sin(i * math.tau / 16) * 0.11) for i in range(16)]
    for z, m, spots in ((0.0, pen(), ring), (0.012, paint, [(0, 0)])):      # the outline = copies pushed out in a circle
        cu = bpy.data.curves.new(text, "FONT")
        cu.body, cu.align_x, cu.align_y, cu.space_line = text, "CENTER", "CENTER", 0.85
        if _in_fredoka(text) and os.path.exists(FONT):
            cu.font = bpy.data.fonts.load(FONT, check_existing=True)
        else:                                              # Blender's own font knows every alphabet but is thinner
            cu.offset = 0.02
        cu.materials.append(m)
        for x, y in spots:
            o = _object("text", cu, (x, y, z), (0, 0, tilt))
            o.parent = g
    bpy.context.view_layer.update()
    wide, high = o.dimensions.x / 2, o.dimensions.y / 2                     # half the text, in letter heights
    pin(g, frame, at, size)
    if arrow:
        cam = _shot_at(frame)["cam"]
        w, h = _window(cam, 0.6)
        tip = Vector(((arrow[0] - at[0]) * w, (at[1] - arrow[1]) * h)) / g.scale.x        # in letter heights
        a = Vector((max(-wide, min(wide, tip.x)), math.copysign(high + 0.35, tip.y)))
        side = Vector((-(tip - a).y, (tip - a).x)).normalized() * (tip - a).length * (0.16 if tip.x >= 0 else -0.16)
        shaft = [(1 - t) ** 2 * a + 2 * t * (1 - t) * ((a + tip) / 2 + side) + t * t * tip for t in [i / 12 for i in range(13)]]
        d = (shaft[-1] - shaft[-3]).normalized()
        wings = [tip - Matrix.Rotation(math.radians(r), 2) @ d * 0.62 for r in (38, -38)]
        lines = [[(*p, 0) for p in shaft], [(*wings[0], 0), (*tip, 0), (*wings[1], 0)]]
        for z, m, wd in ((-0.02, pen(), 0.30), (0.008, paint, 0.13)):
            o = _pen("arrow", lines, 1, m, width=wd)
            o.parent, o.location.z, o.scale.z, o.visible_shadow, o["pinned"] = g, z, 0.05, False, 1
    last = _until(frame, hold)
    s3d.pop_in(g, frame, dur=8, sfx=None)
    if last < _shot_at(frame)["end"]:
        s3d.shrink_out(g, last - 6, dur=6)
    else:
        s3d.hide_at(g, last + 1)
    if sfx:
        s3d.marker("pop", frame, gain=-4)
    _pins.append({"what": f"callout {text!r}", "frame": frame, "at": at, "half": ((wide + 0.11) * size, (high + 0.11) * size)})
    return g


# ---------------------------------------------------------------- finishing
def _full_scale(o, start, end, memo):
    """The largest world scale an object reaches in a shot: it may pop in, swell or be swapped between two samples."""
    if o not in memo:
        curves = [fc for fc in s3d.fcurves(o) if fc.data_path == "scale"]
        best, own = 0.0, list(o.scale)
        for f in {start, end} | {k.co.x for fc in curves for k in fc.keyframe_points if start < k.co.x < end}:
            for fc in curves:
                own[fc.array_index] = fc.evaluate(f)
            best = max(best, sum(abs(x) for x in own) / 3)
        inv = sum(o.matrix_parent_inverse.to_scale()) / 3 if o.parent else 1.0
        memo[o] = best * abs(inv) * _full_scale(o.parent, start, end, memo)
    return memo[o]


def fit_ink(px=6.0, falloff=0.35):
    """Call it last, when every object and shot exists. Sets the outline and pen width of each object for each shot, so
    a close-up and a wide have the same line on screen (`px` at 1080x1920). Things behind the subject get a slightly
    thinner line, things in front a thicker one (`falloff`, 0 = none)."""
    sc = bpy.context.scene
    k = max(sc.render.resolution_x, sc.render.resolution_y)
    objs = [o for o in sc.objects if ("ink" in o or "pen" in o) and "pinned" not in o]
    for s in _shots:
        n = max(1, min(3, round((s["end"] - s["start"]) / 30)))
        frames = [round(s["start"] + (s["end"] - s["start"]) * i / n) for i in range(n + 1)]
        seen, sizes = [], {None: 1.0}
        for f in frames:
            sc.frame_set(f)
            eye = s["cam"].matrix_world.translation.copy()
            focus = max(0.05, (s["aim"].matrix_world.translation - eye).length)
            row = {}
            for o in objs:
                mid = o.matrix_world @ (sum((Vector(c) for c in o.bound_box), Vector()) / 8)
                row[o] = max(0.05, (mid - eye).length)
            seen.append((f, focus, row))
        for o in objs:
            scale = _full_scale(o, s["start"], s["end"], sizes)
            if scale < 0.02:                               # shrunk to nothing for the whole shot
                continue
            for f, focus, row in seen:
                d = row[o]
                width = px / k * d * s["cam"].data.sensor_width / s["cam"].data.lens
                width *= min(1.35, max(0.6, (focus / d) ** falloff)) / scale
                if "ink" in o:
                    o.modifiers["ink"].thickness = width * o["ink"]
                    o.keyframe_insert('modifiers["ink"].thickness', frame=f)
                else:
                    o.data.bevel_depth = width * o["pen"] / 2
                    o.data.keyframe_insert("bevel_depth", frame=f)
    for o in objs:
        for fc in s3d.fcurves(o if "ink" in o else o.data):
            if fc.data_path.endswith(("thickness", "bevel_depth")):
                for kp in fc.keyframe_points:
                    kp.interpolation = "LINEAR"
    sc.frame_set(sc.frame_start)


def check():
    """What s3d.check_scene() can't know about this look. Pass it on: s3d.render_mp4(..., qa=toon.check())."""
    sc, probs = bpy.context.scene, []
    if "EEVEE" not in sc.render.engine:
        probs.append(f"render engine is {sc.render.engine}: toon paint (Shader to RGB) is black outside EEVEE")
    at = sc.frame_start
    for s in sorted(_shots, key=lambda s: s["start"]):
        if s["start"] > at:
            probs.append(f"no shot covers frames {at}-{s['start'] - 1}")
        if not s["moves"]:
            probs.append(f"shot {s['name']!r} has a frozen camera: give shot() two or more positions")
        at = max(at, s["end"] + 1)
    if at <= sc.frame_end:
        probs.append(f"no shot covers frames {at}-{sc.frame_end}")
    for p in _pins:
        (x, y), (w, h) = p["at"], p["half"]
        h *= sc.render.resolution_x / sc.render.resolution_y
        if x - w < 0.03 or x + w > 0.97 or y - h < 0.06 or y + h > 0.67:
            probs.append(f"{p['what']} at frame {p['frame']} leaves the safe area (x 0.03-0.97, y 0.06-0.67: "
                         f"captions start below)")
    return probs
