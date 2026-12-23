"""Steel-girder resistance (S6-25 Section 10)."""

import json
import math

import numpy as np
import pytest

from quickerbridge.browser import dispatch
from quickerbridge.engine import analyse, stage_effects, stage_moments
from quickerbridge.models import CompositeSlab, Model, Resistance, Section, Span
from quickerbridge.resistance import (
    classes,
    frd,
    girder,
    omega2,
    plates,
    resistance,
    resistance_all,
    simply_supported,
    station_check,
    unbraced_segments,
)
from quickerbridge.section_props import steel_properties
from quickerbridge.sections import section_at, section_source


def example_section(**slab):
    """The author's validation sheet (Notion, 2026-10-05): 350×25 / 1125×14 /
    600×50 girder, 225 mm slab on a 50 mm haunch, be = 3110 mm, 2 × 4200 mm²
    of bars at 48 and 177 mm below the top of the slab."""
    spacing = 200 * 3110 / 4200  # 15M bars: 4200 mm² per layer over be
    data = dict(
        slab_thickness=225,
        haunch=50,
        effective_width=3110,
        fc=35,
        bar_top="15M",
        bar_bottom="15M",
        spacing_top=spacing,
        spacing_bottom=spacing,
        cover_top=40,
        cover_bottom=40,
        fy=345,
    )
    data.update(slab)
    return Section(composite=CompositeSlab(**data))


def _forces_balance(p):
    return p["Cc"] + p["Cr"] + p["Cs"] == pytest.approx(p["Ts"], rel=1e-9)


def two_span(slab=True):
    m = Model()
    for s in m.sections:
        if slab:
            s.composite = example_section().composite
    return m


def steel_two_span(**kw):
    m = Model(**kw)
    m.sections[0].composite = None
    return Model.model_validate(m.model_dump())


def steel_model():
    return Model(sections=[Section(composite=CompositeSlab())])


# --- The author's validation sheets -------------------------------------------


def test_validation_sheet_positive_moment_and_shear():
    out = resistance(
        example_section(),
        Resistance(stiffener_spacing=3000),
        "composite",
        mf_pos=11000,
        vf=2400,
    )
    c = out["classes"]
    assert (c["top_flange"]["class"], c["bottom_flange"]["class"]) == (1, 1)
    assert c["web"]["positive"]["class"] == 2 and c["positive"] == 2
    assert c["top_flange"]["ratio"] == pytest.approx(7.0)
    v = out["shear"]
    assert v["a_h"] == pytest.approx(2.6667, abs=1e-4)
    assert v["kv"] == pytest.approx(5.90, abs=5e-3)
    assert v["h_w"] == pytest.approx(80.4, abs=0.05)
    assert v["case"] == "b"  # inelastic buckling
    assert v["Fcr"] == pytest.approx(162.9, abs=0.05)
    assert v["Ft"] == pytest.approx(11.05, abs=0.005)
    assert v["Fs"] == pytest.approx(173.9, abs=0.05)
    assert v["Vr"] == pytest.approx(2602, abs=0.5)
    assert out["check"]["shear"]["ratio"] == pytest.approx(0.922, abs=5e-4)
    assert v["tension_field"]
    p = out["positive"]
    assert p["Cc_full"] == pytest.approx(14649, abs=0.5)
    assert p["Cr"] == pytest.approx(3024, abs=0.5)
    assert p["C1"] == pytest.approx(17673, abs=0.5)
    assert p["C2"] == pytest.approx(17862, abs=0.5)
    assert p["pna"] == "steel" and p["rule"] == "10.11.5.2.4"
    assert p["a"] == 225
    assert p["dc_flange"] == pytest.approx(0.8, abs=0.05) and p["dc_web"] == 0
    assert p["Cs"] == pytest.approx(95, abs=0.5)
    assert p["Ts"] == pytest.approx(17768, abs=0.5)
    assert p["y_st"] == pytest.approx(823, abs=0.5)
    assert p["y_sc"] == pytest.approx(0, abs=0.5)
    e = p["e"]
    assert e["Cc"] == pytest.approx(985, abs=0.5)
    assert e["Cr_top"] == pytest.approx(1050, abs=0.5)
    assert e["Cr_bottom"] == pytest.approx(921, abs=0.5)
    assert e["Cs"] == pytest.approx(823, abs=0.5)
    assert p["Mr"] == pytest.approx(17494, abs=1)
    assert out["check"]["positive"]["ratio"] == pytest.approx(0.629, abs=5e-4)


