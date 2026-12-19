"""
doom3-pvp: generates the sword and mace models (OBJ) and their textures (TGA).

Everything here is made from code, so it is original content we can ship freely.
Run:  python doom3pvp_tools/make_melee_assets.py   (from the RBDOOM-3-BFG folder)

Model space (Doom units, ~1 inch): the grip is at the origin and the weapon points up +Z.
The blade's flat faces look along +-X, its edges along +-Y.
"""
import math
import os
import random
import struct

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "base", "models", "doom3pvp", "melee")


# ---------------------------------------------------------------- meshes

class Mesh:
    def __init__(self):
        self.groups = []  # (material, [triangles]) ; triangle = [(pos, uv), x3]

    def group(self, material):
        tris = []
        self.groups.append((material, tris))
        return tris


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def norm(a):
    l = math.sqrt(a[0] ** 2 + a[1] ** 2 + a[2] ** 2) or 1.0
    return (a[0] / l, a[1] / l, a[2] / l)


def quad(tris, p0, p1, p2, p3, uv=((0, 0), (1, 0), (1, 1), (0, 1))):
    tris.append([(p0, uv[0]), (p1, uv[1]), (p2, uv[2])])
    tris.append([(p0, uv[0]), (p2, uv[2]), (p3, uv[3])])


def prism(tris, ring_bottom, ring_top, z0, z1, caps=True, v0=0.0, v1=1.0):
    """ring_* : list of (x, y) around the axis, counter-clockwise seen from +Z"""
    n = len(ring_bottom)
    for i in range(n):
        j = (i + 1) % n
        a = (ring_bottom[i][0], ring_bottom[i][1], z0)
        b = (ring_bottom[j][0], ring_bottom[j][1], z0)
        c = (ring_top[j][0], ring_top[j][1], z1)
        d = (ring_top[i][0], ring_top[i][1], z1)
        quad(tris, a, b, c, d, ((i / n, v0), ((i + 1) / n, v0), ((i + 1) / n, v1), (i / n, v1)))
    if caps:
        cb = (0.0, 0.0, z0)
        ct = (0.0, 0.0, z1)
        for i in range(n):
            j = (i + 1) % n
            tris.append([(cb, (0.5, 0.5)), ((ring_bottom[j][0], ring_bottom[j][1], z0), (0.5, 0)), ((ring_bottom[i][0], ring_bottom[i][1], z0), (0, 0))])
            tris.append([(ct, (0.5, 0.5)), ((ring_top[i][0], ring_top[i][1], z1), (0, 0)), ((ring_top[j][0], ring_top[j][1], z1), (0.5, 0))])


def ring(radius, sides, phase=0.0):
    return [(radius * math.cos(2 * math.pi * i / sides + phase), radius * math.sin(2 * math.pi * i / sides + phase)) for i in range(sides)]


def box(tris, mn, mx):
    x0, y0, z0 = mn
    x1, y1, z1 = mx
    quad(tris, (x0, y0, z0), (x0, y1, z0), (x1, y1, z0), (x1, y0, z0))  # bottom
    quad(tris, (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1))  # top
    quad(tris, (x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1))
    quad(tris, (x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1))
    quad(tris, (x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1))
    quad(tris, (x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1))


def write_obj(mesh, path):
    lines = ["# doom3-pvp generated model, see doom3pvp_tools/make_melee_assets.py"]
    vi = 1
    vs, vts, vns, body = [], [], [], []
    for gi, (material, tris) in enumerate(mesh.groups):
        body.append("o part%d" % gi)
        body.append("usemtl %s" % material)
        for t in tris:
            p = [v[0] for v in t]
            n = norm(cross(sub(p[1], p[0]), sub(p[2], p[0])))
            idx = []
            for pos, uv in t:
                vs.append("v %.4f %.4f %.4f" % pos)
                vts.append("vt %.4f %.4f" % uv)
                vns.append("vn %.4f %.4f %.4f" % n)
                idx.append(vi)
                vi += 1
            body.append("f %d/%d/%d %d/%d/%d %d/%d/%d" % (idx[0], idx[0], idx[0], idx[1], idx[1], idx[1], idx[2], idx[2], idx[2]))
    with open(path, "w", newline="\n") as f:
        f.write("\n".join(lines + vs + vts + vns + body) + "\n")


