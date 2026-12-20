"""v1.05: manual axle factor per span and S6-25 14.9.3 controlled speed."""

import json

import numpy as np
import pytest

from quickerbridge.engine import analyse, snapshot, traverse
from quickerbridge.loads import axle_groups, dynamic_factor
from quickerbridge.models import Model, Span
from quickerbridge.projects import SCHEMA_VERSION, create_project, validate_project


def simple_spans(lengths=(12.0, 18.0, 15.0), **kwargs):
    spans = [Span(length=v, simple=True) for v in lengths]
    return Model(spans=spans, supports=["pin"] + ["roller"] * len(spans), **kwargs)


def per_span(model, factors):
    data = model.model_dump()
    data["live"]["axle_per_span"] = True
    data["live"]["axle_factors"] = list(factors)
    return Model.model_validate(data)


def live_only(model):
    data = model.model_dump()
    data["load_mode"] = "live"
    return Model.model_validate(data)


@pytest.mark.parametrize("case", ["truck", "governing"])
def test_per_span_factor_scales_each_simple_span(case):
    base = live_only(simple_spans())
    base.live.case = case
    base = Model.model_validate(base.model_dump())
    factors = [1.0, 1.5, 0.7]
    span_ids = np.asarray(analyse(base)["span_ids"])
    for k, f in enumerate(factors):
        # Single factor f on every span: the reference for span k.
        single = base.model_copy(deep=True)
        single.live.axle_factor = f
        ref = analyse(Model.model_validate(single.model_dump()))
        out = analyse(per_span(base, factors))
        on = span_ids == k
        for sense in ("max", "min"):
            for key in ("M", "V", "D"):
                a = np.asarray(out[sense][key])[on]
                b = np.asarray(ref[sense][key])[on]
                assert a == pytest.approx(b, rel=1e-9, abs=1e-9)


def test_per_span_truck_moment_is_proportional():
    base = live_only(simple_spans())
    base.live.case = "truck"
    base = Model.model_validate(base.model_dump())
    ref = analyse(base)
    factors = [1.2, 0.8, 2.0]
    out = analyse(per_span(base, factors))
    ids = np.asarray(ref["span_ids"])
    expected = np.asarray(ref["max"]["M"]) * np.asarray(factors)[ids]
    assert np.asarray(out["max"]["M"]) == pytest.approx(expected, rel=1e-9, abs=1e-9)
    # Reactions: the larger of the two adjacent spans.
    r = np.asarray(ref["max"]["R"])
    f = [1.2, 1.2, 2.0, 2.0]
    assert np.asarray(out["max"]["R"]) == pytest.approx(r * f, rel=1e-9)


def test_per_span_snapshot_matches_envelope_simple_spans():
    base = live_only(simple_spans())
    base.live.case = "truck"
    model = per_span(Model.model_validate(base.model_dump()), [1.0, 1.7, 0.6])
    out = analyse(model)
    nx = len(out["x"])
    j = int(np.argmax(out["max"]["M"]))
    snap = snapshot(model, out["case_max"][nx + j], nx + j, "max")
    assert snap["M"][j] == pytest.approx(out["max"]["M"][j], rel=1e-6)
    assert abs(snap["equilibrium"]["force"]) < 1e-6
    frames = traverse(model, "forward", 20)["frames"]
    assert len(frames) == 20


def test_per_span_all_equal_matches_single_factor_continuous():
    base = live_only(Model())  # two continuous spans, CL-750-QC, lane case
    single = base.model_copy(deep=True)
    single.live.axle_factor = 1.3
    ref = analyse(Model.model_validate(single.model_dump()))
    out = analyse(per_span(base, [1.3, 1.3]))
    for sense in ("max", "min"):
        for key in ("M", "V", "D", "R"):
            assert np.asarray(out[sense][key]) == pytest.approx(
                np.asarray(ref[sense][key]), rel=1e-9, abs=1e-9
            )


def test_per_span_continuous_sanity():
    base = live_only(Model())
    lo = analyse(per_span(base, [1.0, 1.0]))
    hi = analyse(per_span(base, [1.0, 1.5]))
    ids = np.asarray(lo["span_ids"])
    m_lo, m_hi = np.asarray(lo["max"]["M"]), np.asarray(hi["max"]["M"])
    # Span 1 unchanged, span 2 larger but at most x1.5 (the lane load is not
    # amplified by the axle factor).
    assert m_hi[ids == 0] == pytest.approx(m_lo[ids == 0], rel=1e-9, abs=1e-9)
    pos = (ids == 1) & (m_lo > 1)
    assert np.all(m_hi[pos] > m_lo[pos])
    assert np.all(m_hi[pos] <= 1.5 * m_lo[pos] + 1e-9)


def test_per_span_off_is_unchanged_and_ft_replaces_it():
    base = Model()
    ref = analyse(base)
    data = base.model_dump()
    data["live"]["axle_factors"] = [3.0, 4.0]  # stored but option off
    out = analyse(Model.model_validate(data))
    assert out["max"] == ref["max"] and out["min"] == ref["min"]


