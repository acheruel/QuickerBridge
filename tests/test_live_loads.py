"""Vehicles, lane loads, pedestrians, dynamic allowance and axle factors."""

import json
from pathlib import Path

import numpy as np
import pycba as cba
import pytest

from quickerbridge import engine
from quickerbridge.browser import dispatch
from quickerbridge.engine import analyse, mtq_active, snapshot, traverse
from quickerbridge.loads import (
    axle_groups,
    dynamic_factor,
    lane_parameters,
    vehicle_data,
    vehicle_variants,
)
from quickerbridge.models import DeadLoad, LiveLoad, Model, Section, Span
from quickerbridge.projects import create_project, validate_project


def simple(length=10, **kwargs):
    return Model(spans=[Span(length=length)], supports=["pin", "roller"], **kwargs)


def live_only(model):
    data = model.model_dump()
    data["load_mode"] = "live"
    return Model.model_validate(data)


def simple_spans(lengths=(12.0, 18.0, 15.0), **kwargs):
    spans = [Span(length=v, simple=True) for v in lengths]
    return Model(spans=spans, supports=["pin"] + ["roller"] * len(spans), **kwargs)


def envelope_moments(vehicle, fraction=0.8, case="governing", mtq_auto=False):
    """2 x 34.8 m, steel alone, prismatic S1 (1200, 350x25 / 600x50), live only."""
    model = Model(sections=[Section()], dead=[], load_mode="live")
    model.self_weight.apply = False
    model.live.vehicle = vehicle
    model.live.lane_fraction = fraction
    model.live.case = case
    model.live.mtq_auto = mtq_auto
    model.live.lane_extent = "full"  # v0.9.7 reference values (whole deck)
    result = analyse(model)
    return max(result["max"]["M"]), min(result["min"]["M"])


def mtq_run(auto, fraction=0.8, spans=2, length=34.8):
    model = Model(
        spans=[Span(length=length) for _ in range(spans)],
        supports=["roller"] + ["pin"] * (spans - 1) + ["roller"],
        sections=[Section()],
        dead=[],
        load_mode="live",
    )
    model.self_weight.apply = False
    model.live.case = "lane"
    model.live.mtq_auto = auto
    model.live.lane_fraction = fraction
    model.live.lane_extent = "full"  # v0.9.7 reference values (whole deck)
    return model, analyse(model)


def live_beam(lengths, **live):
    model = Model(
        spans=[Span(length=L) for L in lengths],
        supports=["roller"] + ["pin"] * (len(lengths) - 1) + ["roller"],
        sections=[Section()],
        dead=[],
        load_mode="live",
    )
    model.self_weight.apply = False
    for key, value in live.items():
        setattr(model.live, key, value)
    return model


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


def per_span(model, factors):
    data = model.model_dump()
    data["live"]["axle_per_span"] = True
    data["live"]["axle_factors"] = list(factors)
    return Model.model_validate(data)


# --- Vehicles and dynamic load allowance --------------------------------------


def test_s6_dynamic_groups_exact_original_numbering():
    assert dynamic_factor([4]) == 1.4
    assert dynamic_factor([1, 2]) == 1.3
    assert dynamic_factor([1, 2, 3]) == 1.3
    assert dynamic_factor([3, 4, 5]) == 1.25
    assert dynamic_factor([1, 2, 3, 4, 5]) == 1.25
    assert dynamic_factor([1, 2, 3], False) == 1
    for name in ("CL625", "CL750QC"):
        assert len(axle_groups(LiveLoad(vehicle=name))) == 31


def test_pycba_us_vehicle_definitions_and_factors():
    truck = LiveLoad(vehicle="HL93Truck")
    tandem = LiveLoad(vehicle="HL93Tandem")
    cooper = LiveLoad(vehicle="Cooper", cooper_e=80)
    np.testing.assert_allclose(vehicle_data(truck)[0], [35, 145, 145])
    np.testing.assert_allclose(vehicle_data(tandem)[0], [110, 110])
    np.testing.assert_allclose(
        vehicle_data(cooper)[0],
        cba.VehicleLibrary.US.get_cooper(80).axw,
    )
    variants = vehicle_variants(truck)
    assert len(variants) == 20
    assert variants[0][2]["rear_spacing"] == pytest.approx(4.3)
    assert variants[-1][2]["rear_spacing"] == pytest.approx(9.0)
    assert dynamic_factor([1, 2, 3], vehicle="HL93Truck") == pytest.approx(1.33)
    assert dynamic_factor([1, 2], vehicle="Cooper") == 1
    assert (
        len(axle_groups(truck))
        == len(axle_groups(tandem))
        == len(axle_groups(cooper))
        == 1
    )
    assert lane_parameters(truck) == (9.3, 1.0, "full")
    assert lane_parameters(cooper)[0] == pytest.approx(116.75122309711286)