def blade_section(half_w, half_t, fuller):
    """cross-section ring (x = thickness, y = width), counter-clockwise from +Z.
    fuller = 0..1, depth of the groove running down the middle of each flat"""
    ft = half_t * (1.0 - 0.45 * fuller)
    pts = [
        (0.0, half_w),                       # edge
        (half_t * 0.55, half_w * 0.62),      # bevel
        (half_t, half_w * 0.3),              # flat
        (ft, half_w * 0.12),                 # fuller lip
        (ft * 0.92, 0.0),                    # fuller bottom
        (ft, -half_w * 0.12),
        (half_t, -half_w * 0.3),
        (half_t * 0.55, -half_w * 0.62),
        (0.0, -half_w),                      # other edge
    ]
    back = [(-x, y) for (x, y) in reversed(pts[1:-1])]
    ring_pts = pts + back
    # make it counter-clockwise seen from +Z: (x, y) order
    return list(reversed(ring_pts))


def make_sword():
    m = Mesh()
    steel = m.group("models/doom3pvp/melee/steel")
    grip = m.group("models/doom3pvp/melee/leather")
    gold = m.group("models/doom3pvp/melee/brass")

    # blade: beveled edges, a fuller down the middle, gentle leaf taper to a sharp point
    base_z, tip_z = 1.3, 33.0
    steps = 14
    rings = []
    for k in range(steps + 1):
        f = k / steps
        z = base_z + (tip_z - 3.5 - base_z) * f
        half_w = 1.35 * (1.0 - 0.28 * f) + 0.08 * math.sin(f * math.pi)
        half_t = 0.26 * (1.0 - 0.3 * f)
        fuller = 1.0 if f < 0.55 else max(0.0, 1.0 - (f - 0.55) / 0.3)
        rings.append((z, blade_section(half_w, half_t, fuller)))
    for k in range(steps):
        z0, r0 = rings[k]
        z1, r1 = rings[k + 1]
        prism(steel, r0, r1, z0, z1, caps=False, v0=k / (steps + 2), v1=(k + 1) / (steps + 2))
    zl, rl = rings[-1]
    tip = (0.0, 0.0, tip_z)
    n = len(rl)
    for i in range(n):
        j = (i + 1) % n
        steel.append([((rl[i][0], rl[i][1], zl), (i / n, 0.9)), ((rl[j][0], rl[j][1], zl), ((i + 1) / n, 0.9)), (tip, ((i + 0.5) / n, 1.0))])
    r0 = rings[0][1]
    for i in range(n):  # close the blade base
        j = (i + 1) % n
        steel.append([((0, 0, base_z), (0.5, 0.5)), ((r0[j][0], r0[j][1], base_z), (0, 0)), ((r0[i][0], r0[i][1], base_z), (1, 0))])

    # crossguard: a center block with quillons that taper and curve toward the blade
    box(gold, (-0.6, -1.3, -0.1), (0.6, 1.3, 1.3))
    for side in (1, -1):
        segs = 6
        prev = None
        for k in range(segs + 1):
            f = k / segs
            y = side * (1.2 + 3.6 * f)
            zc = 0.6 + 1.1 * f * f
            hz = 0.55 * (1.0 - 0.45 * f)
            hx = 0.5 * (1.0 - 0.35 * f)
            sq = [(-hx, y, zc - hz), (hx, y, zc - hz), (hx, y, zc + hz), (-hx, y, zc + hz)]
            if prev:
                for i in range(4):
                    j = (i + 1) % 4
                    if side > 0:
                        quad(gold, prev[i], prev[j], sq[j], sq[i])
                    else:
                        quad(gold, prev[j], prev[i], sq[i], sq[j])
            prev = sq
        # rounded end knob
        tip_pt = (0.0, side * (5.2), 0.6 + 1.1 + 0.2)
        for i in range(4):
            j = (i + 1) % 4
            if side > 0:
                gold.append([(prev[i], (0, 0)), (prev[j], (1, 0)), (tip_pt, (0.5, 1))])
            else:
                gold.append([(prev[j], (0, 0)), (prev[i], (1, 0)), (tip_pt, (0.5, 1))])

    # grip: leather wrap with raised rings, a brass collar each end
    bands = 6
    z = -6.0
    for k in range(bands):
        h = 6.0 / bands
        prism(grip, ring(0.58, 10), ring(0.66, 10), z, z + h * 0.5, caps=False, v0=0, v1=0.5)
        prism(grip, ring(0.66, 10), ring(0.58, 10), z + h * 0.5, z + h, caps=False, v0=0.5, v1=1)
        z += h
    prism(gold, ring(0.75, 10), ring(0.75, 10), -0.6, -0.05, caps=True)
    prism(gold, ring(0.8, 10), ring(0.8, 10), -6.4, -5.8, caps=True)

    # pommel: a faceted ball
    lat = 5
    rad = 1.05
    cz = -7.5
    prev = None
    for k in range(lat + 1):
        a = math.pi * k / lat
        r = rad * math.sin(a) + 0.001
        zz = cz + rad * math.cos(a)
        cur = [(x, y, zz) for (x, y) in ring(r, 10)]
        if prev:
            for i in range(10):
                j = (i + 1) % 10
                quad(gold, cur[i], cur[j], prev[j], prev[i])
        prev = cur
    return m


