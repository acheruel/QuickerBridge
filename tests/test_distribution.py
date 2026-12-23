"""Truck load fraction FT (S6-25 Section 5) for every bridge type."""

import json
import math
from pathlib import Path

import numpy as np
import pytest

import quickerbridge.distribution as D
from quickerbridge.engine import analyse
from quickerbridge.models import Model, default_model


def bridge(lengths=(17.557, 17.607), supports=None, **distribution):
    data = {
        "enabled": True,
        "girders": 6,
        "spacing": 3.25,
        "overhang": 1.73,
        "carriageway": 18.8,
        "skew": 17.7,
        **distribution,
    }
    return Model.model_validate(
        {
            "spans": [{"length": L} for L in lengths],
            "supports": supports or ["pin"] + ["roller"] * len(lengths),
            "distribution": data,
        }
    )


@pytest.fixture
def example(monkeypatch):
    # The reference spreadsheet uses the pre-S6-25 pier value 0.25 (L1 + L2).
    monkeypatch.setattr(D, "PIER_FACTOR", 0.25)
    return D.truck_fraction(bridge())


# (state, girder, effect, sign, where) -> (DT, λ or γc, FT) from the example sheet
EXAMPLE = [
    (("ULS", "interior", "moment", "+", "span:1"), 3.36, 0.081, 0.912),
    (("ULS", "interior", "moment", "+", "span:2"), 3.36, 0.081, 0.911),
    (("ULS", "interior", "moment", "-", "support:2"), 3.17, 0.072, 0.971),
    (("ULS", "exterior", "moment", "+", "span:1"), 3.426, 0.081, 0.907),
    (("ULS", "exterior", "moment", "-", "support:2"), 3.418, 0.072, 0.916),
    (("ULS", "interior", "shear", "+", "span:1"), 3.40, 0.0, 0.956),
    (("ULS", "exterior", "shear", "+", "span:2"), 3.40, 0.0, 0.956),
    (("FLS", "interior", "moment", "+", "span:1"), 4.048, 0.05, 0.737),
    (("FLS", "interior", "moment", "+", "span:2"), 4.049, 0.05, 0.737),
    (("FLS", "interior", "moment", "-", "support:2"), 3.801, 0.05, 0.823),
    (("FLS", "interior", "shear", "+", "span:1"), 3.60, 0.0, 0.903),
]


def pick(result, state, girder, effect, sign, where):
    (row,) = [
        r
        for r in result["rows"]
        if (r["state"], r["girder"], r["effect"], r["sign"], r["where"])
        == (state, girder, effect, sign, where)
    ]
    return row


def frame(supports, lengths=(20, 30, 20), **distribution):
    return Model.model_validate(
        {
            "spans": [{"length": length} for length in lengths],
            "supports": supports,
            "support_springs": [1e6 if s == "spring" else 0 for s in supports],
            "distribution": {"enabled": True, **distribution},
        }
    )


def live_bridge(apply, **distribution):
    data = bridge(apply=apply, **distribution).model_dump()
    data["load_mode"] = "live"
    return Model.model_validate(data)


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


def slab_bridge(bridge_type="slab", lengths=(20.0,), **distribution):
    data = {
        "enabled": True,
        "bridge_type": bridge_type,
        "slab_width": 12.0,
        "carriageway": 10.4,
        "skew": 0,
        **distribution,
    }
    return Model.model_validate(
        {
            "spans": [{"length": L} for L in lengths],
            "supports": ["pin"] + ["roller"] * len(lengths),
            "distribution": data,
        }
    )


coef = D.deck_coefficients


def clamp(v, lo, hi):
    return min(max(v, lo), hi)


def deck_bridge(deck, lengths=(20.0,), **distribution):
    data = {
        "enabled": True,
        "bridge_type": deck,
        "girders": 4,
        "spacing": 2.5,
        "overhang": 1.0,
        "carriageway": 8.5,
        "skew": 20.0,
        **distribution,
    }
    return Model.model_validate(
        {
            "spans": [{"length": L} for L in lengths],
            "supports": ["pin"] + ["roller"] * len(lengths),
            "distribution": data,
        }
    )


def rows(result, **match):
    return [r for r in result["rows"] if all(r[k] == v for k, v in match.items())]


# --- Slab on girders: the author's reference sheet ----------------------------


def test_example_derived_values(example):
    d = example["derived"]
    assert (d["n"], d["RL"]) == (5, 0.6)
    assert d["We"] == pytest.approx(3.76)
    assert d["B"] == pytest.approx(19.71)
    assert d["mu"] == pytest.approx(0.46 / 0.6)
    # Figure 5.2: truck axis on the axis of the exterior design lane.
    assert d["DVE"] == pytest.approx(0.455 + 3.76 / 2 - 0.9)
    assert [round(s["Fs"], 3) for s in d["spans"]] == [1.029, 1.029]
    assert [round(p["Le"], 3) for p in d["positive"]] == [13.168, 13.205]
    assert [round(p["Le"], 3) for p in d["negative"]] == [8.791]


def test_example_values(example):
    for key, dt, lam, ft in EXAMPLE:
        row = pick(example, *key)
        assert row["DT"] == pytest.approx(dt, abs=0.006)
        assert row["lambda"] == pytest.approx(lam, abs=0.0006)
        assert row["FT"] == pytest.approx(ft, abs=0.0011)


