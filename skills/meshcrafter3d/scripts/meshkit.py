# SPDX-License-Identifier: GPL-3.0-or-later
"""Shapes built from numbers taken from the images. Plain numpy, runs outside Blender.

A part file imports this, builds meshes in metres and calls save(). See references/building.md.
Faces have 4 columns; the last one is -1 for a triangle. Normals point outwards.
"""
import numpy as np

from project import PARTS

MM = 0.001


# ---------- numbers and curves ----------
def step(x, a, b):
    """0 before a, 1 after b, smooth between."""
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def interp(x, points):
    """Smooth profile through (x, value...) pairs that never overshoots. Use it for widths and depths measured by height.
    It rounds every point. For hard ridges (collars, machined parts) use numpy.interp instead: straight between the points."""
    p = np.array(sorted(points), float)
    X, V = p[:, 0], p[:, 1:]
    h = np.diff(X)[:, None]
    d = np.diff(V, axis=0) / h
    m = np.zeros_like(V)
    m[0], m[-1] = d[0], d[-1]
    if len(X) > 2:
        w1, w2 = 2 * h[1:] + h[:-1], h[1:] + 2 * h[:-1]
        with np.errstate(divide="ignore", invalid="ignore"):
            m[1:-1] = np.where(d[1:] * d[:-1] > 0, (w1 + w2) / (w1 / d[:-1] + w2 / d[1:]), 0)
    x = np.clip(np.asarray(x, float), X[0], X[-1])
    i = np.clip(np.searchsorted(X, x) - 1, 0, len(X) - 2)
    t = ((x - X[i]) / h[i, 0])[..., None]
    r = ((1 + 2 * t) * (1 - t) ** 2 * V[i] + t * (1 - t) ** 2 * h[i] * m[i] + t * t * (3 - 2 * t) * V[i + 1] + t * t * (t - 1) * h[i] * m[i + 1])
    return r[..., 0] if V.shape[1] == 1 else r


def even(p, n):
    """n points at equal spacing along a polyline."""
    p = np.asarray(p, float)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    u = np.linspace(0, s[-1], n)
    return np.stack([np.interp(u, s, p[:, k]) for k in range(p.shape[1])], 1)


def curve(p, n, closed=False, corners=()):
    """Smooth curve through the points, n points at equal spacing. corners = indices that stay sharp."""
    p = np.asarray(p, float)
    if len(corners):
        cuts = [0, *corners, len(p) - 1]
        bits = [curve(p[a:b + 1], 60 * (b - a) + 1) for a, b in zip(cuts[:-1], cuts[1:]) if b > a]
        return even(np.concatenate([q if k == 0 else q[1:] for k, q in enumerate(bits)]), n)
    if len(p) == 2:
        return even(p, n)
    q = np.concatenate([p[-1:], p, p[:2]]) if closed else np.concatenate([2 * p[:1] - p[1:2], p, 2 * p[-1:] - p[-2:-1]])
    t = np.linspace(0, 1, 40, endpoint=False)[:, None]
    out = []
    for i in range(1, len(q) - 2):
        a, b, c, d = q[i - 1:i + 3]
        l1, l2, l3 = (max(np.linalg.norm(v), 1e-9) for v in (b - a, c - b, d - c))
        m1 = ((b - a) / l1 * l2 + (c - b) / l2 * l1) / (l1 + l2) * l2
        m2 = ((c - b) / l2 * l3 + (d - c) / l3 * l2) / (l2 + l3) * l2
        out.append((2 * t ** 3 - 3 * t ** 2 + 1) * b + (t ** 3 - 2 * t ** 2 + t) * m1 + (3 * t ** 2 - 2 * t ** 3) * c + (t ** 3 - t ** 2) * m2)
    dense = np.concatenate(out + [p[:1] if closed else p[-1:]])
    return even(dense, n + 1 if closed else n)[:n]


_grid = np.random.default_rng(7).random((64, 64, 64)).astype(np.float32)