def test_hl93_full_lane_applies_im_to_axles_only_and_cooper_snapshot_balances():
    base = dict(
        spans=[Span(length=12)],
        supports=["pin", "roller"],
        sections=[Section(kind="ei", EI=20_000_000)],
        load_mode="live",
    )
    dynamic = Model(**(base | {"live": LiveLoad(vehicle="HL93Tandem", case="lane")}))
    nominal = dynamic.model_copy(deep=True)
    nominal.live.dynamic = False
    a, b = analyse(dynamic), analyse(nominal)
    assert max(a["max"]["M"]) > max(b["max"]["M"])
    assert any(
        case["case"] == "lane" and case["factor"] == pytest.approx(1.33)
        for case in a["case_max"]
    )

    cooper = Model(**(base | {"live": LiveLoad(vehicle="Cooper", case="lane")}))
    envelope = analyse(cooper)
    extreme = envelope["extrema"][0]
    view = snapshot(cooper, extreme, extreme["index"], extreme["sense"])
    index = extreme["index"] % len(envelope["x"])
    assert view[extreme["response"]][index] == pytest.approx(extreme["value"], abs=1e-7)
    assert abs(view["equilibrium"]["force"]) < 1e-6
    assert abs(view["equilibrium"]["moment"]) < 1e-4


def test_user_load_factors_and_maintenance_vehicle():
    dead = simple(load_mode="dead", dead=[DeadLoad(w=10, factor=2)])
    assert max(analyse(dead)["max"]["M"]) == pytest.approx(250)

    base = simple(
        length=10.13,
        load_mode="live",
        live=LiveLoad(vehicle="Maintenance", case="truck", direction="both"),
    )
    factored = base.model_copy(deep=True)
    factored.live.factor = 2
    factored.live.axle_factor = 3
    a, b = analyse(base), analyse(factored)
    for sense in ("min", "max"):
        for effect in ("V", "M", "D", "R"):
            np.testing.assert_allclose(b[sense][effect], 6 * np.array(a[sense][effect]))
    np.testing.assert_allclose(vehicle_data(base.live)[0], [24, 56])
    np.testing.assert_allclose(vehicle_data(base.live)[1], [0, 2])
    assert lane_parameters(base.live) == (0, 1, "none")
    assert axle_groups(base.live)[0]["factor"] == 1