def make_mace():
    m = Mesh()
    iron = m.group("models/doom3pvp/melee/iron")
    wood = m.group("models/doom3pvp/melee/wood")
    gold = m.group("models/doom3pvp/melee/brass")

    prism(wood, ring(0.6, 8), ring(0.7, 8), -6.0, 13.0, caps=True)
    box(gold, (-0.8, -0.8, -7.0), (0.8, 0.8, -6.0))
    prism(gold, ring(1.0, 8), ring(1.0, 8), 12.0, 13.2, caps=True)

    # head: an eight-sided barrel with flanges and spikes
    cz = 16.5
    prism(iron, ring(1.3, 8), ring(2.6, 8), 13.0, 14.6, caps=True)
    prism(iron, ring(2.6, 8), ring(2.6, 8), 14.6, 18.4, caps=False)
    prism(iron, ring(2.6, 8), ring(1.3, 8), 18.4, 20.0, caps=True)
    # spikes: pyramids pointing out of each face, two rows, plus one on top
    for row_z in (15.4, 17.6):
        for i in range(8):
            a = 2 * math.pi * (i + 0.5) / 8 + (math.pi / 8 if row_z > 16 else 0)
            dx, dy = math.cos(a), math.sin(a)
            px, py = -dy, dx
            c = (dx * 2.3, dy * 2.3, row_z)
            s = 0.55
            corners = [
                (c[0] + px * s, c[1] + py * s, c[2] - s),
                (c[0] - px * s, c[1] - py * s, c[2] - s),
                (c[0] - px * s, c[1] - py * s, c[2] + s),
                (c[0] + px * s, c[1] + py * s, c[2] + s),
            ]
            tip = (dx * 4.6, dy * 4.6, row_z)
            for k in range(4):
                iron.append([(corners[k], (0, 0)), (corners[(k + 1) % 4], (1, 0)), (tip, (0.5, 1))])
    top = (0.0, 0.0, 22.5)
    sq = [(0.7, 0.0), (0.0, 0.7), (-0.7, 0.0), (0.0, -0.7)]
    for k in range(4):
        a = (sq[k][0], sq[k][1], 19.6)
        b = (sq[(k + 1) % 4][0], sq[(k + 1) % 4][1], 19.6)
        iron.append([(a, (0, 0)), (b, (1, 0)), (top, (0.5, 1))])
    return m