def test_example_gamma_values(example):
    assert pick(example, "FLS", "interior", "moment", "+", "span:1")[
        "gamma_c"
    ] == pytest.approx(1.049, abs=0.0006)
    assert pick(example, "FLS", "interior", "moment", "-", "support:2")["gamma_c"] == 1
    ext = pick(example, "FLS", "exterior", "moment", "+", "span:1")
    assert ext["DT"] == pytest.approx(3.738, abs=0.0006)
    assert ext["gamma_c"] == pytest.approx(1.25 - 0.5 * 1.73 / 3.25)
    assert pick(example, "FLS", "exterior", "moment", "-", "support:2")[
        "DT"
    ] == pytest.approx(3.709, abs=0.0006)


def test_points_where_the_code_tables_differ_from_the_example_sheet(example):
    # Table 5.3: exterior moment at FLS for n >= 3 has λ = 0.0, and γe enters as
    # S / (DT γc (1 + μλ + γe)). The sheet's 0.756 is reproduced with λ = 0.05.
    ext = pick(example, "FLS", "exterior", "moment", "+", "span:1")
    assert ext["lambda"] == 0.0
    x = example["derived"]["DVE"] - 1
    assert ext["gamma_e"] == pytest.approx(0.28 * x * (1 + 0.4 * x**2))
    with_sheet_lambda = 3.25 / (
        ext["DT"]
        * ext["gamma_c"]
        * (1 + example["derived"]["mu"] * 0.05 + ext["gamma_e"])
    )
    assert with_sheet_lambda == pytest.approx(0.756, abs=0.0006)
    assert ext["FT"] == pytest.approx(0.781, abs=0.0006)
    # Table 5.6: interior supports of continuous spans, γc = (S/4.5)^0.15 ≤ 0.9.
    pier = pick(example, "ULS", "interior", "shear", "-", "support:2")
    assert pier["gamma_c"] == 0.9
    assert pier["FT"] == pytest.approx(3.25 / (3.40 * 0.9))


def test_s6_25_pier_value_and_exterior_shear_skew():
    r = D.truck_fraction(bridge())
    (neg,) = r["derived"]["negative"]
    assert neg["Le"] == pytest.approx(0.20 * (17.557 + 17.607))
    row = pick(r, "ULS", "exterior", "shear", "+", "span:1")
    assert row["FT_Fs"] == pytest.approx(row["FT"] * row["Fs"])
    assert pick(r, "ULS", "interior", "shear", "+", "span:1")["Fs"] == 1.0
    assert row["Fs"] > 1


# --- Code tables --------------------------------------------------------------


def test_table_3_5_lanes():
    for wc, n in [
        (5.9, 1),
        (6.0, 1),
        (6.1, 2),
        (10.0, 2),
        (13.5, 3),
        (17.0, 4),
        (20.5, 5),
        (24, 6),
        (27.5, 7),
        (30, 8),
    ]:
        assert D.design_lanes(wc) == n


def test_table_3_6_and_minimum_bounds():
    assert [D.lane_factor(n) for n in range(1, 8)] == [
        1,
        0.9,
        0.8,
        0.7,
        0.6,
        0.55,
        0.55,
    ]
    # Wide spacing on a narrow deck: the 1.05 n RL / N floor governs at ULS.
    m = bridge(girders=4, spacing=0.8, overhang=0.3, carriageway=3.0, skew=0)
    r = D.truck_fraction(m)
    row = pick(r, "ULS", "interior", "moment", "+", "span:1")
    assert row["minimum_governs"] and row["FT"] == pytest.approx(1.05 * 1 * 1.0 / 4)
    assert r["derived"]["minimum"]["FLS"] == pytest.approx(1.05 / 4)


def test_table_5_4_5_5_5_7_branches():
    assert D.gamma_c_interior_fls(1, 30, 3) == 1
    assert D.gamma_c_interior_fls(2, 8, 3) == 1
    assert D.gamma_c_interior_fls(2, 30, 1.0) == 1
    assert D.gamma_c_interior_fls(2, 30, 3) == pytest.approx(1 + 0.54 * 0.5)
    assert D.gamma_c_interior_fls(2, 30, 4) == pytest.approx(1 + 0.72 * 0.5)
    assert D.gamma_c_interior_fls(2, 60, 3) == pytest.approx(1.54)
    assert D.gamma_c_interior_fls(2, 60, 4) == 1.72
    assert D.gamma_c_interior_fls(2, 50, 3) == pytest.approx(0.3 * 3 + 0.64)
    # Table 5.5, S6-25: 1.10 up to 0.3 S, then 1.25 − 0.50 Sc/S ≤ 1.10.
    assert D.gamma_c_exterior(3, 0.9) == 1.10
    assert D.gamma_c_exterior(3, 1.4) == pytest.approx(1.25 - 0.5 * 1.4 / 3)
    assert D.gamma_c_exterior(3, 1.7) == pytest.approx(1.25 - 0.5 * 1.7 / 3)
    assert D.gamma_c_shear(1.5, False) == pytest.approx((1.5 / 2) ** 0.25)
    assert D.gamma_c_shear(3.0, False) == 1.0
    assert D.gamma_c_shear(2.0, True) == pytest.approx((2 / 4.5) ** 0.15)
    assert D.gamma_e(1, 10, 1.5) == 0
    assert D.gamma_e(5, 20, 1.5) == pytest.approx(0.28 * 0.5 * 1.1)
    assert D.gamma_e(5, 40, 1.5) == pytest.approx(0.28 * 0.5 * (1 + 160 * 0.25 / 1600))


