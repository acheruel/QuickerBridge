"""Section properties, stiffness and staged stresses."""

import json

import numpy as np
import pytest
from pydantic import ValidationError

from quickerbridge.browser import _results, dispatch
from quickerbridge.engine import analyse, stress_all, stress_at
from quickerbridge.models import (
    CompositeSlab,
    Model,
    Section,
    Span,
    concrete_modulus,
    default_model,
)
from quickerbridge.section_props import (
    composite_properties,
    concrete_modulus as slab_modulus,
    section_properties,
    steel_properties,
    stress_profile,
)
from quickerbridge.sections import NEBT, properties, section_at, span_ei


def nebt(**slab):
    return Section(kind="nebt", nebt="NEBT1400", E=28, composite=CompositeSlab(**slab))


def close(value, expected, digits):
    """Equal to the sheet's displayed number of significant digits."""
    assert float(f"{value:.{digits}g}") == pytest.approx(expected)


# Validated reference (author, 2026-10-01): 1200 mm girder, 350 × 25 top
# flange, 14 mm web, 600 × 50 bottom flange; 225 mm slab on a 50 mm haunch,
# be = 3110 mm, 15M @ 150 top and bottom (4147 mm²), bar centroids 43 and
# 157 mm below the top of the slab (covers 35 / 60), f'c = 35 MPa, 24 kN/m³.
SHEET_SLAB = CompositeSlab(
    slab_thickness=225,
    effective_width=3110,
    haunch=50,
    spacing_top=150,
    spacing_bottom=150,
    cover_top=35,
    cover_bottom=60,
    y3=915,  # S3 (stiffener end) 915 mm below the 1n elastic neutral axis
)


@pytest.fixture(scope="module")
def ref():
    return composite_properties(Section(), SHEET_SLAB)


# Reference sheet slab of test_v093bis (225 mm slab, 15M @ 150, y = 915 mm).
SHEET_SLAB_95 = CompositeSlab(
    slab_thickness=225,
    effective_width=3110,
    haunch=50,
    spacing_top=150,
    spacing_bottom=150,
    cover_top=35,
    cover_bottom=60,
    y3=915,
)


def request(action, data):
    return json.loads(dispatch(json.dumps({"action": action, "data": data})))


# --- Steel girders and stiffness ----------------------------------------------


def test_asymmetric_steel_girder_against_raw_area_integrals():
    s = Section(
        depth=1800,
        top_width=600,
        top_thickness=30,
        bottom_width=650,
        bottom_thickness=40,
        web_thickness=16,
    )
    # Integrate b(y), y*b(y), and y²*b(y) from bottom upwards (mm units).
    strips = [(650, 0, 40), (16, 40, 1770), (600, 1770, 1800)]
    a = sum(b * (hi - lo) for b, lo, hi in strips)
    q = sum(b * (hi**2 - lo**2) / 2 for b, lo, hi in strips)
    i0 = sum(b * (hi**3 - lo**3) / 3 for b, lo, hi in strips)
    p = properties(s)
    assert p["A"] == pytest.approx(a / 1e6)
    assert p["centroid"] == pytest.approx(q / a)
    assert p["I"] == pytest.approx((i0 - q * q / a) / 1e12, rel=1e-13)


def test_modifier_changes_only_flexural_stiffness():
    m = Model(spans=[Span(length=10)], supports=["pin", "roller"], load_mode="dead")
    before = properties(m.sections[0])
    result = analyse(m)
    # Legacy multiplier (projects before v0.9.99 with M != 1).
    m.sections[0].inertia_source = "manual"
    m.sections[0].inertia_modifier = 4
    after = properties(m.sections[0])
    for key in ("I", "A", "centroid"):
        assert after[key] == before[key]
    assert after["EI"] == 4 * before["EI"]
    assert after["I_effective"] == 4 * before["I"]
    stiffer = analyse(m)
    for key in ("V", "M", "R"):
        np.testing.assert_allclose(stiffer["max"][key], result["max"][key])
    np.testing.assert_allclose(stiffer["max"]["D"], np.array(result["max"]["D"]) / 4)


