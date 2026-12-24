"""Properties of any drawn cross-section (v1.06).

Finite-element formulation of ``sectionproperties`` (Robbie van Leeuwen, MIT
licence, https://sectionproperties.readthedocs.io, "Theory"; after W. D.
Pilkey, *Analysis and Design of Elastic Beams*, 2002), rewritten in vectorised
NumPy with its own mesh (``section_mesh``) and its own sparse solver, because
Triangle and SciPy are not available in the browser build. The tests compare
both programs.

Six-node triangles. Units: mm, MPa. x to the right, y upward, moments of area
about the centroid. Several materials: transformed section, referred to the
stiffest one, n = E / Eref for the axial terms and G / Gref for torsion and
shear. Parts in contact act together (no slip).
"""

import math

import numpy as np

from .section_mesh import automatic_size, mesh_section

# Degree 4 rule on the triangle: exact for every integral below.
_A, _B = 0.445948490915965, 0.091576213509771
_WA, _WB = 0.223381589678011, 0.109951743655322
_POINTS = np.array(
    [
        [_A, _A, 1 - 2 * _A],
        [_A, 1 - 2 * _A, _A],
        [1 - 2 * _A, _A, _A],
        [_B, _B, 1 - 2 * _B],
        [_B, 1 - 2 * _B, _B],
        [1 - 2 * _B, _B, _B],
    ]
)
_WEIGHTS = np.array([_WA] * 3 + [_WB] * 3)


class _Elements:
    """Six-node triangles, evaluated at the integration points."""

    def __init__(self, nodes, triangles):
        corners = nodes[triangles]  # (elements, 3, 2)
        x, y = corners[..., 0], corners[..., 1]
        # Gradients of the area coordinates.
        gx = np.roll(y, -1, 1) - np.roll(y, -2, 1)
        gy = np.roll(x, -2, 1) - np.roll(x, -1, 1)
        twice = (x * gx).sum(1)
        self.area = twice / 2
        gx, gy = gx / twice[:, None], gy / twice[:, None]
        z = _POINTS
        following = np.roll(z, -1, 1)
        self.N = np.hstack([z * (2 * z - 1), 4 * z * following])  # (points, 6)
        corner = 4 * z - 1
        grads = []
        for g in (gx, gy):
            edge = 4 * (
                z[None] * np.roll(g, -1, 1)[:, None] + following[None] * g[:, None]
            )
            grads.append(np.concatenate([corner[None] * g[:, None], edge], axis=2))
        self.B = np.stack(grads, axis=2)  # (elements, points, 2, 6)
        self.x, self.y = x @ z.T, y @ z.T  # (elements, points)
        self.w = self.area[:, None] * _WEIGHTS


def _connect(triangles, n):
    """Mid-side nodes: element table (elements, 6) and number of nodes."""
    pairs = np.sort(
        np.stack([triangles, np.roll(triangles, -1, 1)], axis=2).reshape(-1, 2), axis=1
    )
    _, inverse = np.unique(pairs[:, 0] * n + pairs[:, 1], return_inverse=True)
    middle = inverse.reshape(-1, 3) + n
    return np.hstack([triangles, middle]), int(middle.max()) + 1


def _levels(table, count, start):
    """Breadth-first layers of nodes: each one only touches its neighbours."""
    level = np.full(count, -1)
    level[start] = 0
    pending = np.ones(len(table), bool)
    k = 0
    while True:
        touched = pending & (level[table] == k).any(axis=1)
        if not touched.any():
            return level
        pending &= ~touched
        nodes = np.unique(table[touched])
        level[nodes[level[nodes] < 0]] = k + 1
        k += 1


def _pieces(table, count):
    """Part number of each element. Parts are joined along an edge; a contact
    at a single point (mid-side nodes only) does not join plates."""
    sides, label, parts = table[:, 3:], np.full(len(table), -1), 0
    while (label < 0).any():
        start = sides[np.argmax(label < 0), 0]
        label[_levels(sides, count, start)[sides[:, 0]] >= 0] = parts
        parts += 1
    return label


