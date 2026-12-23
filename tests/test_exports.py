"""Excel and CSV exports."""

import csv
import io
import json
from io import BytesIO, StringIO

import pytest
from openpyxl import load_workbook

from quickerbridge import engine
from quickerbridge.browser import dispatch
from quickerbridge.engine import analyse
from quickerbridge.exports import csv_bytes, excel_bytes
from quickerbridge.models import (
    DeadLoad,
    Model,
    Section,
    Span,
    ThermalLoad,
    default_model,
)
from quickerbridge.thermal import analyse_thermal


def thermal_model(spans=(10,), **thermal):
    return Model(
        spans=[Span(length=length) for length in spans],
        supports=["pin"] + ["roller"] * len(spans),
        sections=[Section(kind="ei", EI=180_000)],
        load_mode="thermal",
        thermal=ThermalLoad(**({"depth": 1800, "depth_source": "manual"} | thermal)),
    )


EI = 2.0e6  # kN m²


def beam(spans, supports, mode="dead", w=10.0, **kwargs):
    return Model(
        spans=[Span(length=length) for length in spans],
        supports=supports,
        sections=[Section(kind="ei", EI=EI)],
        dead=[DeadLoad(w=w)],
        load_mode=mode,
        **kwargs,
    )


L = 20.0

W = 10.0


def spring_beam(supports, springs, spans=(L,), mode="dead"):
    return Model(
        spans=[Span(length=s) for s in spans],
        supports=supports,
        support_springs=springs,
        sections=[Section(kind="ei", EI=EI)],
        dead=[DeadLoad(w=W)],
        load_mode=mode,
    )


def six_spans(split=None, **live):
    m = default_model().model_dump()
    lengths = [18, 35, 45, 35, 18, 18]
    m["spans"] = [
        {"length": length, "section": 0, "zones": [], "simple": i == 0}
        for i, length in enumerate(lengths)
    ]
    m["nonprismatic"] = False
    m["supports"] = ["roller"] * 7
    if split is not None:
        m["supports"][split] = "split"
    m["live"].update(live)
    return Model.model_validate(m)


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


def pick(result, state, girder, effect, sign, where):
    (row,) = [
        r
        for r in result["rows"]
        if (r["state"], r["girder"], r["effect"], r["sign"], r["where"])
        == (state, girder, effect, sign, where)
    ]
    return row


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


def frame(supports, lengths=(20, 30, 20), **distribution):
    return Model.model_validate(
        {
            "spans": [{"length": length} for length in lengths],
            "supports": supports,
            "support_springs": [1e6 if s == "spring" else 0 for s in supports],
            "distribution": {"enabled": True, **distribution},
        }
    )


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


def workbook(result, language="fr"):
    return load_workbook(BytesIO(excel_bytes(result, language)))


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


def records(sheet, place=5):
    out = []
    for row in sheet.iter_rows(min_row=2, values_only=True):
        item = dict(zip(COLUMNS, row[place:]))
        item["place"] = row[:place]
        out.append(item)
    return out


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


def per_span(model, factors):
    data = model.model_dump()
    data["live"]["axle_per_span"] = True
    data["live"]["axle_factors"] = list(factors)
    return Model.model_validate(data)


def simple_spans(lengths=(12.0, 18.0, 15.0), **kwargs):
    spans = [Span(length=v, simple=True) for v in lengths]
    return Model(spans=spans, supports=["pin"] + ["roller"] * len(spans), **kwargs)


def live_only(model):
    data = model.model_dump()
    data["load_mode"] = "live"
    return Model.model_validate(data)


def test_exports_consistent_reactions_once_and_french():
    r = analyse(Model(spans=[Span(length=30), Span(length=30)], load_mode="dead"))
    data = list(csv.reader(StringIO(csv_bytes(r, "fr").decode("utf-8-sig"))))
    assert data[0][0] == "Travée"
    assert len(data) == 23
    assert sum(bool(row[-1]) for row in data[1:]) == 3
    wb = load_workbook(BytesIO(excel_bytes(r, "fr")))
    assert "Réactions" in wb.sheetnames
    # Permanent loads alone: one R column (v0.9.7, no min/max duplication).
    assert wb["Réactions"]["C3"].value == pytest.approx(375)
    assert wb["Réactions"]["D1"].value is None
    assert wb["Stations"].max_row == 23


def test_thermal_workbook_is_one_case_with_input_metadata():
    workbook = load_workbook(BytesIO(excel_bytes(analyse(thermal_model()), "fr")))
    assert workbook.sheetnames == [
        "Stations",
        "Réactions",
        "Modèle",
    ]
    assert workbook["Stations"]["F1"].value == "V (kN)"
    assert workbook["Réactions"]["C1"].value == "R (kN)"
    metadata = dict(workbook["Modèle"].iter_rows(values_only=True))
    from quickerbridge.version import APP_VERSION

    assert metadata["QuickerBridge"] == APP_VERSION
    assert metadata["ΔT = Ttop − Tbottom (°C)"] == 15