def test_table_5_3_single_lane_and_caps():
    dt, lam = D.coefficients("ULS", "interior", "moment", 1, 20)
    assert dt == pytest.approx(4.60 - 3.10 / 5) and lam == pytest.approx(0.05 - 0.005)
    assert D.coefficients("ULS", "interior", "moment", 2, 3)[0] == 2.80
    assert D.coefficients("FLS", "exterior", "moment", 1, 100)[0] == 3.50
    assert D.coefficients("FLS", "exterior", "moment", 2, 100)[0] == 3.80
    assert D.coefficients("FLS", "exterior", "moment", 3, 100)[0] == 4.10
    assert D.coefficients("FLS", "interior", "moment", 2, 25)[0] == pytest.approx(4.2)
    assert D.coefficients("FLS", "interior", "moment", 3, 25)[0] == pytest.approx(4.25)
    assert D.coefficients("ULS", "exterior", "shear", 1, 9) == (3.50, 0.0)


def test_classes_c_and_d_table_a5_3_3():
    le = 20.0
    r = math.sqrt(le + 5)
    cd = lambda *a: D.coefficients(*a, road_class="CD")
    # ULS/SLS1, interior moment: n = 2 and n = 3 rows, with their floors.
    assert cd("ULS", "interior", "moment", 2, le)[0] == pytest.approx(4.80 - 5.60 / r)
    assert cd("ULS", "interior", "moment", 3, le)[0] == pytest.approx(4.50 - 5.30 / r)
    assert cd("ULS", "interior", "moment", 2, 3)[0] == 2.90
    assert cd("ULS", "interior", "moment", 3, 3)[0] == 3.15
    assert cd("ULS", "interior", "moment", 1, le) == D.coefficients(
        "ULS", "interior", "moment", 1, le
    )
    # Exterior moment n = 3 and shear n = 2, 3.
    assert cd("ULS", "exterior", "moment", 3, le) == (
        pytest.approx(3.80 + le / 475),
        pytest.approx(0.10 - 0.25 / le),
    )
    assert cd("ULS", "exterior", "moment", 2, le)[0] == pytest.approx(3.40 + le / 500)
    assert cd("ULS", "interior", "shear", 2, le) == (3.55, 0.0)
    assert cd("ULS", "interior", "shear", 3, le) == (3.55, 0.0)
    # SLS2/FLS rows equal Table 5.3 for n ≤ 3; more lanes use the n = 3 row.
    for n in (1, 2, 3):
        for girder in ("interior", "exterior"):
            assert cd("FLS", girder, "moment", n, le) == D.coefficients(
                "FLS", girder, "moment", n, le
            )
    assert cd("FLS", "interior", "moment", 5, le) == D.coefficients(
        "FLS", "interior", "moment", 3, le
    )
    m = bridge(road_class="CD")
    assert "cd_lanes" in D.truck_fraction(m)["warnings"]  # Wc = 18.8 m: n = 5


def test_dve_is_capped_at_3_m():
    # Wide overhang: curb (B − Wc)/2 = 3.0 m, so the raw DVE would be 3.98 m.
    m = bridge(girders=4, spacing=3.0, overhang=4.0, carriageway=11.0, skew=0)
    r = D.truck_fraction(m)
    assert r["derived"]["DVE"] == 3.0 and "dve_capped" in r["warnings"]
    ext = pick(r, "FLS", "exterior", "moment", "+", "span:1")
    assert ext["gamma_e"] == pytest.approx(D.gamma_e(4, ext["Le"], 3.0))
    assert "dve_capped" not in D.truck_fraction(bridge())["warnings"]


def test_warnings_and_skew():
    r = D.truck_fraction(bridge(overhang=2.5, carriageway=22))
    assert {"overhang", "width"} <= set(r["warnings"])
    m = bridge()
    m.live.vehicle = "HL93Truck"
    assert "vehicle" in D.truck_fraction(m)["warnings"]
    assert D.skew_factor(20, 3, 0) == 1.0
    eps = 20 / 3 * math.tan(math.radians(30))
    assert D.skew_factor(20, 3, 30) == pytest.approx(1.2 - 2 / (eps + 10))


# --- Effective spans Le and zones ---------------------------------------------


def test_le_configurations_figure_5_1():
    three = Model.model_validate(
        {
            "spans": [{"length": 20}, {"length": 30}, {"length": 20}],
            "supports": ["pin", "roller", "roller", "roller"],
        }
    )
    pos, neg = D.effective_spans(three, 3, 3)
    assert [p[1] for p in pos] == [15, 15, 15]
    assert [n[1] for n in neg] == [pytest.approx(10), pytest.approx(10)]
    # Integral abutments, Figure 5.1 d).
    integral = three.model_copy(deep=True)
    integral.supports = ["fixed", "roller", "roller", "spring"]
    integral.support_springs = [0, 0, 0, 1e6]
    pos, neg = D.effective_spans(integral, 2.5, 4.0)
    assert [p[1] for p in pos] == [12, 15, 12]
    assert [round(n[1], 6) for n in neg] == [5.5, 12.5, 12.5, 7.0]
    # An isostatic middle span splits the bridge: three simple spans.
    iso = three.model_copy(deep=True)
    iso.spans[1].simple = True
    pos, neg = D.effective_spans(iso, 3, 3)
    assert [p[1] for p in pos] == [20, 30, 20] and neg == []
    # Le limits of clause 5.6.4.6.
    assert D.clamp_le(2) == 3 and D.clamp_le(80) == 60