def test_author_sheet_steel_girder_alone_positive_moment():
    """The author's sheet (Notion, 2026-10-06), Mr+ of the girder alone:
    L = 6000 mm, ω2 = 1, Iyc 89E+6, βx −852, B1 −2.1, B2 2.8, Mu 8149,
    My 5060, Mr (class 3) 4567, Frd 0.992, Mr' 4531, Mf 4500: 99.3 %."""
    out = resistance(example_section(), Resistance(), "steel", mf_pos=4500)
    assert out["kind"] == "steel"
    p = out["positive"]
    lt = p["ltb"]
    assert lt["L"] == 6000 and lt["omega2"] == 1
    assert lt["Iyc"] == pytest.approx(89.3e6, rel=1e-3)
    assert lt["beta_x"] == pytest.approx(-852, abs=1)
    assert lt["B1"] == pytest.approx(-2.1, abs=0.05)
    assert lt["B2"] == pytest.approx(2.8, abs=0.05)
    assert lt["Mu"] == pytest.approx(8149, rel=1e-3)
    assert p["My"] == pytest.approx(5060, abs=1)
    assert p["Mr"] == pytest.approx(4567, abs=1)  # class 3 rule, 10.10.3.3
    # Web 2dc/w = 113.4 > 1900/√Fy = 102.3: class 4, Frd for Mf (10.10.4.4).
    cls = out["classes"]
    assert cls["web"]["positive"]["ratio"] == pytest.approx(113.4, abs=0.05)
    assert cls["web"]["positive"]["class"] == 4 and cls["positive"] == 4
    check = out["check"]["positive"]
    assert check["Frd"] == pytest.approx(0.992, abs=5e-4)
    assert check["Mr"] == pytest.approx(4531, abs=1)
    assert check["ratio"] == pytest.approx(0.993, abs=5e-4)
    # Class 1-2 formula with Mp from the plastic modulus (PNA in the bottom
    # flange): Mr = 1.15 φs Mp (1 − 0.28 Mp/Mu) ≤ φs Mp.
    g = girder(example_section())
    mp = g["Zx"] * 345 / 1e6
    assert p["Mp"] == pytest.approx(mp)
    mu = lt["Mu"]
    expected = min(1.15 * 0.95 * mp * (1 - 0.28 * mp / mu), 0.95 * mp)
    neg = resistance(example_section(), Resistance(), "steel")["negative"]
    assert neg["class"] == 1  # bottom flange in compression, small dc
    assert neg["ltb"]["beta_x"] == pytest.approx(852, abs=1)  # sign flips
    assert neg["Mr"] == pytest.approx(
        min(1.15 * 0.95 * mp * (1 - 0.28 * mp / neg["ltb"]["Mu"]), 0.95 * mp)
    )
    assert expected > 0


# --- Classes ------------------------------------------------------------------


def test_flange_class_3_limit_is_250():
    s = example_section()
    root = math.sqrt(345)
    # b/2t = 12.5: above 200/√345 = 10.77, below 250/√345 = 13.46.
    s.top_width, s.top_thickness = 500, 20
    cls = classes(s, 345)
    assert 200 / root < cls["top_flange"]["ratio"] < 250 / root
    assert cls["top_flange"]["class"] == 3
    assert cls["limits"]["flange"] == pytest.approx(
        [145 / root, 170 / root, 250 / root]
    )
    out = resistance(s, Resistance(), "steel")
    assert out["positive"]["effective_width"] is None  # no Se: not class 4
    # The section properties window uses the same limits.
    props = steel_properties(s, 345)
    assert props["classes"]["top_flange"][1] == 3
    assert props["limits"]["flange"][2] == pytest.approx(250 / root)


