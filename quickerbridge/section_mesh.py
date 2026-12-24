"""Triangular mesh of a drawn cross-section (v1.06), pure Python.

``sectionproperties`` relies on the compiled Triangle library, which does not
exist for Pyodide. This module gives the same kind of mesh (constrained
Delaunay triangulation refined by Ruppert's algorithm) without any compiled
dependency.

Coordinates are snapped to integers (1/16384 mm), so the orientation and
in-circle tests are exact and the triangulation never fails on collinear or
cocircular points, which are the rule in plate girders.
"""

import math

import numpy as np

UNIT = 16384  # integer units per mm
SNAP = 0.02  # mm: vertices closer than this are the same point
MAX_VERTICES = 6000
OUTSIDE = -1  # region of the void (outside, holes, gaps between plates)


def _merge_and_node(polygons):
    """Vertices (integer) and undirected edges of all the outlines, split at
    every contact and crossing."""
    points, index, cell = [], {}, SNAP

    def vertex(x, y):
        i, j = math.floor(x / cell), math.floor(y / cell)
        best, found = (cell * cell), None
        for a in (i - 1, i, i + 1):
            for b in (j - 1, j, j + 1):
                for k in index.get((a, b), ()):
                    d = (points[k][0] - x) ** 2 + (points[k][1] - y) ** 2
                    if d <= best:
                        best, found = d, k
        if found is None:
            found = len(points)
            points.append((round(x * UNIT) / UNIT, round(y * UNIT) / UNIT))
            index.setdefault((i, j), []).append(found)
        return found

    edges = set()
    for ring in polygons:
        ids = [vertex(x, y) for x, y in ring]
        for a, b in zip(ids, ids[1:] + ids[:1]):
            if a != b:
                edges.add((min(a, b), max(a, b)))
    for _ in range(20):
        p = np.array(points)
        e = np.array(sorted(edges))
        a, d = p[e[:, 0]], p[e[:, 1]] - p[e[:, 0]]
        length = np.hypot(d[:, 0], d[:, 1])
        splits = {}
        # Vertices lying on an edge.
        rx, ry = p[:, 0] - a[:, :1], p[:, 1] - a[:, 1:]
        along = (rx * d[:, :1] + ry * d[:, 1:]) / length[:, None] ** 2
        off = np.abs(rx * d[:, 1:] - ry * d[:, :1]) / length[:, None]
        end = SNAP / length[:, None]
        for i, k in zip(*np.nonzero((off <= SNAP) & (along > end) & (along < 1 - end))):
            if k not in e[i]:
                splits.setdefault(int(i), []).append((float(along[i, k]), int(k)))
        if not splits:
            # Proper crossings.
            cross = d[:, None, 0] * d[None, :, 1] - d[:, None, 1] * d[None, :, 0]
            w = a[None, :] - a[:, None]
            with np.errstate(divide="ignore", invalid="ignore"):
                s = (w[..., 0] * d[None, :, 1] - w[..., 1] * d[None, :, 0]) / cross
                u = (w[..., 0] * d[:, None, 1] - w[..., 1] * d[:, None, 0]) / cross
                hit = (np.abs(cross) > 0) & (s > 0) & (s < 1) & (u > 0) & (u < 1)
            for i, j in zip(*np.nonzero(np.triu(hit, 1))):
                if set(e[i]) & set(e[j]):
                    continue
                k = vertex(*(a[i] + s[i, j] * d[i]))
                for m, f in ((i, s[i, j]), (j, u[i, j])):
                    if k not in e[m]:
                        splits.setdefault(int(m), []).append((float(f), k))
        if not splits:
            return points, edges
        for i, cuts in splits.items():
            u, v = (int(k) for k in e[i])
            edges.discard((u, v))
            chain = [u] + [k for _, k in sorted(cuts)] + [v]
            for m, n in zip(chain, chain[1:]):
                if m != n:
                    edges.add((min(m, n), max(m, n)))
    raise ValueError("drawn.geometry")


