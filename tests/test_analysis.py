"""Beam analysis against closed forms, PyCBA and equilibrium."""

import json
from pathlib import Path

import numpy as np
import pycba as cba
import pytest

from quickerbridge import engine
from quickerbridge.browser import dispatch
from quickerbridge.engine import (
    Basis,
    analyse,
    cached_basis,
    end_releases,
    influence,
    member_types,
    snapshot,
    structure_key,
)
from quickerbridge.loads import dead_intervals
from quickerbridge.models import (
    CompositeSlab,
    DeadLoad,
    LiveLoad,
    Model,
    Section,
    SelfWeight,
    Span,
    Zone,
    default_model,
)
from quickerbridge.sections import (
    LinearSectionEI,
    STEEL_UNIT_WEIGHT,
    interpolate,
    profile_fraction,
    properties,
    span_ei,
    stiffness_profile,
)


def simple(length=10, **kwargs):
    return Model(spans=[Span(length=length)], supports=["pin", "roller"], **kwargs)


def station(result, x, side="right"):
    xs = np.array(result["x"])
    candidates = np.flatnonzero(np.isclose(xs, xs[np.abs(xs - x).argmin()]))
    for i in candidates:
        if result["sides"][i] == side:
            return int(i)
    return int(candidates[0])


def taper_model(plates_left, plates_right):
    s1 = Section(name="S1", inertia_modifier=3.92)
    s2 = Section(
        name="S2", depth=1800, top_width=600, top_thickness=50, inertia_modifier=1.12
    )
    m = Model(nonprismatic=True, sections=[s1, s2], load_mode="live")
    m.spans[0].zones = [
        Zone(end=0.8, section=0),
        Zone(end=1, section=0, end_section=1, profile="parabolic", plates=plates_left),
    ]
    m.spans[1].zones = [
        Zone(
            end=0.2, section=1, end_section=0, profile="parabolic", plates=plates_right
        ),
        Zone(end=1, section=0),
    ]
    return m


S1 = dict(
    name="S1",
    E=200,
    inertia_modifier=3.92,
    depth=1200,
    top_width=350,
    top_thickness=25,
    web_thickness=14,
    bottom_width=600,
    bottom_thickness=50,
)

S2 = dict(
    S1, name="S2", inertia_modifier=1.12, depth=1800, top_width=600, top_thickness=50
)

S2_SHALLOW = dict(S2, name="S2b", depth=1200)


def mirrored(precision="fine", load_mode="live"):
    return Model.model_validate(
        {
            "spans": [
                {
                    "length": 34.8,
                    "zones": [
                        {"end": 0.8, "section": 0},
                        {
                            "end": 1,
                            "section": 2,
                            "end_section": 1,
                            "profile": "parabolic",
                        },
                    ],
                },
                {
                    "length": 34.8,
                    "zones": [
                        {
                            "end": 0.2,
                            "section": 1,
                            "end_section": 2,
                            "profile": "parabolic",
                        },
                        {"end": 1, "section": 0},
                    ],
                },
            ],
            "sections": [S1, S2, S2_SHALLOW],
            "nonprismatic": True,
            "load_mode": load_mode,
            "precision": precision,
        }
    )


EI = 2.0e6  # kN m²


def beam(spans, supports, mode="dead", w=10.0, **kwargs):
    return Model(
        spans=[Span(length=length) for length in spans],
        supports=supports,
        sections=[Section(kind="ei", EI=EI)],
        dead=[DeadLoad(w=w)],
        load_mode=mode,
        **kwargs,
    )


L = 20.0

W = 10.0


def spring_beam(supports, springs, spans=(L,), mode="dead"):
    return Model(
        spans=[Span(length=s) for s in spans],
        supports=supports,
        support_springs=springs,
        sections=[Section(kind="ei", EI=EI)],
        dead=[DeadLoad(w=W)],
        load_mode=mode,
    )


def dead_only(spans, supports, sections=None, w=0.0, **extra):
    data = {
        "spans": [{"length": L} for L in spans],
        "supports": supports,
        "dead": [{"w": w}] if w else [],
        "load_mode": "dead",
        **extra,
    }
    if sections:
        data["sections"] = sections
    return Model.model_validate(data)


def pier_index(r, x):
    return int(np.argmin(np.abs(np.array(r["x"]) - x)))


ROOT = Path(__file__).resolve().parents[1]


def steel_bridge(lengths, supports, simple=()):
    data = json.loads(
        (ROOT / "examples" / "example-two-span-steel.quickerbridge.json").read_text(
            encoding="utf-8"
        )
    )
    m = data["model"]
    span = m["spans"][0]
    m["spans"] = [
        {**span, "length": length, "simple": i in simple}
        for i, length in enumerate(lengths)
    ]
    m["supports"] = supports
    m["live"]["vehicle"] = "CL750QC"
    return Model.model_validate(m)


def two_structures():
    # The bridge of the report: 4 + 3 continuous spans on a split pier.
    return steel_bridge(
        [76, 95, 95, 76, 82.5, 102.5, 82.5],
        ["roller", "pin", "pin", "roller", "split", "roller", "pin", "roller"],
    )


def six_spans(split=None, **live):
    m = default_model().model_dump()
    lengths = [18, 35, 45, 35, 18, 18]
    m["spans"] = [
        {"length": length, "section": 0, "zones": [], "simple": i == 0}
        for i, length in enumerate(lengths)
    ]
    m["nonprismatic"] = False
    m["supports"] = ["roller"] * 7
    if split is not None:
        m["supports"][split] = "split"
    m["live"].update(live)
    return Model.model_validate(m)


def value_at(result, x, side, key="M", case="max"):
    xs = result["x"]
    i = next(
        k
        for k in range(len(xs))
        if abs(xs[k] - x) < 1e-9 and result["sides"][k] == side
    )
    return result[case][key][i]


