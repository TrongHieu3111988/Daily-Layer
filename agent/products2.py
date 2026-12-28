"""Batch 2 recipes, chosen from market research (Oct 2026):
gridfinity starter (traffic), flat Christmas ornaments (seasonal), flexi koi (print-in-place), AirTag collar holder (pets)."""
import numpy as np
from forge import *

# ---------- 2D helpers (xy), extruded in z ----------
def cap2(p, a, b, r):
    pa = p[..., :2] - np.asarray(a, float); ba = np.asarray(b, float) - np.asarray(a, float)
    h = np.clip((pa @ ba) / (ba @ ba), 0, 1)
    return np.linalg.norm(pa - h[..., None] * ba, axis=-1) - r

def circ2(p, c, r): return np.linalg.norm(p[..., :2] - np.asarray(c, float), axis=-1) - r

def rrect2(p, c, half, r):
    q = np.abs(p[..., :2] - np.asarray(c, float)) - (np.asarray(half, float) - r)
    return np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0) - r

def rot2(p, ang):
    c, s = np.cos(ang), np.sin(ang)
    x, y = p[..., 0], p[..., 1]
    return np.stack([c * x + s * y, -s * x + c * y, p[..., 2]], -1)

def star2(p, R, ri, n=5, rot=np.pi / 2):
    """Polygonal star as intersection-free polygon distance (sign via winding)."""
    ang = rot + np.arange(2 * n) * np.pi / n
    rad = np.where(np.arange(2 * n) % 2 == 0, R, ri)
    pts = np.stack([rad * np.cos(ang), rad * np.sin(ang)], 1)
    return poly2(p, pts)

def poly2(p, pts):
    x, y = p[..., 0], p[..., 1]
    d = np.full(x.shape, np.inf); inside = np.zeros(x.shape, bool)
    n = len(pts)
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        e = b - a; w = np.stack([x - a[0], y - a[1]], -1)
        h = np.clip((w @ e) / (e @ e), 0, 1)
        d = np.minimum(d, np.linalg.norm(w - h[..., None] * e, axis=-1))
        cond = ((a[1] <= y) & (b[1] > y)) | ((b[1] <= y) & (a[1] > y))
        xint = a[0] + (y - a[1]) * (b[0] - a[0]) / np.where(b[1] - a[1] == 0, 1e-9, b[1] - a[1])
        inside ^= cond & (x < xint)
    return np.where(inside, -d, d)

def ell2(p, c, a, b, ang=0.0):
    q = rot2(p - np.array([c[0], c[1], 0.0]), ang)
    k = np.hypot(q[..., 0] / a, q[..., 1] / b)
    return (k - 1.0) * min(a, b)

def extrude(d2, p, z0, z1):
    return np.maximum(d2, np.maximum(z0 - p[..., 2], p[..., 2] - z1))

# ---------- Gridfinity-compatible starter set ----------
def _gf_base_inset(z):
    return np.where(z < 0.8, 2.95 - z, np.where(z < 2.6, 2.15, np.where(z < 4.75, 2.15 - (z - 2.6), 0.0)))

def gf_bin(p, nx, ny, units, ox=0.0, oy=0.0):
    z = p[..., 2]
    W, D = 42 * nx - 0.5, 42 * ny - 0.5
    H = 7 * units
    body = extrude(rrect2(p, (ox, oy), (W / 2, D / 2), 3.75), p, 4.75, H)
    feet = []
    for i in range(nx):
        for j in range(ny):
            cx = ox - 21 * (nx - 1) + 42 * i; cy = oy - 21 * (ny - 1) + 42 * j
            ins = _gf_base_inset(np.clip(z, 0, 4.75))
            half = 20.75 - ins
            r = np.maximum(3.75 - ins, 0.8)
            q = np.abs(p[..., :2] - np.array([cx, cy])) - (half - r)[..., None]
            d2 = np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0) - r
            feet.append(extrude(d2, p, 0, 4.76))
    shell = union(body, *feet)
    cav = extrude(rrect2(p, (ox, oy), (W / 2 - 1.2, D / 2 - 1.2), 2.55), p, 7.0, H + 1)
    return diff(shell, cav)

def gf_baseplate(p, nx, ny, ox=0.0, oy=0.0, T=4.65):
    plate = extrude(rrect2(p, (ox, oy), (21 * nx, 21 * ny), 4.0), p, 0, T)
    d = T - p[..., 2]
    ins = np.where(d < 2.15, d, np.where(d < 3.95, 2.15, 2.15 + (d - 3.95)))
    pockets = []
    for i in range(nx):
        for j in range(ny):
            cx = ox - 21 * (nx - 1) + 42 * i; cy = oy - 21 * (ny - 1) + 42 * j
            half = 21 - ins; r = np.maximum(4.0 - ins, 0.8)
            q = np.abs(p[..., :2] - np.array([cx, cy])) - (half - r)[..., None]
            d2 = np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0) - r
            pockets.append(extrude(d2, p, -1, T + 1))
    return diff(plate, *pockets)

def gridfinity_starter(step=0.42):
    parts = []
    v, f = mesh(lambda p: gf_baseplate(p, 3, 3), (-63, -63, 0), (63, 63, 4.65), step)
    parts.append(("baseplate_3x3", v, f, "#3A4750"))
    for name, nx, ny, u, ox, oy, col in [("bin_1x1", 1, 1, 3, -42, 42, "#F2B705"), ("bin_2x1", 2, 1, 3, 21, 42, "#0E7C6B"),
                                         ("bin_1x2", 1, 2, 3, -42, -21, "#E07A5F"), ("bin_2x2", 2, 2, 3, 21, -21, "#E9E4D8")]:
        hw, hd = 21 * nx, 21 * ny
        v, f = mesh(lambda p: gf_bin(p, nx, ny, u, ox, oy), (ox - hw, oy - hd, 0), (ox + hw, oy + hd, 7 * u), step)
        v = v.copy(); v[:, 2] += 4.65 + 0.35 - 4.75 + 0.0  # seat the bins in the plate for the preview
        parts.append((name, v, f, col))
    # print layout: everything flat on the bed, spread out
    pp = [(n, drop_to_bed(v), f, c) for n, v, f, c in parts]
    pp[0] = (pp[0][0], pp[0][1], pp[0][2], pp[0][3])
    offs = {"baseplate_3x3": (0, 0), "bin_1x1": (-42 - 90, 0), "bin_2x1": (150, 0), "bin_1x2": (-42 - 150, 0), "bin_2x2": (150, -90)}
    lay = []
    for n, v, f, c in pp:
        v = v.copy(); ctr = (v.max(0) + v.min(0)) / 2; v[:, 0] -= ctr[0]; v[:, 1] -= ctr[1]
        v[:, 0] += offs[n][0]; v[:, 1] += offs[n][1]; lay.append((n, v, f, c))
    return dict(parts=parts, print_parts=lay, meta=dict(view=(32, -50), line="functional",
                print_hint="Gridfinity-compatible (42 mm grid, 7 mm units), lite profile without stacking lip. 0.2 mm layer, 2 walls, no supports. Baseplate is open-bottom to save filament."))

# ---------- Flat Christmas ornaments ----------
T_ORN = 3.0
def _hanger(p, top_y):
    ring = np.maximum(circ2(p, (0, top_y + 3.2), 4.2), -circ2(p, (0, top_y + 3.2), 2.2))
    return ring

def orn_snowflake(p):
    R = 34; d = circ2(p, (0, 0), 7.5)
    for k in range(6):
        q = rot2(p, np.pi / 2 + k * np.pi / 3)
        d = np.minimum(d, cap2(q, (0, 0), (R, 0), 1.9))
        for t, L, w in ((0.42, 0.26, 1.6), (0.7, 0.17, 1.4)):
            for s in (1, -1):
                a = np.array([t * R, 0.0]); b = a + L * R * np.array([np.cos(s * np.pi / 4), np.sin(s * np.pi / 4)])
                d = np.minimum(d, cap2(q, a, b, w))
        d = np.minimum(d, circ2(q, (R, 0), 2.6))
    d = np.maximum(d, -star2(p, 4.2, 1.9, 6, np.pi / 2))
    return extrude(np.minimum(d, _hanger(p, R + 1.5)), p, 0, T_ORN)

def orn_star(p):
    outer = star2(p, 40, 17, 5)
    inner = star2(p, 31, 12.5, 5)
    rings = np.maximum(outer, -inner)
    core = np.maximum(star2(p, 19, 8, 5), -circ2(p, (0, 0), 3.2))
    d = np.minimum(rings, core)
    for k in range(5):
        q = rot2(p, np.pi / 2 + k * 2 * np.pi / 5)
        d = np.minimum(d, cap2(q, (17, 0), (31, 0), 1.4))
    return extrude(np.minimum(d, _hanger(p, 40.0 - 1.0)), p, 0, T_ORN)

def orn_tree(p):
    tiers = [((0, 38), (-17, 18), (17, 18)), ((0, 26), (-24, 2), (24, 2)), ((0, 12), (-31, -16), (31, -16))]
    d = np.inf
    for a, b, c in tiers:
        d = np.minimum(d, poly2(p, np.array([a, b, c], float)) - 1.0)
    d = np.minimum(d, rrect2(p, (0, -21), (5, 6), 1.2))
    holes = [circ2(p, c, r) for c, r in (((0, 28), 2.6), ((-8, 12), 2.4), ((9, 6), 2.4), ((-14, -6), 2.6), ((2, -4), 2.2), ((16, -10), 2.4), ((-4, -12), 2.0))]
    d = np.maximum(d, -np.minimum.reduce(holes))
    d = np.minimum(d, np.maximum(star2(p - np.array([0, 40.5, 0]), 6.5, 2.8, 5), -1e9))
    return extrude(np.minimum(d, _hanger(p, 45.5)), p, 0, T_ORN)

def orn_bauble(p):
    R = 32
    disc = circ2(p, (0, 0), R)
    lattice = np.inf
    for k in range(12):
        q = rot2(p, k * np.pi / 6)
        lattice = np.minimum(lattice, np.abs(circ2(q, (R * 0.55, 0), R * 0.55)) - 1.1)
    rim = np.abs(disc + 1.6) - 1.6
    d = np.minimum(np.maximum(lattice, disc), rim)
    d = np.minimum(d, circ2(p, (0, 0), 4.5))
    cap = rrect2(p, (0, R + 2.5), (6, 3.5), 1.0)
    d = np.minimum(d, cap)
    return extrude(np.minimum(d, _hanger(p, R + 6.0 - 1.0)), p, 0, T_ORN)