class _Triangulation:
    """Constrained Delaunay triangulation kept as a map of directed edges:
    ``tri[(u, v)] = (w, region)`` for each counter-clockwise triangle u v w."""

    def __init__(self, points):
        self.p = [(int(x * UNIT), int(y * UNIT)) for x, y in points]
        self.tri, self.near, self.fixed = {}, {}, set()
        xs, ys = [q[0] for q in self.p], [q[1] for q in self.p]
        cx, cy = (min(xs) + max(xs)) // 2, (min(ys) + max(ys)) // 2
        r = 8 * max(max(xs) - min(xs), max(ys) - min(ys), UNIT)
        n = len(self.p)
        self.p += [(cx - 2 * r, cy - r), (cx + 2 * r, cy - r), (cx, cy + 2 * r)]
        self.box = (n, n + 1, n + 2)
        self.add(n, n + 1, n + 2, OUTSIDE)
        self.last = (n, n + 1)
        for k in range(n):
            self.insert(k)

    # -- predicates (exact) ----------------------------------------------------
    def orient(self, a, b, c):
        (ax, ay), (bx, by), (cx, cy) = self.p[a], self.p[b], self.p[c]
        return (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)

    def in_circle(self, a, b, c, d):
        dx, dy = self.p[d]
        ax, ay = self.p[a]
        bx, by = self.p[b]
        cx, cy = self.p[c]
        ax -= dx
        ay -= dy
        bx -= dx
        by -= dy
        cx -= dx
        cy -= dy
        return (
            (ax * ax + ay * ay) * (bx * cy - cx * by)
            - (bx * bx + by * by) * (ax * cy - cx * ay)
            + (cx * cx + cy * cy) * (ax * by - bx * ay)
        ) > 0

    # -- structure ---------------------------------------------------------------
    def add(self, u, v, w, region):
        tri, near = self.tri, self.near
        tri[u, v], tri[v, w], tri[w, u] = (w, region), (u, region), (v, region)
        near[u], near[v], near[w] = v, w, u
        self.last = (u, v)

    def remove(self, u, v, w):
        del self.tri[u, v], self.tri[v, w], self.tri[w, u]

    def is_fixed(self, u, v):
        return ((u, v) if u < v else (v, u)) in self.fixed

    def locate(self, k, start=None, stop_at_fixed=False):
        """Triangle containing point k, or the fixed edge that hides it."""
        u, v = start or self.last
        w = self.tri[u, v][0]
        while True:
            for a, b, c in ((u, v, w), (v, w, u), (w, u, v)):
                if self.orient(a, b, k) < 0:
                    if stop_at_fixed and self.is_fixed(a, b):
                        return None, (a, b)
                    u, v = b, a
                    w = self.tri[u, v][0]
                    break
            else:
                return (u, v, w), None

    def cavity(self, k, triangles):
        """Triangles whose circle contains k, and the edges around them."""
        dead, rim, stack = [], [], []
        for u, v, w in triangles:
            dead.append((u, v, w))
            stack += [(u, v), (v, w), (w, u)]
        done = {e for u, v, w in dead for e in ((u, v), (v, w), (w, u))}
        while stack:
            u, v = stack.pop()
            other = self.tri.get((v, u))
            if (v, u) in done:
                continue
            if (
                other is None
                or self.is_fixed(u, v)
                or not (self.in_circle(v, u, other[0], k))
            ):
                rim.append((u, v))
                continue
            w = other[0]
            dead.append((v, u, w))
            done.update(((v, u), (u, w), (w, v)))
            stack += [(u, w), (w, v)]
        return dead, rim

    def fill(self, k, dead, rim, region):
        for t in dead:
            self.remove(*t)
        for u, v in rim:
            if self.orient(u, v, k) > 0:
                self.add(u, v, k, region)

    def insert(self, k):
        """Insert a vertex of the drawing, before any edge is fixed."""
        t, _ = self.locate(k)
        around = [t]
        for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
            if self.orient(a, b, k) == 0:  # on an edge: both sides open
                around.append((b, a, self.tri[b, a][0]))
        self.fill(k, *self.cavity(k, around), OUTSIDE)

    def fix(self, a, b):
        """Force the edge a b into the triangulation."""
        if a == b:
            return
        if (a, b) in self.tri:
            self.fixed.add((min(a, b), max(a, b)))
            return
        # Triangle at a through which the segment leaves.
        u = self.near[a]
        while True:
            v = self.tri[a, u][0]
            ou, ov = self.orient(a, b, u), self.orient(a, b, v)
            ahead = self._ahead(a, b, u)
            if ou == 0 and ahead:
                self.fix(a, u)
                self.fix(u, b)
                return
            if ou < 0 < ov and self._leaves(a, b, u, v):
                break
            u = v
        right, left, dead = [u], [v], [(a, u, v)]
        while True:
            w = self.tri[v, u][0]
            dead.append((v, u, w))
            if w == b:
                break
            o = self.orient(a, b, w)
            if o == 0:  # a vertex on the way: two shorter segments
                self.fix(a, w)
                self.fix(w, b)
                return
            if o > 0:
                left.append(w)
                v = w
            else:
                right.append(w)
                u = w
        for t in dead:
            self.remove(*t)
        self._pocket(a, b, left[::-1])
        self._pocket(b, a, right)
        self.fixed.add((min(a, b), max(a, b)))

    def _ahead(self, a, b, u):
        (ax, ay), (bx, by), (ux, uy) = self.p[a], self.p[b], self.p[u]
        return (bx - ax) * (ux - ax) + (by - ay) * (uy - ay) > 0

    def _leaves(self, a, b, u, v):
        # The ray a→b crosses the edge u v (u on its right, v on its left).
        return self.orient(u, v, b) < 0 or self.orient(u, v, b) == 0

    def _pocket(self, a, b, chain):
        """Delaunay triangles between the edge a b and the vertices on its
        left, listed from b to a."""
        if not chain:
            return
        best = 0
        for i in range(1, len(chain)):
            if self.in_circle(a, b, chain[best], chain[i]):
                best = i
        c = chain[best]
        self._pocket(c, b, chain[:best])
        self._pocket(a, c, chain[best + 1 :])
        self.add(a, b, c, OUTSIDE)

    def triangles(self):
        for (u, v), (w, region) in self.tri.items():
            if u < v and u < w:
                yield u, v, w, region

    # -- regions -------------------------------------------------------------------
    def flood(self):
        """Groups of triangles separated by fixed edges."""
        seen, groups = set(), []
        for u, v, w, _ in list(self.triangles()):
            if (u, v) in seen:
                continue
            group, stack = [], [(u, v, w)]
            seen.update(((u, v), (v, w), (w, u)))
            while stack:
                t = stack.pop()
                group.append(t)
                for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
                    if (b, a) in seen or (b, a) not in self.tri or self.is_fixed(a, b):
                        continue
                    c = self.tri[b, a][0]
                    seen.update(((b, a), (a, c), (c, b)))
                    stack.append((b, a, c))
            groups.append(group)
        return groups

    def paint(self, group, region):
        for u, v, w in group:
            self.tri[u, v], self.tri[v, w], self.tri[w, u] = (
                (w, region),
                (u, region),
                (v, region),
            )

    # -- refinement -------------------------------------------------------------------
    def encroached(self, u, v):
        """A vertex of the section sees the edge under more than 90°."""
        (ux, uy), (vx, vy) = self.p[u], self.p[v]
        for a, b in ((u, v), (v, u)):
            w, region = self.tri[a, b]
            if region != OUTSIDE:
                x, y = self.p[w]
                if (ux - x) * (vx - x) + (uy - y) * (vy - y) < 0:
                    return True
        return False

    def split(self, u, v, corners):
        """Halve a fixed edge. From an acute corner the cut falls on a power
        of two, so the two sides of the corner are cut at the same distance."""
        (ux, uy), (vx, vy) = self.p[u], self.p[v]
        f = 0.5
        if (u in corners) != (v in corners):
            length = math.hypot(vx - ux, vy - uy)
            f = 2.0 ** round(math.log2(length / 2)) / length
            f = f if u in corners else 1 - f
        k = len(self.p)
        self.p.append((round(ux + f * (vx - ux)), round(uy + f * (vy - uy))))
        self.fixed.discard((min(u, v), max(u, v)))
        self.fixed.update(((min(u, k), max(u, k)), (min(v, k), max(v, k))))
        sides = []
        for a, b in ((u, v), (v, u)):
            w, region = self.tri[a, b]
            # The edge itself is replaced by its two halves.
            dead, rim = self._side(k, a, b, w)
            sides.append((dead, rim, region))
        for dead, rim, region in sides:
            for t in dead:
                self.remove(*t)
            for a, b in rim:
                self.add(a, b, k, region)
        return k

    def _side(self, k, a, b, w):
        dead, rim, stack = [(a, b, w)], [], [(b, w), (w, a)]
        while stack:
            u, v = stack.pop()
            other = self.tri.get((v, u))
            if (
                other is None
                or self.is_fixed(u, v)
                or not (self.in_circle(v, u, other[0], k))
            ):
                rim.append((u, v))
                continue
            x = other[0]
            dead.append((v, u, x))
            stack += [(u, x), (x, v)]
        return dead, rim