def test_two_truck_scope_reconstruction_and_factors():
    m = Model.model_validate(
        {
            "spans": [{"length": 35}, {"length": 35}],
            "supports": ["roller", "pin", "roller"],
            "load_mode": "live",
            "live": {
                "vehicle": "HL93Truck",
                "case": "lane",
                "direction": "forward",
                "two_trucks": True,
                "factor": 1.4,
                "axle_factor": 0.7,
            },
        }
    )
    ordinary = m.model_copy(deep=True)
    ordinary.live.two_trucks = False
    base, r = analyse(ordinary), analyse(m)
    assert r["min"]["M"] != base["min"]["M"]
    for sense in ("min", "max"):
        for effect in ("V", "D"):
            np.testing.assert_array_equal(r[sense][effect], base[sense][effect])
        np.testing.assert_array_equal(
            np.array(r[sense]["R"])[[0, -1]], np.array(base[sense]["R"])[[0, -1]]
        )
    np.testing.assert_array_equal(r["max"]["M"], base["max"]["M"])
    assert r["max"]["R"][1] > base["max"]["R"][1]
    for key in ("min", "max"):
        found = 0
        for i, record in enumerate(r["case_" + key]):
            if record["case"] != "hl93_two_trucks":
                continue
            found += 1
            assert record["gap"] >= 15.24 - 1e-8
            assert record["reduction"] == 0.9 and record["factor"] == 1.33
            snap = snapshot(m, record, i, key)
            flat = np.r_[snap["V"], snap["M"], snap["D"], snap["R"], snap["Mr"]]
            expected = np.r_[
                r[key]["V"], r[key]["M"], r[key]["D"], r[key]["R"], r[key]["Mr"]
            ]
            assert flat[i] == pytest.approx(expected[i], abs=1e-6)
            assert abs(snap["equilibrium"]["force"]) < 1e-7
            assert abs(snap["equilibrium"]["moment"]) < 1e-5
            if found == 2:
                break
        if key == "min":
            assert found
    reopened = validate_project(json.dumps(create_project(m, "HL93")))
    assert reopened["model"]["live"]["two_trucks"]
    # Independent three-moment solution for two equal prismatic spans.
    # A point load P at a metres from the exterior support gives
    # M_pier = -P*a*(L²-a²)/(4L²), R_pier = P*a/L - 2*M_pier/L.
    length = 35.0
    centres = np.arange(0, 2 * length + 0.01, 0.05)
    offsets = np.array([0, 14, 28]) * 0.3048
    x = centres[:, None] - offsets + offsets[-1] / 2
    a = np.minimum(x, 2 * length - x)
    on_bridge = (a >= 0) & (a <= length)
    moments = np.where(on_bridge, a * (length**2 - a**2) / (4 * length**2), 0)
    reactions = np.where(on_bridge, a / length + 2 * moments / length, 0)
    left, right = centres <= length, centres >= length
    valid = centres[right][None, :] - centres[left][:, None] >= 15.24 + offsets[-1]
    weights = np.array([35, 145, 145])
    expected = []
    for effect, lane in (
        (moments, 9.3 * length**2 / 8),
        (reactions, 1.25 * 9.3 * length),
    ):
        truck = effect @ weights
        pairs = truck[left, None] + truck[None, right]
        best = np.max(np.where(valid, pairs, -np.inf))
        expected.append(0.9 * 1.4 * 0.7 * (1.33 * best + lane))
    pier = np.argmin(np.abs(np.array(r["x"]) - length))
    assert -r["min"]["M"][pier] == pytest.approx(expected[0], rel=5e-4)
    assert r["max"]["R"][1] == pytest.approx(expected[1], rel=5e-4)


def test_evaluation_vehicles():
    for vehicle, w in [("CL625", 625)]:
        expected = [0.08 * w, 0.2 * w, 0.2 * w, 0.28 * w, 0.24 * w]
        for level, n, gross in (("1", 5, 1.0), ("2", 4, 0.76), ("3", 3, 0.48)):
            live = LiveLoad(vehicle=vehicle, evaluation=level, road_class="CD")
            weights, offsets = vehicle_data(live)
            np.testing.assert_allclose(weights, expected[:n])
            assert weights.sum() == pytest.approx(gross * w)
            np.testing.assert_allclose(offsets, [0, 3.6, 4.8, 11.4, 18.0][:n])
            assert lane_parameters(live) == (7.0, 0.8, "full")
            assert len(axle_groups(live)) == 2**n - 1
        # CL3-W: the full truck is axles 1-2-3, dynamic allowance 0.30.
        groups = axle_groups(LiveLoad(vehicle=vehicle, evaluation="3"))
        assert next(g for g in groups if g["axles"] == [1, 2, 3])["factor"] == 1.3
        for cls, q in (("A", 9.0), ("B", 8.0), ("D", 7.0), ("CD", 7.0)):
            live = LiveLoad(vehicle=vehicle, evaluation="2", road_class=cls)
            assert lane_parameters(live)[0] == q


def test_evaluation_turns_off_mtq_and_is_ignored_elsewhere():
    m = Model()
    m.live.vehicle = "CL750QC"
    assert mtq_active(m)
    m.live.evaluation = "1"
    m = Model.model_validate(m.model_dump())
    # v0.9.98: no evaluation level for the CL-750-QC: design loads, MTQ on.
    assert m.live.evaluation == "design" and mtq_active(m)
    hl = LiveLoad(vehicle="HL93Truck", evaluation="2")
    assert len(vehicle_data(hl)[0]) == 3  # evaluation only for CL-625 / CL-750-QC