@pytest.mark.self_weight
def test_direct_ei_from_concrete_or_modulus():
    s = Section(kind="ei", stiffness_input="concrete", I_direct=0.5)
    assert s.E == pytest.approx(concrete_modulus(35, 24) / 1000)
    assert s.EI == pytest.approx(s.E * 1e6 * 0.5)
    s = Section(kind="ei", stiffness_input="modulus", E=30, I_direct=0.2)
    assert s.EI == pytest.approx(30e6 * 0.2)
    assert Section(kind="ei", EI=1234).EI == 1234


@pytest.mark.self_weight
def test_inertia_from_composite_is_applied_once():
    from quickerbridge.section_props import section_properties

    slab = CompositeSlab()
    s = Section(composite=slab, inertia_source="1n", inertia_modifier=7)
    p = section_properties(s)
    assert s.inertia_modifier == pytest.approx(
        p["composite"]["1n"]["I"] / p["steel"]["Ix"], rel=1e-6
    )
    # EI = E · I(1n): the girder inertia times M, never M twice.
    from quickerbridge.sections import properties

    assert properties(s)["EI"] == pytest.approx(
        s.E * 1e6 * p["composite"]["1n"]["I"] * 1e-12, rel=1e-6
    )
    manual = Section(composite=slab, inertia_modifier=2.5)
    assert manual.inertia_modifier == 2.5


def test_inertia_choice_and_legacy_multiplier():
    assert Section().inertia_source == "steel"
    assert Section(inertia_modifier=1).inertia_source == "steel"
    legacy = Section(inertia_modifier=3.92)
    assert legacy.inertia_source == "manual" and legacy.inertia_modifier == 3.92
    s = Section(inertia_source="1n")  # no slab: the girder alone
    assert s.inertia_modifier == 1
    s = Section(composite=CompositeSlab(), inertia_source="steel", inertia_modifier=5)
    assert s.inertia_modifier == 1
    s = Section(composite=CompositeSlab(), inertia_source="negative")
    assert 1 < s.inertia_modifier < 2


@pytest.mark.self_weight
def test_section_at_follows_zones_and_tapers():
    m = default_model()
    s1, s2 = m.sections
    assert section_at(m, 5.0).depth == s1.depth
    # Over the pier (end of span 1 = start of span 2) the deep section.
    pier = m.spans[0].length
    assert section_at(m, pier, "left").depth == pytest.approx(s2.depth)
    assert section_at(m, pier, "right").depth == pytest.approx(s2.depth)
    # Half-way along the parabolic haunch: between S1 and S2, tangent at S1.
    x = pier - 0.1 * m.spans[0].length
    mid = section_at(m, x).depth
    assert s1.depth < mid < (s1.depth + s2.depth) / 2
    plain = Model()
    assert section_at(plain, 40.0) == plain.sections[0]


# --- NEBT girders -------------------------------------------------------------


@pytest.mark.self_weight
def test_nebt_properties_match_the_standard_table():
    s = Section(kind="nebt", nebt="NEBT1600", E=28)  # E entered (before 0.9.8)
    assert s.stiffness_input == "modulus" and s.E == 28
    p = properties(s)
    assert p["A"] == pytest.approx(0.589884)
    assert p["I"] == pytest.approx(0.20492)
    assert p["centroid"] == pytest.approx(761.2)
    assert p["w"] == pytest.approx(14.45)
    assert p["EI"] == pytest.approx(28e6 * 0.20492)
    # Table weights are the areas at 24.5 kN/m³.
    for data in NEBT.values():
        assert data["w"] == pytest.approx(data["A"] * 1e-6 * 24.5, abs=0.006)
    assert properties(Section(kind="nebt", E=35, inertia_modifier=2))[
        "EI"
    ] == pytest.approx(35e6 * 0.146547 * 2)


def test_nebt_concrete_modulus_from_fc_and_unit_weight():
    # v0.9.8: f'c 50 MPa and 24.5 kN/m³ by default; E follows them.
    from quickerbridge.models import concrete_modulus

    s = Section(kind="nebt")
    assert (s.stiffness_input, s.fc, s.unit_weight) == ("concrete", 50, 24.5)
    assert s.E == pytest.approx(concrete_modulus(50, 24.5) / 1000)
    assert s.E == pytest.approx(34.2103, abs=1e-3)
    # Projects saved with an explicit E keep it.
    assert Section(kind="nebt", E=28).E == 28