def noise(p, scale=1.0, octaves=1):
    """Soft 3D noise from -1 to 1, always the same for the same point."""
    p = np.asarray(p, float) * scale
    out, amp, tot = 0.0, 1.0, 0.0
    for _ in range(octaves):
        i = np.floor(p).astype(int)
        f = p - i
        f = f * f * (3 - 2 * f)
        r = 0.0
        for a in (0, 1):
            for b in (0, 1):
                for c in (0, 1):
                    w = (f[..., 0] if a else 1 - f[..., 0]) * (f[..., 1] if b else 1 - f[..., 1]) * (f[..., 2] if c else 1 - f[..., 2])
                    r = r + w * _grid[(i[..., 0] + a) % 64, (i[..., 1] + b) % 64, (i[..., 2] + c) % 64]
        out, tot = out + amp * (2 * r - 1), tot + amp
        amp *= 0.5
        p = p * 2.03 + 11.7
    return out / tot


# ---------- meshes ----------
class Mesh:
    """v = points, f = faces, a = numbers per point (they reach the materials as attributes)."""

    def __init__(self, v, f, **a):
        self.v = np.asarray(v, float).reshape(-1, 3)
        f = [np.asarray(x, int) for x in (f if isinstance(f, (list, tuple)) else [f])]
        f = [x for x in f if len(x)]
        self.f = np.concatenate([np.c_[x, np.full(len(x), -1)] if x.shape[1] == 3 else x for x in f]) if f else np.zeros((0, 4), int)
        self.a = {k: np.asarray(x, float) for k, x in a.items()}

    def __add__(self, o):
        g = np.where(o.f >= 0, o.f + len(self.v), -1)
        r = Mesh(np.concatenate([self.v, o.v]), np.concatenate([self.f, g]))
        for k in set(self.a) | set(o.a):
            shape = (self.a[k] if k in self.a else o.a[k]).shape[1:]
            r.a[k] = np.concatenate([m.a.get(k, np.zeros((len(m.v), *shape))) for m in (self, o)])
        return r

    def copy(self):
        return Mesh(self.v.copy(), self.f.copy(), **{k: x.copy() for k, x in self.a.items()})

    def flip(self):
        q = self.f[:, 3] >= 0
        self.f[q], self.f[~q] = self.f[q][:, [0, 3, 2, 1]], self.f[~q][:, [2, 1, 0, 3]]   # same diagonal: the back must not poke through the front
        return self

    def mirror(self):
        """The same part on the other side (x to -x)."""
        r = self.copy()
        r.v[:, 0] *= -1
        return r.flip()

    def move(self, d):
        self.v = self.v + np.asarray(d, float)
        return self

    def turn(self, axis, degrees, about=(0, 0, 0)):
        k, t = unit(np.asarray(axis, float)), np.radians(degrees)
        K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
        R = np.eye(3) + np.sin(t) * K + (1 - np.cos(t)) * K @ K
        self.v = (self.v - about) @ R.T + about
        return self

    def triangles(self):
        q = self.f[self.f[:, 3] >= 0]
        return np.concatenate([self.f[self.f[:, 3] < 0][:, :3], q[:, [0, 1, 2]], q[:, [0, 2, 3]]])

    def normals(self):
        t, n = self.triangles(), np.zeros_like(self.v)
        c = np.cross(self.v[t[:, 1]] - self.v[t[:, 0]], self.v[t[:, 2]] - self.v[t[:, 0]])
        for k in range(3):
            for e in range(3):
                n[:, e] += np.bincount(t[:, k], c[:, e], len(n))
        return unit(n)

    def volume(self):
        t = self.triangles()
        return np.einsum("ij,ij->", self.v[t[:, 0]], np.cross(self.v[t[:, 1]], self.v[t[:, 2]])) / 6

    def outward(self):
        """Turn a closed mesh the right way out."""
        return self.flip() if self.volume() < 0 else self

    def smooth(self, rounds=5, k=0.5, fixed=None):
        a, b = edges(self.f).T
        n = len(self.v)
        g = np.maximum(np.bincount(a, minlength=n) + np.bincount(b, minlength=n), 1)[:, None]
        free = np.ones((n, 1)) if fixed is None else 1 - np.asarray(fixed, float)[:, None]
        for _ in range(rounds):
            m = np.stack([np.bincount(a, self.v[b, i], n) + np.bincount(b, self.v[a, i], n) for i in range(3)], 1) / g
            self.v = self.v + (m - self.v) * k * free
        return self