EI_JOINT = 1e5


def joint_beam(n=2, length=10.0, supports=None, **extra):
    data = dict(
        spans=[{"length": length}] * n,
        supports=supports or ["pin"] + ["pin"] * (n - 1) + ["roller"],
        sections=[{"kind": "ei", "EI": EI_JOINT}],
        dead=[{"name": "w", "w": 10}],
        self_weight={"apply": False},
        load_mode="dead",
    )
    data.update(extra)
    return Model.model_validate(data)


def job(model, key="t"):
    return json.loads(
        dispatch(
            json.dumps(
                {"action": "analyse", "data": {"model": model.model_dump(), "job": key}}
            )
        )
    )


# --- Prismatic beams ----------------------------------------------------------


def test_single_span_udl_exact_and_deflection():
    model = simple(load_mode="dead")
    r = analyse(model)
    ei = properties(model.sections[0])["EI"]
    assert r["reactions"][0]["max"] == pytest.approx(50)
    assert max(r["max"]["M"]) == pytest.approx(10 * 10**2 / 8)
    assert max(r["max"]["D"]) == pytest.approx(
        5 * 10 * 10**4 / (384 * ei) * 1000, rel=3e-5
    )
    assert r["max"]["D"][0] == 0
    assert r["max"]["D"][-1] == 0


def test_two_span_continuity_and_both_shear_sides():
    model = Model(spans=[Span(length=30), Span(length=30)], load_mode="dead")
    r = analyse(model)
    np.testing.assert_allclose([v["max"] for v in r["reactions"]], [112.5, 375, 112.5])
    assert min(r["max"]["M"]) == pytest.approx(-1125)
    at_pier = [i for i, x in enumerate(r["x"]) if x == 30]
    assert len(at_pier) == 2
    assert r["max"]["V"][at_pier[1]] - r["max"]["V"][at_pier[0]] == pytest.approx(375)
    np.testing.assert_allclose(r["max"]["D"], r["max"]["D"][::-1], atol=1e-10)
    assert all(r["max"]["D"][i] == 0 for i in at_pier)


def test_point_snapshot_matches_closed_form_and_equilibrium():
    live = LiveLoad(
        vehicle="custom", weights=[100], spacings=[], dynamic=False, case="truck"
    )
    model = simple(load_mode="live", live=live)
    r = snapshot(
        model,
        {
            "case": "truck",
            "axles": [1],
            "factor": 1,
            "direction": "forward",
            "position": 5,
        },
    )
    ei = properties(model.sections[0])["EI"]
    assert max(r["M"]) == pytest.approx(250)
    assert max(r["D"]) == pytest.approx(100 * 10**3 / (48 * ei) * 1000, rel=3e-5)
    assert abs(r["equilibrium"]["force"]) < 1e-9
    assert abs(r["equilibrium"]["moment"]) < 1e-9
    graph = r["plot"]
    at_axle = [i for i, x in enumerate(graph["x"]) if x == 5]
    assert len(at_axle) == 2
    assert graph["V"][at_axle[1]] - graph["V"][at_axle[0]] == pytest.approx(-100)


def test_short_span_shear_limit_and_nonround_midspan():
    live = LiveLoad(
        vehicle="custom", weights=[100], spacings=[], dynamic=True, case="truck"
    )
    model = simple(length=1.3, load_mode="live", live=live)
    r = analyse(model)
    assert max(r["max"]["V"]) == pytest.approx(140, rel=1e-6)
    assert max(r["max"]["M"]) == pytest.approx(140 * 1.3 / 4, rel=1e-6)


def test_dead_load_superposition_and_partial_udl():
    a = simple(load_mode="dead", dead=[DeadLoad(w=3, start=0.1, end=0.6)])
    b = simple(load_mode="dead", dead=[DeadLoad(w=7, start=0.1, end=0.6)])
    ab = simple(load_mode="dead", dead=a.dead + b.dead)
    ra, rb, rab = analyse(a), analyse(b), analyse(ab)
    for key in ("V", "M", "D", "R"):
        np.testing.assert_allclose(
            np.array(ra["max"][key]) + rb["max"][key], rab["max"][key], atol=1e-10
        )
    assert sum(rab["max"]["R"]) == pytest.approx(50)


def test_governing_snapshot_reproduces_each_extreme():
    model = Model()
    r = analyse(model)
    for e in r["extrema"]:
        s = snapshot(model, e, e["index"], e["sense"])
        i = e["index"] % len(r["x"])
        assert s[e["response"]][i] == pytest.approx(e["value"], abs=1e-7)
        assert abs(s["equilibrium"]["force"]) < 1e-6
        assert abs(s["equilibrium"]["moment"]) < 1e-4


def test_validation_rejects_invalid_geometry_and_zones():
    with pytest.raises(ValueError):
        Section(depth=20)
    with pytest.raises(ValueError):
        Model(
            nonprismatic=True,
            spans=[Span(zones=[Zone(end=0.8, section=0)])],
            supports=["pin", "roller"],
        )
    with pytest.raises(ValueError):
        LiveLoad(weights=[100, 100], spacings=[])


def test_seven_spans():
    model = Model(
        spans=[Span(length=20) for _ in range(7)],
        supports=["roller"] + ["pin"] * 6 + ["roller"],
        load_mode="live",
    )
    result = analyse(model)
    assert len(result["reactions"]) == 8
    with pytest.raises(ValueError):
        Model(spans=[Span() for _ in range(8)], supports=["pin"] * 9)


# --- Variable depth -----------------------------------------------------------