def test_evaluation_level_1_cl625_truck_equals_design():
    def run(level, case="truck"):
        m = Model()
        m.spans = m.spans[:1]
        m.supports = ["pin", "roller"]
        m.live.vehicle = "CL625"
        m.live.case = case
        m.live.evaluation = level
        return analyse(m)

    np.testing.assert_allclose(run("1")["max"]["M"], run("design")["max"]["M"])
    # Lane case, road class A: q = 9 kN/m like the design lane load.
    np.testing.assert_allclose(
        run("1", "lane")["max"]["M"], run("design", "lane")["max"]["M"]
    )
    # Fewer axles, less moment.
    assert (
        max(run("3")["max"]["M"])
        < max(run("2")["max"]["M"])
        < max(run("1")["max"]["M"])
    )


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


# --- Lane loads and MTQ fractions ---------------------------------------------


def test_canadian_lane_is_full_deck_and_standard_grid_is_symmetric():
    # The S6 / MTQ lane UDL always covers the whole bridge (bumper to bumper).
    live = LiveLoad(
        vehicle="CL750QC", case="lane", lane_fraction=0.8, factor=1.5, mtq_auto=False
    )
    assert lane_parameters(live) == (12.6, 0.8, "full")
    model = simple(length=10.13, load_mode="live", live=live)
    result = analyse(model)
    view = snapshot(model, result["extrema"][0], result["extrema"][0]["index"], "max")
    assert view["lane"] == [{"start": 0.0, "end": 10.13, "w": pytest.approx(18.9)}]
    assert all(
        case["case"] != "lane" or not case["axles"] or case["axles"] == [1, 2, 3, 4, 5]
        for case in result["case_min"] + result["case_max"]
    )

    maintenance = simple(
        length=10.13,
        load_mode="live",
        live=LiveLoad(vehicle="Maintenance", case="truck", direction="both"),
    )
    envelope = analyse(maintenance)
    for effect in ("M", "D"):
        np.testing.assert_allclose(
            envelope["max"][effect], envelope["max"][effect][::-1], atol=1e-10
        )


def test_reference_envelopes_of_two_34_8_m_spans():
    for vehicle, fraction, case, positive, negative in [
        ("CL750QC", 0.8, "lane", 4002.0, -3659.4),
        ("CL750QC", 0.63, "lane", 3379.3, -3287.1),
        ("CL750QC", 0.8, "governing", 4578.6, None),  # x1.25 truck
        ("CL750QC", 0.63, "governing", 4578.6, None),
        ("CL625", 0.8, "governing", 3766.6, -2818.2),
    ]:
        m_pos, m_neg = envelope_moments(vehicle, fraction, case)
        assert m_pos == pytest.approx(positive, abs=1.0)
        if negative:
            assert m_neg == pytest.approx(negative, abs=1.0)


def test_mtq_automatic_fraction_by_response():
    model, auto = mtq_run(True)
    _, f80 = mtq_run(False, 0.8)
    _, f63 = mtq_run(False, 0.63)
    assert auto["vehicle"]["mtq_auto"] and not f80["vehicle"]["mtq_auto"]
    x = np.array(auto["x"])
    # v1.03: M+ at 63 % everywhere, near the pier too.
    np.testing.assert_allclose(auto["max"]["M"], f63["max"]["M"], atol=1e-6)
    assert min(auto["min"]["M"]) == pytest.approx(-3659.4, abs=1.0)
    np.testing.assert_allclose(auto["min"]["M"], f80["min"]["M"], atol=1e-6)
    for sense in ("min", "max"):
        np.testing.assert_allclose(auto[sense]["V"], f63[sense]["V"], atol=1e-6)
        np.testing.assert_allclose(auto[sense]["D"], f80[sense]["D"], atol=1e-6)
    for sense in ("min", "max"):
        reaction = lambda r, i: r[sense]["R"][i]  # noqa: E731
        assert reaction(auto, 0) == pytest.approx(reaction(f63, 0))
        assert reaction(auto, 2) == pytest.approx(reaction(f63, 2))
        assert reaction(auto, 1) == pytest.approx(reaction(f80, 1))
    # The records carry the fraction used, and a click reproduces it.
    for e in auto["extrema"]:
        view = snapshot(model, e, e["index"], e["sense"])
        assert abs(view["equilibrium"]["force"]) < 1e-6
        assert view["lane"] == [{"start": 0.0, "end": 69.6, "w": 12.6}]
        if e["response"] == "V":
            assert e["fraction"] == 0.63
        if e["response"] == "M" and e["sense"] == "min":
            assert e["fraction"] == 0.8
    assert auto["case_max"][auto["extrema"][2]["index"]]["fraction"] == 0.63