def join(ms):
    ms = list(ms)
    r = ms[0]
    for m in ms[1:]:
        r = r + m
    return r


def edges(f, every=False):
    q, t = f[f[:, 3] >= 0], f[f[:, 3] < 0][:, :3]
    e = np.sort(np.concatenate([np.stack([x[:, i], x[:, (i + 1) % x.shape[1]]], 1) for x in (q, t) if len(x) for i in range(x.shape[1])]), 1)
    return e if every else np.unique(e, axis=0)


def open_edges(f):
    c = np.unique(edges(f, True), axis=0, return_counts=True)[1]
    return int((c == 1).sum()), int((c > 2).sum())


def grid_faces(m, n, closed_rows=False, closed_cols=False):
    i, j = np.meshgrid(np.arange(m if closed_rows else m - 1), np.arange(n if closed_cols else n - 1), indexing="ij")
    a, b = i * n + j, i * n + (j + 1) % n
    k = ((i + 1) % m) * n
    return np.stack([a, b, k + (j + 1) % n, k + j], -1).reshape(-1, 4)


def grid_normals(P, closed_cols=False):
    m, n = P.shape[:2]
    return Mesh(P, grid_faces(m, n, closed_cols=closed_cols)).normals().reshape(P.shape)


# ---------- solid shapes ----------
def rings(centre, half_width, front, back, square=2.0, n=96):
    """Horizontal cross sections, bottom to top: the body of a character, a vase, a hull standing up.
    centre (m,3); half_width, front and back depths per ring; square: 2 = ellipse, 4 = rounded box.
    Column 0 = back, n/4 = asset's right (-X), n/2 = front (-Y), 3n/4 = asset's left (+X)."""
    centre = np.asarray(centre, float)
    m = len(centre)
    w, f, b, e = (np.broadcast_to(np.asarray(x, float), m)[:, None] for x in (half_width, front, back, square))
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)[None]
    s, c = np.sin(t), np.cos(t)
    x = -np.sign(s) * np.abs(s) ** (2 / e) * w
    y = np.sign(c) * np.abs(c) ** (2 / e) * np.where(c > 0, b, f)
    return np.stack([x, y, np.zeros_like(x)], -1) + centre[:, None]


def loft(P, caps=True):
    """Closed skin over rings (m, n, 3)."""
    m, n = P.shape[:2]
    V, F = [P.reshape(-1, 3)], [grid_faces(m, n, closed_cols=True)]
    if caps:
        for k, i in enumerate((0, m - 1)):
            V.append(P[i].mean(0)[None])
            a = i * n + np.arange(n)
            t = np.stack([a, np.roll(a, -1), np.full(n, m * n + k), np.full(n, -1)], 1)
            F.append(t[:, [1, 0, 2, 3]] if i == 0 else t)
    return Mesh(np.concatenate(V), np.concatenate(F)).outward()