def test_zones_follow_figure_5_1():
    r = D.truck_fraction(bridge())
    zones = [(round(z["x0"], 3), round(z["x1"], 3), z["sign"]) for z in r["zones"]]
    pier = 17.557
    assert zones == [
        (0, round(pier - 0.2 * 17.557, 3), "+"),
        (round(pier - 0.2 * 17.557, 3), round(pier + 0.2 * 17.607, 3), "-"),
        (round(pier + 0.2 * 17.607, 3), 35.164, "+"),
    ]
    neg = r["zones"][1]
    assert neg["FT_M"] == pick(r, "ULS", "interior", "moment", "-", "support:2")["FT"]
    assert neg["FT_V"] == pick(r, "ULS", "interior", "shear", "-", "support:2")["FT"]
    # Exterior girder at FLS: zones carry the exterior FLS values, × Fs on shear.
    ext = D.truck_fraction(bridge(girder="exterior", state="FLS"))
    row = pick(ext, "FLS", "exterior", "shear", "+", "span:1")
    assert ext["zones"][0]["FT_V"] == pytest.approx(row["FT"] * row["Fs"])
    # Station sides pick the zone at a hinge between two simple spans.
    iso = bridge(skew=0)
    iso.spans[0].simple = True
    fv, fm, _ = D.station_factors(iso, [17.557, 17.557], ["left", "right"])
    z = D.truck_fraction(iso)["zones"]
    assert fm == [z[0]["FT_M"], z[1]["FT_M"]] and len(z) == 2


def test_three_span_rigid_frame_follows_figure_c5_7():
    m = frame(["fixed", "roller", "roller", "spring"], le_method="frame")
    pos, neg = D.effective_spans(m, 2.5, 4.0)
    # M+: 0.5 L in every span; M−: 0.15 L + h at the legs, 0.20 (L1+L2) at piers.
    assert [p[1] for p in pos] == [10, 15, 10]
    assert [p[2] for p in pos] == ["0,5 L"] * 3
    assert [round(n[1], 6) for n in neg] == [5.5, 10.0, 10.0, 7.0]
    pier, leg = "0,20 (L1+L2)", "0,15 L + h"
    assert [n[2] for n in neg] == [leg, pier, pier, leg]
    # Pier zones: 0.20 L either side, as for Figure 5.1 a).
    assert neg[1][4] == pytest.approx((16.0, 26.0))


def test_single_span_frame_and_one_sided_frame():
    single = frame(["fixed", "fixed"], lengths=(25,), le_method="frame")
    pos, neg = D.effective_spans(single, 3.0, 3.0)
    assert [p[1] for p in pos] == [12.5]
    assert [round(n[1], 6) for n in neg] == [6.75, 6.75]
    # One fixed end: the free end span keeps 0.75 L (Figure 5.1).
    one = frame(["fixed", "roller", "pin"], lengths=(20, 20), le_method="frame")
    pos, neg = D.effective_spans(one, 2.0, 2.0)
    assert [p[1] for p in pos] == [10, 15]
    assert [round(n[1], 6) for n in neg] == [5.0, 8.0]


def test_manual_le_replaces_one_sub_part():
    m = frame(
        ["pin", "roller", "roller", "roller"],
        le_override={"span:2": 22.0, "support:3": 1.0},
    )
    pos, neg = D.effective_spans(m, 3, 3)
    assert pos[1] == (1, 22.0, "manual") and pos[0][1] == 15
    assert neg[1][1:4] == (1.0, "manual", "pier")
    assert neg[1][4] == pytest.approx((44.0, 54.0))  # zone extent unchanged
    r = D.truck_fraction(m)
    row = next(
        x for x in r["rows"] if x["where"] == "support:3" and x["effect"] == "moment"
    )
    assert row["Le"] == 3.0 and row["Le_rule"] == "manual"  # 3 m floor, 5.6.4.6
    assert r["derived"]["le_figure"]["span:2"] == [15.0, "0,5 L"]
    assert r["derived"]["le_figure"]["support:3"] == [10.0, "0,20 (L1+L2)"]
    # A key of a span that no longer exists is ignored.
    m.distribution.le_override = {"span:9": 30.0}
    assert D.effective_spans(m, 3, 3)[0][1] == (1, 15.0, "0,5 L")


def test_manual_le_and_frame_apply_to_every_bridge_type():
    for bridge_type in ["slab", "voided_slab", "steel_grid"]:
        m = frame(
            ["fixed", "fixed"],
            lengths=(18,),
            bridge_type=bridge_type,
            le_method="frame",
            le_override={"support:2": 12.0},
        )
        d = D.truck_fraction(m)["derived"]
        assert d["positive"][0]["Le"] == 9.0
        assert [z["Le"] for z in d["negative"]] == [pytest.approx(5.7), 12.0]
        assert d["negative"][1]["rule"] == "manual"


def test_bad_overrides_are_rejected():
    for override in [
        {"pier:2": 10.0},
        {"span:0": 10.0},
        {"span:1": 0.0},
        {"span:1": 500},
    ]:
        with pytest.raises(ValueError):
            frame(["pin", "roller", "roller", "roller"], le_override=override)


def test_manual_le_keeps_the_skew_factor_of_a_simple_slab_span():
    """Review v1.04: Fs of a simple span does not change with a manual Le."""
    base = dict(bridge_type="slab", skew=30)
    a = frame(["pin", "roller"], lengths=(20,), **base)
    b = frame(["pin", "roller"], lengths=(20,), le_override={"span:1": 20.0}, **base)
    fa = [z["Fs"] for z in D.truck_fraction(a)["zones"]]
    fb = [z["Fs"] for z in D.truck_fraction(b)["zones"]]
    assert fa == fb