def test_class_is_worst_of_three_plates():
    s = example_section()
    s.bottom_width, s.bottom_thickness = 600, 30  # b/2t = 10: class 3 flange
    cls = classes(s, 345)
    assert cls["bottom_flange"]["class"] == 3 and cls["web"]["positive"]["class"] == 2
    # v0.9.98: the bottom flange also governs the M+ class of the composite.
    assert cls["positive"] == cls["negative"] == 3


def test_class_4_flange_effective_modulus():
    s = example_section()
    s.top_width, s.top_thickness = 500, 10  # b/2t = 25 > 250/√345
    out = resistance(s, Resistance(), "steel")
    assert out["classes"]["top_flange"]["class"] == 4
    p = out["positive"]
    t = 10
    # v1.05: effective outstand at the class 3 limit of S6-25 Table 10.3,
    # 250 t/√Fy (was 200 t/√Fy).
    assert p["effective_width"] == pytest.approx(
        2 * min(250 * t / math.sqrt(345), 30 * t)
    )
    gross = girder(s)
    assert p["My"] < min(gross["S_top"], gross["S_bot"]) * 345 / 1e6


def test_class_4_and_modes():
    s = example_section()
    s.web_thickness = 9  # h/w = 125: class 4 web
    out = resistance(s, Resistance())
    assert out["classes"]["web"]["positive"]["class"] == 4
    # v0.9.98: class 4 = class 3 rules, flagged in the page.
    assert out["negative"]["method"] == "elastic" and out["negative"]["class4"]
    assert out["positive"]["Mr"] > 0 and out["positive"]["class4"]
    steel = resistance(example_section(), Resistance(), "steel")
    assert steel["kind"] == "steel" and steel["positive"]["method"] == "steel"
    no_slab = resistance(Section(), Resistance(), "composite")
    assert no_slab["kind"] == "steel"
    with pytest.raises(ValueError):
        resistance(Section(kind="ei"), Resistance())


# --- Shear and interaction ----------------------------------------------------


def test_shear_regimes_and_unstiffened_web():
    s = example_section()
    out = resistance(s, Resistance(stiffened=False))["shear"]
    assert out["kv"] == 5.34 and out["Ft"] == 0 and out["a_h"] is None
    # a/h < 1: kv = 4 + 5.34/(a/h)².
    out = resistance(s, Resistance(stiffener_spacing=900))["shear"]
    assert out["kv"] == pytest.approx(4 + 5.34 / 0.8**2)
    # Stocky web: yielding, Fs = 0.577 Fy.
    stocky = Section(web_thickness=25, composite=s.composite)
    out = resistance(stocky, Resistance())["shear"]
    assert out["case"] == "a" and out["Fs"] == pytest.approx(0.577 * 345)
    # Slender web: elastic buckling, Fcr = 180000 kv / (h/w)².
    slender = Section(web_thickness=9, composite=s.composite)
    out = resistance(slender, Resistance())["shear"]
    assert out["case"] == "c"
    assert out["Fcr"] == pytest.approx(180000 * out["kv"] / out["h_w"] ** 2)


def test_interaction_only_for_tension_field_webs():
    s = example_section()
    out = resistance(s, Resistance(), "composite", mf_pos=11000, vf=2400)
    inter = out["check"]["interaction"]
    assert out["shear"]["tension_field"]
    assert inter["value"] == pytest.approx(
        0.727 * 11000 / 17494 + 0.455 * 2400 / 2602, abs=1e-3
    )
    # Unstiffened web: no tension field, no 10.10.5.2 check.
    plain = resistance(s, Resistance(stiffened=False), "composite", mf_pos=1, vf=1)
    assert "interaction" not in plain["check"]
    # Stocky web (h/w ≤ 502 √(kv/Fy)): no tension field either.
    stocky = Section(web_thickness=25, composite=s.composite)
    assert not resistance(stocky, Resistance(), "composite")["shear"]["tension_field"]


# --- Positive moment ----------------------------------------------------------