def _solve(table, count, stiffness, loads):
    """Direct solution of K u = f (K singular: first node held at zero), by
    block elimination over the breadth-first layers."""
    first = _levels(table, count, table[0, 0])
    start = int(np.argmax(first))  # far end of the section: thin layers
    level = _levels(table, count, start)
    order = np.argsort(level, kind="stable")
    rank = np.empty(count, int)
    rank[order] = np.arange(count)
    sizes = np.bincount(level)
    offset = np.r_[0, np.cumsum(sizes)]
    rows = np.repeat(table, 6, axis=1).ravel()
    cols = np.tile(table, (1, 6)).ravel()
    values = stiffness.ravel()
    lr, lc = level[rows], level[cols]
    ir, ic = rank[rows] - offset[lr], rank[cols] - offset[lc]

    def blocks(mask, width):
        r, c, v, lv = ir[mask], ic[mask], values[mask], lr[mask]
        base = np.r_[0, np.cumsum(sizes[: len(width)] * width)]
        flat = np.bincount(base[lv] + r * width[lv] + c, v, base[-1])
        return [
            flat[base[i] : base[i + 1]].reshape(sizes[i], width[i])
            for i in range(len(width))
        ]

    diagonal = blocks(lr == lc, sizes)
    upper = blocks(lc == lr + 1, sizes[1:])
    f = loads[order].copy()
    # The first layer is the start node: hold it by a stiff diagonal.
    diagonal[0][0, 0] *= 2
    parts, right = [], []
    d, g = diagonal[0], f[offset[0] : offset[1]]
    for i, u in enumerate(upper):
        solved = np.linalg.solve(d, np.hstack([u, g]))
        parts.append(solved[:, : u.shape[1]])
        right.append(solved[:, u.shape[1] :])
        g = f[offset[i + 1] : offset[i + 2]] - u.T @ right[-1]
        d = diagonal[i + 1] - u.T @ parts[-1]
    values = np.linalg.solve(d, g)
    answer = [values]
    for a, b in zip(parts[::-1], right[::-1]):
        values = b - a @ values
        answer.append(values)
    result = np.empty_like(loads)
    result[order] = np.vstack(answer[::-1])
    return result


def _above(points, level):
    """Area and first moment (about y = ``level``) of the triangles above a
    horizontal line; ``points``: (elements, 3) heights and their areas."""
    y, area = points
    y = np.sort(y, axis=1) - level
    low, mid, high = y.T
    total, moment = area.copy(), area * (low + mid + high) / 3
    # Small triangle cut off below the line (one vertex below)...
    one = (low < 0) & (mid >= 0)
    a, b, c = low[one], mid[one], high[one]
    cut = area[one] * a * a / ((b - a) * (c - a))
    total[one] -= cut
    moment[one] -= cut * a / 3
    # ... or left above it (two vertices below).
    two = (mid < 0) & (high > 0)
    a, b, c = low[two], mid[two], high[two]
    kept = area[two] * c * c / ((c - a) * (c - b))
    total[two] = kept
    moment[two] = kept * c / 3
    under = high <= 0
    total[under] = moment[under] = 0
    return total.sum(), moment.sum()


def _plastic(heights, area):
    """Plastic modulus and neutral axis (equal areas on both sides)."""
    low, high = heights.min(), heights.max()
    half = area.sum() / 2
    for _ in range(60):
        level = (low + high) / 2
        if _above((heights, area), level)[0] > half:
            low = level
        else:
            high = level
    # A hole or gap at mid-area: the axis is the middle of the empty band.
    level = (low + high) / 2
    first = _above((heights, area), level)[1]
    whole = (area * (heights.mean(axis=1) - level)).sum()
    return 2 * first - whole, level


def _principal(ix, iy, ixy):
    mean, radius = (ix + iy) / 2, math.hypot((ix - iy) / 2, ixy)
    if radius < 1e-6 * mean:
        return ix, iy, 0.0
    # Angle from x to the major axis 1, in ]−90°, 90°].
    angle = math.degrees(math.atan2(-2 * ixy, ix - iy)) / 2
    return mean + radius, mean - radius, angle


def outlines_properties(outlines, mesh_size=None):
    """Entry point of the section designer: ``[{rings, void, E, nu, gamma}]``;
    ``mesh_size``: element size in mm (None: automatic)."""
    materials, shapes = [], []
    if sum(len(ring) for o in outlines for ring in o["rings"]) > 3000:
        raise ValueError("drawn.size")
    for o in outlines:
        rings = [[(float(x), float(y)) for x, y in ring] for ring in o["rings"]]
        tag = None
        if not o["void"]:
            material = {k: float(o[k]) for k in ("E", "nu", "gamma")}
            if material not in materials:
                materials.append(material)
            tag = materials.index(material)
        shapes.append((rings, tag))
    if not materials:
        raise ValueError("drawn.empty")
    if mesh_size is not None and not 0 < float(mesh_size) < math.inf:
        raise ValueError("drawn.mesh_size")
    out = drawn_properties(shapes, materials, element_size=mesh_size)
    if sum(tag is not None for _, tag in shapes) > 1:
        reference = max(
            (materials[tag] for _, tag in shapes if tag is not None),
            key=lambda m: m["E"],
        )
        out["J_loose"] = float(loose_torsion(shapes, materials, reference, mesh_size))
    return out