@pytest.mark.self_weight
def test_nebt_self_weight_follows_unit_weight():
    from quickerbridge.sections import NEBT, properties

    s = Section(kind="nebt", nebt="NEBT1400", unit_weight=25)
    assert properties(s)["w"] == pytest.approx(NEBT["NEBT1400"]["w"] * 25 / 24.5)


@pytest.mark.self_weight
def test_nebt_section_properties():
    out = section_properties(nebt(enabled=False, y_steel=300))
    g = out["steel"]
    data = NEBT["NEBT1400"]
    assert out["kind"] == "nebt"
    assert g["A"] == data["A"] and g["y_bottom"] == data["yb"]
    assert g["Ix"] == pytest.approx(data["I"] * 1e6)
    assert g["S"]["S5"] == pytest.approx(data["I"] * 1e6 / data["yb"])
    assert g["S"]["S3"] == pytest.approx(data["I"] * 1e6 / 300)


@pytest.mark.self_weight
def test_nebt_composite_uses_girder_modulus():
    s = nebt(effective_width=2500)
    out = section_properties(s)["composite"]
    eg = 28_000.0
    assert out["Eg"] == eg and out["n"] == pytest.approx(eg / out["Ec"])
    assert out["m"] == pytest.approx(200_000 / eg)
    assert "1ne" not in out and "S4" not in out["1n"]["S"]
    # Hand check, 1n: girder + slab / n + bars × m.
    data = NEBT["NEBT1400"]
    base = data["h"] + s.composite.haunch
    bars = [(b["area"] * out["m"], base + b["y_in_slab"]) for b in out["bars"]]
    slab = (out["concrete_area"] / out["n"], base + s.composite.slab_thickness / 2)
    area = data["A"] + slab[0] + sum(a for a, _ in bars)
    ybar = (
        data["A"] * data["yb"] + slab[0] * slab[1] + sum(a * y for a, y in bars)
    ) / area
    assert out["1n"]["A"] == pytest.approx(area)
    assert out["1n"]["y_bottom"] == pytest.approx(ybar)
    neg = out["negative"]
    assert neg["I"] > data["I"] * 1e6 and "web_2dc" not in neg


@pytest.mark.self_weight
def test_nebt_stresses_and_no_taper():
    m = Model(sections=[nebt()], spans=[{"length": 30}, {"length": 30}])
    r = analyse(m)
    i = len(r["x"]) // 4
    out = stress_at(m, r, i)
    mx = out["cases"]["max"]
    assert mx["kind"] == "nebt" and mx["depth"] == 1400 and mx["composite"]
    names = {f["name"] for f in mx["fibres"]}
    assert {"S2", "S5", "slab_top", "bar_top"} <= names and "S4" not in names
    # Girder alone stage: σ = −M (y − ȳ) / I with the tabulated I.
    st = mx["stages"]["steel"]
    assert st["I"] == pytest.approx(NEBT["NEBT1400"]["I"] * 1e6)
    with pytest.raises(ValidationError, match="model.nebt_nonprismatic"):
        Model(sections=[nebt()], nonprismatic=True)


# --- Composite section: the author's reference sheet --------------------------


def test_steel_alone(ref):
    s = ref["steel"]
    assert s["A"] == 54_500
    assert round(s["y_top"]) == 819 and round(s["y_bottom"]) == 381
    close(s["Ix"], 12.0e9, 3)
    close(s["S_top"], 14.7e6, 3)
    close(s["S_bot"], 31.5e6, 3)
    close(s["Iy"], 989.6e6, 4)
    close(s["J"], 27.85e6, 4)
    close(s["Cw"], 109.81e12, 5)
    assert s["h_prime"] == pytest.approx(1162.5)


def test_plastic_modulus_with_pna_in_the_bottom_flange(ref):
    # The reference sheet's "PNA in the web" formula gives 19.0e6 with an
    # impossible yp.bot = −146 mm: here the PNA is in the bottom flange.
    s = ref["steel"]
    assert s["PNA_from_bottom"] == pytest.approx(45.42, abs=0.01)
    assert s["PNA_from_bottom"] < 50
    by_hand = 8750 * (1187.5 - 45.4167) + 15750 * (612.5 - 45.4167)
    by_hand += 600 * (50 - 45.4167) ** 2 / 2 + 600 * 45.4167**2 / 2
    assert s["Zx"] == pytest.approx(by_hand, rel=1e-6)


