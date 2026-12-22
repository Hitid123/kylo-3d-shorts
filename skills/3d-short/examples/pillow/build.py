"""Example "Never do X" short in the cartoon look: "Never charge your phone under your pillow."

  blender --background --python build.py -- <workdir> [preview|half|full]
<workdir> needs beats.json (beats.py). Output: render.mp4 + render.sfx.json, or preview/f####.png.

How it is told:
  * the wrong way first, with a red cross; the reason in a cutaway; what it leads to; the right way with a green check;
  * a sleeping cat carries the feelings: she sleeps through the mistake, panics at the smoke, sleeps again at the end;
  * a new shot every 2-5 s, the camera drifts in every one of them, each action lands on the word that names it.
Facts in script.txt: Apple, "Important safety information for iPhone" (not under a pillow while it charges); fire
services (Dublin, Seattle, Petawawa): heat gets trapped in bedding, charge on a hard, flat surface.
"""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def _find_scripts(here):
    """The plugin's scripts folder, wherever this build.py was copied to (a project folder, the example itself)."""
    import glob
    for c in (os.environ.get("KYLO_SCRIPTS", ""), os.path.join(here, "..", "..", "scripts"), os.path.join(here, "scripts")):
        if c and os.path.exists(os.path.join(c, "toon.py")):
            return os.path.abspath(c)
    hits = sorted(glob.glob(os.path.expanduser("~/.claude/plugins/cache/*/kylo-3d-shorts/*/skills/3d-short/scripts/toon.py")),
                  key=lambda p: [int(x) if x.isdigit() else 0 for x in p.split(os.sep)[-5].split(".")])
    if hits:
        return os.path.dirname(hits[-1])
    raise SystemExit("set KYLO_SCRIPTS=<plugin>/skills/3d-short/scripts (version 1.4 or newer: it needs toon.py)")


sys.path.insert(0, _find_scripts(HERE))
import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402
import s3d  # noqa: E402
import toon  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:]
WORK = os.path.abspath(argv[0])
MODE = argv[1] if len(argv) > 1 else "full"
B = s3d.load_beats(os.path.join(WORK, "beats.json"))
END = B[-1]["fe"] + 24
W = lambda i, word=None, off=0: s3d.when(B, i, word, off)  # noqa: E731

toon.new_toon(seconds=END / 30, backdrop="#cbc6ef")
sc = bpy.context.scene
sc.frame_end = END

# ---------------------------------------------------------------- paint: lavender room, mint pillow, ginger cat
WOOD = toon.tex("Wood", toon.planks("wood", "#ecc58a", "#d0a262"), tile=0.95)
SHEET, WHITE = toon.mat("Sheet", "#fbeee2", 0.84), toon.mat("White", "#fffdf6", 0.86)
MINT = toon.mat("Mint", "#b9e4d8", 0.80)
STUFFING = toon.tex("Stuffing", toon.pattern("stuffing", "#fdf3df", "#e2cfa8", "curl", n=4, size=0.065), tile=0.34, dark=0.96)
FUR, FUR2 = toon.mat("Fur", "#eda055"), toon.mat("Stripe", "#cd7a33")
CREAM, PINK = toon.mat("Cream", "#fdebd2", 0.82), toon.mat("Pink", "#ee8f8f")
YELLOW, HOT, FIRE = toon.flat("Lamp", "#ffe08a"), toon.flat("Heat", "#ff8a3c"), toon.flat("Fire", "#ff7a2e")
SMOKE = toon.mat("Smoke", "#dcd8e8", 0.84)