def test_plastic_neutral_axis_in_slab():
    # Small girder under a wide slab: C1 > C2, a < tc, Cc + Cr = C2.
    s = Section(
        depth=800,
        top_width=300,
        top_thickness=20,
        web_thickness=12,
        bottom_width=300,
        bottom_thickness=20,
        composite=example_section(effective_width=3000).composite,
    )
    s.composite.spacing_top = s.composite.spacing_bottom = 300
    p = resistance(s, Resistance())["positive"]
    assert p["pna"] == "slab" and p["rule"] == "10.11.5.2.3"
    assert 0 < p["a"] < 225
    assert p["Cc"] + p["Cr"] == pytest.approx(p["C2"], rel=1e-9)
    # Hand check of Mr = Cc ec + Cr er about the steel centroid.
    area = 300 * 20 * 2 + 760 * 12
    ybar = 400  # symmetric girder, from its top
    zt = 225 + 50 + ybar
    mr = p["Cc"] * (zt - p["a"] / 2) + sum(b["C"] * (zt - b["z"]) for b in p["bars"])
    assert p["Mr"] == pytest.approx(mr / 1000, rel=1e-9)
    assert p["C2"] == pytest.approx(0.95 * area * 345 / 1000)


def test_class_3_positive_slender_web_rule():
    # Deep class-3 web (h/w ≈ 98) under a narrow slab: the plastic compressed
    # web depth exceeds 850 w/√Fy, Figure 10.8 applies.
    s = Section(
        depth=1560,
        top_width=400,
        top_thickness=30,
        web_thickness=15,
        bottom_width=700,
        bottom_thickness=60,
        composite=example_section(effective_width=900, slab_thickness=180).composite,
    )
    s.composite.spacing_top = s.composite.spacing_bottom = 300
    out = resistance(s, Resistance(), mf_pos=5000)
    assert out["classes"]["web"]["positive"]["class"] == 3
    p = out["positive"]
    limit = 850 * 15 / math.sqrt(345)
    assert p["dc_web"] > limit
    assert p["rule"] == "10.11.6.2.2"
    assert p["Asc"] == pytest.approx(400 * 30 + 850 * 15**2 / math.sqrt(345))
    assert p["Cs"] == pytest.approx(0.95 * p["Asc"] * 345 / 1000)
    assert p["Ast"] * 0.95 * 345 / 1000 == pytest.approx(p["Ts"], rel=1e-9)
    assert _forces_balance(p)
    # Hand check: moments of each force about the tension resultant.
    mr = sum(f * p["e"][k] for k, f in (("Cc", p["Cc"]), ("Cs", p["Cs"])))
    mr += sum(b["C"] * p["e"]["Cr_" + b["layer"]] for b in p["bars"])
    assert p["Mr"] == pytest.approx(mr / 1000, rel=1e-9)


def test_frd_bounds_and_short_unbraced_length():
    data = resistance(example_section(), Resistance(), "steel")["positive"]["frd"]
    assert frd(data, 0) == 1.0
    # A small Mf: 1900/√(Mf/φS) exceeds 2dc/w, no reduction.
    assert frd(data, 200) == 1.0
    assert frd(data, 6000) < frd(data, 4500) < 1
    # Short unbraced length: Mu large, Mr tends to φs My (class 3).
    short = resistance(example_section(), Resistance(unbraced_length=500), "steel")
    assert short["positive"]["Mr"] == pytest.approx(0.95 * 5060, rel=2e-3)


# --- Negative moment ----------------------------------------------------------


def test_negative_moment_class_1_2_plastic():
    out = resistance(example_section(), Resistance(), mf_neg=8000)
    n = out["negative"]
    assert n["method"] == "plastic" and n["rule"] == "10.11.5.3.1"
    assert n["Tr"] == pytest.approx(3024, abs=0.5)
    ps = 0.95 * 54500 * 345 / 1000
    assert n["Ts"] == pytest.approx((ps - n["Tr"]) / 2, rel=1e-9)
    assert n["Cs"] == pytest.approx(n["Ts"] + n["Tr"], rel=1e-9)
    # Tension area from the top: top flange then web.
    at = n["Ts"] * 1000 / (0.95 * 345)
    assert n["dt_web"] == pytest.approx((at - 350 * 25) / 14, rel=1e-9)
    mr = n["Tr"] / 2 * (n["e"]["Tr_top"] + n["e"]["Tr_bottom"]) + n["Ts"] * n["e"]["Ts"]
    assert n["Mr"] == pytest.approx(mr / 1000, rel=1e-9)
    assert out["check"]["negative"]["ratio"] == pytest.approx(8000 / n["Mr"])