def sweep(C, up, profile, closed=False, caps=True, scale=None):
    """Run a flat profile (side, height) along the curve C. up = the profile's height direction. For trims, straps, horns, blades."""
    C = np.asarray(C, float)
    n, k = len(C), len(profile)
    T = unit(np.roll(C, -1, 0) - np.roll(C, 1, 0)) if closed else unit(np.gradient(C, axis=0))
    N = np.broadcast_to(np.asarray(up, float), C.shape)
    N = unit(N - T * (N * T).sum(1, keepdims=True))
    B = np.cross(T, N)
    pf, e = np.asarray(profile, float), np.ones(n) if scale is None else np.asarray(scale, float)
    P = C[:, None] + (B[:, None] * pf[None, :, :1] + N[:, None] * pf[None, :, 1:]) * e[:, None, None]
    V, F = [P.reshape(-1, 3)], [grid_faces(n, k, closed_rows=closed, closed_cols=True)]
    if not closed and caps:                      # rounded ends
        count = n * k
        for i, s in ((0, -1), (n - 1, 1)):
            mid = P[i].mean(0)
            r = np.linalg.norm(P[i] - mid, axis=1).min()
            last = i * k + np.arange(k)
            for shrink, out in ((0.8, 0.45), (0.4, 0.75)):
                V.append(mid + (P[i] - mid) * shrink + T[i] * s * r * out)
                now = count + np.arange(k)
                count += k
                q = np.stack([last, np.roll(last, -1), np.roll(now, -1), now], 1)
                F.append(q if s > 0 else q[:, ::-1])
                last = now
            V.append((mid + T[i] * s * r * 0.85)[None])
            q = np.stack([last, np.roll(last, -1), np.full(k, count)], 1)
            count += 1
            F.append(np.c_[q if s > 0 else q[:, ::-1], np.full(k, -1)])
    return Mesh(np.concatenate(V), np.concatenate(F)).outward()


def tube(C, radius, sides=12, **k):
    """Round tube. radius: one number or one per point (0 at a tip makes a spike, use 1e-4 instead)."""
    a = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    C = np.asarray(C, float)
    up = np.eye(3)[np.abs(unit(np.gradient(C, axis=0))).max(0).argmin()]
    circle = np.c_[np.cos(a), np.sin(a)]
    return sweep(C, up, circle * radius, **k) if np.isscalar(radius) else sweep(C, up, circle, scale=radius, **k)


def spike(base, tip, width, depth=None, up=None, sides=4, shoulder=0.0):
    """Straight pointed solid from base to tip: thorn, blade, nail, spear head. width and depth at the thickest place,
    which sits at `shoulder` (0 = at the base, 0.3 = a third of the way, like a spear head)."""
    base, tip = np.asarray(base, float), np.asarray(tip, float)
    t = unit(tip - base)
    up = np.asarray(up if up is not None else np.eye(3)[np.abs(t).argmin()], float)
    a = np.arange(sides) * 2 * np.pi / sides
    profile = np.c_[np.cos(a) * width / 2, np.sin(a) * (depth or width) / 2]
    at = [0.0, 1.0] if not shoulder else [0.0, shoulder, 1.0]
    size = [1.0, 0.02] if not shoulder else [0.45, 1.0, 0.02]
    N = unit(up - t * (up @ t))
    B = np.cross(t, N)
    P = np.array([base + (tip - base) * k + (profile[:, :1] * B + profile[:, 1:] * N) * s for k, s in zip(at, size)])
    return loft(P)


def trim(C, up, width=5 * MM, height=2.4 * MM, **k):
    """Raised metal border: nearly flat top, chamfered sides."""
    x = np.array([1.0, 1.0, 0.80, 0.52, 0.22, 0.0])
    y = np.array([-0.35, 0.40, 0.84, 1.0, 0.92, 0.8])
    return sweep(C, up, np.c_[np.r_[x, -x[-2::-1]] * width / 2, np.r_[y, y[-2::-1]] * height * 0.86], **k)