def test_mtq_single_span_and_hinge_use_63():
    _, auto = mtq_run(True, spans=1, length=30)
    _, f63 = mtq_run(False, 0.63, spans=1, length=30)
    for sense in ("min", "max"):
        for key in "VMDR":
            np.testing.assert_allclose(auto[sense][key], f63[sense][key], atol=1e-6)
    model, _ = mtq_run(True, spans=3, length=30)
    model.spans[1].simple = True
    result = analyse(model)
    nx = len(result["x"])
    # Supports next to the simple span have no deck continuity: 63 %.
    for k in (1, 2):
        assert result["case_max"][3 * nx + k]["fraction"] == 0.63


def test_lane_extent_default_and_ordering():
    assert Model().live.lane_extent == "spans"
    full = analyse(
        live_beam([30, 40, 30], vehicle="CL625", case="lane", lane_extent="full")
    )
    spans = analyse(live_beam([30, 40, 30], vehicle="CL625", case="lane"))
    infl = analyse(
        live_beam([30, 40, 30], vehicle="CL625", case="lane", lane_extent="influence")
    )
    for key in ("V", "M", "D", "R"):
        # Placing the UDL only where it helps can never reduce an extreme.
        assert np.all(np.array(spans["max"][key]) >= np.array(full["max"][key]) - 1e-6)
        assert np.all(np.array(spans["min"][key]) <= np.array(full["min"][key]) + 1e-6)
        # Influence parts: numerical areas (piecewise-linear lines), 1e-4.
        tol = 1e-4 * np.abs(spans["max"][key]).max()
        assert np.all(np.array(infl["max"][key]) >= np.array(spans["max"][key]) - tol)
        assert np.all(np.array(infl["min"][key]) <= np.array(spans["min"][key]) + tol)
    assert max(spans["max"]["M"]) > max(full["max"]["M"]) * 1.05


def test_lane_udl_alone_matches_hand_values():
    # Simple span, lane case: the UDL part at midspan is w L^2 / 8 whatever
    # the extent (the influence line has one sign).
    for extent in ("full", "spans", "influence"):
        r = analyse(
            live_beam(
                [20],
                vehicle="custom",
                case="lane",
                lane_extent=extent,
                weights=[1e-6],
                spacings=[],
                lane_w=10.0,
                lane_fraction=0.8,
                dynamic=False,
            )
        )
        assert max(r["max"]["M"]) == pytest.approx(10 * 20**2 / 8, rel=2e-3)
    # Two equal spans, UDL alone: M+ with one span loaded 0.0957 w L^2 (exact
    # 0.095703), M- with both spans 0.125 w L^2.
    r = analyse(
        live_beam(
            [20, 20],
            vehicle="custom",
            case="lane",
            weights=[1e-6],
            spacings=[],
            lane_w=10.0,
            dynamic=False,
        )
    )
    assert max(r["max"]["M"]) == pytest.approx(0.095703 * 10 * 400, rel=3e-3)
    assert min(r["min"]["M"]) == pytest.approx(-0.125 * 10 * 400, rel=3e-3)