def test_section_classes(ref):
    c = ref["steel"]["classes"]
    assert c["top_flange"] == (pytest.approx(7.0), 1)
    assert c["bottom_flange"] == (pytest.approx(6.0), 1)
    assert round(c["web"][0], 1) == 80.4 and c["web"][1] == 2
    assert round(c["web_2dc"][0]) == 113 and c["web_2dc"][1] is True


def test_materials_and_bars(ref):
    assert slab_modulus(35, 24000 / 9.81) == pytest.approx(28_987, abs=1)
    assert round(ref["n"], 2) == 6.90
    assert round(ref["Gc"]) == 12_283 and round(ref["Gs"]) == 76_923
    assert round(ref["concrete_area"]) == 691_457
    assert [round(b["area"]) for b in ref["bars"]] == [4147, 4147]
    assert [round(b["from_top"]) for b in ref["bars"]] == [43, 157]


def test_composite_1n(ref):
    c = ref["1n"]
    assert round(c["A"]) == 163_010
    assert round(c["y_top_slab"]) == 440 and round(c["y_bottom"]) == 1035
    close(c["I"], 47.4e9, 3)
    # 0.08 % from the sheet: rounding of I or of the bar position there.
    assert c["S"]["S1"] == pytest.approx(119.6e6, rel=1.5e-3)
    close(c["S"]["S2"], 287.8e6, 4)
    # 47.44e9 / 915 = 51.85e6: the sheet shows 51.8 (half-unit rounding).
    assert c["S"]["S3"] == pytest.approx(51.8e6, rel=1.5e-3)
    close(c["S"]["S4"], 48.2e6, 3)
    close(c["S"]["S5"], 45.8e6, 3)
    close(c["J"], 970.6e6, 4)


def test_composite_3n(ref):
    c = ref["3n"]
    assert round(c["A"]) == 96_199
    assert round(c["y_top_slab"]) == 667 and round(c["y_bottom"]) == 808
    close(c["I"], 35.0e9, 3)
    close(c["S"]["S1"], 56.1e6, 3)
    close(c["S"]["S2"], 89.3e6, 3)
    close(c["S"]["S5"], 43.4e6, 3)


def test_effective_properties(ref):
    close(ref["1ne"]["I"], 42.1e9, 3)
    close(ref["1ne"]["S_top"], 246.8e6, 4)
    close(ref["1ne"]["S_bot"], 43.7e6, 3)
    close(ref["3ne"]["I"], 31.6e9, 3)
    close(ref["3ne"]["S_top"], 78.1e6, 3)
    close(ref["3ne"]["S_bot"], 41.6e6, 3)


@pytest.mark.self_weight
def test_negative_region_is_steel_plus_bars_only():
    out = section_properties(Section(composite=SHEET_SLAB_95))
    steel, neg = out["steel"], out["composite"]["negative"]
    # Hand check: parallel axes with both bar layers (4147 mm² each) at 43 and
    # 157 mm below the top of the slab (top of slab at 1200 + 50 + 225).
    bars = [(4146.67, 1475 - 43), (4146.67, 1475 - 157)]
    area = steel["A"] + sum(a for a, _ in bars)
    ybar = (steel["A"] * steel["y_bottom"] + sum(a * y for a, y in bars)) / area
    inertia = (
        steel["Ix"]
        + steel["A"] * (steel["y_bottom"] - ybar) ** 2
        + sum(a * (y - ybar) ** 2 for a, y in bars)
    )
    assert neg["A"] == pytest.approx(area, rel=1e-5)
    assert neg["y_bottom"] == pytest.approx(ybar, rel=1e-5)
    assert neg["I"] == pytest.approx(inertia, rel=1e-5)
    assert neg["S"]["S5"] == pytest.approx(inertia / ybar, rel=1e-5)
    assert neg["S"]["S1"] == pytest.approx(inertia / (1432 - ybar), rel=1e-5)
    assert neg["ratio"] == pytest.approx(inertia / steel["Ix"], rel=1e-5)
    # No concrete: f'c, unit weight and FrQr do not change I'.
    other = SHEET_SLAB_95.model_copy(update={"fc": 70, "unit_weight": 18, "frqr": 0.5})
    assert section_properties(Section(composite=other))["composite"]["negative"][
        "I"
    ] == pytest.approx(neg["I"])
    # Web compressed from the bottom flange under M−: dc = ȳ' − tb.
    assert neg["web_2dc"][0] == pytest.approx(2 * (ybar - 50) / 14, rel=1e-5)
    assert out["region"] == "positive"