def test_negative_moment_class_3_elastic_checks():
    # Class 3 bottom flange (b/2t = 10.0): linear stresses of 10.11.6.3.1.
    s = example_section()
    s.bottom_width, s.bottom_thickness = 600, 30
    out = resistance(s, Resistance(), mf_neg=4000, mfd=1500)
    assert out["classes"]["bottom_flange"]["class"] == 3
    n = out["negative"]
    k = out["check"]["negative"]
    assert n["method"] == "elastic" and k["Mfd"] == 1500 and k["Mfc"] == 2500
    # Steel-alone bottom modulus by hand.
    parts = [(b * t, z + t / 2, b * t**3 / 12) for _, b, t, z in plates(s)]
    area = sum(a for a, _, _ in parts)
    zbar = sum(a * z for a, z, _ in parts) / area
    inertia = sum(i + a * (z - zbar) ** 2 for a, z, i in parts)
    sb = inertia / (s.depth - zbar)
    assert n["S"]["S_bot"] == pytest.approx(sb, rel=1e-9)
    a = next(c for c in k["checks"] if c["id"] == "a")
    assert a["stress"] == pytest.approx(
        1500e6 / sb + 2500e6 / n["S"]["S_bot_c"], rel=1e-9
    )
    # v0.9.98: Fcr of the bottom flange from lateral-torsional buckling.
    assert a["limit"] == pytest.approx(0.95 * n["Fcr"]) and n["Fcr"] <= 345
    c = next(c for c in k["checks"] if c["id"] == "c")
    assert c["limit"] == pytest.approx(0.9 * 400)
    # At Mr (equivalent), the governing stress reaches its limit.
    at = resistance(s, Resistance(), mf_neg=k["Mr"], mfd=1500)["check"]["negative"]
    assert max(ck["ratio"] for ck in at["checks"]) == pytest.approx(1.0)
    # The composite section is stiffer: S' > S at the bottom fibre.
    assert n["S"]["S_bot_c"] > n["S"]["S_bot"]


def test_class_3_negative_equivalent_moment():
    s = example_section()
    s.bottom_width, s.bottom_thickness = 600, 30
    base = resistance(s, Resistance(), "composite")
    n = base["negative"]
    assert n["method"] == "elastic"
    # Fcr: lateral-torsional buckling of the bottom flange over L (a wide
    # flange braced every 6 m reaches Fy; a long unbraced length does not).
    assert n["Fcr"] == pytest.approx(345)
    longer = resistance(s, Resistance(unbraced_length=25000), "composite")
    assert longer["negative"]["Fcr"] < 345
    chk = station_check(base, 0, 3000, 1000, 0)["negative"]
    at = station_check(base, 0, chk["Mr"], 1000, 0)["negative"]
    assert max(c["ratio"] for c in at["checks"]) == pytest.approx(1.0)
    assert chk["ratio"] == pytest.approx(3000 / chk["Mr"])


def test_girder_alone_moment_for_class_3_negative():
    m = two_span()
    m.dead[0].stage = "steel"
    r = analyse(m)
    m_sw, m_steel, _ = stage_moments(m, r)
    s = m.sections[0]
    s.bottom_width, s.bottom_thickness = 600, 30
    m = Model.model_validate(m.model_dump())
    pier = int(np.argmin(np.abs(np.array(r["x"]) - 34.8)))
    d = resistance_all(m, r, Resistance(), index=pier)
    expected = min(-(m_sw[pier] + m_steel[pier]), -r["min"]["M"][pier])
    assert d["check"]["negative"]["Mfd"] == pytest.approx(expected)
    assert d["effects"]["M_girder"] == pytest.approx(m_sw[pier] + m_steel[pier])