# ---------------------------------------------------------------- textures

def write_tga(path, w, h, pixel):
    data = bytearray()
    for y in range(h):
        for x in range(w):
            r, g, b = pixel(x, y)
            data += bytes((max(0, min(255, int(b))), max(0, min(255, int(g))), max(0, min(255, int(r)))))
    header = struct.pack("<BBBHHBHHHHBB", 0, 0, 2, 0, 0, 0, 0, 0, w, h, 24, 0)
    with open(path, "wb") as f:
        f.write(header + data)


def value_noise(seed, size, cells):
    rnd = random.Random(seed)
    grid = [[rnd.random() for _ in range(cells + 1)] for _ in range(cells + 1)]

    def at(x, y):
        fx, fy = x / size * cells, y / size * cells
        ix, iy = int(fx) % cells, int(fy) % cells
        tx, ty = fx - int(fx), fy - int(fy)
        tx, ty = tx * tx * (3 - 2 * tx), ty * ty * (3 - 2 * ty)
        a = grid[iy][ix] * (1 - tx) + grid[iy][(ix + 1) % cells] * tx
        b = grid[(iy + 1) % cells][ix] * (1 - tx) + grid[(iy + 1) % cells][(ix + 1) % cells] * tx
        return a * (1 - ty) + b * ty
    return at


def make_textures():
    S = 128
    rnd = random.Random(7)
    streak = [rnd.random() for _ in range(S)]
    n1 = value_noise(1, S, 8)
    n2 = value_noise(2, S, 16)

    def steel(x, y):
        # polished steel: brushed streaks along the blade, a cool tint
        v = 175 + 30 * (streak[x] - 0.5) + 14 * (n1(x, y) - 0.5)
        return (v - 4, v + 2, v + 12)

    def steel_s(x, y):
        v = 235 + 20 * (streak[x] - 0.5)
        return (v, v, v)

    def iron(x, y):
        v = 85 + 45 * (n2(x, y) - 0.5) + 20 * (n1(x, y) - 0.5)
        return (v + 4, v, v - 4)

    def iron_s(x, y):
        v = 110 + 60 * (n2(x, y) - 0.5)
        return (v, v, v)

    def wood(x, y):
        grain = math.sin(x * 0.35 + 6 * n1(x, y) + 3 * n2(x, y))
        v = 0.55 + 0.25 * grain + 0.15 * (n2(x, y) - 0.5)
        return (150 * v + 30, 95 * v + 18, 50 * v + 8)

    def wood_s(x, y):
        return (35, 30, 25)

    def leather(x, y):
        wrap = 1.0 if ((x + y * 2) % 16) < 12 else 0.55
        v = (0.75 + 0.25 * n2(x, y)) * wrap
        return (85 * v, 52 * v, 32 * v)

    def leather_s(x, y):
        return (40, 35, 30)

    def brass(x, y):
        v = 0.8 + 0.25 * (n1(x, y) - 0.5)
        return (210 * v, 160 * v, 70 * v)

    def brass_s(x, y):
        return (200, 180, 120)

    for name, fn in [("steel", steel), ("steel_s", steel_s), ("iron", iron), ("iron_s", iron_s),
                     ("wood", wood), ("wood_s", wood_s), ("leather", leather), ("leather_s", leather_s),
                     ("brass", brass), ("brass_s", brass_s)]:
        write_tga(os.path.join(OUT, name + ".tga"), S, S, fn)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    write_obj(make_sword(), os.path.join(OUT, "sword.obj"))
    write_obj(make_mace(), os.path.join(OUT, "mace.obj"))
    make_textures()
    print("wrote", sorted(os.listdir(OUT)))