# --- FT in the analysis -------------------------------------------------------


def test_ft_scales_axle_effects_on_v_and_m_by_zone():
    for case in ["truck", "lane"]:
        off, on = live_bridge(False), live_bridge(True)
        for m in (off, on):
            m.live.case = case
            m.live.lane_fraction = 0.8
        a, b = analyse(off), analyse(on)
        zones = b["ft"]["zones"]
        x = np.array(a["x"])
        sides = a["sides"]
        fv, fm, _ = D.station_factors(on, x, sides)
        # v0.9.2: FT applies to the whole live load (trucks and lane load): every
        # V, M and δ value is exactly the zone fraction times the one-lane value;
        # each reaction takes the shear FT of the zone holding its support.
        for sense in ("max", "min"):
            np.testing.assert_allclose(b[sense]["M"], np.array(a[sense]["M"]) * fm)
            np.testing.assert_allclose(b[sense]["V"], np.array(a[sense]["V"]) * fv)
            np.testing.assert_allclose(b[sense]["D"], np.array(a[sense]["D"]) * fm)
        by_zone = {z["where"]: z for z in zones}
        expected = [
            by_zone["span:1"]["FT_V"],
            by_zone["support:2"]["FT_V"],
            by_zone["span:2"]["FT_V"],
        ]
        np.testing.assert_allclose(b["max"]["R"], np.array(a["max"]["R"]) * expected)
        assert {z["sign"] for z in zones} == {"+", "-"}


def test_ft_snapshots_reproduce_the_envelope_and_keep_equilibrium():
    from quickerbridge.engine import snapshot, traverse

    m = live_bridge(True)
    r = analyse(m)
    for e in r["extrema"]:
        s = snapshot(m, e, e["index"], e["sense"])
        i = e["index"] % len(r["x"])
        assert s[e["response"]][i] == pytest.approx(e["value"], abs=1e-7)
        assert abs(s["equilibrium"]["force"]) < 1e-6
    frames = traverse(m, "forward", 12)["frames"]
    assert len(frames) == 12
    # Displayed axle loads stay the physical ones (no FT on the arrows).
    loads = [a["load"] for f in frames for a in f["axles"]]
    assert max(loads) == pytest.approx(200 * 1.25)  # CL-750-QC axle 4 × DLA


def test_exterior_girder_dead_load_shear_takes_fs():
    base = bridge(skew=30).model_dump()
    base["load_mode"] = "dead"
    interior = Model.model_validate(base)
    interior.distribution.apply = True
    exterior = interior.model_copy(deep=True)
    exterior.distribution.girder = "exterior"
    plain = Model.model_validate(base)
    a, i, e = analyse(plain), analyse(interior), analyse(exterior)
    np.testing.assert_allclose(i["max"]["V"], a["max"]["V"])
    _, _, fs = D.station_factors(exterior, a["x"], a["sides"])
    np.testing.assert_allclose(e["max"]["V"], np.array(a["max"]["V"]) * fs)
    np.testing.assert_allclose(e["max"]["M"], a["max"]["M"])
    assert min(fs) > 1
    # Dead-load reactions of the exterior girder take Fs as well.
    span_fs = [s["Fs"] for s in D.truck_fraction(exterior)["derived"]["spans"]]
    np.testing.assert_allclose(
        e["max"]["R"], np.array(a["max"]["R"]) * [span_fs[0], max(span_fs), span_fs[1]]
    )
    np.testing.assert_allclose(i["max"]["R"], a["max"]["R"])


@pytest.mark.self_weight
def test_fs_on_dead_loads_can_be_switched_off():
    import numpy as np

    m = default_model()
    m.distribution.enabled = m.distribution.apply = True
    m.distribution.girder = "exterior"
    m.load_mode = "dead"
    on = analyse(m)
    m.distribution.fs_dead = False
    off = analyse(m)
    assert max(on["max"]["V"]) > max(off["max"]["V"])
    np.testing.assert_allclose(on["max"]["M"], off["max"]["M"])


def test_ft_summary_shows_shear_fraction_without_fs():
    model = steel_bridge([30, 40, 30], ["roller", "pin", "pin", "roller"])
    model.distribution.enabled = True
    model.distribution.skew = 30
    model.distribution.girder = "exterior"
    zones = D.truck_fraction(model)["zones"]
    assert any(z["Fs"] > 1.001 for z in zones)
    for z in zones:
        assert z["FT_V"] >= z["FT_V_raw"]
    span = next(z for z in zones if z["where"] == "span:1")
    assert span["FT_V"] == pytest.approx(span["FT_V_raw"] * span["Fs"])
    model.distribution.girder = "interior"
    for z in D.truck_fraction(model)["zones"]:
        assert z["FT_V"] == pytest.approx(z["FT_V_raw"])


# --- Slab and voided-slab bridges ---------------------------------------------


