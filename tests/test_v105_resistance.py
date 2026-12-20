"""v1.05 resistance: S6-25 Table 10.3 class 3 flanges (250/√Fy), no M− on
simply supported bridges, ω2 of 10.10.2.3 computed on request."""

import json
import math

import numpy as np
import pytest

from quickerbridge.engine import analyse
from quickerbridge.models import Model, Resistance, Span
from quickerbridge.resistance import (
    classes,
    omega2,
    resistance,
    resistance_all,
    simply_supported,
    unbraced_segments,
)
from quickerbridge.section_props import steel_properties

from test_v0997 import example_section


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


def steel_two_span(**kw):
    m = Model(**kw)
    m.sections[0].composite = None
    return Model.model_validate(m.model_dump())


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
    # A 2-span continuous bridge keeps everything.
    m2 = Model.model_validate(Model().model_dump())
    r2 = analyse(m2)
    out2 = resistance_all(m2, r2, Resistance())
    assert out2["has_negative"] is True
    assert "Mr_neg" in out2["rows"] and "r_neg" in out2["summary"]
    d2 = resistance_all(m2, r2, Resistance(), index=5)
    assert "negative" in d2["check"] and "negative" in d2["classes"]
