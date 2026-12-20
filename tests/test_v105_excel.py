"""v1.05: Excel calculation sheets (raw D and L, factors, Md, Ml, Md + Ml)
and no natural-frequency sheets in the workbook."""

from io import BytesIO

import pytest
from openpyxl import load_workbook

from quickerbridge.engine import analyse
from quickerbridge.exports import excel_bytes
from quickerbridge.models import Model
from tests.test_v09 import bridge
from tests.test_v105_loads import per_span, simple_spans

EFFECTS = {"Calcul M": "M", "Calcul V": "V", "Calcul flèche": "D"}
# Columns after the five station columns (Travée ... Côté).
COLUMNS = [
    "sense",
    "D",
    "L",
    "Lr",
    "aD",
    "aL",
    "k",
    "FT",
    "Md",
    "Ml",
    "total",
    "case",
    "dla",
]


def workbook(result, language="fr"):
    return load_workbook(BytesIO(excel_bytes(result, language)))


def records(sheet, place=5):
    out = []
    for row in sheet.iter_rows(min_row=2, values_only=True):
        item = dict(zip(COLUMNS, row[place:]))
        item["place"] = row[:place]
        out.append(item)
    return out


def factored(**live):
    """Two dead loads with different factors, self-weight, live factors."""
    data = {
        "spans": [{"length": 20}, {"length": 26}, {"length": 20}],
        "supports": ["pin", "roller", "roller", "roller"],
        "dead": [
            {"name": "DC", "w": 12, "factor": 1.25},
            {"name": "DW", "w": 4, "factor": 1.5, "span": 1},
        ],
        "self_weight": {"apply": True, "factor": 1.1},
        "live": {"factor": 1.7, **live},
    }
    return Model.model_validate(data)


def unit_factors(model):
    data = model.model_dump()
    for load in data["dead"]:
        load["factor"] = 1
    data["self_weight"]["factor"] = 1
    data["live"]["factor"] = 1
    data["live"]["axle_factor"] = 1
    data["live"]["axle_factors"] = [1] * len(data["live"]["axle_factors"])
    data["distribution"]["apply"] = False
    return Model.model_validate(data)


def test_column_order_and_headers():
    wb = workbook(analyse(factored()))
    header = [c.value for c in wb["Calcul M"][1]]
    assert header[:6] == [
        "Travée",
        "Station",
        "x (m)",
        "x local (m)",
        "Côté",
        "Enveloppe",
    ]
    assert header[6].startswith("D : M permanent brut, non pondéré (kN·m)")
    assert header[7].startswith("L : M surcharge brute") and "CMD incluse" in header[7]
    assert header[8].startswith("dont Lr")
    assert header[9].startswith("αD") and header[10].startswith("αL")
    assert header[11].startswith("k facteur d’essieu") and header[12] == "FT"
    assert header[13] == "Md = αD·D (kN·m)"
    assert header[14] == "Ml = αL·FT·[k·(L − Lr) + Lr] (kN·m)"
    assert header[15] == "Md + Ml (kN·m)"
    assert header[16] == "Cas déterminant"
    en = workbook(analyse(factored()), "en")
    header = [c.value for c in en["V calculation"][1]]
    assert header[5:8] == [
        "Envelope",
        "D: raw dead V, unfactored (kN)",
        "L: raw live V, unfactored, DLA included (kN)",
    ]
    assert header[13:16] == [
        "Vd = αD·D (kN)",
        "Vl = αL·FT·[k·(L − Lr) + Lr] (kN)",
        "Vd + Vl (kN)",
    ]
    assert "Deflection calculation" in en.sheetnames
    assert "R calculation" in en.sheetnames
    assert wb.sheetnames[:6] == [
        "Stations",
        "Calcul M",
        "Calcul V",
        "Calcul flèche",
        "Réactions",
        "Calcul R",
    ]