@pytest.mark.self_weight
def test_y_per_configuration():
    c = SHEET_SLAB_95.model_copy(
        update={"y3": 500, "y_steel": 300, "y_3n": 600, "y_1n": 915, "y_neg": 200}
    )
    out = section_properties(Section(composite=c))
    comp = out["composite"]
    assert out["steel"]["S"]["S3"] == pytest.approx(out["steel"]["Ix"] / 300)
    assert comp["3n"]["S"]["S3"] == pytest.approx(comp["3n"]["I"] / 600)
    # Same value as the reference sheet with one y = 915 mm below the 1n ENA.
    assert comp["1n"]["S"]["S3"] == pytest.approx(51.8e6, rel=1.5e-3)
    assert comp["negative"]["S"]["S3"] == pytest.approx(comp["negative"]["I"] / 200)
    # Unset y falls back to y3.
    out = section_properties(Section(composite=SHEET_SLAB_95))
    assert out["composite"]["3n"]["points"]["S3"] == pytest.approx(
        out["composite"]["3n"]["y_bottom"] - 915
    )


@pytest.mark.self_weight
def test_steel_only_y_and_region_without_slab():
    s = Section(composite=CompositeSlab(enabled=False, y_steel=250, region="negative"))
    out = dispatch(
        json.dumps(
            {"action": "section_properties", "data": {"section": s.model_dump()}}
        )
    )
    out = json.loads(out) if isinstance(out, str) else out
    out = out.get("result", out)
    assert "composite" not in out and out["region"] == "negative"
    assert out["steel"]["S"]["S3"] == pytest.approx(out["steel"]["Ix"] / 250)


@pytest.mark.self_weight
def test_bars_must_lie_inside_the_slab():
    # Audit P1: 300 mm top cover in a 200 mm slab put the bars under the slab.
    with pytest.raises(ValidationError, match="composite.bars"):
        CompositeSlab(slab_thickness=200, cover_top=300)
    with pytest.raises(ValidationError, match="composite.bars"):
        CompositeSlab(slab_thickness=80, cover_top=40, cover_bottom=35)  # overlap
    with pytest.raises(ValidationError, match="composite.bars"):
        CompositeSlab(spacing_top=12)  # spacing below the bar diameter
    CompositeSlab()  # defaults are valid
    CompositeSlab(slab_thickness=225, cover_top=35, cover_bottom=60)


# --- Staged stresses ----------------------------------------------------------


@pytest.mark.self_weight
def test_steel_alone_bending_stress_by_hand():
    s = Section()
    p = steel_properties(s)
    r = stress_profile(s, {"steel": 1000.0})
    # σ = −M (y − ȳ) / I, sagging compresses the top (negative).
    assert r["total"]["S5"] == pytest.approx(1e9 * p["y_bottom"] / p["Ix"])
    assert r["total"]["S2"] == pytest.approx(-1e9 * p["y_top"] / p["Ix"])
    assert not r["composite"]