def test_slab_ft_hand_calculation():
    r = D.truck_fraction(slab_bridge())
    d = r["derived"]
    assert (d["n"], d["RL"], d["B"], d["Be"]) == (3, 0.8, 12.0, 12.0)
    mu = (10.4 / 3 - 3.3) / 0.6
    m = pick(r, "ULS", "interior", "moment", "+", "span:1")
    assert m["DT"] == pytest.approx(4.50 - 4.5 / 20)
    assert m["lambda"] == pytest.approx(0.15 - 0.30 / 20)
    assert m["FT"] == pytest.approx(12 / (12 * 4.275 * (1 + mu * 0.135)))
    v = pick(r, "ULS", "interior", "shear", "+", "span:1")
    assert v["DT"] == pytest.approx(2.35 + 0.35 * math.sqrt(20)) and v["lambda"] == 0
    f = pick(r, "FLS", "interior", "shear", "+", "span:1")
    assert f["DT"] == pytest.approx(3.20 + 0.10 * 20)  # Table 5.2 (classes A, B)
    fm = pick(r, "FLS", "exterior", "moment", "+", "span:1")
    assert fm["DT"] == pytest.approx(11.0 - 14.5 / math.sqrt(20))
    assert fm["lambda"] == pytest.approx(0.15 - 0.40 / 20)
    # Interior and exterior portions share the tables; no γc / γe.
    assert fm["FT"] == pick(r, "FLS", "interior", "moment", "+", "span:1")["FT"]
    assert d["minimum"] == {
        "ULS": pytest.approx(1.05 * 3 * 0.8 / 12),
        "FLS": pytest.approx(1.05 / 12),
    }


def test_slab_equivalent_width_and_floor():
    wide = D.truck_fraction(slab_bridge(equivalent_width=10.0))
    base = D.truck_fraction(slab_bridge())
    a = pick(wide, "ULS", "interior", "moment", "+", "span:1")
    b = pick(base, "ULS", "interior", "moment", "+", "span:1")
    assert a["FT"] == pytest.approx(b["FT"] * 12 / 10)
    assert wide["derived"]["minimum"]["ULS"] == pytest.approx(1.05 * 3 * 0.8 / 10)
    assert (
        "equivalent_width"
        in D.truck_fraction(slab_bridge(equivalent_width=13.0))["warnings"]
    )
    assert "slab_width" in D.truck_fraction(slab_bridge(slab_width=9.0))["warnings"]


def test_slab_tables_branches():
    le = 16.0
    assert D.slab_moment("ULS", 1, le) == (
        pytest.approx(4.20 - 1 / le),
        pytest.approx(0.15 - 0.3 / le),
    )
    assert D.slab_moment("ULS", 2, le)[0] == pytest.approx(4.15 - 3 / le)
    assert D.slab_moment("ULS", 2, 1.2)[0] == 3.00
    assert D.slab_moment("ULS", 4, le)[0] == pytest.approx(5.10 - 7 / le)
    assert D.slab_moment("FLS", 2, le)[0] == pytest.approx(7.0 - 12 / le)
    assert D.slab_moment("FLS", 5, le)[0] == pytest.approx(
        15.0 - 31 / math.sqrt(le + 4)
    )
    # Classes C and D (Table A5.3.1): n = 2 and 3, more lanes use n = 3.
    assert D.slab_moment("ULS", 2, le, "CD")[0] == pytest.approx(4.35 - 3.15 / le)
    assert D.slab_moment("ULS", 3, le, "CD")[0] == pytest.approx(5.15 - 5.15 / le)
    assert D.slab_moment("ULS", 3, 3, "CD")[0] == 3.55
    assert D.slab_moment("FLS", 5, le, "CD") == D.slab_moment("FLS", 3, le)
    # Shear (Tables 5.2 / A5.3.2).
    assert D.slab_shear("ULS", 2, le, False, 3, "CD")[0] == pytest.approx(
        2.45 + 0.40 * 4
    )
    assert D.slab_shear("ULS", 1, le, True, 3) == (3.60, 0.0)
    assert D.slab_shear("ULS", 2, le, True, 3) == (3.50, 0.0)
    assert D.slab_shear("ULS", 2, le, True, 3, "CD") == (3.70, 0.0)
    assert D.slab_shear("FLS", 3, le, True, 3) == (3.60, 0.0)
    # Voided slab, web lines closer than 2.0 m: DT × (S/2)^0.25.
    assert D.slab_shear("ULS", 2, le, True, 1.0)[0] == pytest.approx(3.50 * 0.5**0.25)


def test_slab_skew_factor_on_exterior_dead_load():
    assert D.slab_skew_factor(30, False) == pytest.approx(
        1 + math.sin(math.radians(50))
    )
    assert D.slab_skew_factor(30, True) == pytest.approx(
        1 + 0.5 * math.sin(math.radians(50))
    )
    assert D.slab_skew_factor(4, False) == 1.0  # sin(−2°) < 0: floor 1.0
    simple = D.truck_fraction(slab_bridge(skew=30))
    cont = D.truck_fraction(slab_bridge(skew=30, lengths=(15.0, 15.0)))
    assert simple["derived"]["spans"][0]["Fs"] == pytest.approx(1.766, abs=1e-3)
    assert cont["derived"]["spans"][0]["Fs"] == pytest.approx(1.383, abs=1e-3)
    # v0.9.5: Fs on the exterior-portion live-load shear too (and dead loads).
    row = pick(simple, "ULS", "exterior", "shear", "+", "span:1")
    assert row["FT_Fs"] == pytest.approx(row["FT"] * 1.766, rel=1e-3)
    inner = pick(simple, "ULS", "interior", "shear", "+", "span:1")
    assert inner["FT_Fs"] == inner["FT"]
    assert pick(simple, "ULS", "exterior", "moment", "+", "span:1")["Fs"] == 1.0
    ext = D.truck_fraction(slab_bridge(skew=30, girder="exterior"))
    assert ext["zones"][0]["FT_V"] == pytest.approx(row["FT_Fs"])
    assert simple["zones"][0]["FT_V"] == pytest.approx(inner["FT"])
    m = slab_bridge(skew=30)
    m.load_mode = "dead"
    m.distribution.apply = True
    m.distribution.girder = "exterior"
    plain = m.model_copy(deep=True)
    plain.distribution.apply = False
    a, e = analyse(plain), analyse(m)
    np.testing.assert_allclose(
        e["max"]["V"], np.array(a["max"]["V"]) * 1.766, rtol=1e-3
    )