# ---------------------------------------------------------------- the room
toon.plane("Wall", (8, 4), (0, 2.36, 2.0), toon.tex("Wall", toon.pattern("wall", "#cbc6ef", "#b4ade6", "star", size=0.022), tile=1.5), rot=(90, 0, 0))
toon.plane("Floor", (8, 7), (0, -1.1, 0), toon.tex("Floor", toon.planks("floor", "#e6d3bd", "#cfb799"), tile=1.4, rot=90))
toon.box("Baseboard", (8, 0.05, 0.16), (0, 2.33, 0.08), WHITE)
toon.box("Headboard", (2.2, 0.09, 1.2), (0, 2.27, 0.62), WOOD, bevel=0.04)
toon.box("BedFrame", (2.16, 2.2, 0.2), (0, 1.13, 0.2), WOOD)
toon.box("Mattress", (2.06, 2.12, 0.3), (0, 1.13, 0.41), SHEET, bevel=0.06)                     # top at z = 0.56
toon.box("Blanket", (2.12, 1.1, 0.36), (0, 0.6, 0.42), toon.tex("Blanket", toon.pattern("blanket", "#8fa8ea", "#e8edfd", "moon", n=3, size=0.055), tile=0.8), bevel=0.06)
toon.box("Fold", (2.13, 0.2, 0.05), (0, 1.1, 0.605), SHEET, bevel=0.02)
toon.box("Stand", (0.62, 0.52, 0.58), (1.46, 1.98, 0.31), WOOD, bevel=0.02)                        # nightstand, top at 0.64
toon.slab("StandTop", (0.70, 0.60, 0.04), (1.46, 1.97, 0.62), WOOD, radius=0.05)
toon.box("Drawer", (0.50, 0.03, 0.2), (1.46, 1.71, 0.45), WOOD, bevel=0.01)
toon.ell("Knob", (1.46, 1.68, 0.45), (0.022, 0.02, 0.022), WHITE, line=0.7)
toon.tube("LampPole", [(1.66, 2.12, 0.64), (1.66, 2.12, 0.9)], 0.016, WHITE)
toon.ell("LampFoot", (1.66, 2.12, 0.65), (0.075, 0.075, 0.022), WHITE)
toon.tube("LampShade", [(1.66, 2.12, 0.86), (1.66, 2.12, 1.08)], [0.15, 0.09], YELLOW)
NIGHT = toon.flat("Night", "#7486cf")
toon.box("Window", (0.92, 0.08, 0.92), (-0.42, 2.34, 1.80), WHITE)
toon.box("Glass", (0.78, 0.02, 0.78), (-0.42, 2.295, 1.80), NIGHT, bevel=0, line=0.7, edges=0)
toon.ell("Moon", (-0.60, 2.28, 1.93), (0.10, 0.006, 0.10), YELLOW, line=0.6)
toon.ell("MoonBite", (-0.565, 2.274, 1.955), (0.085, 0.006, 0.085), NIGHT, line=0)
for x, z, r in ((-0.27, 2.03, 0.012), (-0.18, 1.86, 0.008), (-0.34, 1.62, 0.009), (-0.66, 1.62, 0.010), (-0.14, 1.60, 0.012)):
    toon.ell("Star", (x, 2.28, z), (r, 0.004, r), YELLOW, line=0)
toon.box("BarV", (0.05, 0.05, 0.8), (-0.42, 2.28, 1.80), WHITE, bevel=0.008, line=0.7)
toon.box("BarH", (0.8, 0.05, 0.05), (-0.42, 2.28, 1.80), WHITE, bevel=0.008, line=0.7)
toon.box("Sill", (1.06, 0.16, 0.05), (-0.42, 2.29, 1.33), WHITE)
toon.box("PictureFrame", (0.62, 0.05, 0.5), (0.62, 2.33, 1.72), WOOD)
toon.box("Picture", (0.5, 0.02, 0.38), (0.62, 2.30, 1.72), toon.mat("PictureBlue", "#cfeaf5", 0.9), bevel=0, line=0.6, edges=0)
toon.ell("Fish", (0.60, 2.285, 1.72), (0.12, 0.008, 0.06), toon.flat("FishRed", "#f2806a"), line=0.6)
toon.tube("FishTail", [(0.70, 2.285, 1.72), (0.79, 2.285, 1.72)], [0.012, 0.055], bpy.data.materials["FishRed"], line=0.6)
toon.ell("FishEye", (0.53, 2.276, 1.735), (0.010, 0.004, 0.010), toon.pen(), line=0)

# ---------------------------------------------------------------- pillow, and its cut-open twin for the inside view
PILLOW, SIZE = Vector((0, 1.68, 0.675)), (1.04, 0.66, 0.26)
pillow = toon.cushion("Pillow", SIZE, PILLOW, MINT)
for sx, sy, a in ((1, -1, 0.9), (1, -1, 0.35), (-1, -1, 0.9), (-1, -1, 0.35), (1, 1, 0.6), (-1, 1, 0.6)):   # folds run in from the corners
    toon.stroke("Fold", pillow, [(sx * (0.50 - t), PILLOW.y + sy * (0.315 - t * a), PILLOW.z + 0.02 + t) for t in (0.0, 0.04, 0.09, 0.13)],
                line=0.6, taper=(1, 0.8, 0.15))