@pytest.mark.self_weight
def test_composite_positive_and_cracked_negative():
    s = Section(composite=CompositeSlab())
    comp = composite_properties(s, s.composite)
    top = s.depth + s.composite.haunch + s.composite.slab_thickness
    pos = stress_profile(s, {"1n": 2000.0})
    one = comp["1n"]
    expected_concrete = -2e9 * (top - one["y_bottom"]) / one["I"] / comp["n"]
    assert pos["total"]["slab_top"] == pytest.approx(expected_concrete)
    assert pos["total"]["slab_top"] < 0 and pos["total"]["S5"] > 0
    # 3n: concrete stress divided by 3n.
    three = stress_profile(s, {"3n": 2000.0})
    assert three["stages"]["3n"]["ratio"] == pytest.approx(3 * comp["n"])
    # Negative moment: cracked composite, concrete carries nothing, bars in tension.
    neg = stress_profile(s, {"1n": -2000.0})
    assert neg["stages"]["1n"]["cracked"]
    assert neg["total"]["slab_top"] == 0 and neg["total"]["bar_top"] > 0
    assert neg["total"]["S5"] < 0


@pytest.mark.self_weight
def test_stress_request_reproduces_the_envelope_moments():
    m = default_model()
    m.sections[0].composite = CompositeSlab()
    request("analyse", {"model": m.model_dump(), "job": "stress-test"})
    result = _results["stress-test"]
    i = int(np.argmax(result["max"]["M"]))
    out = request("stress", {"job": "stress-test", "index": i})
    mo = out["moments"]
    total_max = mo["self_weight"] + mo["dead_steel"] + mo["dead_3n"] + mo["live_max"]
    assert total_max == pytest.approx(result["max"]["M"][i])
    case = out["cases"]["max"]
    assert case["stages"]["steel"]["M"] == pytest.approx(
        mo["self_weight"] + mo["dead_steel"]
    )
    assert case["stages"]["3n"]["M"] == pytest.approx(mo["dead_3n"])
    assert case["stages"]["1n"]["M"] == pytest.approx(mo["live_max"])
    assert case["composite"] and case["total"]["S5"] > 0
    with pytest.raises(ValueError):
        request("stress", {"job": "stress-test", "index": 10_000})


@pytest.mark.self_weight
def test_stress_needs_a_known_girder_and_no_thermal():
    # v0.9.6: NEBT girders have stresses too; a direct-EI section does not.
    m = Model.model_validate({"sections": [{"kind": "ei"}]})
    request("analyse", {"model": m.model_dump(), "job": "stress-ei"})
    with pytest.raises(ValueError):
        request("stress", {"job": "stress-ei", "index": 10})
    t = Model(load_mode="thermal")
    request("analyse", {"model": t.model_dump(), "job": "stress-thermal"})
    with pytest.raises(ValueError):
        request("stress", {"job": "stress-thermal", "index": 10})


@pytest.mark.self_weight
def test_stress_uses_the_current_slab_data():
    m = default_model()
    request("analyse", {"model": m.model_dump(), "job": "stress-slab"})
    i = int(np.argmax(_results["stress-slab"]["max"]["M"]))
    bare = request("stress", {"job": "stress-slab", "index": i})
    assert not bare["cases"]["max"]["composite"]
    slab = CompositeSlab().model_dump()
    with_slab = request(
        "stress",
        {"job": "stress-slab", "index": i, "composites": [slab, None]},
    )
    assert with_slab["cases"]["max"]["composite"]


@pytest.mark.self_weight
def test_stress_s3_fibre_steel_alone_and_reference():
    from quickerbridge.section_props import stress_profile

    s = Section(composite=CompositeSlab(enabled=False, y_steel=250))
    out = stress_profile(s, {"steel": 1000.0, "3n": 0.0, "1n": 0.0})
    fibres = {f["name"]: f["y"] for f in out["fibres"]}
    ybar = out["stages"]["steel"]["ybar"]
    assert fibres["S3"] == pytest.approx(ybar - 250)
    assert out["s3_ref"] == "steel" and out["s3_y"] == 250
    # S3 stress = M y / I (tension below the axis under a sagging moment).
    assert out["total"]["S3"] == pytest.approx(
        1000e6 * 250 / out["stages"]["steel"]["I"]
    )
    s = Section(composite=SHEET_SLAB_95.model_copy(update={"y_1n": 600}))
    out = stress_profile(s, {"steel": 0.0, "3n": 0.0, "1n": 1000.0})
    fibres = {f["name"]: f["y"] for f in out["fibres"]}
    assert out["s3_ref"] == "1n" and out["s3_y"] == 600
    assert fibres["S3"] == pytest.approx(out["stages"]["1n"]["ybar"] - 600)