def _inside(ring, x, y):
    odd = False
    for (ax, ay), (bx, by) in zip(ring, ring[1:] + ring[:1]):
        if (ay > y) != (by > y) and x < (bx - ax) * (y - ay) / (by - ay) + ax:
            odd = not odd
    return odd


def _refine(mesh, size, min_angle):
    """Ruppert refinement: no triangle under ``min_angle`` (except at sharp
    corners of the drawing) nor larger than ``size(x, y)``."""
    p, tri, fixed = mesh.p, mesh.tri, mesh.fixed
    ratio = 1 / (2 * math.sin(math.radians(min_angle)))
    limit = ratio * ratio
    # Corners sharper than 60° need the concentric cuts of ``split``.
    star = {}
    for u, v in fixed:
        star.setdefault(u, []).append(v)
        star.setdefault(v, []).append(u)
    corners = set()
    for k, others in star.items():
        angles = sorted(
            math.atan2(p[o][1] - p[k][1], p[o][0] - p[k][0]) for o in others
        )
        gaps = [b - a for a, b in zip(angles, angles[1:])]
        gaps.append(angles[0] + 2 * math.pi - angles[-1])
        if len(others) > 1 and min(gaps) < math.radians(60):
            corners.add(k)
    shortest = (0.2 * UNIT) ** 2

    def bad(u, v, w):
        (ax, ay), (bx, by), (cx, cy) = p[u], p[v], p[w]
        la = (bx - cx) ** 2 + (by - cy) ** 2
        lb = (cx - ax) ** 2 + (cy - ay) ** 2
        lc = (ax - bx) ** 2 + (ay - by) ** 2
        area2 = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
        r2 = la * lb * lc / (4 * area2 * area2)  # circumradius squared
        low = min(la, lb, lc)
        gx, gy = (ax + bx + cx) / 3 / UNIT, (ay + by + cy) / 3 / UNIT
        if max(la, lb, lc) > (size(gx, gy) * UNIT) ** 2:
            return True
        if r2 <= limit * low or low < shortest:
            return False
        # The small angle belongs to the drawing: nothing to improve there.
        apex, i, j = ((u, v, w), (v, w, u), (w, u, v))[(la, lb, lc).index(low)]
        return not (
            apex in corners and mesh.is_fixed(apex, i) and mesh.is_fixed(apex, j)
        )

    edges = list(fixed)
    queue = [(u, v, w) for u, v, w, region in mesh.triangles() if region != OUTSIDE]

    def cut(u, v):
        k = mesh.split(u, v, corners)
        edges.append((u, k))
        edges.append((k, v))
        around(k)

    def around(k):
        """New triangles and fixed edges next to a new vertex."""
        starts = [mesh.near[k]]
        u = starts[0]
        while True:
            w, region = tri[k, u]
            if region != OUTSIDE:
                queue.append((k, u, w))
                if mesh.is_fixed(u, w):
                    edges.append((u, w))
            u = w
            if u == starts[0]:
                return

    while edges or queue:
        if len(p) > MAX_VERTICES:
            return False
        if edges:
            u, v = edges.pop()
            if not mesh.is_fixed(u, v) or (u, v) not in tri:
                continue
            (ux, uy), (vx, vy) = p[u], p[v]
            if (ux - vx) ** 2 + (uy - vy) ** 2 > 4 * shortest and mesh.encroached(u, v):
                cut(u, v)
            continue
        u, v, w = queue.pop()
        found = tri.get((u, v))
        if found is None or found[0] != w or not bad(u, v, w):
            continue
        (ax, ay), (bx, by), (cx, cy) = p[u], p[v], p[w]
        bx, by, cx, cy = bx - ax, by - ay, cx - ax, cy - ay
        d = 2 * (bx * cy - by * cx)
        b2, c2 = bx * bx + by * by, cx * cx + cy * cy
        k = len(p)
        p.append(
            (round(ax + (cy * b2 - by * c2) / d), round(ay + (bx * c2 - cx * b2) / d))
        )
        t, wall = mesh.locate(k, (u, v), stop_at_fixed=True)
        if t is None:
            p.pop()
            (ax, ay), (bx, by) = p[wall[0]], p[wall[1]]
            if (ax - bx) ** 2 + (ay - by) ** 2 > 4 * shortest:
                cut(*wall)
                queue.append((u, v, w))
            continue
        opened = [t]
        for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
            if mesh.orient(a, b, k) == 0 and not mesh.is_fixed(a, b):
                opened.append((b, a, tri[b, a][0]))
        dead, rim = mesh.cavity(k, opened)
        x, y = p[k]
        walls = []
        for a, b in rim:
            if mesh.is_fixed(a, b):
                (ax, ay), (bx, by) = p[a], p[b]
                if (ax - x) * (bx - x) + (ay - y) * (by - y) <= 0:
                    walls.append((a, b))
        if walls:
            p.pop()
            again = False
            for a, b in walls:
                (ax, ay), (bx, by) = p[a], p[b]
                if (ax - bx) ** 2 + (ay - by) ** 2 > 4 * shortest and mesh.is_fixed(
                    a, b
                ):
                    cut(a, b)
                    again = True
            if again:
                queue.append((u, v, w))
            continue
        if any(p[a] == (x, y) for t in dead for a in t):
            p.pop()
            continue
        mesh.fill(k, dead, rim, tri[u, v][1])
        around(k)
    return True


