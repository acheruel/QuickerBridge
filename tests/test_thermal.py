"""Thermal gradients, shrinkage and creep."""

import json

import numpy as np
import pytest

from quickerbridge.browser import dispatch
from quickerbridge.engine import analyse
from quickerbridge.models import CompositeSlab, Model, Section, Span, ThermalLoad
from quickerbridge.section_props import section_properties
from quickerbridge.thermal import analyse_thermal, free_curvature, slab_restraint


def thermal_model(spans=(10,), **thermal):
    return Model(
        spans=[Span(length=length) for length in spans],
        supports=["pin"] + ["roller"] * len(spans),
        sections=[Section(kind="ei", EI=180_000)],
        load_mode="thermal",
        thermal=ThermalLoad(**({"depth": 1800, "depth_source": "manual"} | thermal)),
    )


EI = 2.0e6  # kN m²

L = 20.0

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


def slab_model(imposed):
    model = Model(sections=[Section(composite=CompositeSlab())], load_mode="thermal")
    model.thermal.imposed = imposed
    return model


def test_simple_span_linear_gradient_is_free_curvature_only():
    model = thermal_model(delta_T=15, alpha_micro=12, depth=1800)
    result = analyse(model)
    assert result["kind"] == "thermal"
    assert result["meta"]["curvature"] == pytest.approx(-1e-4)
    np.testing.assert_allclose(result["values"]["V"], 0, atol=1e-10)
    np.testing.assert_allclose(result["values"]["M"], 0, atol=1e-10)
    np.testing.assert_allclose(result["values"]["R"], 0, atol=1e-10)
    assert min(result["values"]["D"]) == pytest.approx(-1.25, rel=3e-4)
    stiffer = model.model_copy(deep=True)
    stiffer.sections[0].EI *= 10
    np.testing.assert_allclose(
        analyse(stiffer)["values"]["D"], result["values"]["D"], atol=1e-10
    )


def test_two_span_gradient_produces_continuity_restraint_and_equilibrium():
    result = analyse(thermal_model(spans=(10, 10)))
    assert max(result["values"]["M"]) == pytest.approx(27, rel=1e-8)
    np.testing.assert_allclose(result["values"]["R"], [2.7, -5.4, 2.7])
    assert result["meta"]["equilibrium_error"] < 1e-10


def test_thermal_fixed_fixed_gives_uniform_moment_and_no_deflection():
    L = 12.0
    model = Model(
        spans=[Span(length=L)],
        supports=["fixed", "fixed"],
        sections=[Section(kind="ei", EI=EI)],
        load_mode="thermal",
        thermal=ThermalLoad(
            delta_T=20, alpha_micro=12, depth=1500, depth_source="manual"
        ),
    )
    r = analyse_thermal(model)
    kappa = r["meta"]["curvature"]
    np.testing.assert_allclose(r["values"]["M"], -EI * kappa, rtol=1e-9)
    np.testing.assert_allclose(r["values"]["D"], 0, atol=1e-9)
    np.testing.assert_allclose(r["values"]["R"], 0, atol=1e-9)
    assert r["values"]["M"][0] > 0  # hot top, restrained: sagging
    assert r["reactions"][0]["moment"] == pytest.approx(EI * kappa, rel=1e-9)
    assert r["meta"]["equilibrium_error"] < 1e-9


def test_thermal_with_springs_between_pinned_and_fixed():
    def run(supports, springs):
        return analyse_thermal(
            Model(
                spans=[Span(length=L)],
                supports=supports,
                support_springs=springs,
                sections=[Section(kind="ei", EI=EI)],
                load_mode="thermal",
                thermal=ThermalLoad(delta_T=20),
            )
        )

    fixed = run(["fixed", "fixed"], [])["values"]["M"][0]
    spring = run(["spring", "spring"], [3e5, 3e5])
    kappa = spring["meta"]["curvature"]
    # Symmetric springs: uniform M with θ = M/k = (−κ·L/2 − M·L/2EI)… closed form:
    expected = -kappa * L / 2 / (L / (2 * EI) + 1 / 3e5)
    np.testing.assert_allclose(spring["values"]["M"], expected, rtol=1e-6)
    assert 0 < expected < fixed
    assert spring["meta"]["equilibrium_error"] < 1e-9


def test_mirrored_nonprismatic_thermal_deflection_is_symmetric():
    result = analyse_thermal(mirrored(load_mode="thermal"))
    x = np.array(result["x"])
    d = np.array(result["values"]["D"])
    assert np.abs(d - np.interp(x[-1] - x, x, d)).max() < 1e-5