@pytest.mark.self_weight
def test_variable_depth_stress_sections_match_the_analysis():
    # Tapered zones between S1 and S2: interpolated depth, plates of the deeper
    # section (default "deep" option), same I as the analysis EI.
    m = default_model()
    r = analyse(m)
    L = m.spans[0].length
    for i, (x, side) in enumerate(zip(r["x"], r["sides"])):
        if not 0.8 * L < x < 1.2 * L:
            continue
        sec = section_at(m, x, side)
        local, span = (x, 0) if x <= L else (x - L, 1)
        ei = float(
            span_ei(m, span)(min(local, L - 1e-9) if span == 0 else max(local, 1e-9))
        )
        assert m.sections[0].depth <= sec.depth <= m.sections[1].depth
        assert properties(sec)["EI"] == pytest.approx(ei, rel=2e-3)
        st = stress_at(m, r, i)["cases"]["max"]["stages"]["steel"]
        assert st["I"] / 1e12 == pytest.approx(properties(sec)["I"], rel=1e-9)
        assert st["ybar"] == pytest.approx(properties(sec)["centroid"], rel=1e-9)


@pytest.mark.self_weight
def test_stress_all_matches_station_requests():
    m = default_model()
    for s in m.sections:
        s.composite = CompositeSlab()
    r = analyse(m)
    a = stress_all(m, r)
    assert len(a["stations"]) == len(r["x"])
    for i in (0, 20, len(r["x"]) // 2, len(r["x"]) - 1):
        one = stress_at(m, r, i)
        for case in ("max", "min"):
            for k, v in one["cases"][case]["total"].items():
                assert a["stations"][i][case][k] == pytest.approx(v, abs=1e-9)
    values = [v for st in a["stations"] for c in ("max", "min") for v in st[c].values()]
    assert a["tension"] == pytest.approx(max(values))
    assert a["compression"] == pytest.approx(min(values))


@pytest.mark.self_weight
def test_slab_weight_on_girder_alone_and_self_weight_always_on_steel():
    from quickerbridge.models import DeadLoad
    from quickerbridge.engine import stage_moments

    m = default_model()
    for s in m.sections:
        s.composite = CompositeSlab()
    m.dead = [DeadLoad(name="slab", w=15, stage="steel"), DeadLoad(name="wearing", w=5)]
    r = analyse(m)
    m_sw, m_steel, m_3n = stage_moments(m, r)
    i = int(max(range(len(r["x"])), key=lambda k: r["dead"]["M"][k]))
    # Linear analysis: moments are proportional to the uniform loads.
    assert m_steel[i] / m_3n[i] == pytest.approx(15 / 5, rel=1e-6)
    assert m_sw[i] + m_steel[i] + m_3n[i] == pytest.approx(r["dead"]["M"][i])
    out = stress_at(m, r, i)
    st = out["cases"]["max"]["stages"]
    assert st["steel"]["M"] == pytest.approx(m_sw[i] + m_steel[i])
    assert st["3n"]["M"] == pytest.approx(m_3n[i])


# --- Web plate and four angles (v1.07) ------------------------------------------

BUILT_UP = {
    # Old riveted girders: 72 × 5/16 in web, angles
    # 5 × 3 × 3/8 in, backs 1/4 in beyond the plate; then an uneven gap.
    "bridge": dict(leg_out=127, leg_web=76.2, thickness=9.525, gap_top=6.35),
    "uneven": dict(leg_out=150, leg_web=100, thickness=12, gap_top=20),
}


def built_up(name, gap_bottom=6.35, plate=1828.8, w=7.938, **slab):
    b = dict(BUILT_UP[name], gap_bottom=gap_bottom)
    depth = plate + b["gap_top"] + gap_bottom
    return Section(
        depth=depth,
        web_thickness=w,
        built_up=b,
        composite=CompositeSlab(**{"fy": 210, "enabled": False, **slab}),
    )


def built_up_outlines(s):
    """The five pieces, drawn as in the section designer."""
    b, w, d = s.built_up, s.web_thickness / 2, s.depth
    angle = [
        (0, 0),
        (b.leg_out, 0),
        (b.leg_out, b.thickness),
        (b.thickness, b.thickness),
        (b.thickness, b.leg_web),
        (0, b.leg_web),
    ]
    rings = [[(-w, b.gap_bottom), (w, b.gap_bottom), (w, d - b.gap_top)]]
    rings[0].append((-w, d - b.gap_top))
    for side in (1, -1):
        rings.append([(side * (w + x), y) for x, y in angle])
        rings.append([(side * (w + x), d - y) for x, y in angle])
    steel = {"void": False, "E": 200_000, "nu": 0.3, "gamma": 77}
    return [{"rings": [r], **steel} for r in rings]


@pytest.mark.parametrize("name", BUILT_UP)
def test_built_up_girder_matches_the_drawn_section(name):
    s = built_up(name)
    data = {"outlines": built_up_outlines(s)}
    fem = json.loads(dispatch(json.dumps({"action": "drawn_section", "data": data})))
    p = steel_properties(s, 210)
    for key in ("A", "Ix", "Iy", "Zx"):
        assert p[key] == pytest.approx(fem[key], rel=1e-3), key
    assert p["y_bottom"] == pytest.approx(fem["centroid"][1], abs=1e-3)
    # The five pieces side by side, not connected; Σ b t³/3 has no end effect.
    assert p["J"] == pytest.approx(fem["J_loose"], rel=0.05)


def test_built_up_girder_by_hand_and_in_the_analysis():
    s = built_up("bridge")
    a, b, t, w, plate = 127, 76.2, 9.525, 7.938, 1828.8
    arm_out, arm_web = s.depth / 2 - t / 2, s.depth / 2 - (b + t) / 2
    ix = w * plate**3 / 12
    ix += 4 * (a * t**3 / 12 + a * t * arm_out**2)
    ix += 4 * (t * (b - t) ** 3 / 12 + t * (b - t) * arm_web**2)
    area = w * plate + 4 * t * (a + b - t)
    p = steel_properties(s, 210)
    assert (p["A"], p["Ix"]) == pytest.approx((area, ix), rel=1e-12)
    # Outstanding leg b/t; web between the rivet lines, usual gauge of a 3 in leg.
    assert p["classes"]["top_flange"] == (pytest.approx(a / t), 3)
    assert p["classes"]["web"] == (pytest.approx((s.depth - 2 * 44.45) / w), 4)
    # Stiffness and weight of the analysis: the true I and A.
    q = properties(s)
    assert q["EI"] == pytest.approx(200e6 * ix * 1e-12)
    assert q["w"] == pytest.approx(77 * area * 1e-6)
    # A taper changes the web plate only.
    deep = Section.model_validate({**s.model_dump(), "depth": s.depth + 400})
    assert properties(deep)["A"] - q["A"] == pytest.approx(400 * w * 1e-6)


def test_built_up_composite_section_by_hand():
    s = built_up("uneven", enabled=True)
    c, p = s.composite, section_properties(s)["composite"]["1n"]
    steel = steel_properties(s, 210)
    n = 200_000 / slab_modulus(c.fc, c.unit_weight * 1000 / 9.81)
    top = s.depth + c.haunch + c.slab_thickness
    bars = [(200 * c.effective_width / 300, top - z) for z in (68, 225 - 43)]
    net = c.effective_width * c.slab_thickness - sum(a for a, _ in bars)
    parts = [(steel["A"], steel["y_bottom"], steel["Ix"])]
    parts += [(net / n, top - 112.5, net / n * 225**2 / 12)]
    parts += [(a, y, 0) for a, y in bars]
    area = sum(a for a, _, _ in parts)
    y0 = sum(a * y for a, y, _ in parts) / area
    assert p["y_bottom"] == pytest.approx(y0)
    assert p["I"] == pytest.approx(sum(i + a * (y - y0) ** 2 for a, y, i in parts))


@pytest.mark.parametrize(
    "change",
    [{"thickness": 80}, {"leg_web": 950}, {"gap_top": 90}, {"gauge": 80}],
)
def test_built_up_impossible_angles_are_rejected(change):
    b = dict(BUILT_UP["bridge"], **change)
    with pytest.raises(ValidationError, match="geometry.angles"):
        Section(depth=1841.5, web_thickness=7.938, built_up=b)