def test_lane_snapshots_reproduce_the_envelope():
    for extent in ["spans", "influence"]:
        model = live_beam(
            [20, 30, 20], vehicle="CL750QC", case="lane", lane_extent=extent
        )
        r = analyse(model)
        nx = len(r["x"])
        for j in range(0, 3 * nx, 5):
            for sense in ("min", "max"):
                record = r["case_" + sense][j]
                if record["case"] == "unloaded":
                    continue
                view = snapshot(model, record, j, sense)
                got = np.r_[view["V"], view["M"], view["D"]][j]
                assert got == pytest.approx(
                    r[sense]["V" if j < nx else "M" if j < 2 * nx else "D"][j % nx],
                    rel=1e-6 if extent == "spans" else 1e-4,
                    abs=1e-6,
                )
                assert abs(view["equilibrium"]["force"]) < 1e-6
                assert abs(view["equilibrium"]["moment"]) < 1e-5


def test_lane_load_stays_on_its_own_structure():
    basis = engine.Basis(two_structures()).build()
    units = basis.span_units()
    x, nx = basis.x, basis.nx
    right = np.flatnonzero(x > 342.001)
    left = np.flatnonzero(x < 341.999)
    for block in range(3):  # V, M, δ
        assert not units[:4][:, block * nx + right].any()
        assert not units[4:][:, block * nx + left].any()
    index = nx + int(np.argmin(np.abs(x - 355.41)))
    for sense in ("max", "min"):
        pieces = engine.lane_pieces(basis, "spans", index, sense)
        assert pieces and all(a >= 342.0 - 1e-9 for a, _, _ in pieces)
    assert engine.lane_pieces(basis, "spans", index, "max") == [
        (342.0, 424.5, 1.0),
        (527.0, 609.5, 1.0),
    ]


def test_browser_manual_position_keeps_selected_canadian_lane_case():
    model = Model(load_mode="live")
    model.live.case = "lane"
    dispatch(
        json.dumps(
            {
                "action": "analyse",
                "data": {"job": "lane-test", "model": model.model_dump()},
            }
        )
    )
    view = json.loads(
        dispatch(
            json.dumps(
                {
                    "action": "snapshot",
                    "data": {
                        "job": "lane-test",
                        "index": 0,
                        "sense": "max",
                        "position": 20,
                        "direction": "forward",
                    },
                }
            )
        )
    )
    assert view["record"]["case"] == "lane"
    assert [axle["load"] for axle in view["axles"]] == [40, 128, 128, 160, 144]
    assert view["lane"] == [{"start": 0.0, "end": 69.6, "w": 12.6}]


# --- Pedestrians --------------------------------------------------------------


def test_pedestrian_load_hand_values():
    # v0.9.97 (S6-25): p = 4.25 (0.5 + √(5/s)) ≤ 4.25 kPa.
    # 20 m: s = 20 m, p = 4.25 (0.5 + 0.5) = 4.25 kPa, 2 m wide: 8.5 kN/m.
    m = live_beam([20], source="pedestrian")
    r = analyse(m)
    assert max(r["max"]["M"]) == pytest.approx(8.5 * 20**2 / 8, rel=1e-6)
    assert r["vehicle"]["weights"] == [] and r["vehicle"]["pedestrian_width"] == 2.0
    # 2 x 30 m: M+ with one span (s = 30), M- with both (s = 60).
    p30, p60 = (4.25 * (0.5 + (5 / s) ** 0.5) for s in (30, 60))
    r = analyse(live_beam([30, 30], source="pedestrian"))
    assert max(r["max"]["M"]) == pytest.approx(0.095703 * 2 * p30 * 900, rel=2e-3)
    assert min(r["min"]["M"]) == pytest.approx(-0.125 * 2 * p60 * 900, rel=1e-6)
    e = next(x for x in r["extrema"] if x["response"] == "M" and x["sense"] == "min")
    assert e["case"] == "pedestrian" and e["spans"] == [1, 2]
    assert e["intensity"] == pytest.approx(p60)


def test_pedestrian_combinations_beat_sign_rule():
    # p depends on s: loading an extra span of the right sign can lower p for
    # the others. Every combination is checked: the envelope is at least the
    # best single-span and all-same-sign arrangements.
    m = live_beam([40, 10, 40], source="pedestrian")
    r = analyse(m)
    nx = len(r["x"])
    for j in range(0, 3 * nx, 7):
        for sense in ("min", "max"):
            record = r["case_" + sense][j]
            if record["case"] != "pedestrian":
                continue
            view = snapshot(m, record, j, sense)
            got = np.r_[view["V"], view["M"], view["D"]][j]
            ref = r[sense]["V" if j < nx else "M" if j < 2 * nx else "D"][j % nx]
            assert got == pytest.approx(ref, rel=1e-9, abs=1e-9)