def sphere(centre, radius, n=32, squash=(1, 1, 1)):
    t = np.linspace(-np.pi / 2, np.pi / 2, n // 2 + 1)[1:-1]
    P = rings(np.c_[0 * t, 0 * t, np.sin(t)], np.cos(t), np.cos(t), np.cos(t), n=n)
    M = loft(P)
    M.v[-2:, 2] = -1, 1
    M.v = M.v * radius * np.asarray(squash) + np.asarray(centre)
    return M


def box(centre, size, bevel=0.0, turn=0.0):
    """Block with bevelled edges. size (x, y, z)."""
    s = np.asarray(size, float) / 2
    b = min(bevel, s.min() * 0.9)
    levels = [(-s[2], b), (-s[2] + b, 0), (s[2] - b, 0), (s[2], b)] if b else [(-s[2], 0), (s[2], 0)]
    P = []
    for z, i in levels:
        x, y = s[0] - i, s[1] - i
        c = b if b else 0
        ring = [(-x + c, y), (-x, y - c), (-x, -y + c), (-x + c, -y), (x - c, -y), (x, -y + c), (x, y - c), (x - c, y)] if b else [(-x, y), (-x, -y), (x, -y), (x, y)]
        P.append([(u, v, z) for u, v in ring])
    return loft(np.array(P, float)).turn((0, 0, 1), turn).move(centre)


def extrude(outline, thickness, frame=None, bevel=0.0):
    """Flat plate from an outline (n,2). frame = (origin, right, up); the plate is centred on it and grows both ways.
    The outline may be concave (it is cut into triangles)."""
    q = np.asarray(outline, float)
    if np.sum(q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1]) < 0:
        q = q[::-1]
    o, r, u = (np.asarray(x, float) for x in (frame or ((0, 0, 0), (1, 0, 0), (0, 0, 1))))
    d, n = np.cross(r, u), len(q)
    e1, e2 = unit(q - np.roll(q, 1, 0)), unit(np.roll(q, -1, 0) - q)
    m = np.stack([e1[:, 1] + e2[:, 1], -(e1[:, 0] + e2[:, 0])], 1)
    m = m / np.maximum((m * m).sum(1, keepdims=True) / 2, 0.35)
    h, b = thickness / 2, min(bevel, thickness * 0.45)
    layers = [(-h, b), (-h + b, 0), (h - b, 0), (h, b)] if b else [(-h, 0), (h, 0)]
    V = np.concatenate([o + (q - m * i)[:, :1] * r + (q - m * i)[:, 1:] * u + d * z for z, i in layers])
    t, k = ears(q), len(layers)
    return Mesh(V, [grid_faces(k, n, closed_cols=True), t[:, ::-1], t + (k - 1) * n]).outward()


def ears(q):
    """Triangles filling a simple polygon."""
    ids, out = list(range(len(q))), []
    x2 = lambda a, b: a[..., 0] * b[..., 1] - a[..., 1] * b[..., 0]
    while len(ids) > 3:
        for k in range(len(ids)):
            a, b, c = ids[k - 1], ids[k], ids[(k + 1) % len(ids)]
            if x2(q[b] - q[a], q[c] - q[b]) <= 1e-14:
                continue
            p = q[[i for i in ids if i not in (a, b, c)]]
            if not ((x2(q[b] - q[a], p - q[a]) > -1e-14) & (x2(q[c] - q[b], p - q[b]) > -1e-14) & (x2(q[a] - q[c], p - q[c]) > -1e-14)).any():
                break
        else:
            k = 0
            a, b, c = ids[-1], ids[0], ids[1]
        out.append((a, b, c))
        ids.pop(k)
    return np.array(out + [tuple(ids)])


# ---------- cloth and plates over a guide ----------
def shell(P, thickness, closed_cols=False):
    """Give a sheet of points (m, n, 3) a thickness with a rounded border. The sheet is the outside; it grows inwards."""
    m, n = P.shape[:2]
    if closed_cols:
        loops = [np.arange(n), (m - 1) * n + np.arange(n)[::-1]]
    else:
        loops = [np.r_[np.arange(n), np.arange(1, m) * n + n - 1, (m - 1) * n + np.arange(n - 1)[::-1], np.arange(1, m - 1)[::-1] * n]]
    return _thick(P.reshape(-1, 3), grid_faces(m, n, closed_cols=closed_cols), grid_normals(P, closed_cols).reshape(-1, 3), thickness, loops)