def test_composite_negative_class_2_has_no_lateral_buckling():
    s = Section(composite=CompositeSlab())
    short = resistance(s, Resistance(unbraced_length=1000), "composite")["negative"]
    long = resistance(s, Resistance(unbraced_length=40000), "composite")["negative"]
    assert short["class"] <= 2 and short["method"] == "plastic"
    assert long["Mr"] == pytest.approx(short["Mr"])
    assert "ltb" not in long


# --- Lateral buckling factor --------------------------------------------------


def test_omega2_formula():
    assert omega2(100, 100, 100, 100) == pytest.approx(1.0)  # uniform moment
    # Linear from M to 0: Ma = 0.75 M, Mb = 0.5 M, Mc = 0.25 M.
    expected = 4 / math.sqrt(1 + 4 * 0.75**2 + 7 * 0.5**2 + 4 * 0.25**2)
    assert expected == pytest.approx(1.75, abs=0.01)
    assert omega2(100, 75, 50, 25) == pytest.approx(expected)
    assert omega2(-100, -75, -50, -25) == pytest.approx(expected)
    # Double curvature, small quarter-point moments: capped at 2.5.
    assert omega2(100, 0, 0, 0) == 2.5
    assert omega2(0, 0, 0, 0) == 1.0


def test_omega2_off_is_unchanged_and_on_raises_mu():
    m = steel_two_span()
    r = analyse(m)
    base = resistance_all(m, r, Resistance())
    off = resistance_all(m, r, Resistance(omega2_auto=False))
    assert off["rows"] == base["rows"] and off["summary"] == base["summary"]
    assert not off["omega2_auto"] and "omega2_pos" not in off["rows"]
    on = resistance_all(m, r, Resistance(omega2_auto=True))
    rows = on["rows"]
    assert on["omega2_auto"]
    assert all(1.0 <= w <= 2.5 for w in rows["omega2_pos"] + rows["omega2_neg"])
    assert max(rows["omega2_neg"]) > 1.2
    # ω2 ≥ 1 and the segment is at most L: the resistance never drops.
    for a, b in zip(base["rows"]["Mr_pos"], rows["Mr_pos"]):
        assert b >= a - 1e-6
    for a, b in zip(base["rows"]["Mr_neg"], rows["Mr_neg"]):
        assert b >= a - 1e-6
    i = int(np.argmax(rows["omega2_neg"]))
    d = resistance_all(m, r, Resistance(omega2_auto=True), index=i)
    lt = d["negative"]["ltb"]
    seg = lt["segment"]
    assert lt["omega2"] == pytest.approx(rows["omega2_neg"][i])
    assert lt["L"] == pytest.approx((seg["x1"] - seg["x0"]) * 1000)
    assert seg["x0"] - 1e-9 <= r["x"][i] <= seg["x1"] + 1e-9
    assert lt["omega2"] == pytest.approx(
        omega2(seg["Mmax"], seg["Ma"], seg["Mb"], seg["Mc"])
    )
    json.dumps(d, allow_nan=False)


def test_unbraced_segments_from_each_span_start():
    m = steel_two_span()
    r = analyse(m)
    segs = unbraced_segments(m, r, Resistance(unbraced_length=6000))
    bounds = sorted(
        {(s["positive"]["segment"]["x0"], s["positive"]["segment"]["x1"]) for s in segs}
    )
    # 34.8 m spans: 5 segments of 6 m and one of 4.8 m in each span.
    assert len(bounds) == 12
    assert bounds[5] == pytest.approx((30.0, 34.8))
    assert bounds[6] == pytest.approx((34.8, 40.8))
    # The pier stations: left side in span 1, right side in span 2.
    pier = [i for i, x in enumerate(r["x"]) if abs(x - 34.8) < 1e-9]
    by_side = {r["sides"][i]: segs[i]["negative"]["segment"] for i in pier}
    assert by_side["left"]["x1"] == pytest.approx(34.8)
    assert by_side["right"]["x0"] == pytest.approx(34.8)
    # Uniform-moment check: a constant curve gives ω2 = 1.
    flat = {
        **r,
        "max": {**r["max"], "M": [10.0] * len(r["x"])},
        "min": {**r["min"], "M": [10.0] * len(r["x"])},
    }
    for s in unbraced_segments(m, flat, Resistance()):
        assert s["positive"]["omega2"] == pytest.approx(1.0)