def check_identities(wb, result):
    """raw × factors = factored, and Md + Ml = the combined envelope."""
    stations = list(wb["Stations"].iter_rows(min_row=2, values_only=True))
    columns = {"V": (5, 6), "M": (7, 8), "D": (9, 10)}
    for name, effect in EFFECTS.items():
        rows = records(wb[name])
        assert len(rows) == 2 * len(stations)
        for n, row in enumerate(rows):
            assert row["Md"] + row["Ml"] == pytest.approx(row["total"], abs=1e-9)
            station = stations[n // 2]
            assert row["place"] == station[:5]
            expected = station[columns[effect][0 if row["sense"] == "min" else 1]]
            assert row["total"] == pytest.approx(expected, abs=1e-9)
            if row["aD"] is not None:
                assert row["aD"] * row["D"] == pytest.approx(row["Md"], abs=1e-6)
            if row["L"] is not None:
                live = (
                    row["aL"]
                    * row["FT"]
                    * (row["k"] * (row["L"] - row["Lr"]) + row["Lr"])
                )
                assert live == pytest.approx(row["Ml"], rel=1e-9, abs=1e-6)
    for row in records(wb["Calcul R"], place=2):
        support = result["reactions"][row["place"][0] - 1]
        assert row["total"] == pytest.approx(support[row["sense"]], abs=1e-9)
        assert row["Md"] + row["Ml"] == pytest.approx(row["total"], abs=1e-9)


def compare_with_raw(wb, raw, effects=EFFECTS):
    """D and L columns against an analysis with every factor set to 1."""
    index = {
        (round(x, 9), side): i
        for i, (x, side) in enumerate(zip(raw["x"], raw["sides"]))
    }
    sides = {"gauche": "left", "droite": "right"}
    for name, effect in effects.items():
        for row in records(wb[name]):
            i = index[(round(row["place"][2], 9), sides[row["place"][4]])]
            d = raw["dead"][effect][i]
            assert row["D"] == pytest.approx(d, rel=1e-9, abs=1e-6)
            live = raw[row["sense"]][effect][i] - d
            assert row["L"] == pytest.approx(live, rel=1e-7, abs=1e-6)


def test_raw_values_match_an_unfactored_analysis():
    # Lane case only: k scales the axle part, never the UDL, and the
    # governing arrangement is the same with every factor set to 1.
    model = factored(case="lane", axle_factor=1.3)
    result = analyse(model)
    wb = workbook(result)
    check_identities(wb, result)
    compare_with_raw(wb, analyse(unit_factors(model)))
    rows = [r for name in EFFECTS for r in records(wb[name])]
    assert all(r["aL"] == 1.7 and r["k"] == 1.3 for r in rows)
    assert any(r["case"].startswith("voie") and r["Lr"] != 0 for r in rows)
    # Several dead-load factors: αD is the effective factor Md / D at the
    # station (load effects of opposite signs can put it outside 1.1-1.5).
    factors = [r["aD"] for r in records(wb["Calcul M"]) if r["D"]]
    assert len(set(round(f, 6) for f in factors)) > 1


def test_truck_only_axle_factor_is_a_plain_multiplier():
    model = factored(case="truck", axle_factor=0.8)
    result = analyse(model)
    wb = workbook(result)
    check_identities(wb, result)
    compare_with_raw(wb, analyse(unit_factors(model)))
    for row in records(wb["Calcul M"]):
        assert row["Lr"] == 0
        assert row["Ml"] == pytest.approx(1.7 * 0.8 * row["L"], rel=1e-9, abs=1e-6)


@pytest.mark.parametrize("girder", ["interior", "exterior"])
def test_ft_column_and_raw_live_without_ft(girder):
    model = bridge(lengths=(20.0, 24.0), apply=True, girder=girder)
    model.live.factor = 1.7
    model.live.axle_factor = 2.0  # replaced by FT
    result = analyse(model)
    assert result["ft"]
    wb = workbook(result)
    check_identities(wb, result)
    compare_with_raw(wb, analyse(unit_factors(model)))
    zones = result["ft"]["zones"]
    for name, key in (("Calcul M", "FT_M"), ("Calcul V", "FT_V")):
        rows = records(wb[name])
        assert {r["k"] for r in rows} == {1}
        for row in rows:
            x, side = row["place"][2], row["place"][4]
            q = min(max(x + (-1e-9 if side == "gauche" else 1e-9), 0), zones[-1]["x1"])
            zone = next(z for z in zones if z["x0"] - 1e-12 <= q <= z["x1"] + 1e-12)
            assert row["FT"] == pytest.approx(zone[key])
    alpha = wb["Calcul V"].cell(1, 10).value
    assert ("Fs inclus" in alpha) == (girder == "exterior")


def test_per_span_axle_factor_follows_the_span():
    factors = [1.1, 1.5, 0.7]
    model = per_span(simple_spans(), factors)
    model.live.case = "truck"
    model = Model.model_validate(model.model_dump())
    result = analyse(model)
    wb = workbook(result)
    check_identities(wb, result)
    for name in EFFECTS:
        for row in records(wb[name]):
            span = row["place"][0]
            assert row["k"] == pytest.approx(factors[span - 1])
    reactions = {r["place"][0]: r["k"] for r in records(wb["Calcul R"], place=2)}
    assert reactions == pytest.approx({1: 1.1, 2: 1.5, 3: 1.5, 4: 0.7})


def test_pedestrians_and_two_hl93_trucks_are_decomposed():
    ped = Model.model_validate(
        {
            "spans": [{"length": 15}, {"length": 15}],
            "supports": ["pin", "roller", "roller"],
            "live": {"source": "pedestrian", "factor": 1.5},
        }
    )
    result = analyse(ped)
    wb = workbook(result)
    check_identities(wb, result)
    rows = [r for r in records(wb["Calcul M"]) if r["case"] == "piétons"]
    assert rows and all(r["L"] == pytest.approx(r["Lr"]) for r in rows)
    hl93 = Model.model_validate(
        {
            "spans": [{"length": 35}, {"length": 35}],
            "supports": ["roller", "pin", "roller"],
            "live": {
                "vehicle": "HL93Truck",
                "case": "lane",
                "two_trucks": True,
                "factor": 1.4,
                "axle_factor": 0.7,
            },
        }
    )
    result = analyse(hl93)
    wb = workbook(result, "en")
    rows = [r for r in records(wb["M calculation"]) if r["case"].startswith("2 HL-93")]
    assert rows
    for row in rows:
        assert row["Lr"] < 0 and row["dla"] == 1.33
        live = 1.4 * (0.7 * (row["L"] - row["Lr"]) + row["Lr"])
        assert live == pytest.approx(row["Ml"], rel=1e-9)


def test_zero_factor_leaves_raw_live_blank():
    model = factored()
    model.live.factor = 0
    result = analyse(model)
    wb = workbook(result)
    rows = [r for r in records(wb["Calcul M"]) if r["case"] != "aucune surcharge"]
    assert all(r["L"] is None and r["Ml"] == 0 for r in rows)


def test_no_natural_frequency_sheets():
    model = factored()
    model.modal.mass_source = "custom"
    model.modal.mass = 20
    for language in ("fr", "en"):
        wb = workbook(analyse(model), language)
        assert not {"Modes", "Mode shapes", "Formes modales"} & set(wb.sheetnames)
        assert not any("modal" in name.lower() for name in wb.sheetnames)
        meta = dict(
            (row[0], row[1])
            for row in wb["Modèle" if language == "fr" else "Model"].iter_rows(
                values_only=True
            )
        )
        assert not any("Mass" in str(key) for key in meta)
        assert not any(sheet._charts for sheet in wb.worksheets)