def cut_open(o, name, y, inside):
    """Copy of a mesh with everything in front of the plane y = const sliced off and the cut face painted `inside`."""
    c = o.copy()
    c.data = o.data.copy()
    c.name = name
    sc.collection.objects.link(c)
    c.data.materials.clear()
    for m in (o.data.materials[0], inside, toon.ink()):
        c.data.materials.append(m)
    c.modifiers["ink"].material_offset = 2
    bm = bmesh.new()
    bm.from_mesh(c.data)
    cut = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, y - o.location.y, 0),
                                 plane_no=(0, -1, 0), clear_outer=True)["geom_cut"]
    face = bmesh.ops.contextual_create(bm, geom=[e for e in cut if isinstance(e, bmesh.types.BMEdge)])["faces"]
    for f in face:
        f.material_index, f.smooth = 1, False
    bm.to_mesh(c.data)
    bm.free()
    return c


CUT_Y = PILLOW.y - 0.02
half = cut_open(pillow, "PillowCut", CUT_Y, STUFFING)


# ---------------------------------------------------------------- the phone (three copies: bed, inside view, table)
def phone(name, loc, turn=0, plug=True):
    """Phone lying on its back with a battery on the screen; returns (group, {part: paint})."""
    paint = {"body": toon.mat(name + "Body", "#4a5482", 0.75), "screen": toon.flat(name + "Screen", "#c9f3dd"),
             "level": toon.flat(name + "Level", "#4fae62")}
    parts = [toon.slab(name, (0.36, 0.18, 0.028), (0, 0, 0.014), paint["body"], radius=0.032),
             toon.slab(name + "_screen", (0.325, 0.146, 0.001), (0, 0, 0.0283), paint["screen"], radius=0.02, line=0, edges=0.4),
             toon.slab(name + "_case", (0.150, 0.080, 0.001), (0, 0, 0.0289), toon.pen(), radius=0.016, line=0, edges=0),
             toon.slab(name + "_cap", (0.022, 0.034, 0.001), (0.078, 0, 0.0289), toon.pen(), radius=0.008, line=0, edges=0),
             toon.slab(name + "_empty", (0.136, 0.066, 0.001), (0, 0, 0.0293), WHITE, radius=0.010, line=0, edges=0),
             toon.slab(name + "_level", (0.076, 0.054, 0.001), (-0.024, 0, 0.0297), paint["level"], radius=0.006, line=0, edges=0)]
    if plug:
        parts.append(toon.box(name + "_plug", (0.045, 0.036, 0.018), (0.199, 0, 0.014), WHITE, bevel=0.005, line=0.6, edges=0.4))
    g = toon.pivot(name, parts)
    g.location, g.rotation_euler.z = loc, math.radians(turn)
    return g, paint


def cable(name, pts, parent=None):
    c = toon.tube(name, pts, 0.0075, WHITE, line=0.7)
    c.parent = parent


bed_phone, _ = phone("Phone", (0.54, 1.51, 0.56))
cable("Cable", [(0.22, 0, 0.014), (0.32, 0.03, 0.012), (0.43, -0.02, 0.012), (0.505, 0.0, 0.0), (0.52, 0.0, -0.2)], bed_phone)
hot_phone, hot = phone("PhoneHot", (0, CUT_Y - 0.055, 0.56))
cable("CableHot", [(0.22, 0, 0.014), (0.5, -0.03, 0.012), (0.8, 0.0, 0.012), (1.05, 0.0, 0.0), (1.07, 0.0, -0.2)], hot_phone)
SAFE = Vector((1.36, 1.90, 0.64))                                          # on the table its cable is already waiting
safe_phone, _ = phone("PhoneSafe", SAFE, turn=70, plug=False)
toon.box("SafePlug", (0.045, 0.036, 0.018), (SAFE.x + 0.068, SAFE.y + 0.187, 0.654), WHITE, bevel=0.005, rot=(0, 0, 70), line=0.6, edges=0.4)
cable("SafeCable", [(SAFE.x + 0.074, SAFE.y + 0.205, 0.654), (1.46, 2.20, 0.650), (1.47, 2.28, 0.63), (1.47, 2.31, 0.40)])