def drawn_properties(shapes, materials, density=1.0, with_mesh=True, element_size=None):
    """Properties of the drawing.

    ``shapes``: ``(rings, material number or None)`` from back to front;
    ``materials``: list of ``{"E": MPa, "nu": -, "gamma": kN/m³}``.
    """
    nodes, triangles, tags, boundary = mesh_section(
        shapes, density=density, element_size=element_size
    )
    used = [materials[k] for k in np.unique(tags)]
    reference = max(used, key=lambda m: m["E"])
    shear = lambda m: m["E"] / (2 * (1 + m["nu"]))  # noqa: E731
    same = all((m["E"], m["nu"]) == (used[0]["E"], used[0]["nu"]) for m in used)
    pick = lambda values: np.array(values)[tags]  # noqa: E731
    n = pick([m["E"] / reference["E"] for m in materials])
    ng = pick([shear(m) / shear(reference) for m in materials])
    nu = pick([m["nu"] for m in materials])

    el = _Elements(nodes, triangles)
    ea = el.area * n
    centre = nodes[triangles].mean(axis=1)
    A = ea.sum()
    xc, yc = (ea @ centre) / A
    el.x -= xc
    el.y -= yc
    x, y = el.x, el.y
    we = el.w * n[:, None]
    Ix, Iy, Ixy = (we * y * y).sum(), (we * x * x).sum(), (we * x * y).sum()
    I1, I2, angle = _principal(Ix, Iy, Ixy)
    low, high = nodes.min(axis=0), nodes.max(axis=0)
    lengths = np.array([math.dist(nodes[a], nodes[b]) for a, b, _ in boundary])
    closed = np.array([c for _, _, c in boundary])
    out = {
        "A": A,
        "A_gross": el.area.sum(),
        "weight": float(el.area @ pick([m["gamma"] for m in materials])) / 1e6,
        "perimeter": lengths[~closed].sum(),
        "box": [low[0], low[1], high[0], high[1]],
        "centroid": [xc, yc],
        "Ix": Ix,
        "Iy": Iy,
        "Ixy": Ixy if abs(Ixy) > 1e-7 * (Ix + Iy) else 0.0,
        "I1": I1,
        "I2": I2,
        "angle": angle,
        "rx": math.sqrt(Ix / A),
        "ry": math.sqrt(Iy / A),
        "Sx_top": Ix / (high[1] - yc),
        "Sx_bottom": Ix / (yc - low[1]),
        "Sy_left": Iy / (xc - low[0]),
        "Sy_right": Iy / (high[0] - xc),
        "composite": not same,
        "Eref": reference["E"],
    }
    if same:
        Zx, py = _plastic(nodes[triangles][..., 1], el.area)
        Zy, px = _plastic(nodes[triangles][..., 0], el.area)
        out |= {"Zx": Zx, "Zy": Zy, "plastic_axes": [px, py]}
    table, count = _connect(triangles, len(nodes))
    out["pieces"] = int(_pieces(table, count).max()) + 1
    if out["pieces"] == 1:
        out |= _warping(el, table, count, n, ng, nu, (A, Ix, Iy, Ixy), reference)
        out["shear_centre"] = [out["ex"] + xc, out["ey"] + yc]
    if with_mesh:
        out["mesh"] = {
            "nodes": np.round(nodes, 2).ravel().tolist(),
            "triangles": triangles.ravel().tolist(),
            "elements": len(triangles),
            "auto_size_mm": automatic_size(float(out["A_gross"]), density),
            "size_mm": element_size or automatic_size(float(out["A_gross"]), density),
        }
    out["elements"] = len(triangles)
    return {k: v.item() if isinstance(v, np.generic) else v for k, v in out.items()}


