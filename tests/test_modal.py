"""Free vibration: closed forms and PyCBA."""

import math

import numpy as np
import pycba as cba
import pytest

from quickerbridge.modal import G, analyse_modal
from quickerbridge.models import Model
from quickerbridge.sections import properties
from quickerbridge.thermal import analyse_thermal


def closed_form(beta_l, length, ei, m):
    return beta_l**2 / (2 * math.pi * length**2) * math.sqrt(ei / m)


def vibrating(lengths, supports, ei=2.4e6, w=24.0, **extra):
    data = {
        "spans": [{"length": length} for length in lengths],
        "supports": supports,
        "sections": [{"kind": "ei", "EI": ei}],
        "dead": [{"w": w}],
        "modal": {"modes": 12},
        **extra,
    }
    return Model.model_validate(data)


def mirrored_haunch():
    girder = {
        "depth": 1200,
        "top_width": 400,
        "top_thickness": 30,
        "web_thickness": 16,
        "bottom_width": 500,
        "bottom_thickness": 40,
    }
    deep = {**girder, "name": "S2", "depth": 1900}
    return Model.model_validate(
        {
            "spans": [
                {
                    "length": 30,
                    "zones": [
                        {"end": 0.75, "section": 0},
                        {
                            "end": 1,
                            "section": 0,
                            "end_section": 1,
                            "profile": "parabolic",
                            "plates": "deep",
                        },
                    ],
                },
                {
                    "length": 30,
                    "zones": [
                        {
                            "end": 0.25,
                            "section": 1,
                            "end_section": 0,
                            "profile": "parabolic",
                            "plates": "deep",
                        },
                        {"end": 1, "section": 0},
                    ],
                },
            ],
            "supports": ["roller", "pin", "roller"],
            "sections": [{**girder, "name": "S1"}, deep],
            "nonprismatic": True,
            "dead": [{"w": 30}],
        }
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


def test_simply_supported_matches_closed_form():
    L, ei, w = 30.0, 3.1e6, 20.0
    r = analyse_modal(vibrating([L], ["pin", "roller"], ei, w))
    for n, mode in enumerate(r["modes"][:6], start=1):
        exact = closed_form(n * math.pi, L, ei, w / G)
        assert mode["f"] == pytest.approx(exact, rel=1e-4)
        assert mode["T"] == pytest.approx(1 / exact, rel=1e-4)
        assert mode["symmetry"] == ("S" if n % 2 else "A")


def test_fixed_fixed_and_propped_cantilever():
    L, ei, w = 25.0, 1.7e6, 15.0
    fixed = analyse_modal(vibrating([L], ["fixed", "fixed"], ei, w))["modes"]
    assert fixed[0]["f"] == pytest.approx(closed_form(4.730041, L, ei, w / G), 1e-5)
    assert fixed[1]["f"] == pytest.approx(closed_form(7.853205, L, ei, w / G), 1e-5)
    propped = analyse_modal(vibrating([L], ["fixed", "roller"], ei, w))["modes"]
    assert propped[0]["f"] == pytest.approx(closed_form(3.926602, L, ei, w / G), 1e-5)


def test_two_equal_spans_default_model():
    r = analyse_modal(Model())
    ei = properties(Model().sections[0])["EI"]
    f_ss = closed_form(math.pi, 34.8, ei, 10 / G)
    assert r["modes"][0]["f"] == pytest.approx(f_ss, rel=1e-5)
    assert r["modes"][0]["symmetry"] == "A"
    # Second mode: each span behaves as pinned-clamped.
    assert r["modes"][1]["f"] / r["modes"][0]["f"] == pytest.approx(
        (3.926602 / math.pi) ** 2, rel=1e-4
    )
    assert r["modes"][1]["symmetry"] == "S"
    assert r["references"][0]["f_simple"] == pytest.approx(f_ss)
    assert len(r["modes"]) == len(r["shapes"]) == 6
    assert all(len(s) == len(r["x"]) for s in r["shapes"])
    assert all(max(abs(v) for v in s) == pytest.approx(1) for s in r["shapes"])


def test_agrees_with_pycba_modal():
    for supports in [
        ["pin", "roller", "roller", "roller"],
        ["fixed", "roller", "pin", "fixed"],
        ["spring", "roller", "roller", "spring"],
    ]:
        lengths, ei, w = [22.0, 31.0, 26.5], 2.2e6, 18.0
        springs = [4e5, 0, 0, 9e5]
        extra = {"support_springs": springs} if "spring" in supports else {}
        ours = analyse_modal(vibrating(lengths, supports, ei, w, **extra))
        pycba_supports = []
        for kind, k in zip(supports, springs):
            pycba_supports.append([-1, k] if kind == "spring" else kind)
        ba = cba.BeamAnalysis(lengths, ei, supports=pycba_supports)
        reference = ba.modal(w / G, n_modes=12, nseg=40)
        np.testing.assert_allclose(
            [m["f"] for m in ours["modes"]], reference.f[:12], rtol=1e-8
        )


def test_mass_participation_and_custom_mass():
    r = analyse_modal(vibrating([30.0], ["pin", "roller"]))
    ratios = [m["mass_ratio"] for m in r["modes"]]
    # Simply supported: 8/pi^2 in mode 1, 8/(9 pi^2) in mode 3, zero if even
    # (the mass lumped on the two support nodes is not excited: -0.2 %).
    assert ratios[0] == pytest.approx(8 / math.pi**2, rel=5e-3)
    assert ratios[1] == pytest.approx(0, abs=1e-12)
    assert ratios[2] == pytest.approx(8 / (9 * math.pi**2), rel=2.5e-2)
    assert 0.95 < sum(ratios) <= 1 + 1e-9
    custom = vibrating(
        [30.0], ["pin", "roller"], modal={"mass_source": "custom", "mass": 4.0 * G}
    )
    r4 = analyse_modal(custom)
    scale = math.sqrt((24 / G) / 4.0)
    assert r4["modes"][0]["f"] == pytest.approx(r["modes"][0]["f"] * scale, rel=1e-7)
    assert r4["mass"]["total_t"] == pytest.approx(120)


def test_load_factor_is_not_mass_and_partial_loads():
    plain = analyse_modal(vibrating([30.0], ["pin", "roller"]))
    factored = Model.model_validate(
        {
            **vibrating([30.0], ["pin", "roller"]).model_dump(),
            "dead": [{"w": 24, "factor": 1.35}],
        }
    )
    assert analyse_modal(factored)["modes"][0]["f"] == pytest.approx(
        plain["modes"][0]["f"]
    )
    # Two half-length loads equal one full load: the mesh breaks at mid-span.
    halves = Model.model_validate(
        {
            **vibrating([30.0], ["pin", "roller"]).model_dump(),
            "dead": [
                {"w": 24, "start": 0, "end": 0.5},
                {"w": 24, "start": 0.5, "end": 1},
            ],
        }
    )
    assert analyse_modal(halves)["modes"][0]["f"] == pytest.approx(
        plain["modes"][0]["f"], rel=1e-9
    )
    # A partial load only: the unloaded length is reported, no singular matrix.
    partial = Model.model_validate(
        {
            **vibrating([30.0], ["pin", "roller"]).model_dump(),
            "dead": [{"w": 24, "end": 0.6}],
        }
    )
    result = analyse_modal(partial)
    assert result["mass"]["unloaded_length"] == pytest.approx(12)
    assert result["modes"][0]["f"] > plain["modes"][0]["f"]


def test_no_mass_is_reported():
    with pytest.raises(ValueError, match="modal.no_mass"):
        analyse_modal(vibrating([30.0], ["pin", "roller"], w=0))


def test_nonprismatic_mirror_symmetry_and_convergence():
    m = mirrored_haunch()
    r = analyse_modal(m)
    assert [mode["symmetry"] for mode in r["modes"][:4]] == ["A", "S", "A", "S"]
    # v1.0: the mesh is automatic; convergence against twice the elements.
    from quickerbridge import engine

    engine.MESH_OVERRIDE = {"modal": 80}
    try:
        fine = analyse_modal(m)
    finally:
        engine.MESH_OVERRIDE = None
    np.testing.assert_allclose(
        [x["f"] for x in r["modes"][:8]], [x["f"] for x in fine["modes"][:8]], rtol=1e-4
    )
    # The haunch stiffens the interior support: mode 2 (hogging over the pier)
    # rises more than the antisymmetric mode 1, which has no pier curvature.
    prismatic = analyse_modal(m.model_copy(update={"nonprismatic": False}))
    assert (
        r["modes"][0]["f"] / prismatic["modes"][0]["f"]
        < r["modes"][1]["f"] / prismatic["modes"][1]["f"]
    )


@pytest.mark.self_weight
def test_self_weight_is_modal_mass_without_its_load_factor():
    base = dead_only([30], ["pin", "roller"])
    factored = base.model_copy(deep=True)
    factored.self_weight.factor = 3
    f = analyse_modal(base)["modes"][0]["f"]
    assert analyse_modal(factored)["modes"][0]["f"] == pytest.approx(f)
    ei = properties(base.sections[0])["EI"]
    m = properties(base.sections[0])["w"] * 1.15 / 9.81
    assert f == pytest.approx(math.pi / (2 * 30**2) * math.sqrt(ei / m), rel=1e-5)


@pytest.mark.self_weight
def test_modal_simple_spans_vibrate_as_simple_beams():
    for supports in [["pin", "roller", "roller"], ["fixed"] * 3]:
        m = Model.model_validate(
            {
                "spans": [
                    {"length": 25, "simple": True},
                    {"length": 25, "simple": True},
                ],
                "supports": supports,
                "sections": [{"kind": "ei", "EI": 2.4e6}],
                "dead": [{"w": 24}],
            }
        )
        modes = analyse_modal(m)["modes"]
        f = math.pi / (2 * 25**2) * math.sqrt(2.4e6 / (24 / 9.81))
        assert modes[0]["f"] == pytest.approx(f, rel=1e-5)
        assert modes[1]["f"] == pytest.approx(f, rel=1e-5)  # two identical beams


def test_thermal_and_modal_with_a_joint():
    m = joint_beam(
        load_mode="thermal", joint={"enabled": True, "x": 13, "kind": "hinge"}
    )
    t = analyse_thermal(m)
    # Statically determinate Gerber beam: a curvature gives no moment.
    assert max(abs(v) for v in t["values"]["M"]) < 1e-8
    full = analyse_modal(joint_beam())
    left = analyse_modal(joint_beam(joint={"enabled": True, "x": 13, "keep": "left"}))
    both = analyse_modal(joint_beam(joint={"enabled": True, "x": 15, "kind": "cut"}))
    assert left["modes"][0]["f"] != pytest.approx(full["modes"][0]["f"], rel=1e-3)
    # The cut node appears twice in the mode shapes (two deck ends).
    assert both["x"].count(15.0) == 2