# ---------------------------------------------------------------- the cat (built at the origin, facing -Y, then moved)
def build_cat():
    body = toon.blob("CatBody", [((0, 0.14, 0.165), (0.215, 0.33, 0.185)), ((0.14, 0.30, 0.12), (0.11, 0.17, 0.13)),
                                 ((-0.14, 0.30, 0.12), (0.11, 0.17, 0.13)), ((0, -0.10, 0.145), (0.17, 0.16, 0.145))], FUR)
    for k, y in enumerate((0.02, 0.15, 0.28, 0.40)):
        toon.stroke(f"Back{k}", body, [(-0.15, y + 0.03, 0.30), (0, y, 0.40), (0.15, y + 0.03, 0.30)], FUR2, width=0.042)
    paws = [toon.blob(f"CatPaw{s}", [((s * 0.085, -0.275, 0.045), (0.06, 0.09, 0.046))], FUR) for s in (1, -1)]
    for s, p in zip((1, -1), paws):
        for k in (-1, 1):
            toon.stroke("Toe", p, [(s * 0.085 + k * 0.02, -0.35, 0.065), (s * 0.085 + k * 0.022, -0.37, 0.03)], line=0.6)
    tail = toon.tube("CatTail", [(0, 0, 0), (0.17, -0.02, -0.02), (0.29, -0.16, -0.03), (0.30, -0.36, -0.03), (0.22, -0.52, -0.02), (0.12, -0.58, -0.02)],
                     [0.055, 0.056, 0.055, 0.052, 0.046, 0.012], FUR)
    tail.location = (0.02, 0.44, 0.085)
    skull = toon.blob("CatSkull", [((0, -0.27, 0.235), (0.178, 0.150, 0.148)), ((0.07, -0.31, 0.19), (0.10, 0.09, 0.085)),
                                   ((-0.07, -0.31, 0.19), (0.10, 0.09, 0.085))], FUR)
    muzzle = toon.blob("CatMuzzle", [((0.042, -0.405, 0.178), (0.056, 0.042, 0.042)), ((-0.042, -0.405, 0.178), (0.056, 0.042, 0.042)),
                                     ((0, -0.392, 0.150), (0.045, 0.036, 0.034))], CREAM, line=0.6)
    nose = toon.ell("CatNose", (0, -0.449, 0.208), (0.021, 0.012, 0.014), PINK, line=0.6, seg=20)
    lips = toon.stroke("Lips", muzzle, [(-0.060, -0.44, 0.182), (-0.036, -0.45, 0.157), (-0.012, -0.46, 0.154), (0, -0.46, 0.166),
                                       (0.012, -0.46, 0.154), (0.036, -0.45, 0.157), (0.060, -0.44, 0.182)], line=0.7)
    toon.stroke("UnderNose", muzzle, [(0, -0.46, 0.198), (0, -0.46, 0.166)], line=0.7, taper=(1, 1, 1))
    shout = toon.ell("CatShout", (0, -0.445, 0.152), (0.026, 0.012, 0.031), toon.flat("Mouth", "#7a2f3a"), line=0.6)
    ears, whiskers = [], []
    for s in (1, -1):
        e = toon.tube(f"CatEar{s}", [(0, 0, -0.02), (s * 0.012, 0, 0.07), (s * 0.026, 0, 0.145)], [0.078, 0.052, 0.006], FUR)
        i = toon.tube(f"CatEarIn{s}", [(0, -0.036, 0.0), (s * 0.012, -0.034, 0.060), (s * 0.024, -0.030, 0.108)], [0.050, 0.033, 0.004], PINK, line=0)
        e.location, e.scale.y, e.rotation_euler.y = (s * 0.112, -0.245, 0.335), 0.62, math.radians(s * 14)
        i.parent = e
        ears.append(e)
        for dz in (0.022, 0.0, -0.022):
            whiskers.append(toon.tube("Whisker", [(s * 0.082, -0.425, 0.180 + dz * 0.5), (s * 0.150, -0.440, 0.182 + dz), (s * 0.215, -0.425, 0.176 + dz * 1.8)],
                                      [0.0024, 0.0024, 0.0012], toon.pen(), line=0))
    for k, x in enumerate((-0.052, 0.0, 0.052)):
        toon.stroke(f"Brow{k}", skull, [(x * 1.3, -0.28, 0.385), (x, -0.38, 0.318 - 0.012 * (k == 1))], FUR2, width=0.026, taper=(1, 1, 0.2))
    head = toon.pivot("CatHead", [skull, muzzle, nose, shout] + ears + whiskers, at=(0, -0.17, 0.20))     # turns at the neck
    root = toon.pivot("Cat", [head, body, tail] + paws)
    eyes = toon.Eyes(skull, [(0.078, -0.41, 0.262), (-0.078, -0.41, 0.262)], size=0.036, start="shut")
    return root, head, tail, ears, eyes, lips, shout