def _thick(P, f, N, t, loops):
    n = len(P)
    t = np.broadcast_to(np.asarray(t, float), n)
    V = [P, P - N * t[:, None]]
    inner = np.where(f[:, 3:] >= 0, f[:, [0, 3, 2, 1]], np.c_[f[:, 2], f[:, 1], f[:, 0], f[:, 3]])
    F, count = [f, np.where(inner >= 0, inner + n, -1)], 2 * n
    for l in loops:
        a, b = P[l], V[1][l]
        out = unit(np.cross(unit(np.roll(a, -1, 0) - np.roll(a, 1, 0)), N[l]))
        rows = [l]
        for s, h in ((0.12, 0.7), (0.5, 1.0), (0.88, 0.7)):
            V.append(a * (1 - s) + b * s + out * (t[l] * 0.35 * h)[:, None])
            rows.append(count + np.arange(len(l)))
            count += len(l)
        rows.append(l + n)
        for u, w in zip(rows[:-1], rows[1:]):
            F.append(np.stack([np.roll(u, -1), u, w, np.roll(w, -1)], 1))
    return Mesh(np.concatenate(V), np.concatenate(F))


class Guide:
    """A smooth surface made of rings, addressed by height and angle. Clothes, belts and armour are drawn on it, a little above it.
    turn: 0 = back, .25 = asset's right, .5 = front, .75 = asset's left."""

    def __init__(self, P):
        self.P, self.z = P, P[..., 2].mean(1)
        if self.z[0] > self.z[-1]:
            raise ValueError("rings must go from bottom to top")
        Q = P
        for _ in range(20):                      # calm normals: lifting a plate must not tear it in the creases
            R = Q.copy()
            R[1:-1] = 0.5 * Q[1:-1] + 0.25 * (Q[2:] + Q[:-2])
            Q = 0.5 * R + 0.25 * (np.roll(R, 1, 1) + np.roll(R, -1, 1))
        self.N = grid_normals(Q, True)
        if ((P - P.mean(1, keepdims=True)) * self.N).sum() < 0:
            self.N = -self.N

    def at(self, z, turn, lift=0.0):
        z, turn, lift = np.broadcast_arrays(*(np.asarray(x, float) for x in (z, turn, lift)))
        m, n = self.P.shape[:2]
        i = np.interp(z, self.z, np.arange(m))
        j = turn * n
        i0, j0 = np.clip(i.astype(int), 0, m - 2), np.floor(j).astype(int)
        fi, fj = (i - i0)[..., None], (j - j0)[..., None]
        a, b = j0 % n, (j0 + 1) % n
        read = lambda G: (G[i0, a] * (1 - fj) + G[i0, b] * fj) * (1 - fi) + (G[i0 + 1, a] * (1 - fj) + G[i0 + 1, b] * fj) * fi
        return read(self.P) + unit(read(self.N)) * lift[..., None]

    def normal(self, z, turn):
        return unit(self.at(z, turn, 1.0) - self.at(z, turn, 0.0))

    def sheet(self, low, high, turns, lift, rows=60, relief=None):
        """Points of a piece between two borders. low and high: heights, one or one per turn. relief(z, turn) adds to the lift."""
        turns = np.asarray(turns, float)
        t = np.linspace(0, 1, rows)[:, None]
        z = np.broadcast_to(low, turns.shape)[None] * (1 - t) + np.broadcast_to(high, turns.shape)[None] * t
        u = np.broadcast_to(turns, z.shape)
        return self.at(z, u, lift + (relief(z, u) if relief else 0.0))

    def plate(self, low, high, turns, lift, thickness, rows=60, relief=None):
        turns = np.asarray(turns, float)
        around = abs(turns[-1] - turns[0]) > 1 - 1.5 / len(turns)
        M = shell(self.sheet(low, high, turns, lift, rows, relief), thickness, closed_cols=around)
        return M.outward()