def xmas_ornaments(step=0.22):
    designs = [("snowflake", orn_snowflake, (-38, -38), (38, 42), "#E8EEF2"), ("star", orn_star, (-41, -36), (41, 49), "#E9B949"),
               ("tree", orn_tree, (-34, -29), (34, 53), "#2F7D4F"), ("bauble", orn_bauble, (-34, -34), (34, 45), "#C8443A")]
    parts, lay = [], []
    for i, (n, fn, lo, hi, col) in enumerate(designs):
        v, f = mesh(fn, (lo[0], lo[1], 0), (hi[0], hi[1], T_ORN), step)
        ox, oy = (i % 2) * 92 - 46, (i // 2) * -100 + 50
        v = v.copy(); v[:, 0] += ox; v[:, 1] += oy
        parts.append((n, v, f, col)); lay.append((n, v, f, col))
    return dict(parts=parts, print_parts=lay, meta=dict(view=(80, 0), line="decor",
                print_hint="Flat, no supports, 3 mm thick. Swap filament at 2.4 mm for a two-tone face. PLA or silk PLA; hang with ribbon."))

# ---------- Flexi koi (print-in-place) ----------
KOI_H = 8.0
def koi_width(x):
    # half-width of the fish outline along x (head at x=0, tail toward +x)
    t = np.clip(x / 96.0, 0, 1)
    return 3.5 + 10.5 * np.sin(np.pi * np.clip(0.08 + 0.95 * t, 0, 1)) ** 0.8 * (1 - 0.55 * t)

def flexi_koi(step=0.22, clr=0.5):
    joints = [16.0, 28.0, 39.5, 50.5, 61.0, 71.5, 82.0]       # pin centres along x
    seg_edges = [-2.0] + joints + [102.0]
    zm0, zm1 = 2.6, KOI_H - 2.6                                  # boss band
    rb = 2.7                                                     # boss radius
    def body_slab(p, x0, x1):
        x, y, z = p[..., 0], p[..., 1], p[..., 2]
        w = koi_width(x)
        ny = np.abs(y) / np.maximum(w, 1e-3); nz = np.abs(z - KOI_H / 2) / (KOI_H / 2)
        sup = (ny ** 3 + nz ** 3) ** (1 / 3) - 1.0
        return np.maximum(sup * np.minimum(w, KOI_H / 2), np.maximum(x0 - x, x - x1))
    def seg(p, i):
        x = p[..., 0]
        x0 = seg_edges[i]; x1 = seg_edges[i + 1]
        # owns the joint at its rear (x1): wraps around the pin; front joint (x0) is a boss on a neck
        rear_r = rb + clr + 1.4
        lo = x0 + (rear_r + clr) if i > 0 else x0
        s = body_slab(p, lo, x1)
        if i < len(joints):
            jx = x1
            wrap = np.maximum(body_slab(p, x1 - 1, x1 + rear_r), circ2(p, (jx, 0), rear_r))
            s = np.minimum(s, wrap)
            cav = np.maximum(circ2(p, (jx, 0), rb + clr), np.maximum(zm0 - clr - p[..., 2], p[..., 2] - (zm1 + clr)))
            ang = np.arctan2(p[..., 1], p[..., 0] - jx)
            wedge = np.maximum(np.abs(ang) - np.radians(38), 1.0 - np.hypot(p[..., 0] - jx, p[..., 1]))
            slot = np.maximum(wedge, np.maximum(zm0 - clr - p[..., 2], p[..., 2] - (zm1 + clr)))
            s = diff(s, cav, slot)
        if i > 0:
            jx = x0
            # clear the previous segment's rounded rear
            s = diff(s, extrude(circ2(p, (jx, 0), rear_r + clr), p, -1, KOI_H + 1))
            boss = extrude(circ2(p, (jx, 0), rb), p, zm0, zm1)
            neck = extrude(rrect2(p, ((jx + lo) / 2 + 0.3, 0), ((lo - jx) / 2 + 0.3, 1.5), 0.4), p, zm0, zm1)
            s = union(s, boss, neck)
        if i == 0:   # head: rounded snout, eyes, fins
            s = np.maximum(s, ell2(p, (15.5, 0), 17.5, 14.0))
            for side in (1, -1):
                s = diff(s, sphere(p, np.array([6.0, side * 6.4, KOI_H - 0.9]), 1.9))
            fins = union(*[extrude(ell2(p, (12.5, side * 12.0), 7.0, 3.2, side * np.radians(-35)), p, 0.0, 2.2) for side in (1, -1)])
            s = union(s, fins)
        if i == len(joints):   # tail fan
            fan = extrude(np.maximum(np.maximum(circ2(p, (90, 0), 20), -circ2(p, (114, 0), 12.5)), 90 - p[..., 0]), p, 0, 2.4)
            s = union(s, fan)
        return s
    def koi(p):
        return np.minimum.reduce([seg(p, i) for i in range(len(joints) + 1)])
    v, f = mesh(koi, (-3, -22, 0), (111, 22, KOI_H), step)
    return dict(parts=[("fishbone", v, f, "#E6DFCC")], expect_shells=len(joints) + 1,
                meta=dict(view=(72, 15), line="print-in-place",
                          print_hint="Print-in-place, no supports, no assembly. 0.2 mm layer, 0.5 mm joint clearance; flex gently after printing. Looks great in silk orange/white or multi-colour layer swaps."))

# ---------- AirTag collar holder ----------
def airtag_holder(step=0.25, strap=25.5):
    def f(p):
        z = p[..., 2]
        puck = extrude(circ2(p, (0, 0), 19.2), p, 4.2, 15.0)
        chamfer = np.hypot(p[..., 0], p[..., 1]) - (19.2 - np.maximum(0, z - 12.0))
        puck = np.maximum(puck, chamfer)
        pocket = extrude(circ2(p, (0, 0), 16.15), p, 5.8, 14.0)
        window = extrude(circ2(p, (0, 0), 13.2), p, 13.0, 20)
        loops = []
        for y in (-11.0, 11.0):
            band = extrude(rrect2(p, (0, y), (strap / 2 + 3.0, 5.0), 2.0), p, 0, 4.6)
            loops.append(band)
        base = union(puck, *loops, extrude(circ2(p, (0, 0), 17.5), p, 0, 4.6))
        tunnel = extrude(rrect2(p, (0, 0), (strap / 2, 30), 0.8), p, 1.2, 4.0)
        return diff(base, pocket, window, tunnel)
    v, fc = mesh(f, (-20, -20, 0), (20, 20, 15.5), step)
    return dict(parts=[("holder", v, fc, "#D9534F")],
                meta=dict(view=(30, -35), line="functional",
                          print_hint="Print in TPU 95A so the AirTag snaps in through the front window. Fits collars up to 25 mm wide. 0.2 mm layer, 3 walls, no supports."))

CATALOG2 = {
    "gridfinity-starter-3x3": (gridfinity_starter, dict(title="Gridfinity Starter Set 3×3", price=0.0,
        blurb="Open-bottom 3×3 baseplate plus four bins (1×1, 2×1, 1×2, 2×2). Drops into any Gridfinity drawer system.",
        tags=["gridfinity", "organizer", "storage"])),
    "xmas-flat-ornaments-4": (xmas_ornaments, dict(title="Nordic Flat Ornaments (set of 4)", price=2.99,
        blurb="Snowflake, star, tree and lattice bauble. Flat prints with built-in hangers, ready for two-tone layer swaps.",
        tags=["christmas", "ornament", "holiday", "gift"])),
    "flexi-fishbone": (flexi_koi, dict(title="Flexi Fishbone", price=1.99,
        blurb="Eight-segment fish skeleton that prints in one piece and wiggles straight off the bed. No supports, no assembly. Great for Halloween.",
        tags=["flexi", "print-in-place", "fidget", "halloween"])),
    "airtag-collar-holder": (airtag_holder, dict(title="AirTag Collar Holder", price=1.49,
        blurb="Snap-in AirTag case that slides onto pet collars up to 25 mm wide. Print in TPU for a secure, soft fit.",
        tags=["pet", "airtag", "dog", "cat"])),
}

# ---------- Rainbow Wiggle Snake (print-in-place, 2026-10-30) ----------
# 13 segments joined by 12 captured bicone pins: every overhang is 45 degrees, nothing bridges, 0.55 mm clearance all round.
SNK_J = [24.0 + 14.0 * k for k in range(12)]           # joint centres along x (head at x ~ 0, tail toward +x)
SNK_TIP = SNK_J[-1] + 28.0
SNK_H, SNK_ZC, SNK_W = 10.0, 4.5, 6.0                  # height, top of the straight walls, body half-width
SNK_CLR, SNK_WRAP = 0.55, 6.0
SNK_PIN = np.array([(0, 0), (2.0, 0), (3.8, 1.8), (3.8, 7.2), (2.0, 9.0), (0, 9.0)], float)
SNK_RAINBOW = ["#E8453C", "#F28C28", "#F6C833", "#4CB963", "#3B8FD9", "#8C5BD6"]

def _snk_w(x):
    head = 9.6 * np.sqrt(np.clip(1 - ((x - 9.0) / 12.5) ** 2, 0, 1))
    tail = np.where(x > SNK_J[-1] + 7.0, SNK_W - (SNK_W - 1.4) * np.clip((x - SNK_J[-1] - 7.0) / (SNK_TIP - SNK_J[-1] - 7.0), 0, 1) ** 1.3, SNK_W)
    body = np.where(x > 13.0, tail, 0.0)
    return np.maximum(head, body)

def _snk_h(x):
    t = np.clip((x - SNK_J[-1] - 7.0) / (SNK_TIP - SNK_J[-1] - 7.0), 0, 1)
    return SNK_H - 5.0 * t ** 1.5 + 1.0 * np.exp(-((x - 9.0) / 7.0) ** 2)   # a little taller head, low pointed tail

def _snk_body(p, x0, x1):
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    w = np.maximum(_snk_w(x), 1e-3); h = _snk_h(x); zc = np.minimum(SNK_ZC, h * 0.45)
    side = np.abs(y) - w
    k = np.hypot(y / w, np.maximum(z - zc, 0) / np.maximum(h - zc, 1e-3))
    dome = (k - 1.0) * np.minimum(w, h - zc)
    d = np.where(z > zc, dome, side)
    return np.maximum(np.maximum(d, -z), np.maximum(x0 - x, x - x1))

def _snk_rz(p, jx):
    r = np.hypot(p[..., 0] - jx, p[..., 1])
    return np.stack([r, p[..., 2], np.zeros_like(r)], -1)

def _snk_pin(p, jx): return poly2(_snk_rz(p, jx), SNK_PIN)

def _snk_seg(p, i):
    n = len(SNK_J)
    x0 = SNK_J[i - 1] if i > 0 else -4.0
    x1 = SNK_J[i] if i < n else SNK_TIP + 1.0
    s = _snk_body(p, x0, min(x1, SNK_TIP + 1.0))
    if i < n:                                            # rear: a disc that wraps the next segment's pin
        jx = x1
        wrap = np.maximum(_snk_body(p, jx - SNK_WRAP, jx + SNK_WRAP), circ2(p, (jx, 0), SNK_WRAP))
        s = np.minimum(s, wrap)
        cav = np.minimum(_snk_pin(p, jx) - SNK_CLR, circ2(p, (jx, 0), 2.0 + SNK_CLR))  # open top and bottom over the pin
        ang = np.arctan2(p[..., 1], p[..., 0] - jx)
        slot = np.abs(ang) - np.radians(50)
        s = diff(s, cav, slot)
    if i > 0:                                            # front: concave face, pin and neck
        jx = x0
        s = diff(s, circ2(p, (jx, 0), SNK_WRAP + SNK_CLR))
        pin = np.maximum(_snk_pin(p, jx), _snk_body(p, jx - 5, jx + 5))
        neck = np.maximum(extrude(rrect2(p, (jx + 3.8, 0), (3.8, 1.6), 0.5), p, 2.4, 6.6), _snk_body(p, jx, jx + 9))
        s = union(s, pin, neck)
    if i == 0:                                           # face: round eyes with pupils, two nostrils
        for sd in (1, -1):
            ey = sd * 4.9; zt = float(_snk_top(7.0, 4.9))
            s = union(s, sphere(p, np.array([7.0, ey, zt - 1.0]), 3.0))
            s = diff(s, sphere(p, np.array([5.6, sd * 5.3, zt + 2.0]), 1.35))
            s = diff(s, sphere(p, np.array([0.6, sd * 2.3, float(_snk_top(0.6, 2.3)) + 0.35]), 0.85))
    return s

def _snk_top(x, y):
    w = float(_snk_w(np.array(x))); h = float(_snk_h(np.array(x))); zc = min(SNK_ZC, h * 0.45)
    return zc + (h - zc) * np.sqrt(max(0.0, 1 - (y / w) ** 2))

def _snk_range(i):
    n = len(SNK_J)
    a = (SNK_J[i - 1] - 7.0) if i > 0 else -6.0
    b = (SNK_J[i] + 7.5) if i < n else SNK_TIP + 2.0
    return a, b

def _snk_sdf(segs):
    def f(P):
        sh = P.shape[:-1]; Q = P.reshape(-1, 3); out = np.full(len(Q), 50.0)
        for i in segs:
            a, b = _snk_range(i); m = (Q[:, 0] > a - 0.5) & (Q[:, 0] < b + 0.5)
            out[m] = np.minimum(out[m], _snk_seg(Q[m], i))
        return out.reshape(sh)
    return f

def rainbow_snake(step=0.28):
    n = len(SNK_J) + 1
    lo, hi = (-5.0, -11.0, 0.0), (SNK_TIP + 1.0, 11.0, SNK_H + 2.5)
    v, f = mesh(_snk_sdf(range(n)), lo, hi, step)
    groups = {}
    for i in range(n): groups.setdefault(min(5, i * 6 // n), []).append(i)
    names = ["red", "orange", "yellow", "green", "blue", "purple"]
    colour_parts = []
    for g, segs in groups.items():
        a, b = _snk_range(segs[0])[0], _snk_range(segs[-1])[1]
        gv, gf = mesh(_snk_sdf(segs), (max(lo[0], a - 1), lo[1], lo[2]), (min(hi[0], b + 1), hi[1], hi[2]), step)
        colour_parts.append((names[g], gv, gf, SNK_RAINBOW[g]))
    # shop preview: the same segments posed in a gentle S, the way it sits after a wiggle (the print file stays straight)
    ang = [0.0] + [np.radians(19) * np.sin(0.9 * k + 0.6) for k in range(1, n)]
    T = [np.eye(3)]
    posed = {}
    for i in range(n):
        if i > 0:
            jx = SNK_J[i - 1]; c, s_ = np.cos(ang[i]), np.sin(ang[i])
            R = np.array([[c, -s_, jx - c * jx], [s_, c, -s_ * jx], [0, 0, 1]])
            T.append(T[-1] @ R)
        a, b = _snk_range(i)
        sv, sf = mesh(_snk_sdf([i]), (a - 1, lo[1], lo[2]), (b + 1, hi[1], hi[2]), step)
        xy = np.c_[sv[:, :2], np.ones(len(sv))] @ T[i].T
        sv = np.c_[xy[:, :2], sv[:, 2]].astype(np.float32)
        g = min(5, i * 6 // n); pv, pf = posed.get(g, (np.zeros((0, 3), np.float32), np.zeros((0, 3), np.int64)))
        posed[g] = (np.concatenate([pv, sv]), np.concatenate([pf, sf + len(pv)]))
    allv = np.concatenate([pv for pv, _ in posed.values()]); ctr = (allv.max(0) + allv.min(0)) / 2
    preview = [(names[g], posed[g][0] - np.array([ctr[0], ctr[1], 0], np.float32), posed[g][1], SNK_RAINBOW[g]) for g in sorted(posed)]
    return dict(parts=preview, print_parts=[("snake", v, f, "#E8453C")], expect_shells=n, colour_3mf=colour_parts,
                meta=dict(view=(62, -75), line="print-in-place",
                          print_hint="Prints straight; the photos show it after a wiggle. Print-in-place, no supports, no assembly: 13 segments on 12 captured pins, 45-degree overhangs only, 0.55 mm clearance. 0.2 mm layers, 2 walls, PLA. One colour, a rainbow/silk-rainbow filament, or the included 3MF with each segment group pre-split for 6 AMS colours. Flex each joint gently after printing. Contains small parts: not for children under 3."))

CATALOG2["rainbow-wiggle-snake"] = (rainbow_snake, dict(title="Rainbow Wiggle Snake", title_vi="Rắn Cầu Vồng Uốn Éo", price=1.99,
    blurb="A 21 cm articulated snake that prints in one piece and slithers straight off the bed. 13 rainbow segments on captured pins, no supports, no assembly.",
    tags=["flexi", "print-in-place", "fidget", "snake", "rainbow", "stocking-stuffer"]))

# ---------- Wiggle Friends Christmas set (print-in-place, 2026-10-31) ----------
# Four 10 cm wiggle friends (reindeer, snowman, penguin, gingerbread) on the same captured bicone pins as the
# Rainbow Wiggle Snake (45-degree overhangs, 0.55 mm clearance). Each prints in one piece; a stocking-stuffer set.
WF_J = [22.0 + 14.0 * k for k in range(5)]           # joints along x; head at x ~ 0..20, tail toward +x
WF_TIP = WF_J[-1] + 19.0
WF_H, WF_ZC, WF_W, WF_RH, WF_HX = 10.0, 4.5, 6.0, 9.5, 9.0
WF_FRIENDS = [   # name, body colour, accent colours
    ("reindeer", "#A0683E", {"nose": "#D9443F", "antler": "#5A3A24"}),
    ("snowman", "#F4F4EF", {"carrot": "#F28C28", "coal": "#2B2E3A", "scarf": "#2F8A57"}),
    ("penguin", "#2E3140", {"face": "#F4F4EF", "beak": "#F2A93B"}),
    ("gingerbread", "#C27C43", {"icing": "#F7F4EC", "gumdrop": "#D9443F"}),
]
WF_Y = [-51.0, -17.0, 17.0, 51.0]

def _wf_w(x):
    head = WF_RH * np.sqrt(np.clip(1 - ((x - WF_HX) / WF_RH) ** 2, 0, 1))
    t = np.clip((x - WF_J[-1] - 6.0) / (WF_TIP - WF_J[-1] - 6.0), 0, 1)
    tail = np.where(x > WF_J[-1] + 6.0, WF_W - (WF_W - 2.2) * t ** 1.2, WF_W)
    return np.maximum(head, np.where(x > 13.0, tail, 0.0))

def _wf_h(x):
    t = np.clip((x - WF_J[-1] - 6.0) / (WF_TIP - WF_J[-1] - 6.0), 0, 1)
    return WF_H - 3.5 * t ** 1.5 + 2.0 * np.exp(-((x - WF_HX) / 7.0) ** 2)

def _wf_body(p, x0, x1):
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    w = np.maximum(_wf_w(x), 1e-3); h = _wf_h(x); zc = np.minimum(WF_ZC, h * 0.45)
    k = np.hypot(y / w, np.maximum(z - zc, 0) / np.maximum(h - zc, 1e-3))
    d = np.where(z > zc, (k - 1.0) * np.minimum(w, h - zc), np.abs(y) - w)
    return np.maximum(np.maximum(d, -z), np.maximum(x0 - x, x - x1))

def _wf_top(x, y):
    w = float(_wf_w(np.array(x))); h = float(_wf_h(np.array(x))); zc = min(WF_ZC, h * 0.45)
    return zc + (h - zc) * np.sqrt(max(0.0, 1 - (y / w) ** 2))

def _wf_pin(p, jx): return poly2(_snk_rz(p, jx), SNK_PIN)

def _wf_dot(p, x, y, r):     # a bump sitting on the body top (buttons, gumdrops); its lower half is buried
    return sphere(p, np.array([x, y, _wf_top(x, y) - 0.6 * r]), r)

def _wf_flat(d2, p, z1):     # flat feature on the bed: rounded top edge, no overhang
    return np.maximum(d2, np.maximum(-p[..., 2], p[..., 2] - z1))

def _wf_features(p, kind, i):
    """(extra solids to add, accent solids by colour) for segment i of a friend."""
    add, acc = [], {}
    def put(name, s): acc[name] = s if name not in acc else np.minimum(acc[name], s)
    if i == 0:
        if kind == "reindeer":
            for sd in (1, -1):
                ant = np.minimum.reduce([cap2(p, (11.0, sd * 7.0), (14.0, sd * 18.0), 1.7), cap2(p, (12.6, sd * 12.5), (5.5, sd * 15.5), 1.5),
                                         cap2(p, (13.7, sd * 16.5), (8.5, sd * 20.0), 1.4)])
                a = _wf_flat(ant, p, 3.4); add.append(a); put("antler", a)
            nose = np.minimum(cyl_z(p, np.array([-0.6, 0, 0]), 3.4, 0, 4.8), sphere(p, np.array([-0.6, 0, 4.8]), 3.4))
            add.append(nose); put("nose", np.minimum(nose, sphere(p, np.array([-0.6, 0, 4.8]), 3.6)))
        elif kind == "snowman":
            car = _wf_flat(poly2(p, np.array([(1.0, 3.0), (-10.0, 0.6), (-10.0, -0.6), (1.0, -3.0)])), p, 4.2)
            car = np.maximum(car, p[..., 2] - (4.4 - 0.35 * np.abs(p[..., 1]) - 0.05 * np.maximum(-p[..., 0], 0)))
            add.append(car); put("carrot", np.maximum(car, p[..., 0] + 0.4))
            for sd in (1, -1):    # coal smile under the carrot
                for k, (sx, sy) in enumerate([(3.4, 4.6), (2.1, 3.0), (1.6, 1.2)]):
                    put("coal", sphere(p, np.array([sx + 0.9, sd * sy, float(_wf_top(sx + 0.9, sy)) - 0.2]), 0.85))
        elif kind == "penguin":
            beak = _wf_flat(poly2(p, np.array([(1.5, 3.2), (-5.5, 0.0), (1.5, -3.2)])), p, 4.6)
            add.append(beak); put("beak", np.maximum(beak, p[..., 0] + 0.2))
            put("face", np.maximum(ell2(p, (4.6, 0.0), 5.4, 8.2), 5.5 - p[..., 2]))
        elif kind == "gingerbread":
            r = np.hypot(p[..., 0] - WF_HX, p[..., 1])
            band = np.maximum(np.abs(r - 7.4) - 0.75, 5.0 - p[..., 2])
            wave = np.abs(r - (7.4 + 0.6 * np.sin(8 * np.arctan2(p[..., 1], p[..., 0] - WF_HX)))) - 0.7
            put("icing", np.maximum(np.maximum(wave, 5.5 - p[..., 2]), p[..., 0] - 13.5))
    if i == 1:
        if kind == "penguin":
            for sd in (1, -1):
                fl = _wf_flat(poly2(p, np.array([(WF_J[0] + 7.0, sd * 5.0), (WF_J[0] + 12.0, sd * 5.0), (WF_J[0] + 12.5, sd * 11.0), (WF_J[0] + 9.0, sd * 10.0)])), p, 3.0)
                add.append(fl)
        if kind == "gingerbread":
            for sd in (1, -1):
                arm = _wf_flat(cap2(p, (WF_J[0] + 9.5, sd * 4.5), (WF_J[0] + 9.0, sd * 10.5), 2.2), p, 4.0)
                add.append(arm); put("icing", np.maximum(_wf_flat(np.abs(cap2(p, (WF_J[0] + 9.5, sd * 4.5), (WF_J[0] + 9.0, sd * 10.5), 2.2) + 0.0) - 0.5, p, 4.2), np.abs(p[..., 1]) - 8.6 * 1.0 + 0 * p[..., 0]))
        if kind == "snowman":   # knitted scarf band just behind the head
            jx = WF_J[0] + 4.6
            band = np.maximum(np.maximum(np.abs(p[..., 0] - jx) - 1.6, _wf_body(p, jx - 3, jx + 3) - 0.9), -p[..., 2])
            add.append(band); put("scarf", band)
    if 1 <= i <= 3:
        mx = (WF_J[i - 1] + WF_J[i]) / 2 + 2.5
        if kind == "snowman": d = _wf_dot(p, mx, 0.0, 1.6); add.append(d); put("coal", d)
        if kind == "gingerbread": d = _wf_dot(p, mx, 0.0, 1.9); add.append(d); put("gumdrop", d)
    return add, acc

def _wf_seg(p, kind, i):
    n = len(WF_J)
    x0 = WF_J[i - 1] if i > 0 else -4.0
    x1 = WF_J[i] if i < n else WF_TIP + 1.0
    s = _wf_body(p, x0, min(x1, WF_TIP + 1.0))
    add, _ = _wf_features(p, kind, i)
    if add: s = np.minimum(s, np.minimum.reduce(add))
    if i < n:
        jx = x1
        wrap = np.maximum(_wf_body(p, jx - SNK_WRAP, jx + SNK_WRAP), circ2(p, (jx, 0), SNK_WRAP))
        s = np.minimum(s, wrap)
        cav = np.minimum(_wf_pin(p, jx) - SNK_CLR, circ2(p, (jx, 0), 2.0 + SNK_CLR))
        slot = np.abs(np.arctan2(p[..., 1], p[..., 0] - jx)) - np.radians(50)
        s = diff(s, cav, slot)
    if i > 0:
        jx = x0
        s = diff(s, circ2(p, (jx, 0), SNK_WRAP + SNK_CLR))
        pin = np.maximum(_wf_pin(p, jx), _wf_body(p, jx - 5, jx + 5))
        neck = np.maximum(extrude(rrect2(p, (jx + 3.8, 0), (3.8, 1.6), 0.5), p, 2.4, 6.6), _wf_body(p, jx, jx + 9))
        s = union(s, pin, neck)
    if i == 0:   # eyes: raised domes with a pupil dimple, like the snake
        for sd in (1, -1):
            ex, ey = 8.2, sd * 4.2; zt = float(_wf_top(ex, abs(ey)))
            s = union(s, sphere(p, np.array([ex, ey, zt - 1.2]), 2.7))
            s = diff(s, sphere(p, np.array([ex - 1.1, sd * 4.5, zt + 1.9]), 1.25))
    return s

def _wf_range(i):
    n = len(WF_J)
    a = (WF_J[i - 1] - 7.0) if i > 0 else -12.0
    b = (WF_J[i] + 7.5) if i < n else WF_TIP + 2.0
    return a, b

def _wf_sdf(kind, segs, accent=None):
    def f(P):
        sh = P.shape[:-1]; Q = P.reshape(-1, 3); out = np.full(len(Q), 50.0)
        for i in segs:
            a, b = _wf_range(i); m = (Q[:, 0] > a - 0.5) & (Q[:, 0] < b + 0.5)
            if not m.any(): continue
            s = _wf_seg(Q[m], kind, i)
            if accent is not None:   # the accent colour region of this segment: inside the part and inside the accent solid
                _, acc = _wf_features(Q[m], kind, i)
                s = np.maximum(s, acc[accent]) if accent in acc else np.full(len(s), 50.0)
            out[m] = np.minimum(out[m], s)
        return out.reshape(sh)
    return f

def _wf_minus(kind, segs, accents):
    base = _wf_sdf(kind, segs)
    accs = [_wf_sdf(kind, segs, a) for a in accents]
    return lambda P: diff(base(P), *[a(P) for a in accs]) if accs else base(P)

def wiggle_friends(step=0.3):
    n = len(WF_J) + 1
    lo, hi = (-12.5, -22.0, 0.0), (WF_TIP + 1.0, 22.0, WF_H + 3.0)
    prints, colour_parts, preview = [], [], []
    def sh(v, y): v = v.copy(); v[:, 1] += y; return v
    for (kind, col, accs), y in zip(WF_FRIENDS, WF_Y):
        v, f = mesh(_wf_sdf(kind, range(n)), lo, hi, step)
        prints.append((kind, sh(v, y), f, col))
        names = list(accs)
        bv, bf = mesh(_wf_minus(kind, range(n), names), lo, hi, step)
        colour_parts.append((kind, sh(bv, y), bf, col)); preview.append((kind, sh(bv, y), bf, col))
        for a in names:
            av, af = mesh(_wf_sdf(kind, range(n), a), lo, hi, step)
            if len(af) == 0: continue
            colour_parts.append((f"{kind}_{a}", sh(av, y), af, accs[a])); preview.append((f"{kind}_{a}", sh(av, y), af, accs[a]))
    return dict(parts=preview, print_parts=prints, expect_shells=4 * n, colour_3mf=colour_parts, zip_3mf_only=True,
                meta=dict(view=(58, -62), line="print-in-place",
                          print_hint="Four 10 cm wiggle friends on one plate (or print one at a time). Print-in-place, no supports, no assembly: 6 segments each on 5 captured pins, 45-degree overhangs only, 0.55 mm clearance. 0.2 mm layers, 2 walls, PLA. One 3MF (opens in Bambu Studio, OrcaSlicer, PrusaSlicer and Cura) with the noses, antlers, beak, scarf and buttons pre-split for AMS colours; for a single-colour print, give every part the same filament. Flex each joint gently after printing. Contains small parts: not for children under 3."))

CATALOG2["wiggle-friends-xmas-4"] = (wiggle_friends, dict(title="Wiggle Friends Christmas Set (4 minis)", title_vi="Bộ 4 Bạn Uốn Éo Giáng Sinh", price=2.99,
    blurb="Four 10 cm articulated stocking stuffers that print in one piece each: a reindeer, a snowman, a penguin and a gingerbread friend. No supports, no assembly.",
    tags=["flexi", "print-in-place", "christmas", "stocking-stuffer", "reindeer", "snowman", "penguin", "gingerbread"]))

# ---------- Christmas cookie cutter set (functional, 2026-11-01) ----------
# Printed upside down: the 2 mm pusher flange lies on the bed, the wall rises 14 mm and thins to a cutting edge. No overhangs, no supports.
CC_H, CC_FL, CC_FW = 14.0, 2.0, 5.0

def _smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b * (1 - h) + a * h - k * h * (1 - h)

def cc_gingerbread(p):
    d = circ2(p, (0, 27), 10.5)
    d = _smin(d, ell2(p, (0, 7), 14, 17), 5)
    for s in (1, -1):
        d = _smin(d, cap2(p, (s * 9, 15), (s * 28, 24), 5.2), 4)
        d = _smin(d, cap2(p, (s * 8, -8), (s * 13, -30), 6.2), 4)
    return d

def cc_tree(p):
    tiers = [((0, 40), (-18, 14), (18, 14)), ((0, 26), (-27, -4), (27, -4)), ((0, 8), (-35, -26), (35, -26))]
    d = np.inf
    for a, b, c in tiers: d = np.minimum(d, poly2(p, np.array([a, b, c], float)) - 2.5)
    return np.minimum(d, rrect2(p, (0, -31), (6, 7), 1.5))

def cc_star(p):
    return star2(p, 43, 19, 5) - 3.0

def _cc_sdf(shape):
    def f(p):
        d = shape(p); z = p[..., 2]
        w = np.where(z < 11.0, 1.5, 1.5 - 0.7 * (z - 11.0) / 3.0)      # wall 1.5 mm, thinning to 0.8 mm at the cutting edge
        wall = np.maximum(d, -(d + w))
        flange = np.maximum(d - CC_FW, -(d + 1.5))
        return np.minimum(extrude(wall, p, 0, CC_H), extrude(flange, p, 0, CC_FL))
    return f

def xmas_cutters(step=0.32):
    designs = [("gingerbread", cc_gingerbread, (-36, -38), (36, 38), "#C98B4A", (-48, 0)),
               ("tree", cc_tree, (-39, -41), (39, 44), "#2F7D4F", (48, 0)),
               ("star", cc_star, (-46, -44), (46, 46), "#E9B949", (0, -95))]
    parts = []
    for n, fn, lo, hi, col, (ox, oy) in designs:
        m = CC_FW + 2
        v, f = mesh(_cc_sdf(fn), (lo[0] - m, lo[1] - m, 0), (hi[0] + m, hi[1] + m, CC_H), step)
        v = v.copy(); v[:, 0] += ox; v[:, 1] += oy + 45
        parts.append((n, v, f, col))
    return dict(parts=parts, print_parts=parts, meta=dict(view=(52, -35), line="functional",
        print_hint="Print as shown, flange down on the bed: no supports, no brim. 0.2 mm layers, 3 walls, 100% of the wall is solid. Each cutter is 14 mm tall with a 2 mm pusher flange; flip it over to cut. For dough and play dough: hand wash in lukewarm water, keep it off the dishwasher. PLA is not guaranteed food safe, so for real cookies use a food-safe filament or press through baking paper. Not a toy for children under 3."))

CATALOG2["xmas-cookie-cutters-3"] = (xmas_cutters, dict(title="Christmas Cookie Cutter Set (3 shapes)", title_vi="Bộ 3 Khuôn Bánh Giáng Sinh", price=0.0,
    blurb="Gingerbread friend, Christmas tree and star cutters with a wide pusher flange, a thin cutting edge and a flat print bed. No supports. Free for the holidays.",
    tags=["christmas", "cookie-cutter", "gingerbread", "baking", "play-dough", "holiday", "free"]))

# ---------- Animal Friends tree ornaments (decor, 2026-11-09) ----------
# Four flat 3 mm plaques (fox, penguin, bear, owl) with a built-in hang hole and raised 1.2 mm colour details
# (light and dark layers sit 0.6 mm into the plaque so they fuse when printed). Flat on the bed, no supports.
OR_T, OR_D0, OR_D1 = 3.0, 2.4, 3.6

def _or_shapes(kind):
    """returns (outline sdf, hole centre, light sdf, dark sdf, body colour)"""
    if kind == "fox":
        def body(p):
            d = ell2(p, (0, 0), 24, 18)
            for s in (1, -1): d = _smin(d, poly2(p, np.array([(s * 9, 11), (s * 24, 8), (s * 21, 29)], float)) - 1.5, 3)
            return _smin(d, circ2(p, (0, 21), 6.5), 3)
        light = lambda p: np.minimum(ell2(p, (0, -8), 13, 9), ell2(p, (0, -3), 5, 7))
        dark = lambda p: np.minimum.reduce([circ2(p, (0, -12), 3.0), circ2(p, (-9, 3), 2.3), circ2(p, (9, 3), 2.3)])
        return body, (0, 21.5), light, dark, "#E07B39"
    if kind == "penguin":
        def body(p):
            d = _smin(ell2(p, (0, -4), 20, 28), circ2(p, (0, 22), 13), 7)
            for s in (1, -1): d = np.minimum(d, ell2(p, (s * 10, -31), 9, 4.5))
            return _smin(d, circ2(p, (0, 36), 6.5), 3)
        light = lambda p: np.minimum(ell2(p, (0, -7), 12, 19), ell2(p, (0, 22), 8, 7))
        dark = lambda p: np.minimum.reduce([circ2(p, (-4.5, 23), 2.0), circ2(p, (4.5, 23), 2.0), poly2(p, np.array([(-3.5, 17), (3.5, 17), (0, 12)], float)) - 0.8])
        return body, (0, 36.5), light, dark, "#34507A"
    if kind == "bear":
        def body(p):
            d = circ2(p, (0, 0), 21)
            for s in (1, -1): d = _smin(d, circ2(p, (s * 16, 16), 7.5), 2)
            return _smin(d, circ2(p, (0, 21), 6.5), 3)
        light = lambda p: np.minimum(ell2(p, (0, -7), 11, 8.5), np.minimum(circ2(p, (-16, 16), 3.8), circ2(p, (16, 16), 3.8)))
        dark = lambda p: np.minimum.reduce([circ2(p, (0, -4), 3.2), circ2(p, (-8, 5), 2.3), circ2(p, (8, 5), 2.3)])
        return body, (0, 21.5), light, dark, "#9B6A43"
    def body(p):   # owl
        d = _smin(ell2(p, (0, -2), 21, 27), circ2(p, (0, 14), 17), 8)
        for s in (1, -1): d = _smin(d, poly2(p, np.array([(s * 8, 26), (s * 20, 24), (s * 18, 38)], float)) - 1.5, 3)
        return _smin(d, circ2(p, (0, 31), 6.0), 3)
    light = lambda p: np.minimum.reduce([circ2(p, (-8.5, 12), 8.2), circ2(p, (8.5, 12), 8.2), ell2(p, (0, -12), 11, 11)])
    dark = lambda p: np.minimum.reduce([circ2(p, (-8.5, 12), 3.8), circ2(p, (8.5, 12), 3.8), poly2(p, np.array([(-3, 6), (3, 6), (0, -1)], float)) - 0.8])
    return body, (0, 31.5), light, dark, "#7B5B3A"

def animal_ornaments(step=0.5):
    kinds = [("fox", (-42, 38)), ("penguin", (42, 38)), ("bear", (-42, -42)), ("owl", (42, -42))]
    parts = []
    for k, (ox, oy) in kinds:
        body, hole, light, dark, col = _or_shapes(k)
        def plaque(p, body=body, hole=hole):
            d = body(p) ; d = np.maximum(d, -(circ2(p, hole, 2.3)))
            return extrude(d, p, 0, OR_T)
        def feat(fn, top, body=body):
            def f(p): return extrude(np.maximum(fn(p), body(p) + 1.2), p, OR_D0, top)
            return f
        lo, hi = (-30, -36, 0), (30, 46, OR_D1 + 0.6)
        for nm, fn, c in ((k, plaque, col), (k + "_light", feat(light, OR_D1), "#FFF4E2"), (k + "_dark", feat(dark, OR_D1 + 0.6), "#2B2E3A")):
            v, f = mesh(fn, lo, hi, step)
            v = v.copy(); v[:, 0] += ox; v[:, 1] += oy
            parts.append((nm, v, f, c))
    return dict(parts=parts, print_parts=parts, meta=dict(view=(52, -35), line="decor",
        print_hint="Print flat as shown, no supports, no brim. 0.2 mm layers, 3 walls. Four plaques of 3 mm with raised colour details: swap filament at layer 12 (2.4 mm) for the light and dark details, or print the plaque in one colour. Thread string or ribbon through the 4.6 mm hang hole. Decoration for the tree, not a toy for children under 3."))

CATALOG2["animal-ornaments-4"] = (animal_ornaments, dict(title="Animal Friends Tree Ornaments (4 pack)", title_vi="Bộ 4 Đồ Treo Cây Thông Hình Thú", price=1.99,
    blurb="Fox, penguin, bear and owl: four flat 3D-printed tree ornaments with raised colour details and a built-in hang hole. No supports, one colour swap.",
    tags=["christmas", "ornament", "fox", "penguin", "bear", "owl", "decor", "holiday", "gift"]))

# ---------- Dragon Egg with a baby dragon inside (figure, 2026-11-10) ----------
# Two egg halves (lip fit, 0.25 mm clearance) and a loose baby dragon that sits inside. Bottom half prints base-down,
# the top half prints rim-down (dome up), the dragon prints on its feet. No supports. Dragon is 4 cm tall: not for under 3.
EG_R, EG_H, EG_W = 30.0, 40.0, 2.4      # egg radius, half-height, wall
EG_FLAT = -33.0                          # flat foot of the egg
EG_LIP = 4.5

def _egg_out(p): return ellipsoid(p, np.zeros(3), (EG_R, EG_R, EG_H))
def _egg_in(p): return ellipsoid(p, np.zeros(3), (EG_R - EG_W, EG_R - EG_W, EG_H - EG_W))

def egg_bottom_sdf(p):
    z = p[..., 2]; rr = np.linalg.norm(p[..., :2], axis=-1)
    shell = np.maximum(_egg_out(p), z)                       # outer, cut at the seam z=0
    shell = np.maximum(shell, EG_FLAT - z)                   # flat foot
    cav = np.maximum(_egg_in(p), (EG_FLAT + EG_W) - z)
    cav = np.maximum(cav, np.where(z > -3.0, rr - 25.2, -1.0))   # inward shoulder below the seam
    cav = np.maximum(cav, z - 0.0)
    body = np.maximum(shell, -cav)
    tube = np.maximum(np.maximum(rr - 27.3, 25.2 - rr), np.maximum(-z, z - EG_LIP))
    return np.minimum(body, tube)

def egg_top_sdf(p):
    z = p[..., 2]; rr = np.linalg.norm(p[..., :2], axis=-1)
    shell = np.maximum(_egg_out(p), -z)
    cav = np.minimum(_egg_in(p), np.maximum(rr - 27.55, np.maximum(-z - 0.0, z - (EG_LIP + 0.3))))
    return np.maximum(shell, -cav)

def _dragon_sdf(P):
    P = P * np.array([1.0, -1.0, 1.0])   # the dragon looks toward -y (toward the viewer)
    x, y, z = P[..., 0], P[..., 1], P[..., 2]
    ax = np.abs(x)
    d = ellipsoid(P, np.array([0, 0, 13.0]), (10.5, 9.5, 13.0))                      # body
    d = sunion(d, ellipsoid(P, np.array([0, 3.0, 27.0]), (7.5, 7.0, 6.5)), 4)       # neck
    d = sunion(d, ellipsoid(P, np.array([0, 5.5, 33.0]), (8.8, 8.8, 7.8)), 3)        # head
    d = sunion(d, ellipsoid(P, np.array([0, 13.5, 31.0]), (5.2, 6.0, 4.0)), 2.5)     # snout
    for s in (1, -1):
        d = sunion(d, ellipsoid(P, np.array([s * 7.0, 7.0, 4.0]), (4.6, 6.5, 4.0)), 3)    # front feet
        d = sunion(d, ellipsoid(P, np.array([s * 8.5, -3.0, 4.0]), (4.6, 6.0, 4.0)), 3)   # back feet
        d = np.minimum(d, cyl_axis(P, (s * 5.0, 6.0, 38.0), (s * 8.0, 0.5, 46.0), 1.7))   # horns
    wing = np.array([(3, 12), (21, 34), (16, 25), (21, 21), (14, 17), (17, 11)], float)   # bat wing outline in (|x|, z)
    wd = poly2(np.stack([ax, z, np.zeros_like(z)], -1), wing)
    d = np.minimum(d, np.maximum(wd - 1.2, np.abs(y + 7.8) - 1.2))
    for i, (cy, cz, r) in enumerate([(-8.5, 12, 2.6), (-9.0, 18, 2.4), (-8.0, 24, 2.2)]):
        d = sunion(d, ellipsoid(P, np.array([0, cy, cz]), (1.6, r, r)), 2)       # back ridge
    tail = [(0, -9, 5, 5.0), (3, -15, 4, 4.2), (9, -19, 3.6, 3.5), (16, -19, 3, 2.7), (21, -15, 2.5, 2.0), (23, -10, 2.2, 1.5)]
    for (tx, ty, tz, r) in tail:
        d = np.minimum(d, sphere(P, np.array([tx, ty, tz]), r))
    for a, b in zip(tail[:-1], tail[1:]):
        d = np.minimum(d, cyl_axis(P, a[:3], b[:3], b[3]))
    for s in (1, -1):   # eye pits
        d = np.maximum(d, -sphere(P, np.array([s * 5.2, 11.0, 35.5]), 1.5))
    return np.maximum(d, -z)

def dragon_egg(step=0.8, egg_step=1.3):
    def part(fn, lo, hi, ox, oy, st):
        v, f = mesh(fn, lo, hi, st)
        v = v.copy(); v[:, 0] += ox; v[:, 1] += oy
        return v, f
    parts = []
    v, f = part(egg_bottom_sdf, (-31, -31, -34), (31, 31, EG_LIP + 1), -36, 20, egg_step); parts.append(("egg_bottom", drop_to_bed(v), f, "#6A4FA3"))
    v, f = part(egg_top_sdf, (-31, -31, -1), (31, 31, 41), 36, 20, egg_step); parts.append(("egg_top", drop_to_bed(v), f, "#4F9FA3"))
    v, f = part(_dragon_sdf, (-28, -24, -1), (14, 22, 48), 0, -42, step); parts.append(("baby_dragon", drop_to_bed(v), f, "#E0643A"))
    return dict(parts=parts, print_parts=parts, meta=dict(view=(34, -25), line="figure",
        print_hint="No supports. Bottom half base-down, top half rim-down with the dome up, dragon on its feet; 0.2 mm layers, 3 walls, 15% infill. The two halves click together over a 0.25 mm lip: a dab of glue is optional. The dragon is about 4.7 cm tall and sits loose inside. Contains small parts: not for children under 3."))

CATALOG2["dragon-egg-baby-dragon"] = (dragon_egg, dict(title="Dragon Egg with Baby Dragon Inside", title_vi="Trứng Rồng Có Rồng Con Bên Trong", price=2.99,
    blurb="A two-part dragon egg that clicks shut around a loose 4.7 cm baby dragon. Prints without supports. Great Christmas stocking surprise.",
    tags=["dragon", "dragon-egg", "surprise", "christmas", "stocking-stuffer", "fantasy", "figure", "gift"]))

# ---------- Wiggle Axolotl (print-in-place, 2026-11-15) ----------
# A 13 cm articulated axolotl on the same captured bicone pins as the Rainbow Wiggle Snake (45-degree overhangs,
# 0.55 mm clearance): 7 segments on 6 pins, a wide smiling head with three flat gill fronds a side, four flat legs
# and a tall narrow tail. Every add-on lies flat on the bed (no overhang); colours are pre-split for AMS.
AX_J = [24.0 + 14.0 * k for k in range(6)]
AX_TIP = AX_J[-1] + 30.0
AX_H, AX_ZC, AX_W, AX_RH, AX_HX = 10.5, 4.5, 6.5, 11.0, 10.0
AX_COL = "#F7A9C4"
AX_ACC = {"gill": "#E0567E", "eye": "#2B2E3A", "spot": "#D9668F"}

def _ax_w(x):
    head = AX_RH * np.sqrt(np.clip(1 - ((x - AX_HX) / AX_RH) ** 2, 0, 1))
    t = np.clip((x - AX_J[-1] - 4.0) / (AX_TIP - AX_J[-1] - 4.0), 0, 1)
    tail = np.where(x > AX_J[-1] + 4.0, AX_W - (AX_W - 2.4) * t ** 1.2, AX_W)
    return np.maximum(head, np.where(x > 14.0, tail, 0.0))

def _ax_h(x):
    t = np.clip((x - AX_J[-1] - 4.0) / (AX_TIP - AX_J[-1] - 4.0), 0, 1)
    h = AX_H - 5.0 * t ** 2.0 + 1.5 * np.exp(-((x - AX_HX) / 7.0) ** 2)
    return np.where(x < AX_HX, np.minimum(h, 3.0 + 1.0 * _ax_w(x)), h)   # round nose: no thin fin where the head narrows

def _ax_body(p, x0, x1):
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    w = np.maximum(_ax_w(x), 1e-3); h = _ax_h(x); zc = np.minimum(AX_ZC, h * 0.45)
    k = np.hypot(y / w, np.maximum(z - zc, 0) / np.maximum(h - zc, 1e-3))
    d = np.where(z > zc, (k - 1.0) * np.minimum(w, h - zc), np.abs(y) - w)
    return np.maximum(np.maximum(d, -z), np.maximum(x0 - x, x - x1))

def _ax_top(x, y):
    w = float(_ax_w(np.array(x))); h = float(_ax_h(np.array(x))); zc = min(AX_ZC, h * 0.45)
    return zc + (h - zc) * np.sqrt(max(0.0, 1 - (y / w) ** 2))

def _ax_features(p, i):
    add, acc = [], {}
    def put(name, s): acc[name] = s if name not in acc else np.minimum(acc[name], s)
    if i == 0:
        for sd in (1, -1):     # three gill fronds a side, flat on the bed, with darker tips
            for (ax, ay), (bx, by), r in [((9.0, 8.5), (5.0, 18.5), 1.8), ((13.0, 9.0), (12.5, 20.5), 1.8), ((16.5, 8.0), (19.5, 17.0), 1.7)]:
                fr = _wf_flat(cap2(p, (ax, sd * ay), (bx, sd * by), r), p, 3.2)
                add.append(fr)
                put("gill", np.maximum(fr, np.hypot(p[..., 0] - bx, p[..., 1] - sd * by) - 4.2))
        for sd in (1, -1):     # little dark eyes (domes added in _ax_seg) and a smile of three dots
            ex, ey = 8.0, sd * 5.4; zt = float(_ax_top(ex, abs(ey)))
            put("eye", sphere(p, np.array([ex, ey, zt - 0.6]), 2.25))
        for sx, sy in [(1.6, 0.0), (1.9, 1.5), (1.9, -1.5), (2.6, 2.9), (2.6, -2.9)]:
            put("eye", sphere(p, np.array([sx, sy, float(_ax_top(sx, abs(sy))) - 0.15]), 0.7))
    if i == 1 or i == 4:       # flat legs with a rounded paddle
        lx = 33.0 if i == 1 else AX_J[3] + 8.0
        for sd in (1, -1):
            leg = _wf_flat(np.minimum(cap2(p, (lx, sd * 5.0), (lx - 3.0, sd * 12.5), 2.0), circ2(p, (lx - 3.2, sd * 12.8), 2.6)), p, 3.0)
            add.append(leg)
    if 2 <= i <= 5:            # two soft spots on the back of each middle segment
        mx = (AX_J[i - 1] + AX_J[i]) / 2 + 2.0
        for sy in (2.4, -2.4):
            yy = sy if i % 2 else -sy * 0.4
            put("spot", sphere(p, np.array([mx + (1.5 if sy > 0 else -1.5), yy, float(_ax_top(mx, abs(yy))) + 0.2]), 1.5))
    return add, acc

def _ax_seg(p, i):
    n = len(AX_J)
    x0 = AX_J[i - 1] if i > 0 else -4.0
    x1 = AX_J[i] if i < n else AX_TIP + 1.0
    s = _ax_body(p, x0, min(x1, AX_TIP + 1.0))
    add, _ = _ax_features(p, i)
    if add: s = np.minimum(s, np.minimum.reduce(add))
    if i < n:
        jx = x1
        wrap = np.maximum(_ax_body(p, jx - SNK_WRAP, jx + SNK_WRAP), circ2(p, (jx, 0), SNK_WRAP))
        s = np.minimum(s, wrap)
        cav = np.minimum(_wf_pin(p, jx) - SNK_CLR, circ2(p, (jx, 0), 2.0 + SNK_CLR))
        slot = np.abs(np.arctan2(p[..., 1], p[..., 0] - jx)) - np.radians(50)
        s = diff(s, cav, slot)
    if i > 0:
        jx = x0
        s = diff(s, circ2(p, (jx, 0), SNK_WRAP + SNK_CLR))
        pin = np.maximum(_wf_pin(p, jx), _ax_body(p, jx - 5, jx + 5))
        neck = np.maximum(extrude(rrect2(p, (jx + 3.8, 0), (3.8, 1.6), 0.5), p, 2.4, 6.6), _ax_body(p, jx, jx + 9))
        s = union(s, pin, neck)
    if i == 0:
        for sd in (1, -1):
            ex, ey = 8.0, sd * 5.4; zt = float(_ax_top(ex, abs(ey)))
            s = union(s, sphere(p, np.array([ex, ey, zt - 1.1]), 2.4))
    return s

def _ax_range(i):
    n = len(AX_J)
    a = (AX_J[i - 1] - 7.0) if i > 0 else -6.0
    b = (AX_J[i] + 7.5) if i < n else AX_TIP + 2.0
    return a, b

def _ax_sdf(segs, accent=None):
    def f(P):
        sh = P.shape[:-1]; Q = P.reshape(-1, 3); out = np.full(len(Q), 50.0)
        for i in segs:
            a, b = _ax_range(i); m = (Q[:, 0] > a - 0.5) & (Q[:, 0] < b + 0.5)
            if not m.any(): continue
            s = _ax_seg(Q[m], i)
            if accent is not None:
                _, acc = _ax_features(Q[m], i)
                s = np.maximum(s, acc[accent]) if accent in acc else np.full(len(s), 50.0)
            out[m] = np.minimum(out[m], s)
        return out.reshape(sh)
    return f

def wiggle_axolotl(step=0.3):
    n = len(AX_J) + 1
    lo, hi = (-6.0, -24.0, 0.0), (AX_TIP + 1.0, 24.0, AX_H + 3.0)
    v, f = mesh(_ax_sdf(range(n)), lo, hi, step)
    names = list(AX_ACC)
    accs = [_ax_sdf(range(n), a) for a in names]
    base = _ax_sdf(range(n))
    bv, bf = mesh(lambda P: diff(base(P), *[a(P) for a in accs]), lo, hi, step)
    colour_parts = [("axolotl", bv, bf, AX_COL)]
    for a, fn in zip(names, accs):
        av, af = mesh(fn, lo, hi, step)
        if len(af): colour_parts.append((f"axolotl_{a}", av, af, AX_ACC[a]))
    # shop preview: the same segments posed in a gentle S after a wiggle (the print file stays straight)
    ang = [0.0] + [np.radians(16) * np.sin(1.0 * k + 0.4) for k in range(1, n)]
    T = [np.eye(3)]; posed = {}
    for i in range(n):
        if i > 0:
            jx = AX_J[i - 1]; c, s_ = np.cos(ang[i]), np.sin(ang[i])
            T.append(T[-1] @ np.array([[c, -s_, jx - c * jx], [s_, c, -s_ * jx], [0, 0, 1]]))
        a, b = _ax_range(i); slo, shi = (a - 1, lo[1], lo[2]), (b + 1, hi[1], hi[2])
        sacc = [_ax_sdf([i], an) for an in names]; sbase = _ax_sdf([i])
        pieces = [("axolotl", mesh(lambda P: diff(sbase(P), *[q(P) for q in sacc]), slo, shi, step))]
        for an, q in zip(names, sacc):
            if an in _ax_features(np.zeros((1, 3)), i)[1]: pieces.append((f"axolotl_{an}", mesh(q, slo, shi, step)))
        for nm, (sv, sf) in pieces:
            if len(sf) == 0: continue
            xy = np.c_[sv[:, :2], np.ones(len(sv))] @ T[i].T
            sv = np.c_[xy[:, :2], sv[:, 2]].astype(np.float32)
            pv, pf = posed.get(nm, (np.zeros((0, 3), np.float32), np.zeros((0, 3), np.int64)))
            posed[nm] = (np.concatenate([pv, sv]), np.concatenate([pf, sf + len(pv)]))
    allv = np.concatenate([pv for pv, _ in posed.values()]); ctr = (allv.max(0) + allv.min(0)) / 2
    cols = {"axolotl": AX_COL, **{f"axolotl_{a}": AX_ACC[a] for a in names}}
    preview = [(nm, pv - np.array([ctr[0], ctr[1], 0], np.float32), pf, cols[nm]) for nm, (pv, pf) in posed.items()]
    return dict(parts=preview, print_parts=[("axolotl", v, f, AX_COL)], expect_shells=n, colour_3mf=colour_parts,
                meta=dict(view=(55, -60), line="print-in-place",
                          print_hint="Prints in one piece, flat on the bed, no supports, no assembly: 7 segments on 6 captured pins, 45-degree overhangs only, 0.55 mm clearance. 0.2 mm layers, 2 walls, PLA. One STL for a single colour (pink or a silk/glow filament), plus a 3MF with the gills, eyes and spots pre-split for AMS colours. Flex each joint gently after printing. Contains small parts: not for children under 3."))

CATALOG2["wiggle-axolotl"] = (wiggle_axolotl, dict(title="Wiggle Axolotl", title_vi="Kỳ Giông Uốn Éo", price=1.49,
    blurb="A 13 cm articulated axolotl with frilly gills and a little smile that prints in one piece and wiggles straight off the bed. No supports, no assembly.",
    tags=["flexi", "print-in-place", "fidget", "axolotl", "stocking-stuffer", "kids"]))

# ---------- LED Tealight Christmas Tree (decor, 2026-11-21) ----------
# A hollow three-tier tree that slips over a standard 38 mm LED tealight. Prints upright, open bottom, no supports:
# tier slopes lean 25-33 degrees from vertical, the scalloped tier skirts flare out at 45 degrees, the diamond
# light windows have 45-degree tops and the star's side arms stay under 50 degrees. LED tealights only, never a flame.
TL_WALL = 2.0
TL_PROF = np.array([(0, 0), (37, 0), (37, 6), (23, 36), (31, 44), (17, 70), (24.5, 77.5), (6.5, 103),
                    (2.6, 110), (0, 117)], float)           # outer (r, z), material on the axis side
TL_TIERS = [(6.0, 36.0, 37.0, 23.0), (44.0, 70.0, 31.0, 17.0), (77.5, 103.0, 24.5, 6.5)]
TL_STAR_Z, TL_STAR_R, TL_STAR_RI = 117.0, 13.0, 6.0

def _tl_rz(P):
    x, y, z = P[..., 0], P[..., 1], P[..., 2]
    r = np.hypot(x, y); th = np.arctan2(y, x)
    # gentle scallops (9 lobes) that grow toward each tier skirt
    amp = np.zeros_like(z)
    for z0, z1, r0, r1 in TL_TIERS:
        t = np.clip((z1 - z) / (z1 - z0), 0, 1)
        amp = np.where((z >= z0 - 8) & (z <= z1), 0.06 * t ** 2, amp)
    r = r / (1.0 + amp * np.cos(9 * th + 0.35 * z / 10))
    return r, th, z

def _tl_tree(P):
    r, th, z = _tl_rz(P)
    d = poly2(np.stack([r, z, np.zeros_like(z)], -1), TL_PROF)
    cav = np.maximum(d + TL_WALL, z - 96.0)           # hollow up to 96 mm, solid tip above
    cav = np.minimum(cav, np.maximum(r - 34.6, z - 5.0))   # open foot: the tealight slides in from below
    shell = np.maximum(d, -cav)
    # diamond light windows: two staggered rows per tier
    holes = []
    for k, (z0, z1, r0, r1) in enumerate(TL_TIERS):
        for row, (fz, n) in enumerate(((0.35, 9), (0.68, 9 if k < 2 else 6))):
            zc = z0 + fz * (z1 - z0); rc = r0 + fz * (r1 - r0)
            off = (row * 0.5 + k * 0.25) * 2 * np.pi / n
            ph = np.mod(th - off + np.pi / n, 2 * np.pi / n) - np.pi / n
            t = rc * ph; s = z - zc
            hs = 3.4 if k < 2 else 2.6
            holes.append(np.maximum((np.abs(t) + np.abs(s)) / np.sqrt(2) - hs / np.sqrt(2), rc - 8 - r))
    return np.maximum(shell, -np.minimum.reduce(holes))

def _tl_star(P):
    x, y, z = P[..., 0], P[..., 1], P[..., 2]
    q = np.stack([x, z - TL_STAR_Z, np.zeros_like(z)], -1)
    d2 = star2(q, TL_STAR_R, TL_STAR_RI)
    rr = np.hypot(x, z - TL_STAR_Z)
    half = 3.4 - 1.6 * np.clip(rr / TL_STAR_R, 0, 1)       # thicker in the middle, like a faceted star
    return np.maximum(d2, np.abs(y) - half)

def tealight_tree(step=0.66):
    lo, hi = (-39, -39, 0), (39, 39, TL_STAR_Z + TL_STAR_R + 1)
    body = lambda P: np.minimum(_tl_tree(P), _tl_star(P))
    v, f = mesh(lambda P: np.maximum(body(P), -P[..., 2]), lo, hi, step)
    tv, tf = mesh(lambda P: np.maximum(np.maximum(_tl_tree(P), -_tl_star(P)), -P[..., 2]), lo, hi, step)
    sv, sf = mesh(lambda P: np.maximum(_tl_star(P), -P[..., 2]), (-12, -4, TL_STAR_Z - 12), (12, 4, TL_STAR_Z + 12), step)
    preview = [("tree", tv, tf, "#2F8F5B"), ("star", sv, sf, "#F2C230")]
    return dict(parts=preview, print_parts=[("tealight_tree", v, f, "#2F8F5B")], expect_shells=1,
                meta=dict(view=(18, -60), line="decor",
                          print_hint="Prints upright in one piece, open side down, no supports, no brim: tier slopes 25-33 degrees, skirts and light windows 45 degrees. 0.2 mm layers, 2-3 walls, 10% infill; green, white or a translucent/silk PLA glows best. Optional filament swap to yellow at 103 mm for the star. Slip it over any standard 38 mm LED tealight (up to 40 mm wide, 40 mm tall with its flame). LED tealights only, never a real candle."))

CATALOG2["led-tealight-tree"] = (tealight_tree, dict(title="LED Tealight Christmas Tree", title_vi="Cây Thông Đèn Nến LED", price=1.99,
    blurb="A 12 cm three-tier Christmas tree with diamond light windows and a star that slips over any 38 mm LED tealight and glows. One piece, no supports.",
    tags=["christmas", "decor", "tealight", "led", "lamp", "tree", "holiday", "gift", "nightlight"]))

# ---------- Screw-Lid Gift Box (functional, 2026-11-22) ----------
# A round 72 mm present box with a screw-on lid and a slot-in bow. Box prints upright, lid prints top-down, bow prints
# flat: no supports anywhere. Right-hand single-start thread, 3.6 mm pitch, 1.4 mm deep, 45-degree flanks and 0.4 mm
# radial (about 0.28 mm normal) clearance. Four raised ribbon bands on the box, 24 grip ribs on the lid.
# Box and lid are exact lathe meshes (lathe_loop: one closed section per angle), so the thread stays sharp and the zip small.
GB_R, GB_BAND, GB_H = 36.0, 1.6, 52.0          # box radius, ribbon band height, shoulder height
GB_R0, GB_TH, GB_P, GB_NECK = 32.0, 1.4, 3.6, 64.0   # thread core radius, depth, pitch, top of the neck
GB_CLR = 0.4
GB_LID0, GB_CEIL, GB_TOP = 52.6, 65.0, 68.2    # lid skirt bottom, inner ceiling, lid top (assembled coordinates)

def _gb_thread(th, z):
    u = np.mod(z - GB_P * th / (2 * np.pi), GB_P)
    return np.clip(GB_TH + 0.2 - np.abs(u - GB_P / 2), 0, GB_TH)

def lathe_loop(thetas, loop):
    """Closed solid from a closed (r, z) section loop for every angle: loop(th) -> (N, M, 2) with matching point order.
    Points on the axis (r = 0) are welded, so floors and lids close. Watertight by construction."""
    L = loop(thetas); N, M = L.shape[:2]
    r, z = L[..., 0], L[..., 1]
    V = np.stack([r * np.cos(thetas)[:, None], r * np.sin(thetas)[:, None], z], -1).reshape(-1, 3)
    idx = np.arange(N * M).reshape(N, M)
    on_axis = (r.reshape(-1) <= 1e-9)
    key = np.where(on_axis, -1 - np.round(z.reshape(-1) * 1e4).astype(np.int64), np.arange(N * M))
    _, first, inv = np.unique(key, return_index=True, return_inverse=True)
    V = V[first]; idx = inv.reshape(N, M)
    a = idx; b = np.roll(idx, -1, 0); c = np.roll(np.roll(idx, -1, 0), -1, 1); d = np.roll(idx, -1, 1)
    F = np.concatenate([np.stack([a, b, c], -1).reshape(-1, 3), np.stack([a, c, d], -1).reshape(-1, 3)])
    F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]
    V = V.astype(np.float32)
    if signed_volume(V, F) < 0: F = F[:, ::-1]
    return V, F.astype(np.int64)

def _gb_bandr(th):
    ph = np.mod(th + np.pi / 4, np.pi / 2) - np.pi / 4
    return GB_R + GB_BAND * (np.abs(GB_R * ph) < 6.0)

def gift_box_loop(th, dz):
    th = th[:, None]; R = _gb_bandr(th)
    zs = np.arange(GB_H, GB_NECK - 1.4 + 1e-6, dz)[None, :] * np.ones_like(th)
    zt = np.linspace(GB_NECK - 1.4, GB_NECK, 8)[None, :] * np.ones_like(th)
    zn = np.concatenate([zs[:, :-1], zt], 1)
    rn = np.minimum(GB_R0 + _gb_thread(th, zn), GB_R0 + GB_TH - (zn - (GB_NECK - 1.4)))
    one = np.ones_like(th); ri = GB_R0 - 2.4
    pts = [np.stack([0 * one, 0 * one], -1), np.stack([R - 0.8, 0 * one], -1), np.stack([R, 0.8 * one], -1),
           np.stack([R, GB_H * one], -1), np.stack(np.broadcast_arrays(rn, zn), -1),
           np.stack([ri * one, GB_NECK * one], -1), np.stack([ri * one, 52.0 * one], -1),
           np.stack([33.6 * one, 48.0 * one], -1), np.stack([33.6 * one, 2.0 * one], -1), np.stack([0 * one, 2.0 * one], -1)]
    return np.concatenate([p if p.ndim == 3 else p[:, None, :] for p in pts], 1)

def gift_lid_loop(th, dz):
    th = th[:, None]; one = np.ones_like(th)
    Ro = GB_R + 0.8 * np.clip(np.cos(24 * th) * 1.6, 0, 1)
    zf = np.arange(GB_LID0, GB_CEIL + 1e-6, dz)[None, :] * one
    rf = GB_R0 + GB_CLR + _gb_thread(th, zf)
    hole = 3.2                                            # bow peg hole (0.2 mm press fit on a 3.0 mm peg)
    pts = [np.stack(np.broadcast_arrays(rf, zf), -1)[:, ::-1][:, ::-1],
           np.stack([hole * one, GB_CEIL * one], -1), np.stack([hole * one, GB_TOP * one], -1),
           np.stack([Ro - 1.0, GB_TOP * one], -1), np.stack([Ro, (GB_TOP - 1.0) * one], -1),
           np.stack([Ro, GB_LID0 * one], -1)]
    out = np.concatenate([p if p.ndim == 3 else p[:, None, :] for p in pts], 1)
    return out

def _gb_bow2(q):                 # bow outline in (x, z): z = 0 sits on the lid, the tab goes below
    d = circ2(q, (0, 11.0), 6.0)
    for s in (1, -1):
        loop = ell2(q, (s * 12.5, 15.0), 12.5, 8.5, s * 0.30)
        tail = poly2(q, np.array([(s * 1.0, 9.0), (s * 15.0, 0.0), (s * 8.5, 0.0), (s * -1.0, 5.0)], float)[::s])
        d = np.minimum.reduce([d, loop, tail])
    wrap = np.maximum(np.abs(q[..., 0]) - 4.0, np.abs(q[..., 1] - 5.5) - 5.5)
    return np.minimum(d, wrap)

def _gb_bow3(P):                 # printed flat (z = thickness); the peg (3.0 mm radius, 3.2 mm long) points along -y
    q = P / 1.3
    body = np.maximum(_gb_bow2(q) * 1.3, np.abs(P[..., 2] - 2.5) - 2.5)
    folds = np.minimum.reduce([np.abs(ell2(q, (s * 13.0, 15.2), 7.0, 3.2, s * 0.30)) * 1.3 - 0.7 for s in (1, -1)])
    body = np.maximum(body, -np.maximum(folds, 4.0 - P[..., 2]))          # 1 mm fold lines pressed into the top face
    peg = np.maximum.reduce([np.hypot(P[..., 0], P[..., 2] - 2.5) - 3.0, np.abs(P[..., 2] - 2.5) - 2.5, -P[..., 1] - 3.2, P[..., 1] - 1.0])
    return np.minimum(body, peg)

def gift_box(step=0.4):
    nth = int(round(288 / step)); th = np.linspace(0, 2 * np.pi, nth, endpoint=False)
    v, f = lathe_loop(th, lambda t: gift_box_loop(t, step * 0.3))
    lv, lf = lathe_loop(th, lambda t: gift_lid_loop(t, step * 0.3))
    bv, bf = mesh(_gb_bow3, (-34, -4, 0), (34, 32, 5), step * 1.25)
    # assembled preview: lid screwed on, bow standing on it with its peg in the hole (x->x, y->-(z-2.5), z->y)
    pb = np.stack([bv[:, 0], -(bv[:, 2] - 2.5), bv[:, 1] + GB_TOP], -1)
    ca, sa = np.cos(np.radians(40)), np.sin(np.radians(40))                        # turned toward the camera (the peg is round)
    pb = np.stack([ca * pb[:, 0] - sa * pb[:, 1], sa * pb[:, 0] + ca * pb[:, 1], pb[:, 2]], -1).astype(np.float32)
    preview = [("box", v, f, "#D63A3A"), ("lid", lv, lf, "#2F8F5B"), ("bow", pb, bf, "#F2C230")]
    plv = lv * np.array([1, -1, -1], np.float32)                                   # lid flipped top-down (a rotation)
    prints = [("box", v, f, "#D63A3A"), ("lid", drop_to_bed(plv + np.array([80, 0, 0], np.float32)), lf, "#2F8F5B"),
              ("bow", drop_to_bed(bv + np.array([0, -70, 0], np.float32)), bf, "#F2C230")]
    return dict(parts=preview, print_parts=prints, expect_shells=3,
                meta=dict(view=(22, -58), line="functional",
                          print_hint="No supports, three parts: box upright, lid top-down (as laid out), bow flat. 0.2 mm layers, 3 walls, 15% infill. Right-hand thread, 3.6 mm pitch, 0.4 mm clearance: screw the lid on gently the first time. Push the bow's peg into the hole on top of the lid (a dab of glue makes it permanent). Inside: 67 mm wide, about 60 mm deep, for small gifts, rolled-up gift cards or treasures. Keep the bow away from children under 3."))

CATALOG2["screw-gift-box"] = (gift_box, dict(title="Screw-Lid Gift Box", title_vi="Hộp Quà Nắp Vặn", price=1.99,
    blurb="A round 72 mm present box with a real screw-on lid, ribbon bands and a slot-in bow. Prints without supports; reusable gift wrap for small presents.",
    tags=["christmas", "gift-box", "gift", "box", "screw-lid", "threaded", "storage", "functional", "holiday"]))

# ---------- Kitty Pencil Cup (functional, 2026-11-29) ----------
# A round pencil cup for a child's desk: two cat ears rise from the rim, a raised face (eyes, nose, cheeks, whiskers,
# smile) on the front and a curled tail on the back. Prints upright, open top, no supports: the walls are vertical and
# every relief is 1.0 mm proud with a 45-degree chamfered underside. The colour details are cut out of the cup exactly
# (no overlap), so the 3MF parts tile the body and a single-colour print is just the cup.
PC_R, PC_W, PC_FLOOR, PC_H = 38.0, 2.4, 3.0, 96.0   # outer radius, wall, floor, rim height
PC_REL = 1.0                                          # relief height
PC_EAR = [(-25.0,), (25.0,)]                          # ear centres along the arc (mm from the front line)

def _pc_cyl(P):
    x, y, z = P[..., 0], P[..., 1], P[..., 2]
    r = np.hypot(x, y); u = PC_R * np.arctan2(x, -y)      # arc length from the front (-y) line
    return r, u, z

def _pc_uz(u, z): return np.stack([u, z, np.zeros_like(z)], -1)

def _pc_ear2(q, inner=False):
    d = np.inf
    for (uc,) in PC_EAR:
        s = 1 if uc > 0 else -1
        if inner: pts = np.array([(uc - s * 9, 99), (uc + s * 6.5, 99), (uc + s * 2, 112)], float); dd = poly2(q, pts) - 0.6
        else: pts = np.array([(uc - s * 15, PC_H - 6), (uc + s * 12, PC_H - 6), (uc + s * 3, 117)], float); dd = poly2(q, pts) - 2.0
        d = np.minimum(d, dd)
    return d

def _pc_face(q):
    """returns (dark 2D sdf, pink 2D sdf) in (u, z)"""
    zc = 60.0
    eyes = np.minimum(ell2(q, (-13, zc + 9), 4.6, 6.4), ell2(q, (13, zc + 9), 4.6, 6.4))
    shine = np.minimum(circ2(q, (-11.4, zc + 11.4), 1.6), circ2(q, (14.6, zc + 11.4), 1.6))
    eyes = np.maximum(eyes, -shine)
    def bar(a, b, w):
        a, b = np.asarray(a, float), np.asarray(b, float); e = b - a
        w2 = q[..., :2] - a; t = np.clip((w2 @ e) / (e @ e), 0, 1)
        return np.linalg.norm(w2 - t[..., None] * e, axis=-1) - w
    whisk = np.inf
    for s in (1, -1):
        for dz, dz2 in ((1.5, 4.0), (-1.5, -2.5)):
            whisk = np.minimum(whisk, bar((s * 27.5, zc + dz - 3), (s * 40, zc + dz2 - 3), 0.8))
    smile = np.inf
    for s in (1, -1):   # two little arcs under the nose (a "w" mouth)
        ring = np.abs(circ2(q, (s * 3.6, zc - 4.0), 3.6)) - 0.8
        smile = np.minimum(smile, np.maximum(ring, q[..., 1] - (zc - 4.0)))
    dark = np.minimum.reduce([eyes, whisk, smile])
    nose = poly2(q, np.array([(-4.0, zc + 1.6), (4.0, zc + 1.6), (0, zc - 2.4)], float)) - 0.8
    cheeks = np.minimum(ell2(q, (-20, zc - 4), 4.8, 3.3), ell2(q, (20, zc - 4), 4.8, 3.3))
    paws = np.inf
    for s in (1, -1):   # two little paw prints near the foot
        pc = (s * 15.0, 16.0)
        paws = np.minimum(paws, ell2(q, pc, 5.2, 4.2))
        for du, dzz in ((-5.2, 5.8), (0, 7.6), (5.2, 5.8)): paws = np.minimum(paws, circ2(q, (pc[0] + du, pc[1] + dzz), 2.1))
    pink = np.minimum.reduce([nose, cheeks, paws, _pc_ear2(q, inner=True)])
    return dark, pink

def _pc_tail2(q):
    """a curled tail on the back (u around +-PC_R*pi): a thick arc from the floor up, ending in a curl"""
    uu = np.where(q[..., 0] < 0, q[..., 0] + 2 * np.pi * PC_R, q[..., 0]) - np.pi * PC_R   # 0 at the back line
    t = np.stack([uu, q[..., 1], np.zeros_like(uu)], -1)
    stem = np.abs(ell2(t, (14, 20), 14, 34)) - 2.6
    stem = np.maximum(stem, -(t[..., 0] - 14))          # left half of the ellipse only
    stem = np.maximum(stem, t[..., 1] - 46)
    curl = np.maximum(np.abs(circ2(t, (5.0, 46), 9.0)) - 2.6, -np.maximum(t[..., 1] - 46, -(t[..., 0] - 5.0)))
    return np.minimum(stem, curl)

def _pc_relief(r, d2, z, zlo=-1e9):
    """raised relief from 0.6 mm inside the wall to PC_REL proud, underside chamfered 45 degrees"""
    out = r - (PC_R + PC_REL)
    inn = (PC_R - 0.6) - r
    cham = d2 + np.maximum(r - PC_R, 0)   # flanks lean 45 degrees above the wall, straight inside it
    return np.maximum.reduce([cham, out, inn])

def _pc_cup(P):
    r, u, z = _pc_cyl(P)
    q2 = np.stack([r - (PC_R - 3.0), z - 3.0, np.zeros_like(z)], -1)
    base = np.where((q2[..., 0] > 0) & (q2[..., 1] < 0), np.hypot(np.maximum(q2[..., 0], 0), np.minimum(q2[..., 1], 0)) - 3.0,
                    np.maximum(r - PC_R, -z))           # rounded 3 mm bottom edge
    outer = np.maximum(base, z - PC_H)
    cup = np.maximum(outer, -(np.maximum(r - (PC_R - PC_W), PC_FLOOR - z)))
    q = _pc_uz(u, z)
    ear = np.maximum.reduce([_pc_ear2(q), r - PC_R, (PC_R - PC_W) - r, (PC_H - 8) - z])
    cup = np.minimum(cup, ear)
    tail = _pc_relief(r, _pc_tail2(q), z)
    tail = np.maximum(tail, 4.0 - z)
    return np.minimum(cup, tail), r, q, z

def _pc_parts(P):
    cup, r, q, z = _pc_cup(P)
    dark2, pink2 = _pc_face(q)
    front = np.abs(q[..., 0]) < 0.5 * np.pi * PC_R           # face only on the front half
    dark = np.where(front, _pc_relief(r, dark2, z), 1.0)
    pink = np.where(front, _pc_relief(r, pink2, z), 1.0)
    pink = np.maximum(pink, -dark)
    feat = np.minimum(dark, pink)
    body = np.maximum(cup, -feat)
    return body, dark, pink

def kitty_pencil_cup(step=0.55):
    lo, hi = (-PC_R - 2, -PC_R - 2, 0), (PC_R + 2, PC_R + 2, 118)
    parts = []
    for i, (nm, c) in enumerate((("cup", "#F2A65A"), ("face_dark", "#2B2E3A"), ("face_pink", "#F49AB5"))):
        if i == 0: v, f = mesh(lambda P: _pc_parts(P)[0], lo, hi, step)
        else:
            flo, fhi = (-PC_R - 2, -PC_R - 2, 8), (PC_R + 2, 0, 116)
            v, f = mesh(lambda P, i=i: _pc_parts(P)[i], flo, fhi, step)
        parts.append((nm, v, f, c))
    return dict(parts=parts, print_parts=parts, colour_3mf=parts, meta=dict(view=(16, -15), line="functional",
        print_hint="Prints upright, open top, no supports, no brim: the walls are vertical and the face and tail stand 1 mm proud with 45-degree flanks. 0.2 mm layers, 3 walls, 15% infill. In one colour print only the cup; with an AMS load the 3MF (cup orange, face dark grey, nose, cheeks, paws and inner ears pink). Holds about 30 pencils or crayons (inside 67 mm wide, 93 mm deep)."))

CATALOG2["kitty-pencil-cup"] = (kitty_pencil_cup, dict(title="Kitty Pencil Cup", title_vi="Cốc Đựng Bút Mèo Con", price=1.49,
    blurb="A round pencil cup with cat ears on the rim, a smiling raised face and a curled tail for a child's desk. Prints upright with no supports; optional 3-colour 3MF.",
    tags=["pencil-holder", "pen-cup", "desk", "kids", "cat", "school", "organizer", "gift", "stocking-stuffer"]))

# ---------- Lucky Goat Keychain (Year of the Goat / Tet 2027, decor, 2026-12-01) ----------
# A flat 4 mm goat-head charm with a reinforced key-ring loop between the horns and raised 1.2 mm colour details
# (gold horns and bell, red collar, pink ears and cheeks, dark eyes and smile) that sit 0.6 mm into the plaque.
GK_T, GK_D0, GK_D1 = 4.0, 3.4, 4.6

def _gk_horn(p, s):
    pts = [(s * 4.0, 10.5), (s * 6.8, 16.5), (s * 11.0, 20.0), (s * 15.5, 19.6), (s * 18.2, 16.4), (s * 17.4, 12.8)]
    rad = [3.6, 3.3, 3.0, 2.7, 2.3, 2.0]
    d = np.full(p.shape[:-1], np.inf)
    for i in range(len(pts) - 1):
        d = np.minimum(d, cap2(p, pts[i], pts[i + 1], rad[i]))
    return d

def _gk_outline(p):
    d = _smin(ell2(p, (0, 1), 12.5, 14.5), ell2(p, (0, -9), 9.5, 7.5), 4)
    for s in (1, -1):
        d = _smin(d, ell2(p, (s * 15.5, 3), 8.0, 4.2, ang=s * 0.35), 2.5)
        d = _smin(d, _gk_horn(p, s), 1.5)
    d = _smin(d, rrect2(p, (0, -16.5), (10.5, 2.8), 2.5), 2)
    d = _smin(d, circ2(p, (0, -21), 3.6), 1.2)
    d = _smin(d, circ2(p, (0, 21), 5.6), 2.5)     # key-ring loop
    return np.maximum(d, -circ2(p, (0, 21.5), 2.5))

def _gk_gold(p):
    return np.minimum.reduce([_gk_horn(p, 1), _gk_horn(p, -1), circ2(p, (0, -21.2), 2.6)])

def _gk_red(p): return np.maximum(rrect2(p, (0, -16.5), (9.0, 1.7), 1.6), -(circ2(p, (0, -21.2), 3.4)))

def _gk_pink(p):
    return np.minimum.reduce([ell2(p, (15.5, 3), 5.2, 2.2, ang=0.35), ell2(p, (-15.5, 3), 5.2, 2.2, ang=-0.35),
                              circ2(p, (8.2, -5.5), 2.2), circ2(p, (-8.2, -5.5), 2.2)])

def _gk_dark(p):
    smile = np.maximum(np.abs(np.linalg.norm(p[..., :2] - np.array([0.0, -9.6]), axis=-1) - 2.8) - 0.6, p[..., 1] + 10.4)
    eyes = np.minimum(ell2(p, (5.5, 1.5), 2.1, 2.7), ell2(p, (-5.5, 1.5), 2.1, 2.7))
    eyes = np.maximum(eyes, -np.minimum(circ2(p, (6.2, 2.6), 0.75), circ2(p, (-4.8, 2.6), 0.75)))   # white catch-lights
    return np.minimum.reduce([eyes, ell2(p, (1.9, -6.2), 0.8, 0.6), ell2(p, (-1.9, -6.2), 0.8, 0.6), smile])

def goat_keychain(step=0.26):
    def plaque(p): return extrude(_gk_outline(p), p, 0, GK_T)
    def feat(fn, inset=0.9):
        def f(p): return extrude(np.maximum(fn(p), _gk_outline(p) + inset), p, GK_D0, GK_D1)
        return f
    lo, hi = (-27, -27, 0), (27, 29, GK_D1 + 0.4)
    parts = []
    for nm, fn, c in (("goat", plaque, "#FBFBF8"), ("gold", feat(_gk_gold), "#E2B24A"), ("red", feat(_gk_red), "#D9443F"),
                      ("pink", feat(_gk_pink), "#F4A6B8"), ("dark", feat(_gk_dark), "#2B2E3A")):
        v, f = mesh(fn, lo, hi, step)
        parts.append((nm, v, f, c))
    return dict(parts=parts, print_parts=parts, meta=dict(view=(64, -12), line="decor",
        print_hint="Print flat as shown, no supports, no brim. 0.2 mm layers, 3-4 walls, 25% infill. A 4 mm goat-head charm (about 45 x 52 mm) with raised colour details: swap filament at layer 18 (3.4 mm), use AMS with the 3MF, or print it in one colour. The 5 mm hole takes a split key ring or a phone-charm cord. A key-ring charm and gift-bag tag, not a toy for children under 3."))

CATALOG2["goat-keychain"] = (goat_keychain, dict(title="Lucky Goat Keychain", title_vi="Móc Khóa Dê Con May Mắn", price=0.0,
    blurb="A flat goat-head charm for the Year of the Goat (Lunar New Year / Tet 2027): gold curled horns and bell, red collar, pink ears, a reinforced key-ring hole. No supports. Free for the new year.",
    tags=["keychain", "lunar-new-year", "tet", "year-of-the-goat", "goat", "charm", "gift", "free"]))

# ---------- Lucky Red Envelope Card Sleeve (Lunar New Year / Tet 2027, functional, 2026-12-05) ----------
# A red-envelope (li xi / hong bao) pocket printed standing up: a 90 x 63 x 2.3 mm slot fits a gift card
# (85.6 x 54 mm) or a folded banknote, thumb notches on both faces, and a raised gold flap line, lucky coin
# and two apricot blossoms on the front. Relief edges slope at 45 degrees so nothing overhangs past 50.
LE_W, LE_H, LE_T, LE_GAP, LE_REL = 48.0, 66.0, 3.0, 1.15, 1.0

def _le_xz(p):              # front-face frame: (x, z) in the 2D helpers, depth = distance out of the front face
    return np.stack([p[..., 0], p[..., 2], -p[..., 1]], -1)

def _le_body(p):
    q = _le_xz(p)
    outer = extrude(rrect2(q, (0, LE_H / 2), (LE_W, LE_H / 2), 4.0), q, -LE_T, LE_T)
    pocket = np.maximum(rrect2(q, (0, LE_H / 2 + 2.5 + 2), (LE_W - 3.0, LE_H / 2 + 2), 1.2), np.abs(p[..., 1]) - LE_GAP)
    notch = np.maximum(circ2(q, (0, LE_H + 1.5), 11.0), np.abs(p[..., 1]) - LE_T - 1)
    return diff(outer, pocket, notch)

def _le_gold2(q):
    flap = np.minimum(cap2(q, (-43.5, 60.0), (0, 41.0), 0.9), cap2(q, (0, 41.0), (43.5, 60.0), 0.9))
    flap = np.maximum(flap, circ2(q, (0, LE_H + 1.5), 12.6) * -1)           # keep clear of the thumb notch
    coin = np.maximum(circ2(q, (0, 24.0), 10.0), -rrect2(q, (0, 24.0), (3.3, 3.3), 0.5))
    ring = np.abs(circ2(q, (0, 24.0), 13.4)) - 0.8
    flowers = []
    for cx in (-31.0, 31.0):
        c = (cx, 15.0)
        petals = np.minimum.reduce([circ2(q, (cx + 3.4 * np.cos(a), 15.0 + 3.4 * np.sin(a)), 2.6)
                                    for a in np.pi / 2 + np.arange(5) * 2 * np.pi / 5])
        flowers.append(np.maximum(petals, -circ2(q, c, 1.1)))
    return np.minimum.reduce([flap, coin, ring] + flowers)

def _le_gold(p):
    q = _le_xz(p); depth = q[..., 2] - LE_T            # 0 on the front face, 1 mm at the top of the relief
    d2 = _le_gold2(q) + np.maximum(depth, 0)           # 45-degree sloped sides
    return np.maximum(d2, np.maximum(-0.4 - depth, depth - LE_REL))

def lucky_envelope(step=0.38):
    lo, hi = (-LE_W - 1, -LE_T - LE_REL - 1, 0), (LE_W + 1, LE_T + 1, LE_H + 1)
    parts = []
    for nm, fn, c in (("envelope", _le_body, "#D9443F"), ("gold", _le_gold, "#E2B24A")):
        v, f = mesh(fn, lo, hi, step)
        parts.append((nm, v, f, c))
    return dict(parts=parts, print_parts=parts, meta=dict(view=(14, -18), line="functional",
        print_hint="Print standing up as shown (the open slot at the top), no supports, no brim. 0.2 mm layers, 3 walls, 15% infill. The slot is 90 x 63 x 2.3 mm: a gift card (85.6 x 54 mm) or a banknote folded to 9 cm wide slides in, and the thumb notches help pull it out. Gold relief is 1 mm proud with 45-degree sides: print both parts with the 3MF on AMS, or in red only and paint the gold. Do not print the slot thinner; it needs 2.3 mm for a card."))

CATALOG2["lucky-envelope-sleeve"] = (lucky_envelope, dict(title="Lucky Red Envelope Card Sleeve", title_vi="Bao Lì Xì In 3D", price=1.49,
    blurb="A reusable red envelope for Lunar New Year / Tet 2027: a stand-up pocket for a gift card or folded banknote, with a raised gold flap, lucky coin and apricot blossoms. Prints upright, no supports.",
    tags=["red-envelope", "lunar-new-year", "tet", "li-xi", "hong-bao", "gift-card-holder", "money-holder", "year-of-the-goat", "gift"]))

# ---------- Lucky Tet Lantern for an LED tealight (Lunar New Year / Tet 2027, decor, 2026-12-06) ----------
# A round red lantern with 12 ribbed gores, a tall diamond light window in every gore, a gold foot ring and a
# gold crown with a hanging loop. Prints upright with the open foot on the bed and no supports: gores lean at
# most 42 degrees, the inside ceiling is a 45-degree cone, the windows have steep pointed ends and the crown has
# a 8 mm vent. The 42 mm foot opening slips over a standard 38 mm LED tealight. LED tealights only, never a flame.
TT_PROF = np.array([(0, 0), (26, 0), (26, 6.5), (28.5, 9.5), (37, 20), (41, 32), (41.5, 40), (41, 48),
                    (37, 60), (29, 71), (20, 81), (20.5, 82), (20.5, 86), (15, 90), (8, 92), (0, 92)], float)
TT_WALL, TT_FOOT, TT_CAP, TT_N = 2.2, 6.5, 80.5, 12

def _tt_rz(P):
    x, y, z = P[..., 0], P[..., 1], P[..., 2]
    r = np.hypot(x, y); th = np.arctan2(y, x)
    w = np.clip((z - 9.0) / 8.0, 0, 1) * np.clip((76.0 - z) / 8.0, 0, 1)   # ribs fade out at foot and crown
    return r * (1.0 + 0.035 * w * (1.0 - np.cos(TT_N * th))), th, z     # grooves between the gores

def _tt_solid(P):
    r, th, z = _tt_rz(P)
    d = poly2(np.stack([r, z, np.zeros_like(z)], -1), TT_PROF)
    rr = np.hypot(P[..., 0], P[..., 1])
    cav = np.maximum(d + TT_WALL, rr + z - 92.0)                    # 45-degree inner ceiling
    cav = np.minimum(cav, np.maximum(rr - 21.0, z - 3.0))           # open foot for the tealight
    cav = np.minimum(cav, rr - 4.0)                                 # crown vent
    shell = np.maximum(d, -cav)
    # one tall diamond window per gore, centred on the gore
    ph = np.mod(th + np.pi / TT_N, 2 * np.pi / TT_N) - np.pi / TT_N
    t = 40.0 * ph; s = P[..., 2] - 40.0
    win = (np.abs(t) / 4.4 + np.abs(s) / 16.0 - 1.0) * 4.4
    win = np.maximum(win, 30.0 - rr)
    # small round windows between the big ones, above and below
    ph2 = np.mod(th, 2 * np.pi / TT_N) - np.pi / TT_N
    dots = np.minimum(np.hypot(40.0 * ph2, P[..., 2] - 25.0), np.hypot(40.0 * ph2, P[..., 2] - 55.0)) - 2.2
    dots = np.maximum(dots, 30.0 - rr)
    return np.maximum(shell, -np.minimum(win, dots))

def _tt_loop(P):
    x, y, z = P[..., 0], P[..., 1], P[..., 2] - 91.5
    q = np.hypot(np.hypot(x, z) - 6.5, y) - 1.8                     # arch over the vent, in the x-z plane
    return np.maximum(q, -z)

def _tt_gold_zone(P):
    z = P[..., 2]
    return np.minimum(z - TT_FOOT, TT_CAP - z)                       # < 0 in the foot ring and the crown

def tet_lantern(step=0.8):
    if step > 1.0: step = 0.9          # build.py asks for a coarser preview; keep the cover and web view smooth
    lo, hi = (-43, -43, 0), (43, 43, 101)
    red = lambda P: np.maximum(np.maximum(_tt_solid(P), -_tt_gold_zone(P)), -P[..., 2])
    gold = lambda P: np.maximum(np.minimum(np.maximum(_tt_solid(P), _tt_gold_zone(P)), _tt_loop(P)), -P[..., 2])
    parts = []
    for nm, fn, c in (("lantern", red, "#D9443F"), ("gold", gold, "#E2B24A")):
        v, f = mesh(fn, lo, hi, step)
        parts.append((nm, v, f, c))
    return dict(parts=parts, print_parts=parts, meta=dict(view=(16, -60), line="decor",
        print_hint="Print upright as shown, open foot on the bed, no supports, no brim: gores lean at most 42 degrees, the inner ceiling is a 45-degree cone and every window has steep pointed ends. 0.2 mm layers, 2 walls, 10% infill. Red and gold: load both STLs together as one multi-part object on AMS, or print in red only with a filament swap at 6.5 mm and 80.5 mm. Translucent or silk red glows best. The 42 mm foot opening slips over any standard 38 mm LED tealight; thread a red cord through the crown loop to hang it. LED tealights only, never a real candle."))

CATALOG2["tet-lantern-tealight"] = (tet_lantern, dict(title="Lucky Tet Lantern (LED tealight)", title_vi="Đèn Lồng Tết May Mắn (nến LED)", price=1.99,
    blurb="A 10 cm red-and-gold Lunar New Year lantern with 12 ribbed gores and glowing diamond windows that slips over any 38 mm LED tealight, with a loop to hang it. Prints upright, no supports.",
    tags=["lantern", "lunar-new-year", "tet", "chinese-new-year", "year-of-the-goat", "tealight", "led", "decor", "nightlight"]))

# ---------- Heart Trinket Box with press-fit lid (Valentine 2027, functional, 2026-12-08) ----------
# A 74 x 68 mm heart box, 30 mm tall, 2.4 mm walls and a 2 mm floor. The lid prints top-down: a 2.4 mm plate
# with a 1.6 mm plug ring that slides 5 mm into the box with 0.25 mm clearance per side (press fit) and a 0.6 mm
# lead-in chamfer. A cream heart border and a small centre heart are 0.6 mm inlays in the lid's top face (first
# three layers), so the colour change needs no supports and the top comes out bed-smooth.
HB_A, HB_H, HB_WALL, HB_FLOOR = 21.7, 30.0, 2.4, 2.0
HB_PLATE, HB_PLUG, HB_CLR, HB_RING, HB_INL = 2.4, 5.0, 0.25, 1.6, 0.6

def _hb_heart(p, a=HB_A, cy=-1.6):
    q = p.copy(); q[..., 1] = q[..., 1] - cy
    r = rot2(q, np.pi / 4)
    sq = rrect2(r, (0, 0), (a, a), 3.0)
    m = a / np.sqrt(2)
    return np.minimum.reduce([sq, circ2(q, (-m, m), a), circ2(q, (m, m), a)])

def _hb_base(P):
    h = _hb_heart(P); z = P[..., 2]
    outer = np.maximum(h, np.maximum(-z, z - HB_H))
    cav = np.maximum(h + HB_WALL, HB_FLOOR - z)
    return np.maximum(outer, -cav)

def _hb_inlay2(P):
    h = _hb_heart(P)
    band = np.maximum(h + 2.0, -(h + 4.0))
    small = _hb_heart(P * np.array([1 / 0.36, 1 / 0.36, 1.0]), cy=-1.6 / 0.36 - 1.0) * 0.36
    return np.minimum(band, small)

def _hb_lid(P):
    h = _hb_heart(P); z = P[..., 2]
    plate = np.maximum(h, np.maximum(-z, z - HB_PLATE))
    top = HB_PLATE + HB_PLUG
    lead = np.clip(z - (top - 0.6), 0, 0.6)                 # chamfer on the plug's leading edge
    ro = h + HB_WALL + HB_CLR + lead                         # outer face of the plug ring
    ring = np.maximum(np.maximum(ro, -(h + HB_WALL + HB_CLR + HB_RING)), np.maximum(HB_PLATE - 0.01 - z, z - top))
    lid = np.minimum(plate, ring)
    return np.maximum(lid, -np.maximum(_hb_inlay2(P), z - HB_INL))   # recess for the inlay

def _hb_inlay(P):
    h = _hb_heart(P); z = P[..., 2]
    return np.maximum(np.maximum(_hb_inlay2(P), h + 0.5), np.maximum(-z, z - HB_INL))

def heart_box(step=0.45):
    if step > 0.6: step = 0.5          # build.py asks for a coarser preview; keep the inlay crisp on the cover
    lo, hi = (-39, -36, 0), (39, 36, HB_H)
    parts = []
    vb, fb = mesh(_hb_base, lo, hi, step); parts.append(("box", vb, fb, "#E8576E"))
    hl = (-39, -36, 0), (39, 36, HB_PLATE + HB_PLUG)
    vl, fl = mesh(_hb_lid, *hl, step); vi, fi = mesh(_hb_inlay, *hl, step)
    pp = [("box", vb, fb, "#E8576E"), ("lid", vl + np.array([84.0, 0, 0], np.float32), fl, "#E8576E"),
          ("lid_inlay", vi + np.array([84.0, 0, 0], np.float32), fi, "#FBF3EA")]
    # display: the lid turned right side up (a half-turn about y keeps the heart and the face winding) beside the box
    def show(v):
        w = v.copy(); w[:, 0] = -w[:, 0]; w[:, 2] = (HB_PLATE + HB_PLUG) - w[:, 2]
        w[:, 0] += 80.0; w[:, 1] -= 8.0
        return w.astype(np.float32)
    disp = [("box", vb, fb, "#E8576E"), ("lid", show(vl), fl, "#E8576E"), ("lid_inlay", show(vi), fi, "#FBF3EA")]
    return dict(parts=disp, print_parts=pp, meta=dict(view=(38, -20), line="functional",
        print_hint="Print the box upright and the lid top-down (as laid out in the files), no supports, no brim. 0.2 mm layers, 3 walls, 15% infill. The cream inlay is the first 0.6 mm of the lid: use the 3MF on AMS, or swap filament at layer 4 (0.6 mm), or print it all in one colour. The plug ring fits the box with 0.25 mm per side; if your printer runs tight, scale the lid to 99.5% in X and Y. A keepsake box for small treasures, not for food and not a toy for children under 3."))

CATALOG2["heart-trinket-box"] = (heart_box, dict(title="Heart Trinket Box (press-fit lid)", title_vi="Hộp Trái Tim Nắp Ấn", price=1.49,
    blurb="A 7 cm heart-shaped keepsake box for Valentine's Day 2027 with a press-fit lid and a cream heart inlay on top, for rings, notes and tiny treasures. No supports.",
    tags=["heart-box", "valentines-day", "trinket-box", "jewelry-box", "keepsake", "ring-box", "gift", "love"]))

# ---------- Lucky Blossom Bud Vase (Tet Dinh Mui 2027, decor, 2026-12-12) ----------
# A 10.4 cm red bud vase for one sprig of apricot (hoa mai) or peach (hoa dao) blossom: a round belly, a 21 mm
# neck and a flared lip, a gold foot and lip band, and a gold branch with six yellow apricot blossoms and six buds
# raised 1 mm round the belly (45-degree flanks, so no supports). 2 mm walls, a 5 mm floor so it does not tip.
# (The profiles' closing edge sits at r = -40 so the axis is not a surface.) Every slope is 34 degrees from vertical or less. Not watertight as printed: dried, silk or paper blossoms, or a
# fresh sprig in a glass tube liner.
BV_PROF = np.array([(-40, 0), (22, 0), (23.5, 1.5), (24, 5), (27, 14), (30, 26), (31, 38), (30, 50), (26, 62),
                    (18, 74), (12.5, 84), (11.5, 90), (12, 96), (14.5, 102), (15, 104), (-40, 104)], float)
BV_OPEN = np.array([(-40, 0), (22, 0), (23.5, 1.5), (24, 5), (27, 14), (30, 26), (31, 38), (30, 50), (26, 62),
                    (18, 74), (12.5, 84), (11.5, 90), (12, 96), (14.5, 102), (15, 104), (15.5, 125), (-40, 125)], float)
BV_WALL, BV_FLOOR, BV_REL, BV_N, BV_R = 2.0, 5.0, 1.0, 6, 31.0
BV_FOOT, BV_LIP = 5.0, 97.0

def _bv_rz(P):
    r = np.hypot(P[..., 0], P[..., 1]); z = P[..., 2]
    return r, z, np.stack([r, z, np.zeros_like(z)], -1)

def _bv_shell(P):
    r, z, q = _bv_rz(P)
    d = poly2(q, BV_PROF)
    cav = np.maximum(poly2(q, BV_OPEN) + BV_WALL, BV_FLOOR - z)
    return np.maximum(d, -cav), d

def _bv_uz(P):
    th = np.arctan2(P[..., 1], P[..., 0])
    per = 2 * np.pi / BV_N
    ph = np.mod(th, per) - per / 2                     # blossom at ph = 0, bud at the seam
    u = BV_R * ph
    return np.stack([u, P[..., 2], np.zeros_like(u)], -1), BV_R * per

def _bv_flower(q, c, rp=3.7, rd=4.3):
    d = circ2(q, c, 3.2)
    for k in range(5):
        a = np.pi / 2 + k * 2 * np.pi / 5
        d = np.minimum(d, circ2(q, (c[0] + rd * np.cos(a), c[1] + rd * np.sin(a)), rp))
    return d

def _bv_2d(P):
    """(yellow petals, gold branch + flower centres) as 2D distances on the unrolled belly"""
    q, W = _bv_uz(P)
    u, z = q[..., 0], q[..., 1]
    zc = 37.0 + 6.0 * np.cos(2 * np.pi * u / W)        # branch: high under the blossom, low at the buds
    branch = np.abs(z - zc) - 1.0
    branch = np.minimum(branch, cap2(q, (7.5, 38.0), (10.6, 49.3), 0.8))     # little twigs up to the buds
    flower = _bv_flower(q, (0.0, 44.0))
    bud = np.minimum(circ2(q, (W / 2, 31.0), 2.4), circ2(q, (-W / 2, 31.0), 2.4))
    bud = np.minimum(bud, circ2(q, (11.0, 51.0), 2.1))
    centre = circ2(q, (0.0, 44.0), 2.1)
    petals = np.maximum(np.minimum(flower, bud), -centre)
    gold = np.minimum(np.maximum(branch, -np.minimum(flower, bud)), centre)
    return petals, gold

def _bv_relief(d, d2):
    """raised 1 mm from the belly, reaching 0.6 mm into the wall, flanks at 45 degrees"""
    return np.maximum.reduce([d2 + np.maximum(d, 0), d - BV_REL, -d - 0.6])

def _bv_parts(P):
    shell, d = _bv_shell(P)
    z = P[..., 2]
    p2, g2 = _bv_2d(P)
    belt = np.abs(z - 40.0) < 16.0
    petals = np.where(belt, _bv_relief(d, p2), 1.0)
    gold_r = np.where(belt, _bv_relief(d, g2), 1.0)
    gold_r = np.maximum(gold_r, -petals)
    feat = np.minimum(petals, gold_r)
    bands = np.maximum(shell, np.minimum(z - BV_FOOT, BV_LIP - z))       # < 0 in the foot and lip bands
    red = np.maximum.reduce([shell, -feat, np.maximum(BV_FOOT - z, z - BV_LIP)])
    gold = np.minimum(bands, gold_r)
    return red, gold, petals

def blossom_vase(step=0.66):
    if step > 0.8: step = 0.75          # build.py asks for a coarser preview; keep the blossoms crisp on the cover
    lo, hi = (-33, -33, 0), (33, 33, 104)
    parts = []
    for i, (nm, c) in enumerate((("vase", "#C8302C"), ("gold", "#D4A23A"), ("blossoms", "#FFD84D"))):
        if i == 2: v, f = mesh(lambda P: _bv_parts(P)[2], (-33, -33, 22), (33, 33, 58), step)
        else: v, f = mesh(lambda P, i=i: _bv_parts(P)[i], lo, hi, step)
        parts.append((nm, v, f, c))
    return dict(parts=parts, print_parts=parts, colour_3mf=parts, meta=dict(view=(14, -62), line="decor",
        print_hint="Print upright, no supports, no brim: every slope is 34 degrees from vertical or less and the blossoms stand 1 mm proud with 45-degree flanks. 0.2 mm layers, 3 walls, 15% infill; the 5 mm floor keeps it from tipping. With an AMS load the 3MF (vase red, foot, lip and branch gold, blossoms yellow; use pink for peach blossom), or print in red only. The neck takes a sprig up to 21 mm thick. Not watertight as printed: use dried, silk or paper blossoms, or put fresh ones in a glass tube liner."))

CATALOG2["tet-blossom-bud-vase"] = (blossom_vase, dict(title="Lucky Blossom Bud Vase (Tet)", title_vi="Bình Hoa Mai Ngày Tết", price=1.49,
    blurb="A 10 cm red-and-gold bud vase for one sprig of apricot or peach blossom at Lunar New Year 2027, with a gold branch and six raised yellow blossoms round the belly. Prints upright, no supports; optional 3-colour 3MF.",
    tags=["vase", "bud-vase", "lunar-new-year", "tet", "chinese-new-year", "year-of-the-goat", "blossom", "decor", "gift"]))

# ---------- Valentine Heart Pals Charms (Valentine 2027 class exchange, decor, 2026-12-13) ----------
# Four flat 4 mm heart-shaped animal faces (bear, kitty, bunny, frog), about 36 x 40 mm each, with a reinforced
# 5 mm ring hole at the top. Raised 1.2 mm colour details (white, rose, dark) sit 0.6 mm into the plaque like the
# goat keychain, so the faces come out with one or two filament swaps. Prints 20+ to a P1S plate for class valentines.
HP_T, HP_D0, HP_D1, HP_A = 4.0, 3.4, 4.6, 10.0
HP_POS = {"bear": (-21.0, 23.0), "kitty": (21.0, 23.0), "bunny": (-21.0, -23.0), "frog": (21.0, -23.0)}
HP_COL = {"bear": "#D9443F", "kitty": "#F4A6B8", "bunny": "#FBFBF8", "frog": "#8FD3A6"}

def _hp_loc(p, kind):
    c = HP_POS[kind]; q = p.copy(); q[..., 0] = p[..., 0] - c[0]; q[..., 1] = p[..., 1] - c[1]; return q

def _hp_heart(q):
    return _hb_heart(q, a=HP_A, cy=-2.5)

def _hp_ears(q, kind, inner=False):
    k = 1.0 if not inner else 0.0
    if kind == "bear":
        r = 4.6 if not inner else 2.4
        return np.minimum(circ2(q, (11.0, 13.6), r), circ2(q, (-11.0, 13.6), r))
    if kind == "kitty":
        d = np.full(q.shape[:-1], np.inf)
        for s in (1, -1):
            pts = np.array([(s * 4.5, 11.0), (s * 13.5, 9.5), (s * 12.0, 21.5)]) if not inner else \
                  np.array([(s * 7.6, 12.6), (s * 11.6, 11.9), (s * 11.0, 17.8)])
            if s < 0: pts = pts[::-1]
            d = np.minimum(d, poly2(q, pts) - (1.2 if not inner else 0.4))
        return d
    if kind == "bunny":
        a, b = (3.4, 9.0) if not inner else (1.6, 6.2)
        return np.minimum(ell2(q, (8.6, 20.5), a, b, ang=0.38), ell2(q, (-8.6, 20.5), a, b, ang=-0.38))
    if kind == "frog":
        r = 5.0 if not inner else 3.2
        return np.minimum(circ2(q, (7.6, 12.4), r), circ2(q, (-7.6, 12.4), r))

def _hp_outline(q, kind):
    d = _smin(_hp_heart(q), _hp_ears(q, kind), 1.8)
    d = _smin(d, circ2(q, (0, 15.6), 4.7), 1.6)          # key-ring loop
    return np.maximum(d, -circ2(q, (0, 16.2), 2.5))

def _hp_dark(q, kind):
    smile = np.maximum(np.abs(np.linalg.norm(q[..., :2] - np.array([0.0, -2.4]), axis=-1) - 2.6) - 0.55, q[..., 1] + 3.4)
    if kind == "frog":
        eyes = np.minimum(circ2(q, (7.6, 12.4), 1.7), circ2(q, (-7.6, 12.4), 1.7))
        smile = np.maximum(np.abs(np.linalg.norm(q[..., :2] - np.array([0.0, 2.0]), axis=-1) - 6.0) - 0.6, q[..., 1] + 1.2)
        return np.minimum(eyes, smile)
    eyes = np.minimum(ell2(q, (4.6, 3.0), 1.5, 1.9), ell2(q, (-4.6, 3.0), 1.5, 1.9))
    eyes = np.maximum(eyes, -np.minimum(circ2(q, (5.1, 3.7), 0.55), circ2(q, (-4.1, 3.7), 0.55)))   # catch-lights
    nose = ell2(q, (0, -0.4), 1.4, 1.0)
    d = np.minimum.reduce([eyes, nose, smile])
    if kind == "kitty":
        for s in (1, -1):
            for dy in (-0.2, -1.8):
                d = np.minimum(d, cap2(q, (s * 9.2, dy), (s * 13.0, dy + (0.5 if dy > -1 else -0.5)), 0.45))
    return d

def _hp_rose(q, kind):
    d = np.minimum(circ2(q, (8.2, -1.6), 1.9), circ2(q, (-8.2, -1.6), 1.9))
    if kind == "frog": d = np.minimum(circ2(q, (8.6, -0.6), 1.9), circ2(q, (-8.6, -0.6), 1.9))
    if kind in ("kitty", "bunny"): d = np.minimum(d, _hp_ears(q, kind, inner=True))
    return d

def _hp_white(q, kind):
    if kind == "bear":
        return np.minimum(ell2(q, (0, -1.6), 4.2, 3.0), _hp_ears(q, kind, inner=True))
    if kind == "frog":
        return _hp_ears(q, kind, inner=True)
    if kind == "kitty":
        return ell2(q, (0, -1.4), 3.6, 2.4)
    return np.full(q.shape[:-1], np.inf)

def _hp_all(p, fn):
    return np.minimum.reduce([fn(_hp_loc(p, k), k) for k in HP_POS])

def heart_pals(step=0.34):
    def plaque(kind):
        def f(p): q = _hp_loc(p, kind); return extrude(_hp_outline(q, kind), p, 0, HP_T)
        return f
    def feat(layer, inset=0.8, gap=0.0):
        def f(p):
            out = []
            for k in HP_POS:
                q = _hp_loc(p, k)
                d = np.maximum(layer(q, k), _hp_outline(q, k) + inset)
                if layer is _hp_white: d = np.maximum(d, -(np.minimum(_hp_dark(q, k), _hp_rose(q, k)) - 0.3))
                if layer is _hp_rose: d = np.maximum(d, -(_hp_dark(q, k) - 0.3))
                out.append(d)
            return extrude(np.minimum.reduce(out), p, HP_D0, HP_D1)
        return f
    def plaque_cut(kind):
        g = plaque(kind)
        def f(p):   # pocket the plaque where the raised details sit, so parts touch but never overlap
            q = _hp_loc(p, kind)
            det = np.minimum.reduce([_hp_dark(q, kind), _hp_rose(q, kind), _hp_white(q, kind)])
            det = np.maximum(det, _hp_outline(q, kind) + 0.8)
            return np.maximum(g(p), -extrude(det, p, HP_D0, HP_D1 + 1))
        return f
    parts = []
    for k in HP_POS:
        c = HP_POS[k]
        v, f = mesh(plaque_cut(k), (c[0] - 20, c[1] - 20, 0), (c[0] + 20, c[1] + 33, HP_T + 0.4), step)
        parts.append((k, v, f, HP_COL[k]))
    lo, hi = (-42, -44, 0), (42, 57, HP_D1 + 0.4)
    for nm, layer, col in (("white", _hp_white, "#FFFFFF"), ("rose", _hp_rose, "#E8576E"), ("dark", _hp_dark, "#2B2E3A")):
        v, f = mesh(feat(layer), lo, hi, step)
        parts.append((nm, v, f, col))
    return dict(parts=parts, print_parts=parts, meta=dict(view=(64, -12), line="decor",
        print_hint="Print flat as shown, no supports, no brim. 0.2 mm layers, 3 walls, 20% infill. Four 4 mm heart charms (about 36 x 40 mm each) with raised colour details: swap filament at layer 18 (3.4 mm), use AMS with the 3MF, or print in one colour. Copy the set on the plate to print 20-24 for a class. The 5 mm hole takes a split ring, a clip or a ribbon for a valentine card, backpack or gift bag. A charm and card tag, not a toy for children under 3."))

CATALOG2["valentine-heart-pals"] = (heart_pals, dict(title="Valentine Heart Pals Charms (4 pack)", title_vi="Bộ 4 Móc Khóa Trái Tim Thú Cưng Valentine", price=0.0,
    blurb="Four flat heart-shaped animal charms for Valentine's Day class exchanges: a bear, a kitty, a bunny and a frog, each with a key-ring hole for a card, backpack or gift bag. No supports; copy the set to print 20+ on one plate. Free for Valentine's 2027.",
    tags=["valentine", "valentines-day", "class-exchange", "classroom", "charm", "keychain", "heart", "kids", "bear", "cat", "bunny", "frog", "free"]))

# ---------- Wiggle Heart Caterpillar (print-in-place, Valentine 2027, 2026-12-20) ----------
# A 12 cm caterpillar of five hearts and a heart tail behind a round smiling head, on the same captured bicone pins
# as the Rainbow Wiggle Snake (45-degree overhangs, 0.55 mm clearance). Each heart's notch wraps the knuckle of the
# heart in front, so the segments swing about 30 degrees each way. Flat-sided with rounded top edges: no supports.
HC_J = [24.0 + 14.0 * k for k in range(6)]
HC_TIP = HC_J[-1] + 17.0
HC_H, HC_R = 10.0, 3.0            # height, top-edge rounding
HC_RL = 5.5                       # heart lobe radius
HC_PINK, HC_RED = "#F58FB0", "#E23D4F"
HC_ACC = {"eye": "#2B2E3A", "cheek": "#D9466F"}

def _hc_ext(d2, p, h=HC_H, r=HC_R):
    """2D shape extruded from the bed to h with a rounded top edge (radius r): vertical walls, flat bottom."""
    qx = d2 + r; qy = p[..., 2] - (h - r)
    out = np.minimum(np.maximum(qx, qy), 0) + np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) - r
    return np.maximum(out, -p[..., 2])

def _hc_heart2(p, x0, tip, rl, lx=5.0):
    """Heart planform: two lobes near x0 (front), point at (tip, 0)."""
    cx = x0 + lx
    pts = []
    for sd in (1, -1):
        C = np.array([cx, sd * rl]); T = np.array([tip, 0.0]); v = T - C; D = np.linalg.norm(v)
        base = np.arctan2(v[1], v[0]); a = np.arccos(rl / D)
        cand = [C + rl * np.array([np.cos(base + s * a), np.sin(base + s * a)]) for s in (1, -1)]
        pts.append(max(cand, key=lambda q: sd * q[1]))
    poly = np.array([[tip, 0.0], pts[0], [cx, rl], [cx, -rl], pts[1]])
    return np.minimum.reduce([circ2(p, (cx, rl), rl), circ2(p, (cx, -rl), rl), poly2(p, poly)])

def _hc_top(x, y):   # top surface height of the head (flat inside, rounded within HC_R of the edge)
    d = 11.0 - np.hypot(x - 10.0, y)
    if d >= HC_R: return HC_H
    return HC_H - HC_R + np.sqrt(max(0.0, HC_R ** 2 - (HC_R - d) ** 2))

def _hc_features(p, i):
    add, acc = [], {}
    def put(name, s): acc[name] = s if name not in acc else np.minimum(acc[name], s)
    if i == 0:
        for sd in (1, -1):    # two flat antennae on the bed ending in little hearts
            add.append(_wf_flat(cap2(p, (4.0, sd * 6.0), (-4.5, sd * 12.0), 1.5), p, 3.0))
            add.append(_wf_flat(circ2(p, (-5.6, sd * 13.0), 2.7), p, 3.0))
            ex, ey = 5.6, sd * 4.6
            put("eye", sphere(p, np.array([ex, ey, _hc_top(ex, ey) - 1.1]), 2.4))
            cx_, cy_ = 9.8, sd * 7.2
            put("cheek", sphere(p, np.array([cx_, cy_, _hc_top(cx_, cy_) - 1.25]), 1.9))
        for sx, sy in [(11.2, 0.0), (10.9, 1.5), (10.9, -1.5), (10.1, 2.8), (10.1, -2.8)]:
            put("eye", sphere(p, np.array([sx, sy, _hc_top(sx, sy) - 0.15]), 0.7))
    return add, acc

def _hc_seg(p, i):
    n = len(HC_J)
    x0 = HC_J[i - 1] if i > 0 else -8.0
    x1 = HC_J[i] if i < n else HC_TIP + 1.0
    if i == 0:
        plan = np.minimum(circ2(p, (10.0, 0), 11.0), rrect2(p, (19.0, 0), (5.0, 5.0), 1.0))
    else:
        tip = x1 if i < n else HC_TIP
        plan = _hc_heart2(p, x0, tip, HC_RL if i < n else 5.0)
    plan = np.maximum(plan, np.maximum(x0 - p[..., 0], p[..., 0] - x1))
    s = _hc_ext(plan, p)
    add, acc = _hc_features(p, i)
    if add: s = np.minimum(s, np.minimum.reduce(add))
    for nm, a in acc.items():
        if nm == "eye" or nm == "cheek": s = np.minimum(s, a)
    if i < n:
        jx = x1
        s = np.minimum(s, _hc_ext(circ2(p, (jx, 0), SNK_WRAP), p))
        cav = np.minimum(_wf_pin(p, jx) - SNK_CLR, circ2(p, (jx, 0), 2.0 + SNK_CLR))
        slot = np.abs(np.arctan2(p[..., 1], p[..., 0] - jx)) - np.radians(50)
        s = diff(s, cav, slot)
    if i > 0:
        jx = x0
        s = diff(s, circ2(p, (jx, 0), SNK_WRAP + SNK_CLR))
        pin = np.maximum(_wf_pin(p, jx), _hc_ext(circ2(p, (jx, 0), 6.0), p))
        neck = extrude(rrect2(p, (jx + 3.8, 0), (3.8, 1.6), 0.5), p, 2.4, 6.6)
        s = union(s, pin, neck)
    return s

def _hc_range(i):
    n = len(HC_J)
    a = (HC_J[i - 1] - 7.0) if i > 0 else -10.0
    b = (HC_J[i] + 7.5) if i < n else HC_TIP + 2.0
    return a, b

def _hc_sdf(segs, accent=None):
    def f(P):
        sh = P.shape[:-1]; Q = P.reshape(-1, 3); out = np.full(len(Q), 50.0)
        for i in segs:
            a, b = _hc_range(i); m = (Q[:, 0] > a - 0.5) & (Q[:, 0] < b + 0.5)
            if not m.any(): continue
            s = _hc_seg(Q[m], i)
            if accent is not None:
                _, acc = _hc_features(Q[m], i)
                s = np.maximum(s, acc[accent]) if accent in acc else np.full(len(s), 50.0)
            out[m] = np.minimum(out[m], s)
        return out.reshape(sh)
    return f

def _hc_col(i): return HC_RED if i % 2 else HC_PINK

def heart_caterpillar(step=0.3):
    n = len(HC_J) + 1
    lo, hi = (-12.0, -19.0, 0.0), (HC_TIP + 1.0, 19.0, HC_H + 2.0)
    v, f = mesh(_hc_sdf(range(n)), lo, hi, step)
    names = list(HC_ACC)
    pinks = [i for i in range(n) if _hc_col(i) == HC_PINK]; reds = [i for i in range(n) if _hc_col(i) == HC_RED]
    accs = [_hc_sdf([0], a) for a in names]
    pk = _hc_sdf(pinks)
    colour_parts = []
    pv_, pf_ = mesh(lambda P: diff(pk(P), *[a(P) for a in accs]), lo, hi, step); colour_parts.append(("pink", pv_, pf_, HC_PINK))
    rv_, rf_ = mesh(_hc_sdf(reds), lo, hi, step); colour_parts.append(("red", rv_, rf_, HC_RED))
    for a, fn in zip(names, accs):
        av, af = mesh(fn, (lo[0], lo[1], lo[2]), (HC_J[0] + 8, hi[1], hi[2]), step)
        if len(af): colour_parts.append((a, av, af, HC_ACC[a]))
    # shop preview: posed in a gentle S after a wiggle (the print file is straight)
    ang = [0.0] + [np.radians(18) * np.sin(1.0 * k + 0.5) for k in range(1, n)]
    T = [np.eye(3)]; posed = {}
    for i in range(n):
        if i > 0:
            jx = HC_J[i - 1]; c, s_ = np.cos(ang[i]), np.sin(ang[i])
            T.append(T[-1] @ np.array([[c, -s_, jx - c * jx], [s_, c, -s_ * jx], [0, 0, 1]]))
        a, b = _hc_range(i); slo, shi = (a - 1, lo[1], lo[2]), (b + 1, hi[1], hi[2])
        sb = _hc_sdf([i]); col = "pink" if _hc_col(i) == HC_PINK else "red"
        if i == 0:
            sacc = [_hc_sdf([0], an) for an in names]
            pieces = [(col, mesh(lambda P: diff(sb(P), *[q(P) for q in sacc]), slo, shi, step))] + \
                     [(an, mesh(q, slo, shi, step)) for an, q in zip(names, sacc)]
        else:
            pieces = [(col, mesh(sb, slo, shi, step))]
        for nm, (sv, sf) in pieces:
            if len(sf) == 0: continue
            xy = np.c_[sv[:, :2], np.ones(len(sv))] @ T[i].T
            sv = np.c_[xy[:, :2], sv[:, 2]].astype(np.float32)
            pv, pf = posed.get(nm, (np.zeros((0, 3), np.float32), np.zeros((0, 3), np.int64)))
            posed[nm] = (np.concatenate([pv, sv]), np.concatenate([pf, sf + len(pv)]))
    allv = np.concatenate([pv for pv, _ in posed.values()]); ctr = (allv.max(0) + allv.min(0)) / 2
    cols = {"pink": HC_PINK, "red": HC_RED, **HC_ACC}
    preview = [(nm, pv - np.array([ctr[0], ctr[1], 0], np.float32), pf, cols[nm]) for nm, (pv, pf) in posed.items()]
    return dict(parts=preview, print_parts=[("caterpillar", v, f, HC_PINK)], expect_shells=n, colour_3mf=colour_parts,
                meta=dict(view=(55, -60), line="print-in-place",
                          print_hint="Prints in one piece, flat on the bed, no supports, no assembly: a head and six hearts on 6 captured pins, 45-degree overhangs only, 0.55 mm clearance. 0.2 mm layers, 2 walls, PLA. One STL for a single colour (red, pink or a silk filament), plus a 3MF pre-split into pink and red hearts, dark eyes and smile and rosy cheeks for AMS. Flex each joint gently after printing. Contains small parts: not for children under 3."))

CATALOG2["wiggle-heart-caterpillar"] = (heart_caterpillar, dict(title="Wiggle Heart Caterpillar", title_vi="Sâu Trái Tim Uốn Éo", price=1.49,
    blurb="A 12 cm caterpillar made of six hearts with a smiling face that prints in one piece and wiggles straight off the bed. A Valentine fidget for class exchanges: no supports, no assembly.",
    tags=["flexi", "print-in-place", "fidget", "valentine", "heart", "caterpillar", "kids"]))

# ---------- Lucky Goat Door Plaque (Lunar New Year / Tet 2027, decor, 2026-12-21) ----------
# A 4 mm red diamond plaque (the shape of a Lunar New Year door sign), 116 mm corner to corner, with a gold border,
# a cream goat face with gold horns in the middle and three yellow apricot blossoms in the corners; a 5.6 mm hanging
# hole in the top corner. Raised 1.2 mm colour details sit 0.6 mm into the plaque, like the Lucky Goat Keychain.
LP_T, LP_D0, LP_D1, LP_A, LP_S, LP_GY = 4.0, 3.4, 4.6, 42.0, 1.25, -5.0
LP_HOLE = (0.0, 47.5)
LP_BLOSSOMS = [(-41.0, 0.0, 1.0), (41.0, 0.0, 1.0), (0.0, -43.0, 0.8), (-22.0, -27.0, 0.62), (22.0, -27.0, 0.62)]

def _lp_outline(p):
    d = rrect2(rot2(p, np.pi / 4), (0, 0), (LP_A, LP_A), 7.0)
    return np.maximum(d, -circ2(p, LP_HOLE, 2.8))

def _lp_border(p):
    d = rrect2(rot2(p, np.pi / 4), (0, 0), (LP_A, LP_A), 7.0)
    band = np.maximum(d + 2.6, -(d + 5.6))
    return np.maximum(band, -circ2(p, LP_HOLE, 6.0))

def _lp_g(p):          # goat space: centred and scaled down so the keychain-sized shapes can be reused
    q = p.copy(); q[..., 0] = p[..., 0] / LP_S; q[..., 1] = (p[..., 1] - LP_GY) / LP_S; return q

def _lp_goat_out(p):
    q = _lp_g(p)
    d = _smin(ell2(q, (0, 1), 12.5, 14.5), ell2(q, (0, -9), 9.5, 7.5), 4)
    for s in (1, -1):
        d = _smin(d, ell2(q, (s * 15.5, 3), 8.0, 4.2, ang=s * 0.35), 2.5)
        d = _smin(d, _gk_horn(q, s), 1.5)
    d = _smin(d, rrect2(q, (0, -16.5), (10.5, 2.8), 2.5), 2)
    d = _smin(d, circ2(q, (0, -21), 3.6), 1.2)
    return d * LP_S

def _lp_blossom(p, cx, cy, k):
    d = np.full(p.shape[:-1], np.inf)
    for i in range(5):
        a = np.pi / 2 + i * 2 * np.pi / 5
        d = np.minimum(d, circ2(p, (cx + 4.2 * k * np.cos(a), cy + 4.2 * k * np.sin(a)), 3.5 * k))
    return d

def _lp_gold(p):
    q = _lp_g(p)
    goat = np.minimum.reduce([_gk_horn(q, 1), _gk_horn(q, -1), circ2(q, (0, -21.2), 2.6),
                              rrect2(q, (0, -16.5), (9.0, 1.7), 1.6)]) * LP_S
    centres = np.minimum.reduce([circ2(p, (bx, by), 1.9 * k) for bx, by, k in LP_BLOSSOMS])
    return np.minimum.reduce([_lp_border(p), goat, centres])

def _lp_pink(p):
    q = _lp_g(p)
    return np.minimum.reduce([ell2(q, (15.5, 3), 5.2, 2.2, ang=0.35), ell2(q, (-15.5, 3), 5.2, 2.2, ang=-0.35),
                              circ2(q, (8.2, -5.5), 2.2), circ2(q, (-8.2, -5.5), 2.2)]) * LP_S

def _lp_dark(p):
    q = _lp_g(p)
    return _gk_dark(q) * LP_S

def _lp_yellow(p):
    d = np.minimum.reduce([_lp_blossom(p, bx, by, k) for bx, by, k in LP_BLOSSOMS])
    return np.maximum(d, -np.minimum.reduce([circ2(p, (bx, by), 1.9 * k) for bx, by, k in LP_BLOSSOMS]))

def _lp_cream(p):
    return np.maximum(_lp_goat_out(p), -np.minimum.reduce([_lp_gold(p), _lp_pink(p), _lp_dark(p)]))

def goat_plaque(step=0.34):
    if step > 0.45: step = 0.4
    def plaque(p): return extrude(_lp_outline(p), p, 0, LP_T)
    def feat(fn, inset=0.8):
        def f(p): return extrude(np.maximum(fn(p), _lp_outline(p) + inset), p, LP_D0, LP_D1)
        return f
    lo, hi = (-62, -62, 0), (62, 62, LP_D1 + 0.4)
    parts = []
    for nm, fn, c in (("plaque", plaque, "#C8302C"), ("gold", feat(_lp_gold), "#E2B24A"), ("goat", feat(_lp_cream), "#FBFBF8"),
                      ("blossoms", feat(_lp_yellow), "#FFD84D"), ("pink", feat(_lp_pink), "#F4A6B8"), ("dark", feat(_lp_dark), "#2B2E3A")):
        v, f = mesh(fn, lo, hi, step)
        parts.append((nm, v, f, c))
    return dict(parts=parts, print_parts=parts, meta=dict(view=(70, -10), line="decor",
        print_hint="Print flat as shown, no supports, no brim. 0.2 mm layers, 3 walls, 15% infill. A 4 mm red diamond plaque (116 x 116 mm corner to corner) with raised 1.2 mm details: swap to gold (or white) at layer 18 (3.4 mm), or load the 3MF with an AMS (plaque red; border, horns, collar and blossom centres gold; goat cream; blossoms yellow; ears and cheeks pink; eyes and smile dark), or print it in red only. Hang it from a pin, ribbon or command hook through the 5.6 mm hole in the top corner. A decoration, not a toy."))

CATALOG2["lucky-goat-plaque"] = (goat_plaque, dict(title="Lucky Goat Door Plaque (Lunar New Year)", title_vi="Biển Treo Cửa Dê Con May Mắn", price=1.49,
    blurb="A red-and-gold diamond plaque for the door or wall at Lunar New Year / Tet 2027 (Year of the Goat): a smiling goat with gold horns, a gold border and yellow apricot blossoms. Prints flat, no supports; optional 6-colour 3MF.",
    tags=["plaque", "door-sign", "wall-decor", "lunar-new-year", "tet", "chinese-new-year", "year-of-the-goat", "goat", "decor", "gift"]))

# ---------- Valentine Wiggle Pals (print-in-place, Valentine 2027, 2026-12-23) ----------
# Four face-up animal friends (bear, bunny, kitty, puppy), each a smiling head, a tummy with a raised heart, a lower body
# with two feet and a heart tail, on the same captured bicone pins as the Rainbow Wiggle Snake (45-degree overhangs,
# 0.55 mm clearance). Everything stands flat on the bed: ears, arms and feet are low flat shapes, so no supports.
VP_HC = (13.6, 12.6)                                   # head half-width (across y) and half-length (along x)
VP_J = [19.0, 38.5, 55.5]                              # joints along x; the head's centre is x = 0, ears towards -x
VP_TIP = VP_J[-1] + 17.0
VP_H, VP_D0, VP_D1 = 10.0, 9.4, 10.9
VP_Y = {"bear": -51.0, "bunny": -17.0, "kitty": 17.0, "puppy": 51.0}
VP_COL = {"bear": "#B8834F", "bunny": "#FBFBF8", "kitty": "#F4A6B8", "puppy": "#F4E3C2"}
VP_ACC = {"white": "#FFFFFF", "rose": "#E8576E", "dark": "#2B2E3A", "brown": "#7A4E33", "red": "#D92F3F"}

def _vp_uv(p):                                         # face frame: u across, v up (towards the ears)
    return np.stack([p[..., 1], -p[..., 0], p[..., 2]], -1)

def _vp_ears(q, kind, inner=False):
    if kind == "bear":
        r = 5.0 if not inner else 2.7
        return np.minimum(circ2(q, (9.8, 11.2), r), circ2(q, (-9.8, 11.2), r))
    if kind == "bunny":
        a, b = (3.9, 9.5) if not inner else (1.9, 6.4)
        return np.minimum(ell2(q, (6.6, 18.6), a, b, ang=-0.16), ell2(q, (-6.6, 18.6), a, b, ang=0.16))
    if kind == "kitty":
        d = np.full(q.shape[:-1], np.inf)
        for s in (1, -1):
            pts = np.array([(s * 3.8, 10.0), (s * 12.0, 6.0), (s * 11.6, 17.0)]) if not inner else \
                  np.array([(s * 7.6, 11.4), (s * 11.0, 10.0), (s * 10.9, 14.6)])
            if s < 0: pts = pts[::-1]
            d = np.minimum(d, poly2(q, pts) - (1.4 if not inner else 0.4))
        return d
    d = np.full(q.shape[:-1], np.inf)                  # puppy: floppy ears hanging down the sides of the head
    if not inner:
        for s in (1, -1): d = np.minimum(d, np.minimum(cap2(q, (s * 10.5, 9.0), (s * 15.2, 4.0), 3.6), cap2(q, (s * 15.2, 4.0), (s * 16.0, -4.0), 3.6)))
    return d

def _vp_head2(q): return ell2(q, (0, 0), *VP_HC)

def _vp_face(q, kind):
    """2D colour layers of the face, all inside the flat top of the head: {colour: sdf}, first listed wins"""
    eyes = np.minimum(ell2(q, (4.9, 2.6), 1.75, 2.2), ell2(q, (-4.9, 2.6), 1.75, 2.2))
    eyes = np.maximum(eyes, -np.minimum(circ2(q, (5.5, 3.5), 0.65), circ2(q, (-4.3, 3.5), 0.65)))
    smile = np.minimum(*[np.maximum(np.abs(circ2(q, (s * 1.45, -3.2), 1.45)) - 0.5, q[..., 1] + 3.2) for s in (1, -1)])
    nose = ell2(q, (0, -1.2), 1.7, 1.15)
    stem = cap2(q, (0, -1.6), (0, -3.2), 0.45)
    dark = np.minimum.reduce([eyes, smile, stem])
    rose = np.minimum(circ2(q, (8.4, -2.2), 1.9), circ2(q, (-8.4, -2.2), 1.9))
    white = ell2(q, (0, -2.8), 5.0, 3.5)
    out = {}
    if kind in ("bear", "puppy"): dark = np.minimum(dark, nose)
    else: rose = np.minimum(rose, nose); dark = np.maximum(dark, -(nose - 0.35))
    if kind == "kitty":
        for s in (1, -1):
            for dy in (0.9, -5.0): dark = np.minimum(dark, cap2(q, (s * 8.0, dy - (0.0 if dy > 0 else -0.2)), (s * 10.6, dy + (0.6 if dy > 0 else -0.4)), 0.5))
    out["dark"] = dark; out["rose"] = rose
    if kind != "bunny": out["white"] = white
    if kind == "puppy": out["brown"] = ell2(q, (-5.0, 3.0), 3.7, 4.2, ang=0.15)
    return out

def _vp_heart(p, cx, k):                               # a small raised heart, the right way up for the face
    return _hb_heart(np.stack([p[..., 1] / k, -(p[..., 0] - cx) / k, p[..., 2]], -1), a=10.0, cy=-2.5) * k

def _vp_parts(p, kind, i):
    """(solids added to segment i, accent solids {colour: region}); every accent region is cut from the finished segment"""
    q = _vp_uv(p); add, acc = [], {}
    def put(nm, s): acc[nm] = s if nm not in acc else np.minimum(acc[nm], s)
    def layers(ls, z0, z1):                            # raised colour details; earlier layers win where they overlap
        taken = None
        for nm, d in ls:
            dd = d if taken is None else np.maximum(d, -taken)
            add.append(extrude(d, p, z0 - 0.4, z1)); put(nm, np.maximum(dd, z0 - p[..., 2]))
            taken = d if taken is None else np.minimum(taken, d)
    if i == 0:
        ear = _vp_ears(q, kind); eh = 7.5 if kind == "puppy" else 6.5
        add.append(_hc_ext(ear, p, h=eh, r=1.6))
        if kind == "puppy": put("brown", np.maximum(ear, -(_vp_head2(q) - 0.0)))
        else:
            inn = np.maximum(_vp_ears(q, kind, True), -(_vp_head2(q) - 0.9))
            layers([("white" if kind == "bear" else "rose", inn)], eh - 0.6, eh + 0.8)
        face = _vp_face(q, kind); inset = _vp_head2(q) + 1.9
        layers([(nm, np.maximum(d, inset)) for nm, d in face.items()], VP_D0, VP_D1)
    elif i == 1:                                       # tummy: two stubby arms and a raised heart
        for s in (1, -1): add.append(_hc_ext(cap2(p, (VP_J[0] + 6.0, s * 7.0), (VP_J[0] + 9.6, s * 12.2), 2.9), p, h=6.5, r=1.6))
        layers([("red", _vp_heart(p, VP_J[0] + 9.9, 0.36))], VP_D0, VP_D1)
    elif i == 2:                                       # lower body: two feet with toe pads
        for s in (1, -1):
            c = (VP_J[1] + 9.0, s * 11.0)
            add.append(_hc_ext(np.minimum(circ2(p, c, 4.2), cap2(p, (VP_J[1] + 7.0, s * 6.0), c, 3.4)), p, h=6.5, r=1.6))
            layers([("rose" if kind != "bear" else "white", circ2(p, c, 2.1))], 5.9, 7.3)
    return add, acc

def _vp_seg(p, kind, i):
    n = len(VP_J)
    x0 = VP_J[i - 1] if i > 0 else -40.0
    x1 = VP_J[i] if i < n else VP_TIP + 1.0
    if i == 0: plan = np.minimum(_vp_head2(_vp_uv(p)), rrect2(p, (VP_J[0] - 5.0, 0), (5.0, 5.0), 1.0))
    elif i < n: plan = np.minimum(rrect2(p, ((x0 + 1.5 + x1 - 5.0) / 2, 0), ((x1 - x0 - 6.5) / 2, 8.6 if i == 1 else 8.0), 3.6), rrect2(p, (x1 - 5.0, 0), (5.0, 5.0), 1.0))
    else: plan = _hc_heart2(p, x0, VP_TIP, 6.2, lx=5.4)
    plan = np.maximum(plan, np.maximum(x0 - p[..., 0], p[..., 0] - x1))
    s = _hc_ext(plan, p)
    add, _ = _vp_parts(p, kind, i)
    if add: s = np.minimum(s, np.minimum.reduce(add))
    if i < n:
        s = np.minimum(s, _hc_ext(circ2(p, (x1, 0), SNK_WRAP), p))
        cav = np.minimum(_wf_pin(p, x1) - SNK_CLR, circ2(p, (x1, 0), 2.0 + SNK_CLR))
        slot = np.abs(np.arctan2(p[..., 1], p[..., 0] - x1)) - np.radians(50)
        s = diff(s, cav, slot)
    if i > 0:
        s = diff(s, circ2(p, (x0, 0), SNK_WRAP + SNK_CLR))
        pin = np.maximum(_wf_pin(p, x0), _hc_ext(circ2(p, (x0, 0), 6.0), p))
        neck = extrude(rrect2(p, (x0 + 3.8, 0), (3.8, 1.6), 0.5), p, 2.4, 6.6)
        s = union(s, pin, neck)
    return s

def _vp_range(i):
    n = len(VP_J)
    return (VP_J[i - 1] - 7.0) if i > 0 else -32.0, (VP_J[i] + 7.5) if i < n else VP_TIP + 2.0

def _vp_sdf(kind, segs, part=None):
    """part None: everything; "body": the animal's own colour; an accent name: that colour's region (the heart tail is red)"""
    n = len(VP_J)
    def f(P):
        sh = P.shape[:-1]; Q = P.reshape(-1, 3); out = np.full(len(Q), 50.0)
        for i in segs:
            a, b = _vp_range(i); m = (Q[:, 0] > a - 0.5) & (Q[:, 0] < b + 0.5)
            if not m.any(): continue
            s = _vp_seg(Q[m], kind, i)
            if part is not None:
                acc = _vp_parts(Q[m], kind, i)[1] if i < n else {}
                if i == n: s = s if part == "red" else np.full(len(s), 50.0)
                elif part == "body": s = diff(s, *acc.values()) if acc else s
                else: s = np.maximum(s, acc[part]) if part in acc else np.full(len(s), 50.0)
            out[m] = np.minimum(out[m], s)
        return out.reshape(sh)
    return f

def _vp_mesh(fn, lo, hi, step):
    try: return mesh(fn, lo, hi, step)
    except (ValueError, RuntimeError): return np.zeros((0, 3), np.float32), np.zeros((0, 3), np.int64)   # this colour is not on this friend

def _vp_friend(args):
    """One friend: (print mesh, {colour: mesh} straight, {colour: [mesh]} posed for the shop preview)."""
    k, kind, y, step = args
    n = len(VP_J) + 1
    lo, hi = (-30.0, -21.0, 0.0), (VP_TIP + 1.0, 21.0, VP_D1 + 0.6)
    off = np.array([0, y, 0], np.float32); names = ["body"] + list(VP_ACC)
    straight, posed = [], []
    prn = step <= 0.3                                      # build.py calls again with a coarser step just for the shop preview
    v, f = mesh(_vp_sdf(kind, range(n)), lo, hi, step) if prn else (np.zeros((0, 3), np.float32), np.zeros((0, 3), np.int64))
    for nm in names if prn else []:
        pv, pf = _vp_mesh(_vp_sdf(kind, range(n), nm), lo, hi, step)
        if len(pf): straight.append((kind if nm == "body" else nm, pv + off, pf))
    T = np.eye(3); bend = [0, 13, -20, 24] if k % 2 else [0, -13, 20, -24]
    for i in range(0 if prn else n):
        if i > 0:
            jx = VP_J[i - 1]; c, s_ = np.cos(np.radians(bend[i])), np.sin(np.radians(bend[i]))
            T = T @ np.array([[c, -s_, jx - c * jx], [s_, c, -s_ * jx], [0, 0, 1]])
        a, b = _vp_range(i)
        for nm in names:
            sv, sf = _vp_mesh(_vp_sdf(kind, [i], nm), (a - 1, lo[1], 0), (b + 1, hi[1], hi[2]), 0.6)
            if not len(sf): continue
            xy = np.c_[sv[:, :2], np.ones(len(sv))] @ T.T
            posed.append((kind if nm == "body" else nm, np.c_[xy[:, 0], xy[:, 1] + (k - 1.5) * 41.0, sv[:, 2]], sf))
    return (kind, v + off, f, VP_COL[kind]), straight, posed

def valentine_wiggle_pals(step=0.3):   # keep the print mesh at 0.3: a 0.4 mm grid bridges the 0.55 mm joint gaps on the diagonal (the shell check caught it)
    from multiprocessing import get_context
    n = len(VP_J) + 1
    with get_context("fork").Pool(4) as pool: res = pool.map(_vp_friend, [(k, kind, y, step) for k, (kind, y) in enumerate(VP_Y.items())])
    cols = {**VP_COL, **VP_ACC}
    def merge(lists):
        d = {}
        for nm, v, f in (t for l in lists for t in l):
            a, b = d.get(nm, (np.zeros((0, 3), np.float32), np.zeros((0, 3), np.int64)))
            d[nm] = (np.concatenate([a, v]).astype(np.float32), np.concatenate([b, f + len(a)]))
        return [(nm, v - np.array([25.0, 0, 0], np.float32), f, cols[nm]) for nm, (v, f) in d.items()]
    return dict(parts=merge(r[2] for r in res), print_parts=[r[0] for r in res], expect_shells=4 * n, colour_3mf=merge(r[1] for r in res),
                meta=dict(view=(62, -90), line="print-in-place",
                          print_hint="Four wiggle friends on one plate (or print one at a time). Print-in-place, flat on the bed, no supports, no assembly: each has a head, two body pieces and a heart tail on 3 captured pins, 45-degree overhangs only, 0.55 mm clearance. 0.2 mm layers, 2 walls, PLA. One STL per friend for a single colour each, plus a 3MF pre-split by colour for AMS. Copy friends on the plate for a class set. Flex each joint gently after printing. Contains small parts: not for children under 3."))

CATALOG2["valentine-wiggle-pals"] = (valentine_wiggle_pals, dict(title="Valentine Wiggle Pals (4 minis)", title_vi="Bộ 4 Bạn Uốn Éo Valentine", price=2.49,
    blurb="Four articulated Valentine animals that print in one piece each: a bear, a bunny, a kitty and a puppy with a heart on the tummy and a heart for a tail. Made for class exchanges: no supports, no assembly.",
    tags=["flexi", "print-in-place", "fidget", "valentine", "valentines-day", "class-exchange", "heart", "bear", "bunny", "cat", "dog", "kids"]))

# ---------- Hop Pals (jumping spring toys, 2026-12-24) ----------
# Three press-and-hop friends (frog, bunny, goat kid) printed lying on their side. Each is one piece: a foot bar, a C-shaped
# spring leg and a body whose front paws stop the squeeze after HP_GAP mm. Lying down, every layer runs along the spring, so
# it bends in its strongest direction. By curved-beam sums the full squeeze is about 9 N and 1 % strain in PLA (yield is ~2 %).
# Plan view: x = forwards, y = up when the toy stands. Raised colour details are on the top face only, so no supports.
HP_W, HP_R, HP_T, HP_CX, HP_GAP = 14.0, 11.0, 1.8, -4.0, 7.0
HP_CY = HP_R + HP_T / 2
HP_COL = {"frog": "#6DBB4E", "bunny": "#FBFBF8", "goat": "#F4E3C2"}
HP_ACC = {"white": "#FFFFFF", "dark": "#2B2E3A", "red": "#D92F3F", "rose": "#F08FA6", "lime": "#B9E08A", "gold": "#E2B24A"}

def _hp_spring(p):
    ring = np.abs(circ2(p, (HP_CX, HP_CY), HP_R)) - HP_T / 2
    return np.maximum(ring, p[..., 0] - HP_CX)

def _hp_plan(p, kind):
    top = 2 * HP_R + HP_T                               # the spring's upper end runs into the belly here
    foot = np.minimum(rrect2(p, (5.0, 1.2), (10.5, 1.2), 1.1), circ2(p, (14.5, 2.3), 2.3))
    paw = cap2(p, (10.0, top), (10.6, 2.4 + HP_GAP + 2.2), 2.2)      # front paws: touch the foot bar at full squeeze
    belly = rrect2(p, (2.0, top + 1.4), (8.0, 2.4), 1.8)
    if kind == "frog":
        b = _smin(ell2(p, (1.5, 31.0), 16.5, 9.0), circ2(p, (9.0, 32.5), 8.6), 4)
        b = _smin(b, circ2(p, (8.4, 41.0), 5.6), 2.0)
    elif kind == "bunny":
        b = _smin(ell2(p, (-2.0, 30.0), 13.0, 8.6), circ2(p, (9.0, 36.0), 9.4), 4)
        b = np.minimum(b, circ2(p, (-15.2, 31.5), 4.6))
        b = _smin(b, np.minimum(ell2(p, (3.6, 50.0), 3.7, 10.0, ang=0.32), ell2(p, (10.6, 51.5), 3.5, 9.6, ang=-0.02)), 1.0)
    else:
        b = _smin(ell2(p, (-2.0, 30.0), 13.5, 8.6), ell2(p, (10.0, 37.0), 9.0, 8.4), 4)
        b = np.minimum(b, cap2(p, (-13.5, 34.0), (-17.2, 37.6), 2.4))                                # tail
        b = _smin(b, ell2(p, (16.0, 34.5), 5.6, 4.6), 2.0)                                           # muzzle
        b = _smin(b, cap2(p, (15.4, 30.4), (14.6, 27.0), 1.7), 1.0)                                  # beard
        b = np.minimum(b, _hp_horn(p)); b = _smin(b, _hp_gear(p), 0.8)
    return np.minimum.reduce([_hp_spring(p), foot, _smin(np.minimum(b, belly), paw, 1.5)])

def _hp_horn(p): return np.minimum(cap2(p, (9.6, 43.5), (6.8, 49.0), 2.5), cap2(p, (6.8, 49.0), (1.8, 51.2), 1.9))
def _hp_gear(p): return ell2(p, (0.4, 40.0), 6.2, 3.0, ang=-0.35)

def _hp_heart(p, cx, cy, k): return _hb_heart(np.stack([(p[..., 0] - cx) / k, (p[..., 1] - cy) / k, p[..., 2]], -1), a=10.0, cy=-2.5) * k

def _hp_eye(p, x, y, r):
    glint = circ2(p, (x + 0.32 * r, y + 0.36 * r), 0.34 * r)
    return np.maximum(circ2(p, (x, y), r), -glint)

def _hp_smile(p, x, y, r): return np.maximum(np.abs(circ2(p, (x, y), r)) - 0.55, p[..., 1] - (y - 0.25 * r))

def _hp_layers(p, kind):
    """2D colour details {name: sdf}, first listed wins where they overlap"""
    out = {}
    if kind == "frog":
        eye = _hp_eye(p, 9.0, 41.2, 2.6)
        out["dark"] = np.minimum(eye, _hp_smile(p, 11.0, 34.0, 4.2)); out["white"] = np.maximum(circ2(p, (8.6, 41.0), 4.1), -circ2(p, (9.0, 41.2), 2.6))
        out["rose"] = circ2(p, (4.6, 33.6), 1.8); out["red"] = _hp_heart(p, -2.6, 28.8, 0.36)
        out["lime"] = np.minimum.reduce([circ2(p, (-9.0, 33.0), 1.8), circ2(p, (-4.2, 35.8), 1.3), circ2(p, (-10.6, 28.4), 1.2)])
    elif kind == "bunny":
        out["dark"] = np.minimum(_hp_eye(p, 10.2, 38.2, 2.2), _hp_smile(p, 13.4, 33.8, 2.3))
        out["rose"] = np.minimum.reduce([circ2(p, (6.6, 33.8), 1.8), ell2(p, (16.0, 36.4), 1.3, 1.0), ell2(p, (3.4, 50.8), 1.6, 6.4, ang=0.32), ell2(p, (10.6, 52.2), 1.5, 6.0, ang=-0.02)])
        out["red"] = _hp_heart(p, -4.4, 29.0, 0.36)
    else:
        out["dark"] = np.minimum.reduce([_hp_eye(p, 11.2, 39.0, 2.1), ell2(p, (19.0, 35.8), 1.1, 0.8), _hp_smile(p, 16.6, 33.8, 2.1)])
        out["rose"] = np.minimum(circ2(p, (8.0, 35.2), 1.8), ell2(p, (0.0, 39.8), 3.7, 1.3, ang=-0.35))
        out["gold"] = _hp_horn(p) + 0.75; out["red"] = _hp_heart(p, -4.4, 29.0, 0.36)
    return out

HP_Z0, HP_Z1 = HP_W - 0.8, HP_W + 0.8
def _hp_body(p, kind, w=HP_W, c=0.9):                   # the outline, chamfered at 45 degrees on the bed and top edges
    d = _hp_plan(p, kind); z = p[..., 2]
    return np.maximum.reduce([d, -z, z - w, (d + c - z) * 0.7071 , (d + c - (w - z)) * 0.7071])

def _hp_part(kind, part):
    def f(P):
        lay = _hp_layers(P, kind); lim = _hp_plan(P, kind) + 0.7 if kind != "goat" else _hp_plan(P, kind) + 0.6
        taken = np.full(P.shape[:-1], 50.0); acc = {}
        for nm, d in lay.items():
            d = np.maximum(d, lim); acc[nm] = extrude(np.maximum(d, -taken), P, HP_Z0, HP_Z1); taken = np.minimum(taken, d)
        if part == "all": return np.minimum(_hp_body(P, kind), extrude(taken, P, HP_Z0, HP_Z1))
        if part == "body": return np.maximum(_hp_body(P, kind), -extrude(taken, P, HP_Z0, HP_Z1 + 1))
        return acc[part] if part in acc else np.full(P.shape[:-1], 50.0)
    return f

def _hp_job(a):
    kind, part, lo, hi, step = a
    try: return mesh(_hp_part(kind, part), lo, hi, step)
    except (ValueError, RuntimeError): return np.zeros((0, 3), np.float32), np.zeros((0, 3), np.int64)   # this colour is not on this friend

def hop_pals(step=0.5):                                 # the preview uses the same grid; 0.34 made a 30 MB zip for no visible gain
    from multiprocessing import get_context
    step = min(step, 0.5)
    lo, hi = (-21.0, 0.0, 0.0), (22.5, 62.5, HP_Z1 + 0.3)
    prn, col, prev = [], {}, {}
    def add(d, nm, v, f):
        a, b = d.get(nm, (np.zeros((0, 3), np.float32), np.zeros((0, 3), np.int64)))
        d[nm] = (np.concatenate([a, v]).astype(np.float32), np.concatenate([b, f + len(a)]))
    parts = ["all", "body"] + list(HP_ACC)
    jobs = [(kind, part, lo, hi, step) for kind in HP_COL for part in parts]
    with get_context("fork").Pool(4) as pool: res = dict(zip([j[:2] for j in jobs], pool.map(_hp_job, jobs, chunksize=1)))
    for k, kind in enumerate(HP_COL):
        v, f = res[kind, "all"]; off = np.array([(k - 1) * 48.0, -28.0, 0], np.float32)
        prn.append((kind, v + off, f, HP_COL[kind]))
        for part in parts[1:]:
            pv, pf = res[kind, part]
            if not len(pf): continue
            nm = kind if part == "body" else part
            add(col, nm, pv + off, pf)
            add(prev, nm, np.stack([pv[:, 0] + (k - 1) * 48.0, -pv[:, 2], pv[:, 1]], -1), pf)      # stood up, faces to the viewer
    cols = {**HP_COL, **HP_ACC}
    return dict(parts=[(n, v, f, cols[n]) for n, (v, f) in prev.items()], print_parts=prn, expect_shells=3,
                colour_3mf=[(n, v, f, cols[n]) for n, (v, f) in col.items()],
                meta=dict(view=(12, -14), line="print-in-place",
                          print_hint="Print lying on the side as placed, no supports, no assembly. 0.2 mm layers, 3 walls, 15% infill; PLA works, PETG is springier. Do not stand them up in the slicer: lying down, the layers run along the C-shaped spring leg, which keeps it strong. To hop: press the back down until the paws touch the foot, then let your finger slip off the tail end. Keep faces out of the way. New design, checked by calculation but not test-printed yet: print one first. One STL per friend for a single colour, plus a 3MF pre-split by colour for AMS. Not for children under 3."))

CATALOG2["hop-pals-3"] = (hop_pals, dict(title="Hop Pals Jumping Toys (3 minis)", title_vi="Bộ 3 Bạn Nhảy Lò Xo", price=0,
    blurb="Three little spring toys that hop when you press their backs: a frog, a bunny and a goat kid, each with a tiny red heart. One piece each, no supports, no assembly. Free, and quick to print for a whole class.",
    tags=["jumping", "spring-toy", "frog", "bunny", "goat", "print-in-place", "valentine", "easter", "lunar-new-year", "class-exchange", "kids", "free"]))

# ---------- Wiggle Capybaras, big one and baby (print-in-place, 2026-12-27) ----------
# Two chubby face-up capybaras with a mandarin on the head, on the same captured bicone pins as the Rainbow Wiggle Snake
# (45-degree overhangs, 0.55 mm clearance). Boxy heads with a wide muzzle, cream belly patches, flat paws: no supports.
# head = half-width, half-length; J = joints along x (head centre x = 0, ears towards -x); W = body half-width per segment.
WC = {
    "big":  dict(head=(17.0, 15.0), k=1.0, J=[21.5, 41.0, 59.0, 77.0], W=[12.4, 13.2, 12.6, 11.6], tip=17.5, man=8.8, y=-24.0),
    "baby": dict(head=(12.8, 11.6), k=0.76, J=[18.0, 36.5], W=[9.6, 9.4], tip=15.0, man=6.9, y=20.0)}
WC_COL = {"big": "#B07C4C", "baby": "#CB9C6A"}
WC_ACC = {"orange": "#F28A22", "green": "#3E9B4F", "brown": "#6E4630", "tan": "#D9B48A", "cream": "#F6E7CC", "dark": "#2B2E3A", "rose": "#EE8D9A"}

def _wc_head2(q, c): return rrect2(q, (0, 0), c["head"], 0.62 * c["head"][1])

def _wc_parts(p, kind, i):
    """(solids added to segment i, accent solids {colour: region}); every accent region is cut from the finished segment"""
    c = WC[kind]; k = c["k"]; hw, hl = c["head"]; q = _vp_uv(p); add, acc = [], {}
    def put(nm, s): acc[nm] = s if nm not in acc else np.minimum(acc[nm], s)
    def layers(ls, z0, z1):
        taken = None
        for nm, d in ls:
            dd = d if taken is None else np.maximum(d, -taken)
            add.append(extrude(d, p, z0 - 0.4, z1)); put(nm, np.maximum(dd, z0 - p[..., 2]))
            taken = d if taken is None else np.minimum(taken, d)
    if i == 0:
        ears = np.minimum(circ2(q, (hw - 2.6 * k, hl - 0.6 * k), 4.6 * k), circ2(q, (-hw + 2.6 * k, hl - 0.6 * k), 4.6 * k))
        inn = np.minimum(circ2(q, (hw - 2.0 * k, hl + 0.2 * k), 2.4 * k), circ2(q, (-hw + 2.0 * k, hl + 0.2 * k), 2.4 * k))
        add.append(_hc_ext(ears, p, h=7.0, r=1.6)); head = _wc_head2(q, c)
        layers([("brown", np.maximum(inn, -(head - 0.6)))], 6.4, 7.8)
        m = c["man"]; mc = (0, hl + m * 0.72)                       # mandarin: a round fruit a little taller than the ears
        man = ell2(q, mc, m * 1.12, m)
        add.append(_hc_ext(man, p, h=9.0, r=2.6))
        def leaf(cx, cy, ang, L, W):                                # a pointed leaf: two circles crossing
            R = (L * L + W * W) / (2 * W); u = (q[..., 0] - cx) * np.cos(ang) + (q[..., 1] - cy) * np.sin(ang); v = -(q[..., 0] - cx) * np.sin(ang) + (q[..., 1] - cy) * np.cos(ang)
            return np.maximum(np.hypot(u, v - (R - W)) - R, np.hypot(u, v + (R - W)) - R)
        lf = np.minimum(leaf(m * 0.42, mc[1] + m * 0.34, 0.35, m * 0.5, m * 0.23), leaf(-m * 0.34, mc[1] + m * 0.30, 2.75, m * 0.40, m * 0.19))
        layers([("green", lf)], 8.0, 10.2)
        put("orange", np.maximum.reduce([man - 0.05, -head, -acc["green"]]))
        eyes = np.minimum(ell2(q, (9.0 * k, 4.0 * k), 2.0 * k, 2.4 * k), ell2(q, (-9.0 * k, 4.0 * k), 2.0 * k, 2.4 * k))
        eyes = np.maximum(eyes, -np.minimum(circ2(q, (9.7 * k, 5.0 * k), 0.75 * max(k, 0.85)), circ2(q, (-8.3 * k, 5.0 * k), 0.75 * max(k, 0.85))))
        nost = np.minimum(ell2(q, (2.5 * k, -0.9 * k), 1.25 * k, 0.85 * k, ang=0.5), ell2(q, (-2.5 * k, -0.9 * k), 1.25 * k, 0.85 * k, ang=-0.5))
        t = max(0.55, 0.62 * k)
        smile = np.minimum(*[np.maximum(np.abs(circ2(q, (s * 1.9 * k, -4.9 * k), 1.9 * k)) - t, q[..., 1] + 4.9 * k) for s in (1, -1)])
        smile = np.minimum(smile, cap2(q, (0, -3.2 * k), (0, -4.9 * k), t))
        rose = np.minimum(circ2(q, (11.9 * k, -2.0 * k), 2.0 * k), circ2(q, (-11.9 * k, -2.0 * k), 2.0 * k))
        muzzle = rrect2(q, (0, -3.6 * k), (8.4 * k, 5.6 * k), 4.6 * k)
        inset = head + 1.6
        layers([(nm, np.maximum(d, inset)) for nm, d in (("dark", np.minimum.reduce([eyes, nost, smile])), ("tan", muzzle), ("rose", rose))], VP_D0, VP_D1)
    else:
        J = c["J"]; n = len(J); x0 = J[i - 1]; w = c["W"][i - 1]
        x1 = J[i] if i < n else x0 + c["tip"]
        mid = x0 + 9.9 if i < n else x0 + 10.4
        if i == 1 or i == n:                                        # flat paws with dark brown mitts
            for s in (1, -1):
                a = (x0 + 7.0, s * (w - 3.0)); b = (x0 + 9.5, s * (w + 3.4 * k)) if i == 1 else (x0 + 12.0, s * (w + 1.8 * k))
                leg = cap2(p, a, b, 3.6 * max(k, 0.85)); add.append(_hc_ext(leg, p, h=6.8, r=1.6))
                put("brown", np.maximum(leg - 0.05, w + 1.4 * k - np.abs(p[..., 1])))
        ins = 0.0 if i < n else 0.6
        patch = ell2(p, (mid, 0), 2.9 + ins, 0.56 * w)              # belly patch between the joint discs
        layers([("cream", patch)], VP_D0, VP_D1 - 0.5)
    return add, acc

def _wc_seg(p, kind, i):
    c = WC[kind]; J = c["J"]; n = len(J)
    x0 = J[i - 1] if i > 0 else -60.0
    x1 = J[i] if i < n else J[-1] + c["tip"]
    if i == 0: plan = np.minimum(_wc_head2(_vp_uv(p), c), rrect2(p, (x1 - 5.0, 0), (5.0, 5.4), 1.0))
    elif i < n: plan = np.minimum(rrect2(p, ((x0 + 1.5 + x1 - 5.0) / 2, 0), ((x1 - x0 - 6.5) / 2, c["W"][i - 1]), 5.0), rrect2(p, (x1 - 5.0, 0), (5.0, 5.4), 1.0))
    else: plan = rrect2(p, ((x0 + 1.5 + x1) / 2, 0), ((x1 - x0 - 1.5) / 2, c["W"][i - 1]), 6.6)
    plan = np.maximum(plan, np.maximum(x0 - p[..., 0], p[..., 0] - x1))
    s = _hc_ext(plan, p)
    s = np.minimum(s, np.minimum.reduce(_wc_parts(p, kind, i)[0]))
    if i < n:
        s = np.minimum(s, _hc_ext(circ2(p, (x1, 0), SNK_WRAP), p))
        cav = np.minimum(_wf_pin(p, x1) - SNK_CLR, circ2(p, (x1, 0), 2.0 + SNK_CLR))
        slot = np.abs(np.arctan2(p[..., 1], p[..., 0] - x1)) - np.radians(50)
        s = diff(s, cav, slot)
    if i > 0:
        s = diff(s, circ2(p, (x0, 0), SNK_WRAP + SNK_CLR))
        pin = np.maximum(_wf_pin(p, x0), _hc_ext(circ2(p, (x0, 0), 6.0), p))
        s = union(s, pin, extrude(rrect2(p, (x0 + 3.8, 0), (3.8, 1.6), 0.5), p, 2.4, 6.6))
    return s

def _wc_range(kind, i):
    J = WC[kind]["J"]; n = len(J)
    return (J[i - 1] - 7.0) if i > 0 else -34.0, (J[i] + 7.5) if i < n else J[-1] + WC[kind]["tip"] + 1.5

def _wc_sdf(kind, segs, part=None):
    def f(P):
        sh = P.shape[:-1]; Q = P.reshape(-1, 3); out = np.full(len(Q), 50.0)
        for i in segs:
            a, b = _wc_range(kind, i); m = (Q[:, 0] > a - 0.5) & (Q[:, 0] < b + 0.5)
            if not m.any(): continue
            s = _wc_seg(Q[m], kind, i)
            if part is not None:
                acc = _wc_parts(Q[m], kind, i)[1]
                if part == "body": s = diff(s, *acc.values())
                else: s = np.maximum(s, acc[part]) if part in acc else np.full(len(s), 50.0)
            out[m] = np.minimum(out[m], s)
        return out.reshape(sh)
    return f

def _wc_job(a):
    """One mesh: the whole print (part None), one colour of it, or one posed segment colour for the shop preview."""
    kind, seg, part, step = a; c = WC[kind]; n = len(c["J"]) + 1
    lo, hi = (-34.0, -23.0, 0.0), (c["J"][-1] + c["tip"] + 1.0, 23.0, VP_D1 + 0.6)
    if seg is None: return _vp_mesh(_wc_sdf(kind, range(n), part), lo, hi, step)
    r = _wc_range(kind, seg); v, f = _vp_mesh(_wc_sdf(kind, [seg], part), (r[0] - 1, lo[1], 0), (r[1] + 1, hi[1], hi[2]), step)
    T = np.eye(3); bend = [0, 14, -20, -16, 22] if kind == "big" else [0, -18, 26]
    for i in range(1, seg + 1):
        jx = c["J"][i - 1]; cs, sn = np.cos(np.radians(bend[i])), np.sin(np.radians(bend[i]))
        T = T @ np.array([[cs, -sn, jx - cs * jx], [sn, cs, -sn * jx], [0, 0, 1]])
    if len(f):
        xy = np.c_[v[:, :2], np.ones(len(v))] @ T.T; v = np.c_[xy[:, :2], v[:, 2]]
    return v, f

def wiggle_capybaras(step=0.3):                        # keep 0.3: coarser grids bridge the 0.55 mm joint gaps
    from multiprocessing import get_context
    prn = step <= 0.3; parts = ["body"] + list(WC_ACC)
    if prn: jobs = [(k, None, pt, step) for k in WC for pt in [None] + parts]
    else: jobs = [(k, i, pt, 0.5) for k in WC for i in range(len(WC[k]["J"]) + 1) for pt in parts]
    with get_context("fork").Pool(4) as pool: res = pool.map(_wc_job, jobs, chunksize=1)
    cols = {**WC_COL, **WC_ACC}; d, prints = {}, []
    for (kind, seg, pt, _), (v, f) in zip(jobs, res):
        if not len(f): continue
        off = np.array([-30.0 if kind == "big" else (-30.0 if prn else 2.0), WC[kind]["y"], 0], np.float32); v = (v + off).astype(np.float32)
        if pt is None: prints.append((kind, v, f, WC_COL[kind])); continue
        nm = kind if pt == "body" else pt
        a, b = d.get(nm, (np.zeros((0, 3), np.float32), np.zeros((0, 3), np.int64))); d[nm] = (np.concatenate([a, v]), np.concatenate([b, f + len(a)]))
    col = [(nm, v, f, cols[nm]) for nm, (v, f) in d.items()]
    return dict(parts=col, print_parts=prints, expect_shells=sum(len(c["J"]) + 1 for c in WC.values()), colour_3mf=col,
                meta=dict(view=(62, -90), line="print-in-place",
                          print_hint="A big capybara and its baby on one plate (or print one at a time). Print-in-place, flat on the bed, no supports, no assembly: 8 segments on 6 captured pins, 45-degree overhangs only, 0.55 mm clearance. 0.2 mm layers, 2 walls, PLA. One STL per capybara for a single colour each, plus a 3MF pre-split by colour for AMS. Flex each joint gently after printing. New design, checked by computer but not test-printed yet: print the baby first. Contains small parts: not for children under 3."))

CATALOG2["wiggle-capybaras"] = (wiggle_capybaras, dict(title="Wiggle Capybara and Baby (2 pack)", title_vi="Bộ Đôi Capybara Uốn Éo", price=1.99,
    blurb="A chubby articulated capybara and its baby, each with a lucky mandarin on its head. They print in one piece and wiggle straight off the bed: no supports, no assembly.",
    tags=["flexi", "print-in-place", "fidget", "capybara", "mandarin", "lunar-new-year", "class-exchange", "kids"]))

# ---------- Easter Bunny Surprise Egg (figure, 2026-12-28) ----------
# Two egg halves with a raised zigzag and dots, and a loose chibi baby bunny that fits inside. The seam sits low, so the
# bunny's face peeks over the rim when the egg is open. Lip fit with 0.25 mm per side; every inner step is a 45-degree cone.
BE_SEAM, BE_LIPH, BE_LO, BE_LI, BE_CLR = -10.0, 4.5, 26.2, 24.2, 0.25
BE_COL = {"egg_bottom": "#8FD3C8", "egg_top": "#F7B7CF", "bunny": "#F3E3CF", "deco": "#FFF6E6", "pink": "#F08CA8", "white": "#FFFFFF", "dark": "#2B2E3A"}

def _be_deco2(p):
    """the pattern as 2D distances on the egg's skin: a zigzag round the belly and rows of dots"""
    x, y, z = p[..., 0], p[..., 1], p[..., 2]; r = np.hypot(x, y); th = np.arctan2(y, x) + np.pi / 2
    def saw(n): return np.abs(((th * n / (2 * np.pi)) % 1.0) * 2 - 1)
    d = 0.8 * np.abs(z - (2.6 + 6.0 * (saw(10) - 0.5))) - 1.5
    for z0, n, rd, sh in [(16.0, 10, 2.9, 0.0), (26.0, 7, 2.5, 0.5), (-21.5, 10, 2.9, 0.0)]:
        a = (((th * n / (2 * np.pi) + sh) + 0.5) % 1.0 - 0.5) * 2 * np.pi / n
        d = np.minimum(d, np.hypot(a * r, (z - z0) * 1.1) - rd)
    return d

def _be_deco(p):
    big = ellipsoid(p, np.zeros(3), (EG_R + 0.8,) * 2 + (EG_H + 0.8,)); small = ellipsoid(p, np.zeros(3), (EG_R - 0.9,) * 2 + (EG_H - 0.9,))
    return np.maximum(np.maximum(big, -small), _be_deco2(p))

def _be_bottom(p):
    z = p[..., 2]; rr = np.hypot(p[..., 0], p[..., 1])
    cav = np.maximum(np.maximum(_egg_in(p), EG_FLAT + EG_W - z), (rr - BE_LI + np.minimum(z - BE_SEAM, 0.0)) * 0.707)
    s = np.maximum(np.maximum(np.maximum(_egg_out(p), z - BE_SEAM), EG_FLAT - z), -cav)
    tube = np.maximum(np.maximum(rr - BE_LO, BE_LI - rr), np.maximum(BE_SEAM - 0.6 - z, z - BE_SEAM - BE_LIPH))
    tube = np.maximum(tube, (rr - BE_LO + z - (BE_SEAM + BE_LIPH) + 0.7) * 0.707)     # lead-in chamfer on the lip
    return np.minimum(s, tube)

def _be_top(p):
    z = p[..., 2]; rr = np.hypot(p[..., 0], p[..., 1])
    zt = BE_SEAM + BE_LIPH + 0.4
    cav = np.where(z < zt, np.maximum(rr - BE_LO - BE_CLR, _egg_in(p)), _egg_in(p))
    return np.maximum(np.maximum(_egg_out(p), BE_SEAM - z), -cav)

def _be_bottom_all(p): return np.minimum(_be_bottom(p), np.maximum(np.maximum(_be_deco(p), p[..., 2] - BE_SEAM), EG_FLAT - p[..., 2]))
def _be_top_all(p): return np.minimum(_be_top(p), np.maximum(_be_deco(p), BE_SEAM - p[..., 2]))

def _be_ear(p, s, k=1.0):
    q = p * np.array([1.0, 1.5, 1.0]); return cyl_cap(q, (s * 5.0, 2.0, 35.0), (s * 7.6, 3.5, 49.0), 4.3 * k)

def cyl_cap(p, a, b, r):
    a, b = np.asarray(a, float), np.asarray(b, float); ba = b - a
    t = np.clip(((p - a) @ ba) / (ba @ ba), 0, 1); return np.linalg.norm(p - a - t[..., None] * ba, axis=-1) - r

def _be_bunny(p, part=None):
    E = lambda c, r: ellipsoid(p, np.array(c, float), r); z = p[..., 2]; C = np.minimum
    d = sunion(E((0, 1, 10.5), (11.5, 10, 12)), E((0, -0.5, 27), (13.4, 11.6, 11)), 3.0)
    for s in (1, -1):
        d = sunion(d, _be_ear(p, s), 1.5)
        d = sunion(d, E((s * 6.2, -7.5, 2.8), (4.6, 7.0, 3.8)), 1.2)
        d = sunion(d, E((s * 7.4, -6.6, 13.0), (3.2, 4.6, 4.6)), 1.2)
        d = sunion(d, E((s * 2.5, -10.6, 23.6), (3.5, 3.0, 2.9)), 0.8)
    tail = E((0, 11.6, 7), (4.8, 4.4, 4.8))
    eyes = C(E((5.9, -10.0, 29.6), (2.1, 1.7, 2.6)), E((-5.9, -10.0, 29.6), (2.1, 1.7, 2.6)))
    nose = E((0, -12.9, 26.0), (2.0, 1.5, 1.4))
    d = np.maximum(np.minimum.reduce([sunion(d, tail, 0.8), eyes, nose]), -z)
    if part is None: return d
    glint = C(E((5.2, -11.6, 30.7), (0.75,) * 3), E((-6.6, -11.6, 30.7), (0.75,) * 3))
    acc = {"dark": np.maximum(eyes - 0.02, -glint)}
    pk = nose - 0.02
    for s in (1, -1):
        q = np.stack([p[..., 0], np.zeros_like(z), z], -1)
        pk = C(pk, np.maximum(cyl_cap(q, (s * 5.7, 0, 39.0), (s * 7.5, 0, 48.4), 2.1), np.maximum(p[..., 1] - 0.6, -3.0 - p[..., 1])))   # inner ears, front side only
        pk = C(pk, np.maximum(E((s * 9.7, -7.6, 25.0), (2.5, 2.8, 1.9)), -eyes))                   # cheeks
        pk = C(pk, E((s * 6.2, -14.6, 3.0), (2.1, 1.5, 1.7)))                                    # toes
    acc["pink"] = pk
    wh = np.minimum.reduce([tail - 0.3, glint] + [E((s * 2.5, -10.9, 23.6), (3.6, 3.0, 3.0)) for s in (1, -1)] + [np.maximum(E((0, -8.4, 10.5), (6.0, 3.0, 7.6)), p[..., 1] + 5)])
    acc["white"] = wh
    if part == "bunny": return np.maximum(d, -np.minimum.reduce(list(acc.values())))
    r = acc[part]
    for k in acc:                                                                                  # first listed wins
        if k == part: break
        r = np.maximum(r, -acc[k])
    return np.maximum(d, r)

def _be_job(a):
    from forge import mesh as M
    kind, st = a; S = EG_FLAT; hb = ((-32, -32, S), (32, 32, BE_SEAM + BE_LIPH + 0.5)); ht = ((-32, -32, BE_SEAM), (32, 32, 41.5)); by = ((-16, -17, 0), (16, 17, 54))
    seamb = lambda p: np.maximum(np.maximum(_be_deco(p), p[..., 2] - BE_SEAM), EG_FLAT - p[..., 2]); seamt = lambda p: np.maximum(_be_deco(p), BE_SEAM - p[..., 2])
    fn, (lo, hi), k = {"P_bottom": (_be_bottom_all, hb, 1), "P_top": (_be_top_all, ht, 1), "P_bunny": (_be_bunny, by, .62),
        "egg_bottom": (lambda p: np.maximum(_be_bottom(p), -seamb(p)), hb, 1), "deco_b": (seamb, hb, 1),
        "egg_top": (lambda p: np.maximum(_be_top(p), -seamt(p)), ht, 1), "deco_t": (seamt, ht, 1),
        **{c: ((lambda p, c=c: _be_bunny(p, c)), by, .62) for c in ("bunny", "dark", "pink", "white")}}[kind]
    return M(fn, lo, hi, st * k)

def bunny_egg(step=0.6):
    from multiprocessing import get_context
    prn = step <= 0.6; step = step if prn else 0.72; cols = ["egg_bottom", "deco_b", "egg_top", "deco_t", "bunny", "dark", "pink", "white"]
    jobs = [(k, step) for k in ((["P_bottom", "P_top", "P_bunny"] if prn else []) + cols)]
    with get_context("fork").Pool(4) as pool: R = dict(zip([j[0] for j in jobs], pool.map(_be_job, jobs, chunksize=1)))
    mv = lambda v, x, y, z: (v + np.array([x, y, z], np.float32)).astype(np.float32)
    bed = {"bottom": (-35, 20, -EG_FLAT), "top": (35, 20, -BE_SEAM), "bunny": (0, -30, 0)}
    grp = lambda k: "bottom" if k in ("egg_bottom", "deco_b") else "top" if k in ("egg_top", "deco_t") else "bunny"
    hexc = lambda k: BE_COL["deco" if k.startswith("deco") else k]
    # shop preview: the bunny sits in the open bottom half exactly where the print puts it, the top half stands beside it
    show = {"bottom": (-27, 0, -EG_FLAT), "bunny": (-27, 0, EG_W), "top": (38, 14, -BE_SEAM)}
    parts = [(k, mv(R[k][0], *show[grp(k)]), R[k][1], hexc(k)) for k in cols]
    pp = [(n, mv(R["P_" + n][0], *bed[n]), R["P_" + n][1], c) for n, c in (("bottom", BE_COL["egg_bottom"]), ("top", BE_COL["egg_top"]), ("bunny", BE_COL["bunny"]))] if prn else []
    return dict(parts=parts, print_parts=pp, expect_shells=3, colour_3mf=[(k, mv(R[k][0], *bed[grp(k)]), R[k][1], hexc(k)) for k in cols], meta=dict(view=(24, -8), line="figure",
        print_hint="No supports. Bottom half base-down, top half rim-down with the dome up, bunny on its feet; 0.2 mm layers (0.12-0.16 mm for the bunny), 3 walls, 15% infill. One STL per piece for a single colour each, plus a 3MF pre-split by colour for AMS. The lip has 0.25 mm clearance per side: sand it lightly if it is tight. New design, checked by computer but not test-printed yet: print the two halves first to check the fit. Contains small parts: not for children under 3."))

CATALOG2["easter-bunny-egg"] = (bunny_egg, dict(title="Easter Bunny Surprise Egg", title_vi="Trứng Phục Sinh Có Thỏ Con", price=2.49,
    blurb="Open the dotty Easter egg and a chibi baby bunny peeks over the rim. Two press-together egg halves and one loose bunny, all printed without supports: a refillable egg for the basket or the hunt.",
    tags=["easter", "bunny", "egg", "surprise", "easter-basket", "egg-hunt", "spring", "figure", "gift"]))