cat, head, tail, ears, eyes, lips, shout = build_cat()
cat.location, cat.scale = (0, PILLOW.y + 0.03, PILLOW.z + 0.095), (0.92,) * 3


# ---------------------------------------------------------------- small helpers for this story
def key(o, attr, *steps):
    """Key an attribute through (frame, value) steps."""
    for f, v in steps:
        setattr(o, attr, v)
        o.keyframe_insert(attr, frame=f)


def heat(spots, f0, f1, m, rise=0.22, period=36, size=1.0, trapped=False):
    """Wavy heat lines that rise from `spots` in a loop. trapped = they bump into a lid and sink back."""
    for i, (x, y, z) in enumerate(spots):
        w = toon.tube("Heat", [(math.sin(k * 1.9 + i) * 0.013, 0, k * 0.026) for k in range(6)], [0.003, 0.008, 0.009, 0.008, 0.006, 0.0015], m, line=0.55)
        w.visible_shadow = False
        f = f0 + round(i * (period + 2) / len(spots))                      # one after another, so the stream never stops
        while f + period <= f1 + 8:
            up = [(0, 0, (0, 0, 0)), (0.3, 0.3, (1, 1, 1)), (0.7, 0.75, (1, 1, 1.1)), (1, 1, (0.3, 0.3, 0.6))]
            if trapped:
                up = [(0, 0, (0, 0, 0)), (0.25, 0.3, (1, 1, 1)), (0.45, 1, (1, 1, 1)), (0.55, 1, (1.35, 1, 0.7)), (0.75, 0.3, (1, 1, 1)), (1, 0, (0, 0, 0))]
            key(w, "location", *((round(f + period * t), (x, y, z + rise * h)) for t, h, _ in up))
            key(w, "scale", *((round(f + period * t), [max(1e-3, c * size) for c in sc_]) for t, _, sc_ in up))
            f += period + 2
        s3d._hide_before(w, f0)
        s3d.hide_at(w, f1 + 1)


def puff(loc, f0, size=1.0, up=0.45, side=0.0, life=44):
    """A round cloud of smoke that swells, drifts up and shrinks away."""
    o = PUFF.copy()
    sc.collection.objects.link(o)
    x, y, z = loc
    key(o, "location", (f0, loc), (f0 + life, (x + side, y, z + up)))
    key(o, "scale", *((round(f0 + life * t), (size * k,) * 3) for t, k in ((0, 0.01), (0.2, 0.9), (0.7, 1.25), (1, 0.01))))
    s3d._hide_before(o, f0)
    s3d.hide_at(o, f0 + life)


def flame(loc, size, f0, f1, lean=0.0):
    """Flickering flame: an orange drop with an ink outline and a yellow heart."""
    drop = [(0, 0, 0), (0.01, 0, 0.05), (-0.012, 0, 0.12), (0.02, 0, 0.20)]
    out = toon.tube("Flame", drop, [0.015, 0.055, 0.038, 0.002], FIRE)
    core = toon.tube("FlameCore", [(x * 0.7, -0.04, z * 0.55 + 0.026) for x, _, z in drop], [0.008, 0.028, 0.019, 0.002], YELLOW, line=0)
    core.parent = out
    out.visible_shadow = core.visible_shadow = False
    out.location, out.rotation_euler.y = loc, lean
    for n, f in enumerate(range(f0, f1 + 3, 3)):
        k = size * min(1, (n + 1) / 3)
        key(out, "scale", (f, (k * RND.uniform(0.85, 1.15), k, k * RND.uniform(0.8, 1.3))))
    s3d._hide_before(out, f0)
    s3d.hide_at(out, f1 + 1)