def test_taper_and_step_against_refined_pycba_members():
    # Independent mesh representation: many constant-EI members with free
    # intermediate nodes, compared to one SectionEI member. This catches
    # erroneous span/zone coordinates and false supports at section changes.
    a, b = Section(), Section(depth=2600)
    model = simple(load_mode="dead", nonprismatic=True, sections=[a, b])
    model.spans[0].zones = [
        Zone(end=0.35, section=1),
        Zone(end=1, section=1, end_section=0, profile="linear"),
    ]
    r = analyse(model)
    sec = span_ei(model, 0)
    n = 200
    dx = 10 / n
    ba = cba.BeamAnalysis(
        [dx] * n,
        sec((np.arange(n) + 0.5) * dx),
        supports=["pin"] + ["free"] * (n - 1) + ["roller"],
    )
    ba.set_loads([[i + 1, 1, 10] for i in range(n)])
    ba.analyze(npts=4)
    # The midpoint is a node, so compare solved nodal displacement directly.
    expected = -ba.beam_results.D[2 * (n // 2)] * 1000
    i = np.argmin(abs(np.array(r["x"]) - 5))
    assert r["max"]["D"][i] == pytest.approx(expected, rel=0.004)


def test_parabolic_haunches_are_mirrored_and_tangent_at_shallow_end():
    deep, shallow = Section(depth=2400), Section(depth=1800)
    t = np.linspace(0, 1, 33)
    left = deep.depth + (shallow.depth - deep.depth) * profile_fraction(
        deep, shallow, t, "parabolic"
    )
    right = shallow.depth + (deep.depth - shallow.depth) * profile_fraction(
        shallow, deep, t, "parabolic"
    )
    np.testing.assert_allclose(left, right[::-1])
    assert left[16] == pytest.approx(1950)  # corrected first-zone midpoint
    epsilon = 1e-6
    assert (
        profile_fraction(deep, shallow, 1, "parabolic")
        - profile_fraction(deep, shallow, 1 - epsilon, "parabolic")
    ) / epsilon < 2e-6


def test_taper_keeps_start_plates_and_jumps_at_next_zone():
    a = Section(depth=1200, inertia_modifier=2)
    b = Section(
        depth=1800, top_width=500, bottom_thickness=60, E=210, inertia_modifier=4
    )
    middle = interpolate(a, b, 0.5)
    assert middle.depth == 1500
    for key in ("top_width", "bottom_thickness", "E", "inertia_modifier"):
        assert getattr(middle, key) == getattr(a, key)
    m = Model(
        nonprismatic=True,
        sections=[a, b],
        spans=[
            Span(
                length=10,
                zones=[
                    Zone(end=0.5, section=0, end_section=1, profile="linear"),
                    Zone(end=1, section=1),
                ],
            )
        ],
        supports=["pin", "roller"],
    )
    ei = span_ei(m, 0)
    assert ei(5) == pytest.approx(properties(interpolate(a, b, 1))["EI"])
    assert ei(5 + 1e-8) == pytest.approx(properties(b)["EI"])
    a.top_thickness = 650
    a.bottom_thickness = 650
    with pytest.raises(ValueError, match="geometry.depth"):
        Model.model_validate(m.model_dump())


def test_fast_lookup_and_stiffness_cache_match_unmodified_pycba():
    fast, original = LinearSectionEI(), cba.SectionEI()
    for section in (fast, original):
        section.add_segment("pwl", [0, 1, 3, 4], [2e6, 1e6, 1.5e6, 3e6])
        section.add_segment("const", [4, 10], 4e6)
    x = np.r_[-1, np.linspace(0, 10, 401), 4 - 1e-11, 4 + 1e-11, 11]
    np.testing.assert_allclose(fast(x), original(x), rtol=1e-14)
    assert fast(4) == original(4)
    # Adding a piece invalidates the lookup, rather than retaining stale data.
    fast.add_segment("const", [10, 11], 8e6)
    assert fast(10.5) == 8e6
    m = Model(
        nonprismatic=True,
        sections=[Section(), Section(depth=1800)],
        spans=[
            Span(
                length=10,
                zones=[
                    Zone(end=0.4, section=0, end_section=1, profile="parabolic"),
                    Zone(end=1, section=1),
                ],
            ),
            Span(length=12),
        ],
        supports=["pin", "roller", "roller"],
    )
    cached = Basis(m)
    eis = [span_ei(m, i) for i in range(2)]
    ordinary = cba.BeamAnalysis([10, 12], eis, supports=m.supports)
    for loads in ([[1, 2, 100, 2.34, 0]], [[2, 3, 10, 1, 8]], [[1, 6, -1e-4]]):
        cached.solve_loads(loads)
        ordinary.set_loads(loads)
        ordinary.analyze(npts=480)
        for key in ("D", "R"):
            np.testing.assert_allclose(
                getattr(cached.ba.beam_results, key),
                getattr(ordinary.beam_results, key),
                atol=1e-10,
            )


def test_nonprismatic_fixed_deflection_uses_refined_integration():
    # A "tapered" zone between identical sections is prismatic in disguise.
    L, w = 20.0, 10.0
    girder = Section()
    model = Model(
        spans=[
            Span(length=L, zones=[Zone(end=0.5, section=0), Zone(end=1, section=0)])
        ],
        supports=["fixed", "fixed"],
        sections=[girder],
        nonprismatic=True,
        dead=[DeadLoad(w=w)],
        load_mode="dead",
    )
    ei = span_ei(model, 0)
    assert isinstance(ei, cba.SectionEI)
    r = analyse(model)
    ei_value = ei(1.0)
    assert r["max"]["D"][station(r, L / 2)] == pytest.approx(
        1000 * w * L**4 / (384 * ei_value), rel=1e-4
    )


def test_plate_options_make_swapped_haunches_mirror():
    for left, right in [("deep", "deep"), ("end", "start")]:
        m = taper_model(left, right)
        e1, e2 = span_ei(m, 0), span_ei(m, 1)
        L = 34.8
        for x in (27.9, 30.0, 33.0, 34.79):
            assert e1(x) == pytest.approx(e2(L - x), rel=1e-9)
        r = analyse(m)
        x = np.array(r["x"])
        v = np.array(r["min"]["M"])
        assert np.abs(v - np.interp(x[-1] - x, x, v)).max() < 1e-6 * np.abs(v).max()


def test_plate_option_validates_flange_fit():
    thick = Section(name="T", depth=400, top_thickness=150, bottom_thickness=150)
    with pytest.raises(ValueError):
        Model(
            nonprismatic=True,
            sections=[Section(depth=280, top_thickness=20, bottom_thickness=20), thick],
            spans=[
                Span(
                    zones=[
                        Zone(
                            end=1,
                            section=0,
                            end_section=1,
                            profile="linear",
                            plates="end",
                        )
                    ]
                )
            ],
            supports=["pin", "roller"],
        )


def test_influence_reactions_keep_equilibrium_with_twin_knots():
    # Fine mode puts EI sampling points 1e-16 m from influence knots.
    basis = cached_basis(structure_key(mirrored()))
    p = np.linspace(0, basis.length, 4001)
    u = basis.unit(p)
    r = u[:, 3 * basis.nx : 3 * basis.nx + basis.ns]
    assert np.abs(r.sum(axis=1) - 1).max() < 1e-9
    assert np.abs(r @ basis.support_x - p).max() < 1e-7
    assert np.abs(u[:, 2 * basis.nx - 1]).max() < 1e-7  # M(end support) = 0


def test_mirrored_nonprismatic_envelope_is_symmetric():
    result = analyse(mirrored())
    x = np.array(result["x"])
    for key in ("M", "D"):
        for sense in ("min", "max"):
            v = np.array(result[sense][key])
            assert (
                np.abs(v - np.interp(x[-1] - x, x, v)).max()
                < 1e-6 * np.abs(v).max() + 1e-9
            )
    assert abs(result["max"]["M"][-1]) < 1e-6


def test_stiffness_steps_are_reported():
    model = mirrored(precision="standard")
    model.spans[1].zones[0].section = 1
    model.spans[1].zones[0].end_section = 0  # S2 plates at 1200 mm: EI step
    jumps = stiffness_profile(model)["jumps"]
    assert any(abs(j["x"] - 34.8 * 1.2) < 1e-6 for j in jumps)
    mirror = sorted(
        round(j["x"], 6)
        for j in stiffness_profile(mirrored(precision="standard"))["jumps"]
    )
    assert mirror == [27.84, 41.76]


def test_analysis_uses_the_composite_inertia_once():
    """v0.9.99 fix: the cached basis kept the slab-derived M (it fell back to
    the girder alone). Pier moment of the composite example under permanent
    loads checked by the force method with the same EI(x) and loads."""
    from quickerbridge.engine import cached_basis, structure_key
    from quickerbridge.loads import dead_intervals
    from quickerbridge.presets import two_span_steel
    from quickerbridge.sections import span_ei

    m = Model.model_validate({**two_span_steel().model_dump(), "load_mode": "dead"})
    basis = cached_basis(structure_key(m))
    x = np.linspace(0, 34.8, 801)
    for k in range(2):
        np.testing.assert_allclose(basis.ei[k](x), span_ei(m, k)(x), rtol=1e-9)
    length, x = 34.8, np.linspace(0, 34.8, 40001)
    num = den = 0.0
    for k, f in ((0, x / length), (1, 1 - x / length)):
        w = np.zeros_like(x)
        for v in dead_intervals(m):
            if v["span"] == k:
                w += v["w"] * ((x >= v["a"]) & (x <= v["b"]))
        cw = np.r_[0, np.cumsum((w[1:] + w[:-1]) / 2 * np.diff(x))]
        cm = np.r_[0, np.cumsum((w[1:] * x[1:] + w[:-1] * x[:-1]) / 2 * np.diff(x))]
        m0 = (cw[-1] * length - cm[-1]) / length * x - (x * cw - cm)
        ei = np.asarray(span_ei(m, k)(x), float)
        num += np.trapezoid(m0 * f / ei, x)
        den += np.trapezoid(f * f / ei, x)
    assert min(analyse(m)["dead"]["M"]) == pytest.approx(-num / den, rel=0.01)


# --- Fixed ends and rotational springs ----------------------------------------


def test_fixed_fixed_udl_matches_closed_form():
    L, w = 20.0, 10.0
    r = analyse(beam([L], ["fixed", "fixed"]))
    M, D = np.array(r["max"]["M"]), np.array(r["max"]["D"])
    assert M[0] == pytest.approx(-w * L**2 / 12, rel=1e-6)
    assert M[-1] == pytest.approx(-w * L**2 / 12, rel=1e-6)
    assert M[station(r, L / 2)] == pytest.approx(w * L**2 / 24, rel=1e-6)
    assert D[station(r, L / 2)] == pytest.approx(
        1000 * w * L**4 / (384 * EI), rel=1e-4
    )
    left, right = r["reactions"]
    assert left["max"] == pytest.approx(w * L / 2, rel=1e-9)
    assert left["type"] == "fixed"
    # Moment reactions are counter-clockwise positive (PyCBA convention).
    assert left["moment_max"] == pytest.approx(w * L**2 / 12, rel=1e-6)
    assert right["moment_max"] == pytest.approx(-w * L**2 / 12, rel=1e-6)


def test_fixed_fixed_influence_matches_closed_form():
    for a in [2.0, 5.0, 7.5]:
        L = 10.0
        model = beam([L], ["fixed", "fixed"], mode="live")
        basis = cached_basis(structure_key(model))
        u = basis.unit([a])[0]
        b = L - a
        nx, ns = basis.nx, basis.ns
        assert u[nx + 0] == pytest.approx(
            -a * b**2 / L**2, abs=2e-4
        )  # M at left end
        assert u[3 * nx + ns] == pytest.approx(
            a * b**2 / L**2, abs=2e-4
        )  # Mr CCW +
        assert u[3 * nx] == pytest.approx(b**2 * (L + 2 * a) / L**3, abs=2e-5)


def test_moving_load_equilibrium_includes_moment_reactions():
    model = beam([18, 24, 18], ["fixed", "pin", "roller", "fixed"], mode="live")
    basis = cached_basis(structure_key(model))
    p = np.linspace(0, basis.length, 1201)
    u = basis.unit(p)
    nx, ns = basis.nx, basis.ns
    r, mr = u[:, 3 * nx : 3 * nx + ns], u[:, 3 * nx + ns :]
    assert np.abs(r.sum(axis=1) - 1).max() < 1e-9
    assert np.abs(r @ basis.support_x + mr.sum(axis=1) - p).max() < 1e-7
    # Sagging M at the right fixed end equals its CCW moment reaction.
    assert np.abs(u[:, 2 * nx - 1] - mr[:, -1]).max() < 1e-7


def test_spring_propped_beam_matches_compatibility():
    for k in [1e3, 3e4, 3e5, 1e6, 1e8]:
        # Rotation of a simple span θ0 = wL³/24EI is shared by the spring and the
        # end moment: M = θ0 / (L/3EI + 1/k).
        r = analyse(spring_beam(["spring", "pin"], [k, 0]))
        expected = W * L**3 / (24 * EI) / (L / (3 * EI) + 1 / k)
        assert r["max"]["M"][0] == pytest.approx(-expected, rel=1e-6)
        assert r["reactions"][0]["moment_max"] == pytest.approx(expected, rel=1e-6)
        assert r["reactions"][0]["fixity"] == pytest.approx(k / (k + 3 * EI / L))
        assert r["reactions"][1]["fixity"] == 0


# --- Simple spans, split piers and deck joints --------------------------------


@pytest.mark.self_weight
def test_pycba_pinned_pinned_member_shears_under_a_point_load():
    for nonprismatic in [False, True]:
        # Local PyCBA fix: an off-centre point load on a PP member gave
        # V_ff + (Ma + Mb)/L instead of the simply-supported shears.
        ei = 1e6
        if nonprismatic:
            ei = cba.SectionEI()
            ei.add_segment("pwl", [0, 30], [1e6, 3e6])
        ba = cba.BeamAnalysis(
            [20, 30, 20], [1e6, ei, 1e6], supports=["pin"] * 4, eletype=[1, 4, 1]
        )
        ba.set_loads([[2, 2, 1.0, 5.0, 0], [2, 3, 2.0, 3.0, 10.0]])
        ba.analyze()
        np.testing.assert_allclose(
            ba.beam_results.R,
            [0, 25 / 30 + 2 * 10 * 22 / 30, 5 / 30 + 2 * 10 * 8 / 30, 0],
            atol=1e-9,
        )


@pytest.mark.self_weight
def test_release_layout_keeps_every_node_stable():
    m = Model(spans=[Span(simple=True)] * 3, supports=["pin"] * 4)
    assert end_releases(m) == [(False, True), (False, True), (False, False)]
    assert member_types(m) == [2, 2, 1]
    fixed = Model(spans=[Span(simple=True)] * 2, supports=["fixed"] * 3)
    assert member_types(fixed) == [4, 4]


@pytest.mark.self_weight
def test_two_simple_spans_behave_as_two_independent_beams():
    for supports in [["pin", "roller", "roller"], ["fixed"] * 3]:
        m = dead_only([20, 30], supports, w=10, self_weight={"apply": False})
        for span in m.spans:
            span.simple = True
        r = analyse(m)
        np.testing.assert_allclose(r["max"]["R"], [100, 250, 150], atol=1e-6)
        np.testing.assert_allclose(r["max"]["Mr"], 0, atol=1e-6)
        assert r["max"]["M"][pier_index(r, 20)] == pytest.approx(0, abs=1e-6)
        left = [m_ for x, m_ in zip(r["x"], r["max"]["M"]) if x <= 20]
        assert max(left) == pytest.approx(10 * 20**2 / 8, rel=1e-6)
        assert max(r["max"]["M"]) == pytest.approx(10 * 30**2 / 8, rel=1e-6)
        # Mid-span deflection of a simple span: 5wL⁴/384EI.
        ei = properties(m.sections[0])["EI"]
        mid = pier_index(r, 35)
        assert r["max"]["D"][mid] == pytest.approx(
            5 * 10 * 30**4 / (384 * ei) * 1000, rel=2e-3
        )


@pytest.mark.self_weight
def test_simple_span_next_to_a_continuous_fixed_span():
    # Span 1 simple; span 2 is pinned at the pier and fixed at the far end:
    # a propped cantilever with M = -wL²/8 at the fixed end.
    m = dead_only(
        [15, 20], ["pin", "roller", "fixed"], w=12, self_weight={"apply": False}
    )
    m.spans[0].simple = True
    r = analyse(m)
    assert r["max"]["M"][pier_index(r, 15)] == pytest.approx(0, abs=1e-6)
    # Hogging wall moment: clockwise on the right end, hence negative (CCW +).
    assert r["max"]["Mr"][2] == pytest.approx(-12 * 20**2 / 8, rel=1e-6)
    assert r["max"]["R"][0] == pytest.approx(12 * 15 / 2, rel=1e-9)


def test_simple_span_is_an_independent_part():
    model = steel_bridge(
        [30, 40, 25, 40, 30], ["roller", "pin", "pin", "pin", "pin", "roller"], [2]
    )
    basis = engine.Basis(model).build()
    assert list(basis.part_bounds) == [70.0, 95.0]
    units = basis.span_units()
    nx = basis.nx
    inside = np.flatnonzero((basis.x > 70.001) & (basis.x < 94.999))
    outside = np.flatnonzero((basis.x < 69.999) | (basis.x > 95.001))
    assert not units[2][nx + outside].any()  # M outside the simple span
    assert not units[[0, 1, 3, 4]][:, nx + inside].any()
    assert not units[:2][:, nx + outside[basis.x[outside] > 95]].any()


def test_envelope_unchanged_by_the_other_structure():
    # The right structure analysed alone gives the same extremes.
    whole = engine.analyse(two_structures())
    alone = engine.analyse(
        steel_bridge([82.5, 102.5, 82.5], ["roller", "roller", "pin", "roller"])
    )
    x = np.array(whole["x"])
    keep = np.flatnonzero(x > 342.0 + 1e-6)
    for key in ("max", "min"):
        got = np.array(whole[key]["M"])[keep]
        np.testing.assert_allclose(
            got, np.array(alone[key]["M"])[-len(keep) :], rtol=1e-6, atol=1e-3
        )


@pytest.mark.self_weight
def test_split_pier_makes_both_sides_independent():
    m = six_spans(split=4)
    basis = engine.cached_basis(engine.structure_key(m))
    x5 = basis.support_x[4]
    # A load in span 5 is carried by supports 5-7 only, as a 2-span beam.
    r = basis.unit([x5 + 9.0])[0][3 * basis.nx : 3 * basis.nx + basis.ns]
    assert np.allclose(r[:4], 0, atol=1e-9)
    assert r[4] == pytest.approx(0.40625) and r[5] == pytest.approx(0.6875)
    # Hinged on both sides: no moment at the split pier.
    result = engine.analyse(m)
    split = result["reactions"][4]["split"]
    assert result["reactions"][4]["type"] == "split"
    assert abs(result["max"]["M"][split["left"]]) < 1e-6
    assert abs(result["min"]["M"][split["right"]]) < 1e-6
    assert result["reactions"][4]["fixity"] == 0


@pytest.mark.self_weight
def test_split_pier_reactions_from_the_shear_jump():
    m = six_spans(split=4)
    m.load_mode = "dead"
    result = engine.analyse(m)
    r = result["reactions"][4]
    left = -result["max"]["V"][r["split"]["left"]]
    right = result["max"]["V"][r["split"]["right"]]
    assert left + right == pytest.approx(r["max"])
    assert left > 0 and right > 0


@pytest.mark.self_weight
def test_split_pier_only_inside_and_ends_mtq_chain():
    with pytest.raises(ValueError):
        six_spans(split=0)
    m = six_spans(split=4, vehicle="CL750QC", mtq_auto=True)
    basis = engine.cached_basis(engine.structure_key(m))
    low, high = engine.mtq_lane_fractions(m, basis)
    assert low[3 * basis.nx + 4] == high[3 * basis.nx + 4] == 0.63  # no continuity
    from quickerbridge.distribution import effective_spans

    positive, negative = effective_spans(m, 0, 0)
    assert 4 not in [k for k, *_ in negative]  # no M− zone at the split pier


def test_hinge_gives_the_gerber_beam():
    r = analyse(joint_beam(joint={"enabled": True, "x": 13, "kind": "hinge"}))
    assert abs(value_at(r, 13, "left")) < 1e-8 and abs(value_at(r, 13, "right")) < 1e-8
    # Right part 13-20 m on the hinge and R3: 35 kN each; left part 0-13 m.
    assert [x["max"] for x in r["reactions"]] == pytest.approx([35, 130, 35])
    # The hinge carries the shear: V is continuous through it.
    assert value_at(r, 13, "left", "V") == pytest.approx(value_at(r, 13, "right", "V"))
    assert value_at(r, 13, "left", "V") == pytest.approx(35)  # sum of the left forces


def test_cut_separates_two_independent_beams():
    m = joint_beam(3, supports=["pin", "pin", "pin", "roller"])
    m.joint.enabled, m.joint.x = True, 15.0
    r = analyse(Model.model_validate(m.model_dump()))
    for side in ("left", "right"):
        assert abs(value_at(r, 15, side, "V")) < 1e-6
        assert abs(value_at(r, 15, side)) < 1e-6
    # Each part: 15 m on supports 10 m apart with a 5 m overhang.
    assert [x["max"] for x in r["reactions"]] == pytest.approx(
        [37.5, 112.5, 112.5, 37.5], abs=2e-3
    )


def test_removed_part_and_cantilever_tip_deflection():
    r = analyse(
        joint_beam(joint={"enabled": True, "x": 13, "kind": "cut", "keep": "left"})
    )
    assert [x["max"] for x in r["reactions"]] == pytest.approx([45.5, 84.5, 0])
    w, span, a = 10, 10, 3
    tip = w * a / (24 * EI_JOINT) * (3 * a**3 + 4 * a**2 * span - span**3) * 1000
    assert value_at(r, 13, "left", "D") == pytest.approx(tip, rel=1e-6)
    beyond = [i for i, x in enumerate(r["x"]) if x > 13 + 1e-6]
    for key in ("V", "M", "D"):
        assert max(abs(r["max"][key][i]) for i in beyond) < 1e-8


def test_unstable_part_and_position_errors():
    with pytest.raises(ValueError, match="joint.unstable"):
        analyse(
            joint_beam(joint={"enabled": True, "x": 13, "kind": "cut", "keep": "right"})
        )
    with pytest.raises(ValueError, match="joint.position"):
        joint_beam(joint={"enabled": True, "x": 10.01})
    with pytest.raises(ValueError, match="joint.position"):
        joint_beam(joint={"enabled": True, "x": 25})


def test_live_load_on_removed_part_has_no_effect():
    m = joint_beam(load_mode="both", joint={"enabled": True, "x": 13, "keep": "left"})
    r = analyse(m)
    assert r["reactions"][2]["max"] == 0 and r["reactions"][2]["min"] == 0
    il = influence(m, int(np.argmin(np.abs(np.array(r["x"]) - 5))))
    q, mo = np.array(il["x"]), np.array(il["M"])
    assert np.abs(mo[q > 13 + 1e-4]).max() < 1e-9
    e = next(x for x in r["extrema"] if x["response"] == "M" and x["sense"] == "max")
    snap = snapshot(m, r["case_max"][e["index"]], e["index"], "max")
    assert abs(snap["equilibrium"]["force"]) < 1e-6
    assert abs(snap["equilibrium"]["moment"]) < 1e-5


def test_cut_influence_line_jumps_across_the_joint():
    m = joint_beam(load_mode="live", joint={"enabled": True, "x": 15, "kind": "cut"})
    m = Model.model_validate(
        {
            **m.model_dump(),
            "spans": [{"length": 10}] * 3,
            "supports": ["pin"] * 3 + ["roller"],
        }
    )
    r = analyse(m)
    il = influence(m, 0, support=1)
    q, reac = np.array(il["x"]), np.array(il["R"])
    # A unit load right of the cut never reaches support 2 (x = 10).
    assert np.abs(reac[q > 15 + 1e-4]).max() < 1e-9
    assert reac[np.argmin(np.abs(q - 14.99))] > 1.4


# --- Self-weight --------------------------------------------------------------


@pytest.mark.self_weight
def test_steel_self_weight_default_15_percent_on_simple_span():
    m = dead_only([20], ["pin", "roller"])
    w = properties(m.sections[0])["A"] * STEEL_UNIT_WEIGHT * 1.15
    r = analyse(m)
    assert sum(r["max"]["R"]) == pytest.approx(w * 20)
    assert max(r["max"]["M"]) == pytest.approx(w * 20**2 / 8, rel=1e-9)
    (interval,) = dead_intervals(m)
    assert interval["self_weight"] and interval["input_w"] == pytest.approx(w)


@pytest.mark.self_weight
def test_nebt_self_weight_default_10_percent_factor_and_switch_off():
    sections = [{"kind": "nebt", "nebt": "NEBT1200"}]
    m = dead_only([25], ["pin", "roller"], sections)
    assert sum(analyse(m)["max"]["R"]) == pytest.approx(12.69 * 1.10 * 25)
    m.self_weight = SelfWeight(nebt_increase=0, factor=1.25)
    assert sum(analyse(m)["max"]["R"]) == pytest.approx(12.69 * 1.25 * 25)
    m.self_weight = SelfWeight(apply=False)
    assert sum(analyse(m)["max"]["R"]) == pytest.approx(0)
    assert dead_intervals(m) == []


@pytest.mark.self_weight
def test_tapered_steel_self_weight_follows_the_web_height():
    shallow, deep = Section(), Section(depth=2400)
    m = Model(
        spans=[Span(length=30)],
        supports=["pin", "roller"],
        sections=[shallow, deep],
        nonprismatic=True,
        dead=[],
        load_mode="dead",
    )
    m.spans[0].zones = [Zone(end=1, section=0, end_section=1, profile="linear")]
    # Linear depth -> linear web area: the weight is the mean of both ends.
    mean = (properties(shallow)["w"] + properties(deep)["w"]) / 2 * 1.15
    r = analyse(m)
    assert sum(r["max"]["R"]) == pytest.approx(mean * 30, rel=1e-9)
    # Heavier deep end carries the larger reaction.
    assert r["max"]["R"][1] > r["max"]["R"][0]


# --- Influence lines, vehicle travel and mesh ---------------------------------


def test_influence_line_matches_unit_load_basis_and_reciprocity():
    model = Model(load_mode="live", supports=["fixed", "pin", "roller"])
    result = job(model, "il")
    nx = len(result["x"])
    i = station(result, 13.92)
    il = json.loads(
        dispatch(json.dumps({"action": "influence", "data": {"job": "il", "index": i}}))
    )
    assert il["x_station"] == pytest.approx(13.92)
    assert il["support"] == 1 and il["fixed"] is True
    # Maxwell–Betti: deflection at i due to unit load at j equals deflection at
    # j due to unit load at i.
    basis = cached_basis(structure_key(model))
    j = station(result, 50.0)
    d_ij = basis.unit([basis.x[j]])[0][2 * nx + i]
    d_ji = basis.unit([basis.x[i]])[0][2 * nx + j]
    assert d_ij == pytest.approx(d_ji, rel=2e-3)
    governing = il["governing_max"]
    assert governing["axles"] and governing["record"] == result["case_max"][nx + i]
    # The line itself reproduces the governing envelope value (truck case).
    xs = np.array(il["x"])
    eta = np.interp([a["x"] for a in governing["axles"]], xs, il["M"])
    assert float(eta @ [a["load"] for a in governing["axles"]]) == pytest.approx(
        result["max"]["M"][i], rel=2e-3
    )


def test_influence_rejects_bad_station_and_thermal():
    model = Model(load_mode="live")
    job(model, "bad")
    with pytest.raises(ValueError):
        dispatch(
            json.dumps({"action": "influence", "data": {"job": "bad", "index": -1}})
        )
    thermal = Model(load_mode="thermal")
    job(thermal, "th")
    with pytest.raises(ValueError, match="thermal"):
        dispatch(json.dumps({"action": "influence", "data": {"job": "th", "index": 0}}))


def test_traverse_frames_match_individual_snapshots():
    for direction in ["forward", "reverse"]:
        model = Model(load_mode="both", supports=["fixed", "pin", "roller"])
        job(model, "tr")
        data = json.loads(
            dispatch(
                json.dumps(
                    {
                        "action": "traverse",
                        "data": {"job": "tr", "direction": direction, "frames": 30},
                    }
                )
            )
        )
        frames = data["frames"]
        assert len(frames) == 30
        for frame in (frames[3], frames[15], frames[27]):
            snap = json.loads(
                dispatch(
                    json.dumps(
                        {
                            "action": "snapshot",
                            "data": {
                                "job": "tr",
                                "index": 0,
                                "sense": "max",
                                "position": frame["position"],
                                "direction": direction,
                            },
                        }
                    )
                )
            )
            np.testing.assert_allclose(frame["M"], snap["M"], atol=1e-3)
            np.testing.assert_allclose(frame["R"], snap["R"], atol=1e-3)
            np.testing.assert_allclose(frame["Mr"], snap["Mr"], atol=1e-3)


def test_traverse_lane_case_includes_full_lane_load():
    model = Model(load_mode="live", live=LiveLoad(vehicle="CL625", case="lane"))
    job(model, "lane")
    data = json.loads(
        dispatch(json.dumps({"action": "traverse", "data": {"job": "lane"}}))
    )
    frame = data["frames"][0]
    assert frame["lane"] and frame["lane"][0]["w"] == pytest.approx(9.0)
    assert frame["record"]["case"] == "lane"


@pytest.mark.self_weight
@pytest.mark.parametrize(
    "live",
    [
        {"vehicle": "CL750QC", "case": "governing"},
        {"vehicle": "CL625", "case": "truck"},
        {"vehicle": "CL750QC", "dynamic": False},
        {
            "vehicle": "custom",
            "weights": [60, 120, 90],
            "spacings": [3, 5],
            "case": "governing",
        },
    ],
)
def test_truck_selector_equals_every_axle_group(monkeypatch, live):
    m = default_model()
    m.live = m.live.model_copy(update=live)
    m = Model.model_validate(m.model_dump())
    fast = engine.analyse(m)
    monkeypatch.setattr(engine, "truck_selector", lambda groups, count: None)
    slow = engine.analyse(m)
    for sense in ("min", "max"):
        for key in ("V", "M", "D", "R", "Mr"):
            assert np.allclose(fast[sense][key], slow[sense][key], atol=1e-9)
    assert fast["case_max"] == slow["case_max"]
    assert fast["case_min"] == slow["case_min"]


@pytest.mark.self_weight
def test_selector_needs_every_subset():
    groups = engine.axle_groups(default_model().live)
    assert engine.truck_selector(groups, 5) is not None
    assert engine.truck_selector(groups[:-1], 5) is None
    special = engine.truck_selector(groups, 5)["special"]
    assert [g["axles"] for g in special] == [[1, 2, 3]]


@pytest.mark.self_weight
def test_crossing_columns_match_full_unit():
    basis = engine.cached_basis(engine.structure_key(default_model()))
    p, cols = engine.crossing_rows(
        basis, np.array([0.0, 3.6, 4.8]), -1, 0.0, basis.length + 4.8
    )
    part = basis.unit_columns(p[:300], cols[:300])
    full = basis.unit(p[:300])
    for slot in range(5):
        c = cols[:300, slot]
        ok = c >= 0
        assert np.allclose(part[ok, slot], full[np.flatnonzero(ok), c[ok]])


@pytest.mark.self_weight
def test_envelope_close_to_dense_crossings():
    # Crossings are evaluated for their own station only (v0.9.8); the
    # envelopes stay within 0.02 % of the extremes of the 0.9.7 traverse.
    r = engine.analyse(default_model())
    assert max(r["max"]["M"]) == pytest.approx(5675.4, rel=2e-4)
    assert min(r["min"]["M"]) == pytest.approx(-6405.9, rel=2e-4)


def test_auto_mesh_is_close_to_a_much_finer_mesh():
    model = Model(spans=[Span(length=10), Span(length=10)], load_mode="live")
    auto = analyse(model)
    engine.MESH_OVERRIDE = {"step": 0.025, "samples": 96, "npts": 960, "grid": 321}
    engine.cached_basis.cache_clear()
    try:
        fine = analyse(model)
    finally:
        engine.MESH_OVERRIDE = None
        engine.cached_basis.cache_clear()
    for key in ("M", "V", "D", "R"):
        ref = np.r_[fine["min"][key], fine["max"][key]]
        val = np.r_[auto["min"][key], auto["max"][key]]
        assert np.abs(val - ref).max() <= 1e-3 * np.abs(ref).max()


def test_display_settings_share_the_cached_structure():
    """Settings that only change a display never start a new analysis."""
    base = Model.model_validate(Model().model_dump())
    changes = {
        "modal": {"mass_source": "custom", "mass": 30},
        "resistance": {"enabled": True, "types": ["steel"], "unbraced_length": 3000},
        "precision": "fine",
        "drawn_sections": [{"name": "A", "parts": [{"type": "rect"}]}],
    }
    for key, value in changes.items():
        other = Model.model_validate({**base.model_dump(), key: value})
        assert structure_key(other) == structure_key(base), key
    slab = base.model_copy(deep=True)
    slab.sections[0].composite = CompositeSlab()
    assert structure_key(slab) == structure_key(base)
    np.testing.assert_array_equal(analyse(slab)["max"]["M"], analyse(base)["max"]["M"])


def test_kept_envelope_gives_the_results_of_a_new_one():
    # v1.09: factors and permanent loads reuse the last vehicle crossings.
    import copy

    from quickerbridge import engine

    model = Model()
    first = engine.analyse(model)
    before = copy.deepcopy(first)
    model.live.factor, model.live.axle_factor, model.dead[0].w = 1.7, 0.6, 33
    size = len(engine._envelopes)
    kept = engine.analyse(model)
    assert len(engine._envelopes) == size  # nothing computed again
    engine._envelopes.clear()
    fresh = engine.analyse(model)
    for result in (kept, fresh):
        result.pop("meta")  # timings
    assert kept == fresh
    assert first == before  # results already given are not modified
    model.live.dynamic = False  # on the axles only: another envelope
    assert engine.analyse(model)["max"]["M"] != kept["max"]["M"]