def test_pedestrian_slab_width_and_bounds():
    m = live_beam([10], source="pedestrian")
    m.sections[0].composite = __import__(
        "quickerbridge.models", fromlist=["CompositeSlab"]
    ).CompositeSlab(effective_width=3000)
    r = analyse(m)
    assert r["vehicle"]["pedestrian_width"] == pytest.approx(3.0)
    assert max(r["max"]["M"]) == pytest.approx(4.25 * 3 * 100 / 8, rel=1e-6)
    m.pedestrian.width_source = "manual"
    m.pedestrian.width = 1500
    assert max(analyse(m)["max"]["M"]) == pytest.approx(4.25 * 1.5 * 100 / 8, rel=1e-6)
    with pytest.raises(ValueError):  # v0.9.97: no editable formula parameters
        Model.model_validate({"pedestrian": {"p_min": 1.6}})


def test_pedestrian_and_maintenance_are_never_added():
    seen = set()
    for length in (12, 40):  # maintenance governs short spans, pedestrians long
        ped = analyse(live_beam([length], source="pedestrian"))
        veh = analyse(live_beam([length], vehicle="Maintenance", case="truck"))
        m = live_beam([length], source="pedestrian")
        m.pedestrian.maintenance = True
        both = analyse(m)
        for key in ("V", "M", "D"):
            np.testing.assert_allclose(
                both["max"][key],
                np.maximum(ped["max"][key], veh["max"][key]),
                atol=1e-9,
            )
            np.testing.assert_allclose(
                both["min"][key],
                np.minimum(ped["min"][key], veh["min"][key]),
                atol=1e-9,
            )
        seen |= {c["case"] for c in both["case_max"]}
        e = next((x for x in both["extrema"] if x["case"] == "truck"), None)
        if e:  # a maintenance extreme reproduces with the maintenance vehicle
            view = snapshot(m, e, e["index"], e["sense"])
            assert sorted(a["load"] for a in view["axles"]) in ([24.0, 56.0], [56.0])
    assert {"pedestrian", "truck"} <= seen


def test_pedestrian_ignores_ft_and_axle_factor():
    m = live_beam([25, 25], source="pedestrian")
    plain = analyse(m)
    m.live.axle_factor = 3.0
    m.distribution.enabled = m.distribution.apply = True
    r = analyse(m)
    np.testing.assert_allclose(r["max"]["M"], plain["max"]["M"])
    assert r["ft"] is None
    m.live.factor = 1.7
    np.testing.assert_allclose(
        analyse(m)["max"]["M"], 1.7 * np.array(plain["max"]["M"]), rtol=1e-9
    )


# --- Axle factor per span -----------------------------------------------------


def test_per_span_factor_scales_each_simple_span():
    for case in ["truck", "governing"]:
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


@pytest.mark.parametrize("factor", [0.55, 1.3])
def test_axle_factor_applies_to_the_lane_load_too(factor):
    # v1.08 correction: the girder takes the factor on axles AND lane load.
    # Closed form for a simple span: envelope of M at midspan and of V at the
    # support, CL-625 lane case (80 % of the truck, no DLA, plus 9 kN/m).
    length, alpha = 24.0, 1.7
    m = Model(
        spans=[Span(length=length)],
        supports=["pin", "roller"],
        load_mode="live",
        live=LiveLoad(vehicle="CL625", case="lane", factor=alpha, axle_factor=factor),
    )
    weights, offsets = np.array([50, 125, 125, 175, 150]), [0, 3.6, 4.8, 11.4, 18]
    best = {"M": 0.0, "V": 0.0}
    for signed in (np.array(offsets), -np.array(offsets)):
        x = np.arange(-20, 45, 0.005)[:, None] + signed
        on = (x >= 0) & (x <= length)
        best["M"] = max(
            best["M"], (np.where(on, np.minimum(x, length - x) / 2, 0) @ weights).max()
        )
        best["V"] = max(best["V"], (np.where(on, 1 - x / length, 0) @ weights).max())
    r = analyse(m)
    middle = int(np.argmin(np.abs(np.array(r["x"]) - length / 2)))
    expected_m = alpha * factor * (0.8 * best["M"] + 9 * length**2 / 8)
    expected_v = alpha * factor * (0.8 * best["V"] + 9 * length / 2)
    assert r["max"]["M"][middle] == pytest.approx(expected_m, rel=1e-3)
    assert max(r["max"]["V"]) == pytest.approx(expected_v, rel=1e-3)
    assert r["reactions"][0]["max"] == pytest.approx(expected_v, rel=1e-3)