RND = random.Random(5)
PUFF = toon.blob("Puff", [((0, 0, 0.01), (0.070, 0.06, 0.066)), ((0.070, 0.01, -0.008), (0.050, 0.05, 0.046)), ((-0.072, 0.01, -0.006), (0.054, 0.05, 0.048)),
                          ((0.038, 0.02, 0.055), (0.050, 0.05, 0.046)), ((-0.036, 0.02, 0.058), (0.046, 0.05, 0.042))], SMOKE, line=0.8, melt=False)
PUFF.hide_render = True

# ---------------------------------------------------------------- shots: a hard cut just before the word, always drifting
cuts = [1] + [f - 3 for f in (W(1), W(1, "and"), W(2), W(3), W(3, "and"), W(4), W(5))] + [END + 1]
HOOK, WARM, CLOSE, TRAP, HOTTER, PANIC, TABLE, CALM = [(a, b - 1) for a, b in zip(cuts, cuts[1:])]
WIDE = ((1.70, -1.55, 2.35), (0.27, 1.58, 0.80))                            # first and last frame: the short loops
toon.shot("Hook", *HOOK, [WIDE, ((1.05, -0.90, 1.95), (0.22, 1.58, 0.80))])
toon.shot("Warm", *WARM, [((-0.30, -0.22, 1.34), (0.34, 1.46, 0.76)), ((0.06, 0.02, 1.20), (0.40, 1.46, 0.75))])
toon.shot("Close", *CLOSE, [((1.22, 0.62, 1.02), (0.60, 1.52, 0.67)), ((1.02, 0.74, 0.94), (0.60, 1.52, 0.67))])
toon.shot("Trapped", *TRAP, [((0.50, -0.75, 1.50), (0, 1.62, 0.74)), ((0.12, -0.30, 1.34), (0, 1.62, 0.72))])
toon.shot("Hotter", *HOTTER, [((-0.30, 0.15, 1.20), (0, 1.62, 0.69)), ((-0.08, 0.50, 1.06), (0, 1.62, 0.67))])
panic = toon.shot("Panic", *PANIC, [((0.42, 0.02, 1.46), (0, 1.42, 0.86)), ((0.16, 0.16, 1.32), (0, 1.42, 0.90))])
toon.shot("Table", *TABLE, [((0.98, 0.22, 1.62), (1.44, 1.94, 0.70)), ((1.22, 0.50, 1.46), (1.44, 1.94, 0.72))])
toon.shot("Calm", *CALM, [(CALM[0], (1.42, 0.10, 1.55), (1.24, 1.88, 0.84)), (W(5, "away"), (1.40, 0.00, 1.58), (1.20, 1.88, 0.84)),
                          (W(5, "everybody") + 8, (1.55, -1.25, 2.20), (0.28, 1.60, 0.82)), (END, *WIDE)])          # from the phone to the cat

# what stands where in which shot
toon.show(pillow, HOOK, WARM, CLOSE, PANIC, TABLE, CALM)
toon.show(half, TRAP, HOTTER)
toon.show(bed_phone, HOOK, WARM, CLOSE, PANIC)
toon.show(hot_phone, TRAP, HOTTER)
toon.show(safe_phone, TABLE, CALM)

# ---------------------------------------------------------------- beat 0: the phone sneaks under the pillow -> cross
f_go, f_in = W(0, "phone"), W(0, "pillow")
P = Vector(bed_phone.location)
key(bed_phone, "location", (1, P + Vector((0.29, 0, 0))), (f_go, P + Vector((0.29, 0, 0))), (f_in, P))
s3d._ease(bed_phone, "SINE", "EASE_IN_OUT", "location")
for o in (pillow, cat):                                                    # the pillow gives way
    z = Vector(o.location)
    key(o, "location", (f_in - 8, z), (f_in - 3, z + Vector((-0.01, 0, 0.028))), (f_in + 4, z))
s3d.marker("whoosh", f_go, prompt="plastic phone sliding over a cotton bed sheet, soft and short", gain=-2)
toon.sway(ears[0], f_in - 4, f_in + 10, deg=16, period=7, axis="Y")
toon.badge("no", f_in + 7)

# ---------------------------------------------------------------- beat 1: charging = warm, the free end lets the heat out
edge = [(0.57, 1.47, 0.592), (0.66, 1.50, 0.592), (0.615, 1.55, 0.592), (0.70, 1.56, 0.592), (0.54, 1.44, 0.592)]
heat(edge[:3], W(1, "warm") - 8, CLOSE[1], HOT, rise=0.11, size=0.9, period=30)
heat(edge[3:], W(1, "charges"), CLOSE[1], HOT, rise=0.13, size=1.05, period=30)
s3d.marker("whoosh", W(1, "warm"), prompt="soft warm electric hum rising slowly, small phone charging, close", gain=-6, seconds=3)