def loose_torsion(shapes, materials, reference, element_size=None):
    """Torsion constant of the parts turning side by side without any
    connection: the lower bound for bolted or riveted sections."""
    solid = [
        (rings, None if tag is None else i) for i, (rings, tag) in enumerate(shapes)
    ]
    nodes, triangles, tags, _ = mesh_section(solid, element_size=element_size)
    shear = lambda m: m["E"] / (1 + m["nu"])  # noqa: E731
    table, count = _connect(triangles, len(nodes))
    total = 0.0
    for part in np.unique(tags):
        label = _pieces(table[tags == part], count)
        ratio = shear(materials[shapes[part][1]]) / shear(reference)
        for k in range(label.max() + 1):
            chosen = np.flatnonzero(tags == part)[label == k]
            used, local = np.unique(triangles[chosen], return_inverse=True)
            own = nodes[used] - nodes[used].mean(axis=0)
            local = local.reshape(-1, 3)
            total += ratio * _torsion(own, local)
    return total


def _torsion(nodes, triangles):
    el = _Elements(nodes, triangles)
    table, count = _connect(triangles, len(nodes))
    stiffness = np.einsum("eq,eqki,eqkj->eij", el.w, el.B, el.B, optimize=True)
    twist = np.stack([el.y, -el.x], axis=2)
    load = np.einsum("eq,eqki,eqk->ei", el.w, el.B, twist, optimize=True)
    load = np.bincount(table.ravel(), load.ravel(), count)[:, None]
    omega = _solve(table, count, stiffness, load)
    return (el.w * (el.x**2 + el.y**2)).sum() - (omega * load).sum()


def _warping(el, table, count, n, ng, nu, geometry, reference):
    """Warping function and shear functions: J, Cw, shear centre, shear areas
    and monosymmetry constants (sectionproperties, "Theory")."""
    A, Ix, Iy, Ixy = geometry
    x, y, N, B = el.x, el.y, el.N, el.B
    we, wg = el.w * n[:, None], el.w * ng[:, None]
    stiffness = np.einsum("eq,eqki,eqkj->eij", wg, B, B, optimize=True)
    r, q = x * x - y * y, 2 * x * y
    # d and h fields of the shear functions; Poisson terms per material.
    d = np.stack([Ix * r - Ixy * q, Ixy * r + Ix * q], axis=2)
    h = np.stack([-Ixy * r + Iy * q, -Iy * r - Ixy * q], axis=2)
    poisson = wg * nu[:, None] / 2
    # 2 (1 + ν) G = E: the axial part, in units of Gref.
    axial = we * 2 * (1 + reference["nu"])
    twist = np.stack([y, -x], axis=2)
    element = [
        np.einsum("eq,eqki,eqk->ei", wg, B, twist, optimize=True),
        np.einsum("eq,eqki,eqk->ei", poisson, B, d, optimize=True)
        + (axial * (Ix * x - Ixy * y)) @ N,
        np.einsum("eq,eqki,eqk->ei", poisson, B, h, optimize=True)
        + (axial * (Iy * y - Ixy * x)) @ N,
    ]
    loads = np.stack([np.bincount(table.ravel(), f.ravel(), count) for f in element], 1)
    omega, psi, phi = _solve(table, count, stiffness, loads).T
    torsion = loads[:, 0]
    polar = (wg * (x * x + y * y)).sum()
    J = polar - omega @ torsion

    # Shear centre from elasticity, then the warping constant about it.
    delta = 2 * (1 + reference["nu"]) * (Ix * Iy - Ixy * Ixy)
    rr = x * x + y * y
    ex = ((poisson * (Iy * x + Ixy * y) * rr).sum() - torsion @ phi) / delta
    ey = ((poisson * (Ix * y + Ixy * x) * rr).sum() + torsion @ psi) / delta
    field = omega[table] @ N.T
    first = (we * field).sum()
    Cw = (
        (we * field * field).sum()
        - first * first / A
        - ey * (we * x * field).sum()
        + ex * (we * y * field).sum()
    )
    # Shear areas.
    a = np.einsum("eqki,ei->eqk", B, psi[table], optimize=True)
    b = np.einsum("eqki,ei->eqk", B, phi[table], optimize=True)
    a -= nu[:, None, None] / 2 * d
    b -= nu[:, None, None] / 2 * h
    return {
        "J": J,
        "Cw": Cw if Cw > 1e-7 * polar * polar / A else 0.0,  # round sections
        "ex": ex,
        "ey": ey,
        "Avx": delta**2 / (wg * (a * a).sum(axis=2)).sum(),
        "Avy": delta**2 / (wg * (b * b).sum(axis=2)).sum(),
        # Positive when the larger flange is the top (right) one, i.e. the one
        # compressed by a positive moment; opposite sign for the other moment.
        "beta_x": 2 * ey - (we * y * rr).sum() / Ix,
        "beta_y": 2 * ex - (we * x * rr).sum() / Iy,
    }
