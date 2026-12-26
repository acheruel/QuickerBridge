"""Live load capacity factor F (CSA S6, 14.15) and factor U (Table 14.10)."""

import json

import pytest

from quickerbridge.browser import dispatch
from quickerbridge.engine import analyse
from quickerbridge.evaluation import U_TABLE, evaluation_all, moment_u, shear_u
from quickerbridge.models import Model, Resistance, Section, Span
from quickerbridge.resistance import moment_check, resistance

COMPACT = dict(  # class 1 plate girder, stocky web
    depth=900,
    web_thickness=16,
    top_width=400,
    top_thickness=32,
    bottom_width=400,
    bottom_thickness=32,
)
SLENDER = COMPACT | dict(depth=1800, web_thickness=9)


def bridge(section, spans=(20,), **live):
    model = Model(
        spans=[Span(length=length) for length in spans],
        supports=["pin"] + ["roller"] * len(spans),
        sections=[Section(name="G", **section)],
    )
    for key, value in live.items():
        setattr(model.live, key, value)
    return Model.model_validate(model.model_dump())


def test_moment_and_shear_factors_of_a_compact_girder():
    model = bridge(COMPACT)
    result = analyse(model)
    settings = Resistance(unbraced_length=1000)
    r = resistance(model.sections[0], settings)
    out = evaluation_all(model, result, settings)
    assert set(out["summary"]) == {"M", "V"}  # stocky web: no interaction
    for key, capacity in (("M", r["positive"]["Mr"]), ("V", r["shear"]["Vr"])):
        u = {"M": 1.00, "V": 1.02}[key]
        dead, high, low = (result[k][key] for k in ("dead", "max", "min"))
        for i, row in enumerate(out["rows"][key]):
            expected = [
                (u * capacity - sign * dead[i]) / live
                for sign, live in ((1, high[i] - dead[i]), (-1, dead[i] - low[i]))
                if live > 1e-3 and (key == "V" or sign > 0)
            ]
            if row and expected:
                assert row["F"] == pytest.approx(min(expected))
    # Twice the live load: half the factor.
    model.live.factor *= 2
    half = evaluation_all(model, analyse(model), settings)["summary"]
    for key in ("M", "V"):
        assert half[key]["F"] == pytest.approx(out["summary"][key]["F"] / 2)


def test_slender_web_reaches_its_own_resistance():
    # Frd of 10.10.4.4 falls with the moment: at F, D + F L = U Mr(D + F L).
    model = bridge(SLENDER, spans=(30, 30))
    result = analyse(model)
    settings = Resistance(stiffener_spacing=1500, unbraced_length=1000)
    r = resistance(model.sections[0], settings)
    out = evaluation_all(model, result, settings)
    signs = set()
    for row in filter(None, out["rows"]["M"]):
        side = r["positive" if row["sign"] > 0 else "negative"]
        effect = row["D"] + row["F"] * row["L"]
        assert row["category"] == "slender" and row["U"] == 1
        assert moment_check(side, effect)["Mr"] == pytest.approx(effect, rel=1e-6)
        signs.add(row["sign"])
    assert signs == {1, -1}
    # 10.10.5.2 with both effects multiplied by F.
    low = out["summary"]["MV"]
    i, f = low["index"], low["F"]
    dead_m, dead_v = result["dead"]["M"][i], result["dead"]["V"][i]
    m, v = (
        [result["dead"][k][i] + f * (result[e][k][i] - result["dead"][k][i])]
        for k, e in (("M", "min"), ("V", "max"))
    )
    v.append(dead_v + f * (result["min"]["V"][i] - dead_v))
    assert dead_m < 0  # over the pier
    rm = -m[0] / moment_check(r["negative"], -m[0])["Mr"]
    rv = max(map(abs, v)) / (1.03 * r["shear"]["Vr"])
    assert 0.727 * rm + 0.455 * rv == pytest.approx(1, rel=1e-6)


def test_u_of_table_14_10():
    def steel(cls, case, **extra):
        return {"class": cls, "ltb": {"case": case}, **extra}

    assert moment_u("steel", steel(1, "plateau")) == ("plastic", 1.00)
    assert moment_u("steel", steel(3, "plateau")) == ("yield", 1.06)
    assert moment_u("steel", steel(3, "inelastic")) == ("ltb_inelastic", 1.04)
    assert moment_u("steel", steel(3, "elastic")) == ("ltb_elastic", 0.96)
    # Slender web: not in the table, never above 1; the lower value is kept.
    assert moment_u("steel", steel(3, "plateau", frd={"S": 1})) == ("slender", 1.0)
    assert moment_u("steel", steel(3, "elastic", frd={"S": 1}))[1] == 0.96
    assert moment_u("composite", {})[1] == 0.96
    assert shear_u({"case": "a", "tension_field": False})[1] == 1.02
    assert shear_u({"case": "c", "tension_field": True})[1] == 1.03
    assert shear_u({"case": "c", "tension_field": False}) == ("shear_slender", 1.0)
    assert U_TABLE["composite"] == 0.96


def test_imposed_u_and_dead_loads_beyond_the_resistance():
    model = bridge(COMPACT)
    model.dead[0].w = 5000
    result = analyse(model)
    settings = Resistance(unbraced_length=1000, u_moment=0.9, u_shear=0.8)
    out = evaluation_all(model, result, settings)
    assert out["summary"]["M"]["F"] < 0 and out["summary"]["V"]["F"] < 0
    assert {row["U"] for row in out["rows"]["M"] if row} == {0.9}
    assert {row["U"] for row in out["rows"]["V"] if row} == {0.8}


def test_browser_action_and_load_case():
    model = bridge(COMPACT).model_dump()

    def call(action, **data):
        return json.loads(dispatch(json.dumps({"action": action, "data": data})))

    call("analyse", model=model, job="ev")
    out = call("evaluation", job="ev", settings={}, composites=[None])
    assert out["summary"]["M"]["F"] > 0
    model["load_mode"] = "live"
    call("analyse", model=model, job="ev-live")
    with pytest.raises(ValueError, match="evaluation.load_mode"):
        call("evaluation", job="ev-live", settings={})