@pytest.mark.self_weight
def test_thermal_gradient_produces_no_moment_in_simple_spans():
    m = Model(
        spans=[Span(length=12, simple=True), Span(length=12, simple=True)],
        supports=["fixed", "pin", "fixed"],
        load_mode="thermal",
    )
    r = analyse(m)
    np.testing.assert_allclose(r["values"]["M"], 0, atol=1e-6)
    np.testing.assert_allclose(r["values"]["R"], 0, atol=1e-6)


@pytest.mark.self_weight
def test_thermal_depth_from_sections_and_bilinear_gradient():
    from quickerbridge.thermal import free_curvature, span_curvatures

    m = Model(load_mode="thermal")
    s = m.sections[0]
    alpha = m.thermal.alpha_micro * 1e-6
    # Linear: h = girder depth (no slab), then + haunch + slab.
    assert free_curvature(m, s) == pytest.approx(alpha * 15 / 1.2)
    s.composite = CompositeSlab(slab_thickness=200)
    assert free_curvature(m, s) == pytest.approx(alpha * 15 / 1.45)
    assert span_curvatures(m)[0] == pytest.approx(-alpha * 15 / 1.45)
    m.thermal.depth_source = "manual"
    m.thermal.depth = 1800
    assert free_curvature(m, s) == pytest.approx(alpha * 15 / 1.8)
    # Bilinear: hand integration over the slab (T linear, 0 at its bottom).
    m.thermal.profile = "bilinear"
    comp = section_properties(s)["composite"]
    c1, tc = comp["1n"], 200.0
    b = comp["concrete_area"] / comp["n"] / tc
    e = 1250.0 - c1["y_bottom"]
    q = b * 30 / tc * (e * tc**2 / 2 + tc**3 / 3)  # 30 °C: v0.9.96 default
    q += sum(
        bar["area"] * comp["m"] * 30 * bar["y_in_slab"] / tc * (e + bar["y_in_slab"])
        for bar in comp["bars"]
    )
    assert free_curvature(m, s) == pytest.approx(alpha * q / c1["I"] * 1000)
    r = analyse(m)
    assert r["kind"] == "thermal" and max(abs(v) for v in r["values"]["M"]) > 0
    s.composite = None
    with pytest.raises(ValueError, match="thermal.needs_slab"):
        analyse(m)


def test_shrinkage_curvature_and_signs():
    model = slab_model("shrinkage")
    section = model.sections[0]
    r = slab_restraint(model, section)
    expected = -250e-6 * r["area"] * r["lever"] / r["I"] * 1000
    assert free_curvature(model, section) == pytest.approx(expected)
    assert expected < 0  # sagging: the slab shortens
    result = analyse_thermal(model)
    m = np.array(result["values"]["M"])
    assert m.min() < -100 and m.max() <= 1e-6  # hogging restraint at the pier
    assert max(result["values"]["D"]) > 0  # bows downward
    assert abs(sum(result["values"]["R"])) < 1e-6
    assert result["meta"]["slab_strain"] == pytest.approx(250)
    # Twice the strain, twice the effects (linear).
    model.thermal.shrinkage_micro = 500
    np.testing.assert_allclose(analyse_thermal(model)["values"]["M"], 2 * m, atol=1e-6)


def test_creep_is_phi_sigma_over_ec_and_independent_of_thermal_inputs():
    from quickerbridge.section_props import concrete_modulus

    creep = slab_model("creep")
    ec = concrete_modulus(35, 24 * 1000 / 9.81)
    result = analyse_thermal(creep)
    assert result["meta"]["slab_strain"] == pytest.approx(2.0 * 3.0 / ec * 1e6)
    creep.thermal.delta_T = -40  # thermal inputs do not affect creep
    np.testing.assert_allclose(
        analyse_thermal(creep)["values"]["M"], result["values"]["M"], atol=1e-9
    )


def test_shrinkage_needs_a_slab():
    model = Model(load_mode="thermal")
    model.thermal.imposed = "shrinkage"
    with pytest.raises(ValueError, match="thermal.needs_slab"):
        analyse_thermal(model)
    with pytest.raises(ValueError, match="thermal.needs_slab"):
        dispatch(
            json.dumps(
                {"action": "analyse", "data": {"model": model.model_dump(), "job": "s"}}
            )
        )