# ---------------------------------------------------------------- beats 2-3: inside the pillow the heat has no way out
spots = []
for i, (c, rx, rz) in enumerate((("#ffd9a3", 0.42, 0.104), ("#ffb072", 0.33, 0.082), ("#f4694a", 0.22, 0.060))):
    e = toon.ell(f"Warmth{i}", (0, CUT_Y - 0.004 - i * 0.003, 0.655 - i * 0.012), (rx, 0.001, rz), toon.flat(f"Warmth{i}", c), line=0)
    toon.show(e, TRAP, HOTTER)
    spots.append(e)
for e, f, dur in zip(spots, (W(2), W(2, "nowhere"), W(3)), (40, 30, 34)):
    key(e, "scale", (f, (0.001,) * 3), (f + dur, (1, 1, 1)))
heat([(x, CUT_Y - 0.03, 0.60) for x in (-0.21, 0.12, -0.12, 0.21)], TRAP[0] + 4, HOTTER[1], toon.flat("HotLine", "#fff0b8"),
     rise=0.05, period=34, size=0.72, trapped=True)
toon.callout("trapped heat", W(2, "nowhere") - 4, at=(0.5, 0.12), arrow=(0.20, 0.515))
for part, c in (("body", "#d8432f"), ("screen", "#ffb29b"), ("level", "#e0463a")):
    toon.color_to(hot[part], c, W(3), dur=W(3, "hotter") - W(3) + 8)
sweat = toon.tube("Sweat", [(0, 0, -0.015), (0, 0, -0.008), (0, 0, 0.006), (0, 0, 0.05)], [0.002, 0.013, 0.016, 0.001], toon.flat("Sweat", "#8fd3f5"), line=0.6)
skull = bpy.data.objects["CatSkull"]
sweat.parent, f_hot, down = skull, W(3, "keeps"), []
for z in (0.325, 0.29, 0.25, 0.215):                                       # down her left temple, on the skin
    q, n = toon.snap(skull, skull.matrix_world @ Vector((0.135, -0.42, z)))
    down.append(q + n * 0.006)
key(sweat, "location", *((f_hot + i * 12, q) for i, q in enumerate(down)))
key(sweat, "scale", (1, (0.001,) * 3), (f_hot, (0.001,) * 3), (f_hot + 7, (1, 1, 1)))
toon.show(sweat, HOTTER)
s3d.marker("whoosh", W(3), prompt="heat rising under pressure, low simmer with a faint sizzle, close", gain=-4, seconds=2.5)

# ---------------------------------------------------------------- beat 3: smoke, she wakes up, fire
f_smoke, f_fire = W(3, "overheated"), W(3, "fire")
for i, (x, y, z, side) in enumerate(((-0.27, 1.55, 0.74, 0.02), (0.29, 1.52, 0.72, -0.02), (-0.22, 1.42, 0.68, -0.03), (0.24, 1.42, 0.68, 0.03),
                                     (-0.30, 1.60, 0.76, 0.04), (0.33, 1.58, 0.74, -0.03), (-0.24, 1.40, 0.68, 0.0), (0.22, 1.40, 0.68, 0.02))):
    puff((x, y, z), f_smoke - 14 + i * 7, size=0.62 + 0.12 * (i % 3), side=side)
eyes.set(f_smoke + 1, "open").blink(f_smoke + 8).set(W(3, "battery") + 3, "wide")
key(head, "location", (f_smoke + 2, Vector(head.location)), (f_smoke + 12, Vector(head.location) + Vector((0, 0.0, 0.03))))
for i, (x, y, size, lean) in enumerate(((-0.25, 1.34, 1.25, -0.12), (0.26, 1.35, 1.4, 0.12), (-0.09, 1.31, 0.8, 0.0), (0.09, 1.31, 0.95, 0.05),
                                        (-0.31, 1.58, 1.5, -0.2), (0.32, 1.58, 1.7, 0.2))):
    flame((x, y, 0.60 if y < 1.5 else 0.70), size, f_fire - 6 + i * 2, PANIC[1], lean)