def test_excel_reports_moment_reactions_for_integral_abutments():
    r = analyse(beam([20], ["fixed", "roller"]))
    wb = load_workbook(BytesIO(excel_bytes(r, "en")))
    sheet = wb["Reactions"]
    header = [c.value for c in sheet[1]]
    # v0.9.98: fixed-end moment "Me" (Mr is the moment resistance).
    assert "Me (kN·m, CCW +)" in header and "Type" in header  # dead only
    assert sheet.cell(2, header.index("Type") + 1).value == "fixed"
    thermal = analyse_thermal(
        Model(
            spans=[Span(length=10)],
            supports=["fixed", "fixed"],
            load_mode="thermal",
        )
    )
    wb = load_workbook(BytesIO(excel_bytes(thermal, "fr")))
    assert "Me (kN·m, anti-horaire +)" in [c.value for c in wb["Réactions"][1]]


def test_excel_lists_spring_stiffness():
    r = analyse(spring_beam(["spring", "roller"], [4.5e5, 0]))
    wb = load_workbook(BytesIO(excel_bytes(r, "en")))
    sheet = wb["Reactions"]
    header = [c.value for c in sheet[1]]
    kind = sheet.cell(2, header.index("Type") + 1).value
    assert "spring" in kind and "450000" in kind.replace(",", "")


@pytest.mark.self_weight
def test_split_pier_in_thermal_modal_and_excel():
    m = six_spans(split=4)
    m.load_mode = "thermal"
    thermal = engine.analyse(m)
    assert thermal["reactions"][4]["split"]
    from quickerbridge.modal import analyse_modal

    assert analyse_modal(m)["modes"]
    pytest.importorskip("openpyxl")
    from io import BytesIO

    from openpyxl import load_workbook
    from quickerbridge.exports import excel_bytes

    m.load_mode = "both"
    wb = load_workbook(BytesIO(excel_bytes(engine.analyse(m), "fr")))
    rows = [r[0] for r in wb["Réactions"].iter_rows(values_only=True)]
    assert "5 gauche" in rows and "5 droite" in rows


def test_excel_carries_name_date_and_version():
    from openpyxl import load_workbook
    from quickerbridge.version import APP_VERSION

    m = live_beam([20], source="pedestrian")
    r = analyse(m)
    wb = load_workbook(
        io.BytesIO(
            excel_bytes(r, "fr", m, {"name": "Pont X", "exported": "2026-10-04 12:00"})
        )
    )
    rows = [tuple(c.value for c in row) for row in wb["Modèle"].iter_rows()]
    assert ("QuickerBridge", APP_VERSION) in rows
    assert ("Nom du modèle", "Pont X") in rows
    assert ("Date d’export", "2026-10-04 12:00") in rows
    gov = [row for row in wb["Cas déterminants"].iter_rows(values_only=True)]
    assert any(str(row[6]).startswith("spans/travées 1") for row in gov[1:])


# --- Truck fraction sheet -----------------------------------------------------


def test_browser_action_and_excel_sheet():
    m = bridge()
    out = json.loads(
        dispatch(
            json.dumps({"action": "axle_factor", "data": {"model": m.model_dump()}})
        )
    )
    assert len(out["zones"]) == 3
    assert pick(out, "ULS", "interior", "moment", "+", "span:1")["FT"] == pytest.approx(
        0.912, abs=0.001
    )
    wb = load_workbook(BytesIO(excel_bytes(analyse(m), "fr", m)))
    sheet = wb["Facteur d'essieu FT"]
    assert sheet.max_row > 20 and sheet["N1"].value == "FT"


@pytest.mark.self_weight
def test_excel_ft_sheet_lists_every_parameter():
    openpyxl = pytest.importorskip("openpyxl")
    from quickerbridge.exports import excel_bytes

    m = default_model()
    m.distribution.enabled = True
    data = excel_bytes(analyse(m), "fr", m)
    wb = openpyxl.load_workbook(io.BytesIO(data))
    sheet = wb["Facteur d'essieu FT"]
    labels = [row[0].value for row in sheet.iter_rows() if row[0].value]
    for expected in (
        "Classe de route",
        "Poutre choisie",
        "FT min ÉLUL",
        "N",
        "DVE (m)",
        "μ",
    ):
        assert expected in labels
    assert any(str(x).startswith("Le M+ travée 1") for x in labels)
    assert any(str(x).startswith("Le M− appui 2") for x in labels)
    assert any(str(x).startswith("Travée 2 · Fs") for x in labels)


def test_slab_excel_sheet():
    m = slab_bridge(lengths=(15.0, 15.0))
    wb = load_workbook(BytesIO(excel_bytes(analyse(m), "en", m)))
    values = [c.value for c in wb["Truck fraction FT"]["A"]]
    assert "Be (m)" in values and "DVE (m)" not in values


def test_deck_analysis_and_excel():
    m = deck_bridge("wood_laminated", deck_thickness=215, apply=True, girder="exterior")
    result = analyse(m)
    assert result["ft"]["zones"]
    assert all(z["Fs"] == 1.0 for z in result["ft"]["zones"])
    book = load_workbook(BytesIO(excel_bytes(result, "en", model=m)))
    text = " ".join(
        str(c.value)
        for ws in book.worksheets
        for row in ws.iter_rows()
        for c in row
        if c.value is not None
    )
    assert "215" in text and "0.6" in text.replace(",", ".")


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


# --- Calculation sheets -------------------------------------------------------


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


def test_ft_column_and_raw_live_without_ft():
    for girder in ["interior", "exterior"]:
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
                q = min(
                    max(x + (-1e-9 if side == "gauche" else 1e-9), 0), zones[-1]["x1"]
                )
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