# --- Steel grid, aluminum and wood decks --------------------------------------


def test_steel_grid_table():
    for t, state, n, cls, moment, shear in [
        (90, "ULS", 1, "AB", 2.70, 2.30),
        (90, "ULS", 3, "AB", 2.70, 2.30),
        (90, "FLS", 2, "AB", 2.70, 2.40),
        (100, "ULS", 1, "AB", 3.60, 3.0),
        (120, "ULS", 2, "AB", 3.40, 3.0),
        (120, "FLS", 2, "AB", 3.60, 3.0),
        (90, "ULS", 1, "CD", 2.70, 2.30),
        (90, "ULS", 2, "CD", 2.80, 2.50),
        (90, "FLS", 3, "CD", 2.70, 2.40),
        (120, "ULS", 1, "CD", 3.60, 3.0),
        (120, "ULS", 3, "CD", 3.60, 3.15),
        (120, "FLS", 2, "CD", 3.60, 3.0),
    ]:
        for girder in ("interior", "exterior"):
            assert coef("steel_grid", state, girder, "moment", n, 20, 2.5, t, cls) == (
                pytest.approx(moment),
                0.0,
                1.0,
            )
        assert coef("steel_grid", state, "interior", "shear", n, 20, 2.5, t, cls) == (
            pytest.approx(shear),
            0.0,
            1.0,
        )


def test_aluminum_uls_moment():
    dt, lam, gc = coef("aluminum", "ULS", "interior", "moment", 2, 20, 2.0, 0, "AB")
    assert dt == pytest.approx(3.8 - 4.4 / 5)
    assert lam == pytest.approx(0.10 - 0.25 / 20)
    assert gc == 1.0
    # Lower bound 2.55 (short Le).
    assert coef("aluminum", "ULS", "interior", "moment", 2, 3, 2.0, 0, "AB")[
        0
    ] == pytest.approx(max(3.8 - 4.4 / math.sqrt(8), 2.55))
    # Classes C and D: λ = 0 (A5.3.4.3).
    assert coef("aluminum", "ULS", "interior", "moment", 2, 20, 2.0, 0, "CD")[1] == 0


def test_aluminum_shear():
    dt, lam, gc = coef("aluminum", "ULS", "interior", "shear", 2, 16, 1.5, 0, "AB")
    assert dt == pytest.approx(min(3.9 - 3.6 / 4, 3.1))
    assert lam == 0
    assert gc == pytest.approx(0.75**0.25)
    assert coef("aluminum", "ULS", "interior", "shear", 2, 60, 2.0, 0, "AB")[
        0
    ] == pytest.approx(3.1)
    dt, _, gc = coef("aluminum", "FLS", "interior", "shear", 2, 16, 2.5, 0, "AB")
    assert dt == pytest.approx(5.2 - 5.4 / 4)
    assert gc == 1.0


def test_aluminum_fls_moment_gamma_c():
    dt, lam, gc = coef("aluminum", "FLS", "interior", "moment", 2, 20, 2.0, 0, "AB")
    assert dt == pytest.approx(4 - 2.5 / math.sqrt(20))
    assert lam == pytest.approx(0.05)
    assert gc == pytest.approx(1 + 0.9 * (0.3 * 2 - 0.36) * 10 / 40)
    # One lane, short Le, small S: γc = 1.
    assert coef("aluminum", "FLS", "interior", "moment", 1, 20, 2.0, 0, "AB")[2] == 1
    assert coef("aluminum", "FLS", "interior", "moment", 2, 8, 2.0, 0, "AB")[2] == 1
    assert coef("aluminum", "FLS", "interior", "moment", 2, 20, 1.2, 0, "AB")[2] == 1
    # Exterior girder: Table 5.10 covers interior girders only.
    assert coef("aluminum", "FLS", "exterior", "moment", 2, 20, 2.0, 0, "AB")[2] == 1
    # Beyond Table 5.10 (Le > 30 m, S > 3 m): capped values.
    assert coef("aluminum", "FLS", "interior", "moment", 2, 50, 4.0, 0, "AB")[
        2
    ] == pytest.approx(1 + 0.9 * (0.3 * 3 - 0.36) * 20 / 40)


def test_wood_laminated_140_ab():
    c = lambda st, n, le, eff="moment": coef(  # noqa: E731
        "wood_laminated", st, "interior", eff, n, le, 2.5, 140, "AB"
    )
    assert c("ULS", 1, 10) == (pytest.approx(clamp(3.70 - 0.3, 3.0, 3.40)), 0.0, 1.0)
    assert c("ULS", 2, 30)[0] == pytest.approx(clamp(4.40 - 70 / 70, 3.0, 3.40))
    assert c("ULS", 2, 5)[0] == pytest.approx(clamp(4.40 - 70 / 45, 3.0, 3.40))
    assert c("FLS", 2, 10)[0] == pytest.approx(clamp(3.90 - 0.3, 3.40, 3.75))
    assert c("ULS", 3, 10, "shear")[0] == pytest.approx(3.0)