MAX_ELEMENTS = 15_000


def automatic_size(area, density=1.0):
    """Recommended element size (mm) for a drawing of this area (mm²)."""
    return math.sqrt(area / 300) / density


def mesh_section(shapes, min_angle=25.0, density=1.0, element_size=None):
    """Mesh the drawing.

    ``element_size`` (mm, v1.07): longest edge allowed, in place of the
    automatic one; always finer at the re-entrant corners. A size that would
    give more than ``MAX_ELEMENTS`` elements is refused with the smallest one
    accepted: ``drawn.mesh:<mm>``.

    ``shapes``: list of ``(rings, tag)`` from back to front; ``rings`` are
    closed outlines (even-odd rule), ``tag`` the material number, or None for
    a void. Where shapes overlap, the front one wins.

    Returns ``(nodes, triangles, tags, boundary)``: mm coordinates, vertex
    numbers (counter-clockwise), material number of each triangle and the
    free edges ``(a, b, closed)`` (``closed``: around an inner void).
    """
    rings = [ring for outline, _ in shapes for ring in outline]
    points, edges = _merge_and_node(rings)
    mesh = _Triangulation(points)
    for a, b in sorted(edges):
        mesh.fix(a, b)
    # Material of each region: the front shape that contains it.
    filled = False
    for group in mesh.flood():
        u, v, w = max(group, key=lambda t: mesh.orient(*t))
        x, y = (sum(mesh.p[k][i] for k in (u, v, w)) / 3 / UNIT for i in (0, 1))
        tag = None
        for outline, value in reversed(shapes):
            if sum(_inside(ring, x, y) for ring in outline) % 2:
                tag = value
                break
        if tag is not None:
            filled = True
            mesh.paint(group, tag)
    # No wall between two regions of the same material.
    for a, b in list(mesh.fixed):
        if mesh.tri[a, b][1] == mesh.tri[b, a][1]:
            mesh.fixed.discard((a, b))
    if not filled:
        raise ValueError("drawn.empty")
    boundary = [
        (a, b)
        for u, v in mesh.fixed
        for a, b in ((u, v), (v, u))
        if mesh.tri[a, b][1] != OUTSIDE and mesh.tri[b, a][1] == OUTSIDE
    ]
    area = sum(
        mesh.orient(u, v, w) for u, v, w, r in mesh.triangles() if r != OUTSIDE
    ) / (2 * UNIT * UNIT)
    if element_size is not None:
        # An element with edges up to h covers about 0.3 h² on average.
        smallest = math.sqrt(area / (0.3 * MAX_ELEMENTS))
        if element_size < smallest:
            raise ValueError(f"drawn.mesh:{math.ceil(10 * smallest) / 10:g}")
    size = _size_function(mesh, boundary, area, density, element_size)
    _refine(mesh, size, min_angle)
    return _export(mesh)