def folds(s, t, items, period=None, most=None):
    """Cloth folds: items = (points [(s,t)...], height, width). Each is born and dies slowly, and crossings do not pile up."""
    out = np.zeros(np.broadcast(s, t).shape)
    for pts, h, w in items:
        q = np.asarray(pts, float)
        run = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]
        best, where = np.full(out.shape, 1e9), np.zeros(out.shape)
        for a, b, c0 in zip(q[:-1], q[1:], run):
            e = b - a
            ds, dt = s - a[0], t - a[1]
            if period:
                dt = (dt + period / 2) % period - period / 2
            k = np.clip((ds * e[0] + dt * e[1]) / (e @ e), 0, 1)
            d = np.hypot(ds - k * e[0], dt - k * e[1])
            where = np.where(d < best, (c0 + k * np.hypot(*e)) / run[-1], where)
            best = np.minimum(best, d)
        wide = w * (0.55 + 0.45 * np.sin(np.pi * where))
        out += h * np.sin(np.pi * np.clip(where, 0, 1)) ** 0.7 * (np.exp(-(best / wide) ** 2) - 0.35 * np.exp(-((best - 1.9 * wide) / wide) ** 2))
    most = most or max(abs(h) for _, h, _ in items) * 1.3
    return most * np.tanh(out / most)


# ---------- volumes: soft unions, hands, faces, creatures ----------
def capsule(p, a, b, ra, rb=None):
    """Distance to a rounded limb from a to b."""
    a, b, rb = np.asarray(a, float), np.asarray(b, float), ra if rb is None else rb
    e = b - a
    t = np.clip(((p - a) @ e) / max(e @ e, 1e-12), 0, 1)
    return np.linalg.norm(p - a - t[..., None] * e, axis=-1) - (ra + (rb - ra) * t)


def ellipsoid(p, c, r):
    q = (p - np.asarray(c, float)) / np.asarray(r, float)
    n = np.linalg.norm(q, axis=-1)
    g = np.linalg.norm(q / np.asarray(r, float), axis=-1)
    return n * (n - 1) / np.maximum(g, 1e-9)


def blend(a, b, k):
    """Union with a soft joint k metres wide."""
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


def cut(a, b, k=1e-6):
    """a without b."""
    return -blend(-a, b, k)


def from_field(field, low, high, step_):
    """Mesh where field(points) crosses zero (negative inside). low, high = corners of the search box, with some room around.
    A few edges shared by 3+ faces along a sharp cut are normal; use a smaller step if there are many."""
    low, high = np.asarray(low, float), np.asarray(high, float)
    size = np.ceil((high - low) / step_).astype(int) + 1
    if np.prod(size.astype(float)) > 6e7:
        raise ValueError(f"{size} samples is too many: use a larger step or split the part")
    ax = [low[i] + np.arange(size[i]) * step_ for i in range(3)]
    f = np.empty(size, np.float32)
    for i in range(0, size[0], 16):
        f[i:i + 16] = field(np.stack(np.meshgrid(ax[0][i:i + 16], ax[1], ax[2], indexing="ij"), -1))
    d = f < 0
    if any(d.take(k, e).any() for e in range(3) for k in (0, -1)):
        raise ValueError("the shape touches the search box: make the box larger")
    c = np.zeros(size - 1, np.int8)
    corner = [(a, b, e) for a in (0, 1) for b in (0, 1) for e in (0, 1)]
    for a, b, e in corner:
        c += d[a:size[0] - 1 + a, b:size[1] - 1 + b, e:size[2] - 1 + e]
    cell = np.argwhere((c > 0) & (c < 8))
    idx = np.full(c.shape, -1, np.int32)
    idx[tuple(cell.T)] = np.arange(len(cell))
    tot, cnt = np.zeros((len(cell), 3)), np.zeros(len(cell))
    i, j, k = cell.T
    for e in range(3):
        for p in corner:
            if p[e]:
                continue
            q = list(p)
            q[e] = 1
            fa, fb = f[i + p[0], j + p[1], k + p[2]], f[i + q[0], j + q[1], k + q[2]]
            ok = (fa < 0) != (fb < 0)
            pt = np.tile(np.array(p, float), (ok.sum(), 1))
            pt[:, e] = fa[ok] / (fa[ok] - fb[ok])
            tot[ok] += pt
            cnt[ok] += 1
    F = []
    for e in range(3):
        o1, o2 = [(1, 2), (2, 0), (0, 1)][e]
        s = [slice(1, -1)] * 3
        s[e] = slice(0, -1)
        t = list(s)
        t[e] = slice(1, None)
        g = np.argwhere(d[tuple(s)] != d[tuple(t)]) + 1
        g[:, e] -= 1
        inside = d[tuple(g.T)]

        def near(x, y):
            h = g.copy()
            h[:, o1] -= x
            h[:, o2] -= y
            return idx[tuple(h.T)]
        q = np.stack([near(1, 1), near(0, 1), near(0, 0), near(1, 0)], 1)
        q[~inside] = q[~inside][:, ::-1]
        F.append(q)
    return Mesh((cell + tot / cnt[:, None]) * step_ + low, np.concatenate(F))