def test_wood_laminated_290_ab():
    c = lambda st, n, le: coef(  # noqa: E731
        "wood_laminated", st, "exterior", "moment", n, le, 2.5, 290, "AB"
    )
    assert c("ULS", 1, 10) == (pytest.approx(3.50), 0.0, 1.0)
    dt, lam, _ = c("ULS", 2, 10)
    assert dt == pytest.approx(clamp(2.90 + 0.4, 3.0, 3.50))
    assert lam == pytest.approx(0.10 - 0.025)
    dt, lam, _ = c("FLS", 2, 10)
    assert dt == pytest.approx(clamp(3.90 - 0.3, 3.40, 3.75))
    assert lam == pytest.approx(0.10 - 0.015)


def test_wood_laminated_interpolation_and_clamp():
    args = ("ULS", "interior", "moment", 2, 10, 2.5)
    a = coef("wood_laminated", *args, 140, "AB")
    b = coef("wood_laminated", *args, 290, "AB")
    m = coef("wood_laminated", *args, 215, "AB")
    assert m[0] == pytest.approx((a[0] + b[0]) / 2)
    assert m[1] == pytest.approx((a[1] + b[1]) / 2)
    assert coef("wood_laminated", *args, 100, "AB") == a
    assert coef("wood_laminated", *args, 400, "AB") == b


def test_wood_laminated_cd():
    c = lambda st, n, le, t, eff="moment": coef(  # noqa: E731
        "wood_laminated", st, "interior", eff, n, le, 2.5, t, "CD"
    )
    assert c("ULS", 2, 30, 140)[0] == pytest.approx(clamp(4.65 - 74 / 70, 3.15, 3.60))
    assert c("ULS", 3, 10, 140, "shear")[0] == pytest.approx(3.15)
    assert c("ULS", 1, 10, 140, "shear")[0] == pytest.approx(3.0)
    dt, lam, _ = c("ULS", 2, 10, 290)
    assert dt == pytest.approx(clamp(3.05 + 0.42, 3.15, 3.70))
    assert lam == pytest.approx(0.10 - 0.025)
    # n above 3 uses the "2 and 3" row.
    assert c("ULS", 4, 10, 290) == c("ULS", 3, 10, 290)


def test_wood_plank():
    for state, n, cls, moment, shear in [
        ("ULS", 1, "AB", 2.40, 2.40),
        ("ULS", 2, "AB", 2.55, 2.55),
        ("FLS", 3, "AB", 2.40, 2.40),
        ("ULS", 1, "CD", 2.40, 2.40),
        ("ULS", 3, "CD", 2.65, 2.65),
        ("FLS", 2, "CD", 2.40, 2.40),
    ]:
        assert coef("wood_plank", state, "interior", "moment", n, 20, 2.5, 0, cls) == (
            pytest.approx(moment),
            0.0,
            1.0,
        )
        assert coef("wood_plank", state, "interior", "shear", n, 20, 2.5, 0, cls)[
            0
        ] == pytest.approx(shear)


def test_lever_rule_inside_and_overhang():
    # B = 9.5, curb face 0.5 m from the deck edge, wheels at 1.1 and 2.9 m,
    # exterior girder at 1.0 m, first interior girder at 3.5 m.
    assert D.lever_exterior(4, 2.5, 1.0, 8.5, 0.6) == pytest.approx(
        0.5 * (1 - 0.1 / 2.5) + 0.5 * (1 - 1.9 / 2.5)
    )
    # Outer wheel on the overhang (outside the exterior girder).
    assert D.lever_exterior(4, 2.5, 1.0, 8.5, 0.2) == pytest.approx(
        0.5 * (1 + 0.3 / 2.5) + 0.5 * (1 - 1.5 / 2.5)
    )
    # Outer wheel 0.4 m outside the exterior girder, second wheel beyond the
    # first interior girder (no contribution).
    assert D.lever_exterior(4, 1.2, 1.0, 5.6, 0.6) == pytest.approx(
        0.5 * (1 + 0.4 / 1.2)
    )


def test_deck_fraction():
    for deck in ["steel_grid", "aluminum", "wood_laminated", "wood_plank"]:
        r = D.truck_fraction(deck_bridge(deck))
        assert r["kind"] == deck
        assert all(row["Fs"] == 1.0 and row["gamma_e"] == 0.0 for row in r["rows"])
        assert all(z["Fs"] == 1.0 for z in r["zones"])
        assert r["derived"]["table"]
        for state in ("ULS", "FLS"):
            (inner,) = rows(r, state=state, girder="interior", effect="shear")
            (outer,) = rows(r, state=state, girder="exterior", effect="shear")
            lever = r["derived"]["lever"]
            assert outer["lever"] == pytest.approx(lever)
            assert outer["FT"] == pytest.approx(max(lever, inner["FT"]))
            assert outer["method"] == ("lever" if lever > inner["FT"] else "interior")
            for row in rows(r, state=state):
                calc = 2.5 / (
                    row["DT"]
                    * row["gamma_c"]
                    * (1 + r["derived"]["mu"] * row["lambda"])
                )
                if not (row["girder"] == "exterior" and row["effect"] == "shear"):
                    assert row["FT"] == pytest.approx(max(calc, row["FT_min"]))


def test_deck_range_warnings():
    assert (
        "wood_thickness"
        in D.truck_fraction(deck_bridge("wood_laminated", deck_thickness=100))[
            "warnings"
        ]
    )
    assert (
        "wood_thickness"
        not in D.truck_fraction(deck_bridge("wood_laminated", deck_thickness=200))[
            "warnings"
        ]
    )
    r = D.truck_fraction(deck_bridge("aluminum", lengths=(60.0,), spacing=3.5))
    assert "alu_range" in r["warnings"]