def _size_function(mesh, boundary, area, density, element_size=None):
    """Largest edge allowed at (x, y): fine at the re-entrant corners, where
    the warping function is singular, and never coarser than ``top``."""
    after = {}
    for a, b in boundary:
        after.setdefault(a, []).append(b)
    notches = []
    for a, b in boundary:
        for c in after.get(b, ()):
            (ax, ay), (bx, by), (cx, cy) = mesh.p[a], mesh.p[b], mesh.p[c]
            turn = math.atan2(
                (bx - ax) * (cy - by) - (by - ay) * (cx - bx),
                (bx - ax) * (cx - bx) + (by - ay) * (cy - by),
            )
            if turn < -math.radians(40):
                notches.append((bx / UNIT, by / UNIT))
    perimeter = sum(math.dist(mesh.p[a], mesh.p[b]) for a, b in boundary) / UNIT
    thickness = 2 * area / perimeter  # exact for a thin strip
    top = automatic_size(area, density)
    fine = 0.18 * thickness / density
    if element_size is not None:
        fine *= min(1.0, element_size / top)
        top = element_size

    def size(x, y):
        value = top
        for nx, ny in notches:
            d = fine + 0.7 * math.hypot(x - nx, y - ny)
            if d < value:
                value = d
        return value

    return size


def _export(mesh):
    number, nodes, triangles, tags = {}, [], [], []
    for u, v, w, region in mesh.triangles():
        if region == OUTSIDE:
            continue
        ids = []
        for k in (u, v, w):
            if k not in number:
                number[k] = len(nodes)
                nodes.append((mesh.p[k][0] / UNIT, mesh.p[k][1] / UNIT))
            ids.append(number[k])
        triangles.append(ids)
        tags.append(region)
    # Voids that do not reach the box are closed cells.
    inner = set()
    for group in mesh.flood():
        t = group[0]
        if mesh.tri[t[0], t[1]][1] == OUTSIDE and not any(
            k in mesh.box for t in group for k in t
        ):
            for t in group:
                inner.update(((t[0], t[1]), (t[1], t[2]), (t[2], t[0])))
    boundary = [
        (number[a], number[b], (b, a) in inner)
        for u, v in mesh.fixed
        for a, b in ((u, v), (v, u))
        if mesh.tri[a, b][1] != OUTSIDE and mesh.tri[b, a][1] == OUTSIDE
    ]
    return np.array(nodes), np.array(triangles), np.array(tags), boundary