# ---------- copies and saving ----------
def place(pos, x=(1, 0, 0), y=(0, 1, 0), z=(0, 0, 1), scale=1.0):
    """Matrix for one copy of a repeated part (rivet, chain link, scale)."""
    m = np.eye(4)
    m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = np.asarray(x) * scale, np.asarray(y) * scale, np.asarray(z) * scale, pos
    return m


def chain(C, link, wire=None):
    """Chain along the curve C. link = length of one link. Returns (link mesh, matrices) for save()."""
    wire = wire or link * 0.11
    C = np.asarray(C, float)
    total = np.linalg.norm(np.diff(C, axis=0), axis=1).sum()
    n = max(2, round(total / (link - 2 * wire)))
    P = even(C, n * 2 + 1)
    t = np.linspace(0, 2 * np.pi, 24, endpoint=False)
    r = link * 0.32 - wire
    h = link / 2 - wire - r
    oval = np.c_[r * np.cos(t), 0 * t, r * np.sin(t) + np.sign(np.sin(t)) * h]
    M = tube(oval, wire, sides=8, closed=True)
    out, ref = [], np.array([0.0, 1.0, 0.0])
    for i in range(n):
        z = unit(P[2 * i + 2] - P[2 * i])
        x = np.cross(ref, z)
        x = unit(x if np.linalg.norm(x) > 1e-3 else np.cross([1.0, 0, 0], z))
        ref = np.cross(z, x)
        y = ref
        out.append(place(P[2 * i + 1], *((x, y) if i % 2 else (y, -x)), z))
    return M, np.array(out)


def save(file, parts):
    """parts: name -> (material, mesh) or (material, mesh, matrices). Writes work/parts/<file>.npz and prints the health of each part."""
    PARTS.mkdir(parents=True, exist_ok=True)
    d = {}
    for name, (mat, M, *copies) in parts.items():
        if not np.isfinite(M.v).all():
            raise ValueError(f"{name}: the mesh has invalid numbers")
        d[f"{name}|v"], d[f"{name}|f"], d[f"{name}|m"] = M.v.astype(np.float32), M.f.astype(np.int32), np.array(mat)
        if copies:
            d[f"{name}|i"] = np.asarray(copies[0], np.float32).reshape(-1, 4, 4)
        for k, x in M.a.items():
            d[f"{name}|a|{k}"] = x.astype(np.float32)
        op, bad = open_edges(M.f)
        n = len(copies[0]) if copies else 1
        warn = "".join(f"   {t}" for t, on in (("OPEN: %d border edges" % op, op), ("%d edges shared by 3+ faces" % bad, bad), ("INSIDE OUT", not op and M.volume() < 0 and "outline" not in M.a)) if on)
        print(f"{name:20s} {mat:12s} {len(M.f):7d} faces x{n:<4d}{warn}")
    np.savez(PARTS / f"{file}.npz", **d)


def outline(M, width):
    """Drawn contour for the toon style: the same mesh pushed outwards and turned inside out. Use it with matkit.ink()."""
    r = M.copy()
    r.v = r.v + M.normals() * width
    r.a["outline"] = np.ones(len(r.v))
    return r.flip()