def test_axle_factors_follow_span_count():
    data = Model().model_dump()
    data["live"]["axle_factor"] = 1.2
    data["live"]["axle_per_span"] = True
    data["live"]["axle_factors"] = [1.5]
    assert Model.model_validate(data).live.axle_factors == [1.5, 1.2]
    data["live"]["axle_factors"] = [1.5, 1.6, 1.7]
    assert Model.model_validate(data).live.axle_factors == [1.5, 1.6]


def test_old_project_without_new_fields_is_identical():
    model = Model()
    project = create_project(model, "old")
    project["schema_version"] = 18
    for key in ("axle_per_span", "axle_factors", "speed_control", "speed"):
        project["model"]["live"].pop(key)
    loaded = validate_project(json.dumps(project))
    assert loaded["schema_version"] == SCHEMA_VERSION == 19
    again = Model.model_validate(loaded["model"])
    assert not again.live.axle_per_span and not again.live.speed_control
    a, b = analyse(model), analyse(again)
    assert a["max"] == b["max"] and a["min"] == b["min"]


def test_project_round_trip_new_fields():
    model = per_span(Model(), [1.1, 0.9])
    model.live.speed_control = True
    model.live.speed = "le25"
    text = json.dumps(create_project(model, "v105"))
    loaded = Model.model_validate(validate_project(text)["model"])
    assert loaded.live.axle_per_span and loaded.live.axle_factors == [1.1, 0.9]
    assert loaded.live.speed_control and loaded.live.speed == "le25"


def test_dynamic_factor_speed_multiplier():
    assert dynamic_factor([1, 2, 3, 4, 5], speed=0.3) == pytest.approx(1.075)
    assert dynamic_factor([1], speed=0.5) == pytest.approx(1.2)
    assert dynamic_factor([1, 2, 3], vehicle="HL93Truck", speed=0.75) == pytest.approx(
        1 + 0.75 * 0.33
    )
    assert dynamic_factor([1, 2], vehicle="Cooper", speed=0.3) == 1.0
    assert dynamic_factor([1, 2], False, speed=0.3) == 1.0


def test_speed_control_scales_truck_effects():
    base = live_only(simple_spans((30.0,)))
    base.live.vehicle = "CL625"
    base.live.case = "truck"
    base = Model.model_validate(base.model_dump())
    controlled = base.model_copy(deep=True)
    controlled.live.speed_control = True
    controlled.live.speed = "le10"
    controlled = Model.model_validate(controlled.model_dump())
    groups = axle_groups(controlled.live)
    full = next(g for g in groups if len(g["axles"]) == 5)
    assert full["factor"] == pytest.approx(1.075)
    ref, out = analyse(base), analyse(controlled)
    j = int(np.argmax(ref["max"]["M"]))
    nx = len(ref["x"])
    # 30 m span: the full CL-625 governs mid-span M (DLA 0.25).
    assert ref["case_max"][nx + j]["axles"] == [1, 2, 3, 4, 5]
    assert out["case_max"][nx + j]["factor"] == pytest.approx(1.075)
    expected = ref["max"]["M"][j] * 1.075 / 1.25
    assert out["max"]["M"][j] == pytest.approx(expected, rel=1e-6)
    # > 40 km/h: multiplier 1.00, unchanged.
    fast = controlled.model_copy(deep=True)
    fast.live.speed = "gt40"
    assert analyse(fast)["max"] == ref["max"]


def test_speed_control_off_by_default():
    live = Model().live
    assert live.speed_control is False and live.axle_per_span is False


def test_ft_replaces_per_span_factors():
    from tests.test_v09 import live_bridge

    a = live_bridge(True)
    b = per_span(live_bridge(True), [3.0, 0.5, 2.0][: len(a.spans)])
    np.testing.assert_allclose(analyse(a)["max"]["M"], analyse(b)["max"]["M"])


def test_per_span_snapshot_matches_envelope_continuous():
    model = per_span(live_only(Model()), [1.0, 1.4])
    out = analyse(model)
    nx = len(out["x"])
    for j in (int(np.argmax(out["max"]["M"])), int(np.argmin(out["min"]["M"]))):
        for sense, key in (("max", "case_max"), ("min", "case_min")):
            snap = snapshot(model, out[key][nx + j], nx + j, sense)
            assert snap["M"][j] == pytest.approx(out[sense]["M"][j], rel=1e-6)


def test_excel_shows_per_span_factors_and_speed():
    from io import BytesIO

    from openpyxl import load_workbook

    from quickerbridge.exports import excel_bytes

    model = per_span(live_only(simple_spans()), [1.1, 1.2, 1.3])
    model.live.speed_control = True
    model.live.speed = "le40"
    wb = load_workbook(BytesIO(excel_bytes(analyse(model), "fr", model)))
    text = " ".join(
        str(c.value) for ws in wb.worksheets for row in ws.iter_rows() for c in row
    )
    assert "T1 1.1, T2 1.2, T3 1.3" in text
    assert "14.9.3 × 0.75" in text