base = Vector(cat.location)
key(cat, "location", (f_fire - 5, base), (f_fire + 2, base + Vector((0, 0.05, 0.15))), (f_fire + 9, base), (f_fire + 14, base + Vector((0, 0.04, 0.08))), (f_fire + 19, base))
key(shout, "scale", (1, (0.001,) * 3), (f_fire - 6, (0.001,) * 3), (f_fire - 2, (1, 1, 1)), (PANIC[1], (1, 1, 1.15)), (PANIC[1] + 1, (0.001,) * 3))
toon.show(lips, (1, f_fire - 5), (TABLE[0], END))                          # closed mouth, gone while she screams
toon.bump(panic, f_fire, amp=0.03, dur=16)
s3d.marker("whoosh", f_smoke - 10, prompt="thin smoke hissing out of a hot battery, quiet fizz", gain=-4, seconds=2)
s3d.marker("heavy", f_fire - 4, prompt="small fire bursts out with a soft whoomp and crackle, cartoon, short", gain=-2, seconds=2)
s3d.marker("pop", f_fire, prompt="startled cat meow, short and comic", gain=-4, seconds=0.8)

# ---------------------------------------------------------------- beat 4: on the table -> check
f_put, f_land = TABLE[0], W(4, "table")
key(safe_phone, "location", (f_put, SAFE + Vector((-0.30, -0.06, 0.38))), (f_land - 14, SAFE + Vector((-0.02, 0, 0.20))),
    (f_land, SAFE), (f_land + 4, SAFE + Vector((0, 0, 0.018))), (f_land + 7, SAFE))
key(safe_phone, "rotation_euler", (f_put, (0.35, -0.45, math.radians(40))), (f_land - 14, (0.12, -0.1, math.radians(66))), (f_land, (0, 0, math.radians(70))))
s3d.marker("wood", f_land, prompt="phone put down on a wooden table, one light knock", gain=0)
toon.badge("yes", W(4, "instead") + 2, at=(0.26, 0.25))

# ---------------------------------------------------------------- beat 5: the heat drifts away, everybody sleeps
AIR = toon.flat("Air", "#ffc48a")
heat([(1.30, 1.86, 0.69), (1.38, 1.95, 0.69), (1.42, 1.84, 0.69)], TABLE[1] - 10, END, AIR, rise=0.34, period=52, size=0.9)
eyes.set(TABLE[0], "shut")
for dx, at, size in ((0, (0.43, 0.335), 0.075), (10, (0.52, 0.265), 0.10), (20, (0.63, 0.18), 0.135)):
    toon.callout("z", W(5, "everybody") + 10 + dx, at=at, size=size, color="#fffdf6", tilt=10, sfx=False)
s3d.marker("whoosh", W(5, "everybody"), prompt="cat purring softly in its sleep, close", gain=-2, seconds=3)

# always alive: breathing, the tip of the tail
for f0, f1, amount, period in ((1, PANIC[0] - 1, 0.035, 78), (PANIC[0], PANIC[1], 0.05, 20), (TABLE[0], END, 0.035, 78)):
    toon.breathe(cat, f0, f1, amount, period)
toon.sway(tail, 1, END, deg=2.5, period=64)

# ---------------------------------------------------------------- the last touches: ink width per shot, QA
toon.fit_ink()
QA = toon.check()

# ---------------------------------------------------------------- output
if MODE == "preview":
    s3d.qa_gate(QA, abort=False)
    out = os.path.join(WORK, "preview")
    os.makedirs(out, exist_ok=True)
    frames = sorted(set(int(x) for x in os.environ.get("FRAMES", "").split(",") if x) or
                    [1, f_in + 16, W(1, "charges"), W(2, "nowhere") + 14, HOTTER[1] - 4, f_smoke + 8, f_fire + 3, f_land - 16,
                     W(4, "instead") + 12, W(5, "drifts") + 6, END - 6])
    for fr in frames:
        s3d.preview_still(os.path.join(out, f"f{fr:04d}.png"), frame=fr, scale=40)
    s3d.export_markers(os.path.join(WORK, "render.sfx.json"))
else:
    if MODE == "half":
        sc.eevee.taa_render_samples = 16
    s3d.render_mp4(os.path.join(WORK, "render.mp4"), scale=50 if MODE == "half" else 100, qa=QA)