# --- Along the bridge ---------------------------------------------------------


def test_resistance_along_the_bridge():
    m = Model.model_validate(two_span().model_dump())
    m.nonprismatic = True
    from quickerbridge.models import apply_default_haunches

    m.sections.append(Section(name="S2", depth=1560, composite=m.sections[0].composite))
    apply_default_haunches(m)
    m = Model.model_validate(m.model_dump())
    r = analyse(m)
    out = resistance_all(m, r, Resistance())
    rows = out["rows"]
    n = len(r["x"])
    assert all(len(v) == n for v in rows.values())
    assert set(rows["kind"]) == {"composite"}
    # Station by station: Mf+ from the envelope, Mr from the section there.
    i = int(np.argmax(r["max"]["M"]))
    sec = section_at(m, r["x"][i], r["sides"][i])
    one = resistance(sec, Resistance(), "composite", mf_pos=r["max"]["M"][i])
    assert rows["Mr_pos"][i] == pytest.approx(one["check"]["positive"]["Mr"])
    assert rows["r_pos"][i] == pytest.approx(r["max"]["M"][i] / rows["Mr_pos"][i])
    assert out["summary"]["r_pos"]["ratio"] == pytest.approx(
        max(v for v in rows["r_pos"] if v is not None)
    )
    # Over the pier the deeper (tapered) girder resists more.
    pier = int(np.argmin(np.abs(np.array(r["x"]) - 34.8)))
    assert rows["Mr_neg"][pier] > rows["Mr_neg"][i]
    # Steel alone for S2 only (index 1): stations with plates of S2.
    steel = resistance_all(m, r, Resistance(types=["composite", "steel"]))
    assert steel["rows"]["kind"][pier] == "steel"
    assert steel["rows"]["kind"][i] == "composite"
    # Detail at a station: same numbers, effects of the envelope.
    detail = resistance_all(m, r, Resistance(), index=i)
    assert detail["check"]["positive"]["Mr"] == pytest.approx(rows["Mr_pos"][i])
    assert detail["effects"]["M_max"] == r["max"]["M"][i]
    json.dumps(detail, allow_nan=False)
    json.dumps(out, allow_nan=False)


def test_section_source_index_and_non_girder_stations():
    m = Model.model_validate(two_span().model_dump())
    m.sections.append(Section(name="EI", kind="ei"))
    m.spans[1].section = 1
    m = Model.model_validate(m.model_dump())
    assert section_source(m, 10.0)[0] == 0 and section_source(m, 50.0)[0] == 1
    r = analyse(m)
    rows = resistance_all(m, r, Resistance())["rows"]
    after = [k for k, x in enumerate(r["x"]) if x > 35]
    assert all(rows["Mr_pos"][k] is None for k in after)
    assert rows["Mr_pos"][0] is not None


def test_type_of_defaults():
    s = example_section()
    r = Resistance()
    assert r.type_of(0, s) == "composite" and r.type_of(0, Section()) == "steel"
    assert Resistance(types=["steel"]).type_of(0, s) == "steel"
    # A composite choice without a slab is the girder alone.
    assert Resistance(types=["composite"]).type_of(0, Section()) == "steel"


def test_dispatch_resistance_all_and_thermal():
    m = two_span()
    dispatch(
        json.dumps({"action": "analyse", "data": {"model": m.model_dump(), "job": "a"}})
    )
    value = json.loads(
        dispatch(
            json.dumps(
                {
                    "action": "resistance",
                    "data": {"job": "a", "settings": {"enabled": True}},
                }
            )
        )
    )
    assert value["summary"]["r_pos"]["ratio"] > 0
    m.load_mode = "thermal"
    m.sections[0].composite = example_section().composite
    dispatch(
        json.dumps({"action": "analyse", "data": {"model": m.model_dump(), "job": "t"}})
    )
    with pytest.raises(ValueError):
        dispatch(
            json.dumps({"action": "resistance", "data": {"job": "t", "settings": {}}})
        )