def test_axle_factor_scales_every_live_result():
    # One factor f = f times the one-lane live effects: every case, vehicle
    # and view (envelope, position, crossing), as FT does.
    for vehicle in ("CL750QC", "HL93Truck", "Cooper"):
        base = live_only(Model())
        base.live.vehicle, base.live.case = vehicle, "governing"
        base = Model.model_validate(base.model_dump())
        one = base.model_copy(deep=True)
        one.live.axle_factor = 0.6
        a, b = analyse(base), analyse(one)
        for sense in ("min", "max"):
            for key in ("V", "M", "D", "R", "Mr"):
                np.testing.assert_allclose(
                    b[sense][key], 0.6 * np.array(a[sense][key]), atol=1e-9
                )
        nx = len(b["x"])
        j = int(np.argmin(b["min"]["M"]))
        for sense, record in (("min", b["case_min"][nx + j]),):
            snap = snapshot(one, record, nx + j, sense)
            assert snap["M"][j] == pytest.approx(b[sense]["M"][j], rel=1e-9)
            k = [i for i, x in enumerate(snap["plot"]["x"]) if x == b["x"][j]]
            assert min(abs(snap["plot"]["M"][i] - snap["M"][j]) for i in k) < 1e-6
            assert abs(snap["equilibrium"]["force"]) < 1e-6
        fa, fb = (traverse(q, "forward", 12)["frames"] for q in (base, one))
        for p, q in zip(fa, fb):
            assert q["axles"] == p["axles"]  # physical axle loads
            np.testing.assert_allclose(q["M"], 0.6 * np.array(p["M"]), atol=1e-3)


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


def test_per_span_snapshot_matches_envelope_continuous():
    model = per_span(live_only(Model()), [1.0, 1.4])
    out = analyse(model)
    nx = len(out["x"])
    for j in (int(np.argmax(out["max"]["M"])), int(np.argmin(out["min"]["M"]))):
        for sense, key in (("max", "case_max"), ("min", "case_min")):
            snap = snapshot(model, out[key][nx + j], nx + j, sense)
            assert snap["M"][j] == pytest.approx(out[sense]["M"][j], rel=1e-6)


def test_axle_factors_follow_span_count():
    data = Model().model_dump()
    data["live"]["axle_factor"] = 1.2
    data["live"]["axle_per_span"] = True
    data["live"]["axle_factors"] = [1.5]
    assert Model.model_validate(data).live.axle_factors == [1.5, 1.2]
    data["live"]["axle_factors"] = [1.5, 1.6, 1.7]
    assert Model.model_validate(data).live.axle_factors == [1.5, 1.6]


# --- permanent loads on several spans (v1.07) ------------------------------------
def test_dead_load_on_several_spans_equals_one_load_per_span():
    def model(dead):
        return Model(
            spans=[Span(length=length) for length in (10, 14, 14, 8)],
            supports=["pin", "roller", "roller", "roller", "roller"],
            load_mode="dead",
            dead=dead,
        )

    together = model([DeadLoad(w=12, spans=[3, 1, 1], start=0.25, end=0.75)])
    separate = model([DeadLoad(w=12, span=i, start=0.25, end=0.75) for i in (1, 3)])
    assert together.dead[0].spans == [1, 3]
    a, b = analyse(together), analyse(separate)
    for key in ("V", "M", "D"):
        assert np.allclose(a["max"][key], b["max"][key], atol=1e-9)
    assert np.any(np.abs(a["max"]["M"]) > 1)
    with pytest.raises(ValueError, match="load.span"):
        model([DeadLoad(spans=[0, 4])])
    with pytest.raises(ValueError):
        DeadLoad(spans=[])
