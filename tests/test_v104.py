"""v1.04: Le of rigid frames and integral bridges (S6-25 Figure C5.7) and Le
entered by hand for every sub-part, for all bridge types of the FT window."""

import json
from pathlib import Path

import pytest

from quickerbridge import distribution as D
from quickerbridge.models import Model
from quickerbridge.projects import SCHEMA_VERSION, validate_project

ROOT = Path(__file__).resolve().parents[1]


def frame(supports, lengths=(20, 30, 20), **distribution):
    return Model.model_validate(
        {
            "spans": [{"length": length} for length in lengths],
            "supports": supports,
            "support_springs": [1e6 if s == "spring" else 0 for s in supports],
            "distribution": {"enabled": True, **distribution},
        }
    )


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


def test_integral_default_is_unchanged():
    """Projects of 1.03 and earlier keep Figure 5.1 d) (0.6 L, 0.25)."""
    m = frame(["fixed", "roller", "roller", "spring"])
    assert m.distribution.le_method == "integral"
    pos, neg = D.effective_spans(m, 2.5, 4.0)
    assert [p[1] for p in pos] == [12, 15, 12]
    assert [round(n[1], 6) for n in neg] == [5.5, 12.5, 12.5, 7.0]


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


def test_frame_choice_without_fixed_ends_changes_nothing():
    a = frame(["pin", "roller", "roller", "roller"], le_method="frame")
    b = frame(["pin", "roller", "roller", "roller"])
    assert D.effective_spans(a, 3, 3) == D.effective_spans(b, 3, 3)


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


@pytest.mark.parametrize("bridge_type", ["slab", "voided_slab", "steel_grid"])
def test_manual_le_and_frame_apply_to_every_bridge_type(bridge_type):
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


@pytest.mark.parametrize(
    "override", [{"pier:2": 10.0}, {"span:0": 10.0}, {"span:1": 0.0}, {"span:1": 500}]
)
def test_bad_overrides_are_rejected(override):
    with pytest.raises(ValueError):
        frame(["pin", "roller", "roller", "roller"], le_override=override)


def test_schema_18_and_older_projects_open_unchanged():
    assert SCHEMA_VERSION >= 18  # 19 in v1.05
    path = ROOT / "examples" / "example-integral-steel.quickerbridge.json"
    raw = json.loads(path.read_text(encoding="utf-8"))
    raw["schema_version"] = 17
    raw["model"]["distribution"].pop("le_method", None)
    raw["model"]["distribution"].pop("le_override", None)
    model = Model.model_validate(validate_project(json.dumps(raw))["model"])
    assert model.distribution.le_method == "integral"
    assert model.distribution.le_override == {}


def test_excel_names_manual_le():
    from openpyxl import load_workbook
    from io import BytesIO

    from quickerbridge.engine import analyse
    from quickerbridge.exports import excel_bytes

    m = frame(
        ["fixed", "roller", "roller", "fixed"],
        le_method="frame",
        le_override={"span:1": 14.0},
    )
    m.load_mode = "live"
    wb = load_workbook(BytesIO(excel_bytes(analyse(m), "fr", m)))
    text = " ".join(
        str(c.value) for row in wb["Facteur d'essieu FT"].iter_rows() for c in row
    )
    assert "manuel" in text and "C5.7" in text


def test_ft_window_offers_the_frame_choice_in_both_languages():
    js = (ROOT / "dist" / "axle.js").read_text(encoding="utf-8")
    assert "distribution.le_method" in js and "function axleLeGrid()" in js
    for key in ("leFrame:", "leManualTitle:", "leManualHelp:", "leFrameHint:"):
        assert js.count(key) == 2  # FR and EN


def test_manual_le_keeps_the_skew_factor_of_a_simple_slab_span():
    """Review v1.04: Fs of a simple span does not change with a manual Le."""
    base = dict(bridge_type="slab", skew=30)
    a = frame(["pin", "roller"], lengths=(20,), **base)
    b = frame(["pin", "roller"], lengths=(20,), le_override={"span:1": 20.0}, **base)
    fa = [z["Fs"] for z in D.truck_fraction(a)["zones"]]
    fb = [z["Fs"] for z in D.truck_fraction(b)["zones"]]
    assert fa == fb