def test_effects_permanent_live_both():
    m = steel_model()
    r = analyse(m)
    out = {}
    for effects in ("dead", "live", "both"):
        out[effects] = resistance_all(m, r, Resistance(effects=effects))
    i = int(np.argmax(r["max"]["M"]))
    mr = out["both"]["rows"]["Mr_pos"][i]
    assert out["dead"]["rows"]["r_pos"][i] == pytest.approx(
        max(r["dead"]["M"][i], 0) / mr
    )
    assert out["live"]["rows"]["r_pos"][i] == pytest.approx(
        (r["max"]["M"][i] - r["dead"]["M"][i]) / mr
    )
    assert out["both"]["rows"]["r_pos"][i] == pytest.approx(r["max"]["M"][i] / mr)
    assert out["live"]["effects"] == "live"


def test_sheet_stages_add_up_and_properties():
    m = steel_model()
    r = analyse(m)
    i = len(r["x"]) // 3
    d = resistance_all(m, r, Resistance(), index=i)
    for key in ("M", "V"):
        st = d["stages"][key]
        dead = st["self_weight"] + st["dead_steel"] + st["dead_3n"]
        assert dead == pytest.approx(r["dead"][key][i], abs=1e-6)
        assert dead + st["live_max"] == pytest.approx(r["max"][key][i])
    assert d["props"]["steel"]["Ix"] > 0 and "composite" in d["props"]
    stages = stage_effects(m, r)
    assert len(stages["V"][0]) == len(r["x"])


def test_simply_supported_detection():
    assert simply_supported(Model(spans=[Span()], supports=["pin", "roller"]))
    assert not simply_supported(Model())  # two continuous spans
    two_simple = Model(spans=[Span(simple=True), Span(simple=True)])
    assert simply_supported(two_simple)
    # One simple span next to a continuous chain of two.
    three = Model(
        spans=[Span(simple=True), Span(), Span()],
        supports=["pin", "roller", "roller", "roller"],
    )
    assert not simply_supported(three)
    three.spans[2].simple = True
    assert simply_supported(three)  # middle span: simple neighbours on both ends
    split = Model(supports=["roller", "split", "roller"])
    assert simply_supported(split)
    fixed = Model(spans=[Span()], supports=["fixed", "roller"])
    assert not simply_supported(fixed)
    spring = Model(
        spans=[Span()], supports=["spring", "spring"], support_springs=[1e6, 1e6]
    )
    assert not simply_supported(spring)
    # A span marked simple is released from a fixed support.
    assert simply_supported(Model(spans=[Span(simple=True)], supports=["fixed", "pin"]))


def test_no_negative_resistance_for_simple_spans():
    m = Model(spans=[Span(length=30)], supports=["pin", "roller"])
    m = Model.model_validate(m.model_dump())
    r = analyse(m)
    out = resistance_all(m, r, Resistance())
    assert out["has_negative"] is False
    for key in ("Mr_neg", "r_neg", "class_neg"):
        assert key not in out["rows"]
    assert "r_neg" not in out["summary"] and "r_pos" in out["summary"]
    d = resistance_all(m, r, Resistance(types=["steel"]), index=5)
    assert "negative" not in d and "negative" not in d["check"]
    assert "negative" not in d["classes"]
    assert "negative" not in d["classes"]["web"]
    assert d["has_negative"] is False
    json.dumps(d, allow_nan=False)
    on = resistance_all(m, r, Resistance(omega2_auto=True, types=["steel"]))
    assert "omega2_neg" not in on["rows"] and "omega2_pos" in on["rows"]
    m.sections[0].composite = example_section().composite
    d = resistance_all(m, r, Resistance(), index=5)
    assert d["kind"] == "composite" and "negative" not in d
    # A 2-span continuous bridge keeps everything.
    m2 = Model.model_validate(Model().model_dump())
    r2 = analyse(m2)
    out2 = resistance_all(m2, r2, Resistance())
    assert out2["has_negative"] is True
    assert "Mr_neg" in out2["rows"] and "r_neg" in out2["summary"]
    d2 = resistance_all(m2, r2, Resistance(), index=5)
    assert "negative" in d2["check"] and "negative" in d2["classes"]
