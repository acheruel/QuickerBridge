"""CSV and Excel exports from the same immutable result shown in the viewer."""

import csv
from io import BytesIO, StringIO
import json

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.worksheet.table import Table, TableStyleInfo

from .version import APP_VERSION, AUTHOR, RELEASE_DATE


WARNING = {
    "en": "Indicative preliminary values only; not a substitute for detailed design.",
    "fr": "Valeurs préliminaires indicatives seulement; elles ne remplacent pas une conception détaillée.",
}
HEADERS = {
    "en": [
        "Span",
        "Station",
        "x (m)",
        "Local x (m)",
        "Side",
        "V min (kN)",
        "V max (kN)",
        "M min (kN·m)",
        "M max (kN·m)",
        "Deflection min (mm, down +)",
        "Deflection max (mm, down +)",
        "R min (kN, up +)",
        "R max (kN, up +)",
    ],
    "fr": [
        "Travée",
        "Station",
        "x (m)",
        "x local (m)",
        "Côté",
        "V min (kN)",
        "V max (kN)",
        "M min (kN·m)",
        "M max (kN·m)",
        "Flèche min (mm, bas +)",
        "Flèche max (mm, bas +)",
        "R min (kN, haut +)",
        "R max (kN, haut +)",
    ],
}
THERMAL_HEADERS = {
    "en": [
        "Span",
        "Station",
        "x (m)",
        "Local x (m)",
        "Side",
        "V (kN)",
        "M (kN·m)",
        "Deflection (mm, down +)",
        "R (kN, up +)",
    ],
    "fr": [
        "Travée",
        "Station",
        "x (m)",
        "x local (m)",
        "Côté",
        "V (kN)",
        "M (kN·m)",
        "Flèche (mm, bas +)",
        "R (kN, haut +)",
    ],
}


def le_rule(rule: str, fr: bool) -> str:
    """v1.04: Le entered by hand reads \"manuel\" / \"manual\"."""
    return ("manuel" if fr else "manual") if rule == "manual" else rule


def rows(result, language):
    seen = set()
    for row in result["table"]:
        values = list(row.values())
        if language == "fr":
            values[4] = {"left": "gauche", "right": "droite"}[values[4]]
        reaction = next(
            (r for r in result["reactions"] if abs(r["x"] - row["x"]) < 1e-8), None
        )
        if reaction and reaction["support"] not in seen:
            values.extend([reaction["min"], reaction["max"]])
            seen.add(reaction["support"])
        else:
            values.extend([None, None])
        yield values


def single_case(result):
    """One value per effect: imposed deformation or permanent loads alone."""
    return (
        result.get("kind") == "thermal"
        or result.get("model", {}).get("load_mode") == "dead"
    )


def thermal_rows(result, language):
    """Rows of a single-case result (no min/max envelope)."""
    seen = set()
    for row in result["table"]:
        values = [
            row[key] if key in row else row[key + "_max"]
            for key in ("span", "station", "x", "local_x", "side", "V", "M", "D")
        ]
        if language == "fr":
            values[4] = {"left": "gauche", "right": "droite"}[values[4]]
        reaction = next(
            (r for r in result["reactions"] if abs(r["x"] - row["x"]) < 1e-8), None
        )
        if reaction and reaction["support"] not in seen:
            values.append(reaction.get("value", reaction.get("max")))
            seen.add(reaction["support"])
        else:
            values.append(None)
        yield values


def csv_bytes(result, language="en"):
    stream = StringIO(newline="")
    writer = csv.writer(stream)
    thermal = single_case(result)
    writer.writerow((THERMAL_HEADERS if thermal else HEADERS)[language])
    writer.writerows((thermal_rows if thermal else rows)(result, language))
    return stream.getvalue().encode("utf-8-sig")


def distribution_sheet(wb, model, language):
    """S6-25 truck load fraction FT (slab-on-girder) as one flat table."""
    from .distribution import truck_fraction

    fr = language == "fr"
    data = truck_fraction(model)
    sheet = wb.create_sheet("Facteur d'essieu FT" if fr else "Truck fraction FT")
    sheet.append(
        [
            "État limite" if fr else "Limit state",
            "Poutre" if fr else "Girder",
            "Effet" if fr else "Effect",
            "Signe" if fr else "Sign",
            "Lieu" if fr else "Location",
            "Le (m)",
            "Règle Le" if fr else "Le rule",
            "DT (m)",
            "λ",
            "γc",
            "γe",
            "FT calculé" if fr else "FT computed",
            "FT min",
            "FT",
            "Fs",
            "FT × Fs",
        ]
    )
    names = {
        "ULS": "ÉLUL / ÉLUT1" if fr else "ULS / SLS1",
        "FLS": "ÉLF / ÉLUT2" if fr else "FLS / SLS2",
        "interior": "intérieure" if fr else "interior",
        "exterior": "extérieure" if fr else "exterior",
        "moment": "moment",
        "shear": "cisaillement" if fr else "shear",
    }
    for r in data["rows"]:
        kind, number = r["where"].split(":")
        where = (
            f"{'Travée' if fr else 'Span'} {number}"
            if kind == "span"
            else f"{'Appui' if fr else 'Support'} {number}"
        )
        sheet.append(
            [
                names[r["state"]],
                names[r["girder"]],
                names[r["effect"]],
                ("positif" if fr else "positive")
                if r["sign"] == "+"
                else ("négatif" if fr else "negative"),
                where,
                r["Le"],
                le_rule(r["Le_rule"], fr),
                r["DT"],
                r["lambda"],
                r["gamma_c"],
                r["gamma_e"],
                r["FT_calc"],
                r["FT_min"],
                r["FT"],
                r["Fs"],
                r["FT_Fs"],
            ]
        )
    d = data["derived"]
    inputs = data["inputs"]
    sheet.append([])
    if "Be" in d:  # slab or voided slab: effects per metre of width
        items = [
            ("Type", inputs["bridge_type"]),
            ("B (m)", d["B"]),
            ("Be (m)", d["Be"]),
        ]
        if inputs["bridge_type"] == "voided_slab":
            items.append(("S (m)", inputs["spacing"]))
        items.append(
            ("Unité / Unit", "par mètre de largeur" if fr else "per metre of width")
        )
    else:
        items = [
            ("N", inputs["girders"]),
            ("S (m)", inputs["spacing"]),
            ("Sc (m)", inputs["overhang"]),
            ("B (m)", d["B"]),
        ]
        if "DVE" in d:
            items.append(("DVE (m)", d["DVE"]))
    if "deck" in d:  # v1.01: grid, aluminum or wood deck on steel girders
        decks = {
            "steel_grid": "grille d’acier" if fr else "steel grid",
            "aluminum": "aluminium" if fr else "aluminum",
            "wood_laminated": "bois lamellé transversal"
            if fr
            else "transversely laminated wood",
            "wood_plank": "bois en madriers" if fr else "wood plank",
        }
        items += [
            ("Tablier / Deck", decks[d["deck"]]),
            ("Tableaux S6 / S6 tables", d["table"]),
        ]
        if d["deck"] in ("steel_grid", "wood_laminated"):
            items.append(
                (
                    "Épaisseur du tablier (mm)" if fr else "Deck thickness (mm)",
                    d["thickness"],
                )
            )
        items += [
            (
                "Distance roue–bord (m)" if fr else "Wheel–curb distance (m)",
                inputs["wheel_edge"],
            ),
            (
                "Roues levier (m du bord)" if fr else "Lever wheels (m from edge)",
                " / ".join(f"{x:.3f}" for x in d["wheels"]),
            ),
            (
                "V poutre ext. : levier R" if fr else "Exterior V: lever R",
                d["lever"],
            ),
        ]
    items += [
        ("Wc (m)", inputs["carriageway"]),
        ("ψ (°)", inputs["skew"]),
        ("n", d["n"]),
        ("RL", d["RL"]),
        ("We (m)", d["We"]),
        ("μ", d["mu"]),
    ]
    # v0.9.6: every parameter of the simplified method used.
    items += [
        ("Classe de route" if fr else "Road class", inputs["road_class"]),
        ("Poutre choisie" if fr else "Selected girder", names[inputs["girder"]]),
        (
            "État limite choisi" if fr else "Selected limit state",
            names[inputs["state"]],
        ),
        (
            "FT appliqué aux enveloppes" if fr else "FT applied to the envelopes",
            ("oui" if fr else "yes") if inputs["apply"] else ("non" if fr else "no"),
        ),
        ("Bordure / Curb (m)", d.get("curb")),
        ("FT min ÉLUL" if fr else "FT min ULS", d["minimum"]["ULS"]),
        ("FT min ÉLF" if fr else "FT min FLS", d["minimum"]["FLS"]),
        ("h gauche (m)" if fr else "h left (m)", inputs["h_left"]),
        ("h droite (m)" if fr else "h right (m)", inputs["h_right"]),
        (  # v1.04
            "Le aux extrémités fixes" if fr else "Le at fixed ends",
            "C5.7" if inputs.get("le_method") == "frame" else "5.1 d)",
        ),
    ]
    for s in d["spans"]:
        items.append((f"{'Travée' if fr else 'Span'} {s['span']} · L (m)", s["L"]))
        items.append((f"{'Travée' if fr else 'Span'} {s['span']} · Fs", s["Fs"]))
    for z in d["positive"]:
        items.append(
            (
                f"Le M+ {'travée' if fr else 'span'} {z['span']} (m) · {le_rule(z['rule'], fr)}",
                z["Le"],
            )
        )
    for z in d["negative"]:
        items.append(
            (
                f"Le M− {'appui' if fr else 'support'} {z['support']} (m) · {le_rule(z['rule'], fr)}",
                z["Le"],
            )
        )
    for zone in data.get("zones", []):
        if isinstance(zone, dict) and {"FT_M", "FT_V"} <= set(zone):
            where = zone.get("where", "")
            items.append(
                (
                    f"Zone {where} · FT M / FT V",
                    f"{zone['FT_M']:.4f} / {zone['FT_V']:.4f}",
                )
            )
    for label, value in items:
        sheet.append([label, value])


# v1.05: calculation sheets, one per effect. Each envelope value is split into
# the raw dead and live effects, the factors, then the factored Md, Ml and
# their sum (= the combined envelope shown in the app).
CALC_EFFECTS = (
    # key, block index (V, M, D, R), symbol, unit fr, unit en, sheet fr, sheet en
    ("M", 1, "M", "kN·m", "kN·m", "Calcul M", "M calculation"),
    ("V", 0, "V", "kN", "kN", "Calcul V", "V calculation"),
    ("D", 2, "δ", "mm, bas +", "mm, down +", "Calcul flèche", "Deflection calculation"),
    ("R", 3, "R", "kN, haut +", "kN, up +", "Calcul R", "R calculation"),
)
CASE_NAMES = {
    "truck": ("camion", "truck"),
    "lane": ("voie", "lane"),
    "pedestrian": ("piétons", "pedestrians"),
    "hl93_two_trucks": ("2 camions HL-93 × 0,9", "2 HL-93 trucks × 0.9"),
    "unloaded": ("aucune surcharge", "no live load"),
}


def calc_headers(symbol, unit, fr, place, fs=False):
    """Column order: raw D and L, factors, factored effects, sum, case.

    ``fs``: the exterior-girder skew factor Fs multiplies the dead-load
    effect (V and R): it is part of the effective αD."""
    d, l = f"{symbol}d", f"{symbol}l"
    if fr:
        alpha = "αD permanentes (= Md / D" + (", Fs inclus)" if fs else ")")
    else:
        alpha = "αD dead factor (= Md / D" + (", Fs included)" if fs else ")")
    if fr:
        return place + [
            "Enveloppe",
            f"D : {symbol} permanent brut, non pondéré ({unit})",
            f"L : {symbol} surcharge brute, non pondérée, CMD incluse ({unit})",
            f"dont Lr : charge répartie, voie ou piétons ({unit})",
            alpha,
            "αL surcharge",
            "k facteur d’essieu (essieux seulement)",
            "FT",
            f"{d} = αD·D ({unit})",
            f"{l} = αL·FT·[k·(L − Lr) + Lr] ({unit})",
            f"{d} + {l} ({unit})",
            "Cas déterminant",
            "1 + CMD du cas (déjà dans L)",
        ]
    return place + [
        "Envelope",
        f"D: raw dead {symbol}, unfactored ({unit})",
        f"L: raw live {symbol}, unfactored, DLA included ({unit})",
        f"of which Lr: distributed, lane or pedestrians ({unit})",
        alpha,
        "αL live factor",
        "k axle factor (axles only)",
        "FT",
        f"{d} = αD·D ({unit})",
        f"{l} = αL·FT·[k·(L − Lr) + Lr] ({unit})",
        f"{d} + {l} ({unit})",
        "Governing case",
        "1 + DLA of the case (already in L)",
    ]


def decomposition(result):
    """Raw dead and live effects and their factors, response by response.

    Returns ``(rows, notes)`` where ``rows[sense][j]`` holds, for response
    column ``j`` (V, M, D, R, Mr blocks of the engine), the raw dead effect D
    (every permanent-load factor and Fs set to 1), the raw live effect L
    (before αL, the axle factor k and FT; dynamic allowance and lane
    fractions included), its distributed part Lr (lane UDL or pedestrians,
    never amplified by k), the factors and the factored effects. The
    factored values are those of the result itself:
    Md + Ml = the combined envelope, Ml = αL·FT·(k·(L − Lr) + Lr).
    """
    import numpy as np

    from .engine import (
        axle_scale,
        cached_basis,
        dead_scale,
        displayed_axle_factor,
        lane_envelope,
        live_scale,
        structure_key,
        vehicle_model,
    )
    from .loads import lane_parameters
    from .models import Model

    model = Model.model_validate(result["model"])
    basis = cached_basis(structure_key(model))
    count = basis.nresponse

    def flat(values):
        return np.r_[values["V"], values["M"], values["D"], values["R"], values["Mr"]]

    dead = flat(result["dead"])
    raw = np.zeros(count)
    if model.load_mode != "live":
        unit = model.model_copy(deep=True)
        for load in unit.dead:
            load.factor = 1.0
        unit.self_weight.factor = 1.0
        old = basis.model
        basis.model = unit
        try:
            raw = basis.static_dead()[0]
        finally:
            basis.model = old
    factors = {load.factor for load in model.dead if load.w}
    if model.self_weight.apply:
        factors.add(model.self_weight.factor)
    uniform = factors.pop() if len(factors) == 1 else None
    ft = live_scale(model, basis)
    ft = np.ones(count) if ft is None else ft
    k = axle_scale(model, basis)
    k = np.full(count, displayed_axle_factor(model)) if k is None else k
    vm = vehicle_model(model)
    lane = {"min": np.zeros(count), "max": np.zeros(count)}
    if vm is not None:
        lane_w, _, style = lane_parameters(vm.live)
        if vm.live.case != "truck" and style != "none":
            lo, hi = lane_envelope(basis, vm.live.lane_extent)
            lane = {"min": lo * lane_w, "max": hi * lane_w}
    cases = result["case_min"] + result["case_max"]
    two = (
        0.9 * basis.full_lane(9.3)
        if any((c or {}).get("case") == "hl93_two_trucks" for c in cases)
        else None
    )
    alpha_l = model.live.factor
    nx, ns = basis.nx, basis.ns
    blocks = [(0, nx), (nx, 2 * nx), (2 * nx, 3 * nx), (3 * nx, 3 * nx + ns)]
    blocks.append((3 * nx + ns, count))
    scale_of = np.zeros(count)
    for a, b in blocks:
        scale_of[a:b] = np.abs(raw[a:b]).max(initial=0.0)
    rows = {}
    for sense in ("min", "max"):
        combined = flat(result[sense])
        out = []
        for j in range(count):
            record = result["case_" + sense][j] or {"case": "unloaded"}
            case = record.get("case", "unloaded")
            md, ml = float(dead[j]), float(combined[j] - dead[j])
            d = float(raw[j])
            if abs(d) > max(1e-12, 1e-9 * scale_of[j]):
                alpha_d = md / d
            else:
                alpha_d = uniform
            kj = 1.0 if case == "pedestrian" else float(k[j])
            fj = float(ft[j])
            lr = 0.0
            if case == "lane":
                lr = float(lane[sense][j])
            elif case == "hl93_two_trucks" and two is not None:
                lr = float(two[j])
            if case == "unloaded":
                live = 0.0
            elif abs(alpha_l * fj) < 1e-12:
                live = lr = None
            else:
                before = ml / (alpha_l * fj)
                if case == "pedestrian":
                    lr = before
                axles = before - lr
                if abs(kj) > 1e-12:
                    live = axles / kj + lr
                elif not record.get("axles"):
                    live = lr
                else:
                    live = None  # k = 0: the raw axle effect is not recoverable
            out.append(
                {
                    "D": d,
                    "L": live,
                    "Lr": lr,
                    "alpha_d": alpha_d,
                    "alpha_l": alpha_l,
                    "k": kj,
                    "FT": fj,
                    "Md": md,
                    "Ml": ml,
                    "total": float(combined[j]),
                    "case": case,
                    "axles": record.get("axles") or [],
                    "dla": None if case == "unloaded" else record.get("factor"),
                }
            )
        rows[sense] = out
    rows["fs"] = dead_scale(model, basis) is not None
    return rows


def calc_values(item, fr):
    name = CASE_NAMES.get(item["case"], (item["case"], item["case"]))[0 if fr else 1]
    if item["case"] in ("truck", "lane", "hl93_two_trucks") and item["axles"]:
        name += " " + "–".join(map(str, item["axles"]))
    return [
        item["D"],
        item["L"],
        item["Lr"],
        item["alpha_d"],
        item["alpha_l"],
        item["k"],
        item["FT"],
        item["Md"],
        item["Ml"],
        item["total"],
        name,
        item["dla"],
    ]


def calculation_sheets(wb, result, language):
    """One sheet per effect: raw D and L, factors, Md, Ml and Md + Ml."""
    fr = language == "fr"
    rows = decomposition(result)
    nx = len(result["x"])
    index = {
        (round(x, 9), side): i
        for i, (x, side) in enumerate(zip(result["x"], result["sides"]))
    }
    sheets = {}
    for key, block, symbol, unit_fr, unit_en, name_fr, name_en in CALC_EFFECTS:
        if key == "R":
            continue
        sheet = wb.create_sheet(name_fr if fr else name_en)
        sheet.append(
            calc_headers(
                symbol,
                unit_fr if fr else unit_en,
                fr,
                HEADERS[language][:5],
                rows["fs"] and key == "V",
            )
        )
        for station in result["table"]:
            i = index[(round(station["x"], 9), station["side"])]
            side = station["side"]
            if fr:
                side = {"left": "gauche", "right": "droite"}[side]
            place = [
                station["span"],
                station["station"],
                station["x"],
                station["local_x"],
                side,
            ]
            for sense in ("min", "max"):
                sheet.append(
                    place + [sense] + calc_values(rows[sense][block * nx + i], fr)
                )
        sheets[key] = sheet
    return rows, sheets


def reaction_calculation_sheet(wb, result, language, rows):
    fr = language == "fr"
    _, block, symbol, unit_fr, unit_en, name_fr, name_en = CALC_EFFECTS[3]
    sheet = wb.create_sheet(name_fr if fr else name_en)
    place = ["Appui" if fr else "Support", "x (m)"]
    sheet.append(
        calc_headers(symbol, unit_fr if fr else unit_en, fr, place, rows["fs"])
    )
    nx = len(result["x"])
    for i, r in enumerate(result["reactions"]):
        for sense in ("min", "max"):
            sheet.append(
                [r["support"], r["x"], sense] + calc_values(rows[sense][3 * nx + i], fr)
            )
    return sheet


def excel_bytes(result, language="en", model=None, info=None):
    from .models import Model

    model = model or Model.model_validate(result["model"])
    thermal = result.get("kind") == "thermal"
    single = single_case(result)
    wb = Workbook()
    ws = wb.active
    ws.title = "Stations"
    ws.append((THERMAL_HEADERS if single else HEADERS)[language])
    for row in (thermal_rows if single else rows)(result, language):
        ws.append(row)
    calc = {}
    if not single:
        decomposed, calc = calculation_sheets(wb, result, language)
    rx = wb.create_sheet("Réactions" if language == "fr" else "Reactions")
    rx.append(
        [
            "Appui" if language == "fr" else "Support",
            "x (m)",
            "R (kN)" if single else "R min (kN)",
        ]
    )
    if not single:
        rx.cell(1, 4, "R max (kN)")
    fixed = any(r.get("type") in ("fixed", "spring") for r in result["reactions"])
    if fixed:
        # Integral (fixed) abutments also carry a moment reaction, CCW +.
        column = 4 if single else 5
        labels = (
            ["Me (kN·m, anti-horaire +)"] if language == "fr" else ["Me (kN·m, CCW +)"]
        )
        if not single:
            labels = [
                label.replace("Me", name)
                for name in ("Me min", "Me max")
                for label in labels
            ]
        for offset, label in enumerate(labels):
            rx.cell(1, column + offset, label)
        rx.cell(1, column + len(labels), "Type")
    for r in result["reactions"]:
        row = (
            [r["support"], r["x"], r.get("value", r.get("max"))]
            if single
            else [r["support"], r["x"], r["min"], r["max"]]
        )
        if fixed:
            row += (
                [r.get("moment", r.get("moment_max", 0.0))]
                if single
                else [r.get("moment_min", 0.0), r.get("moment_max", 0.0)]
            )
            kind = r.get("type", "")
            if kind == "spring":
                kind = f"spring k={r['k']:,.0f} kN·m/rad ({100 * r['fixity']:.0f}%)"
            row.append(kind)
        rx.append(row)
        split = r.get("split")
        if split:
            # v0.9.8 split pier: one bearing line each side of the deck joint,
            # R left = −V(x⁻), R right = V(x⁺).
            lo, hi = result["min"]["V"], result["max"]["V"]
            i, j = split["left"], split["right"]
            sides = ("gauche", "droite") if language == "fr" else ("left", "right")
            for name, values in (
                (sides[0], [-hi[i], -lo[i]]),
                (sides[1], [lo[j], hi[j]]),
            ):
                extra = [values[1]] if single else values
                if fixed:
                    extra += [""] * (1 if single else 2) + ["split"]
                rx.append([f"{r['support']} {name}", r["x"], *extra])
    if not single:
        calc["R"] = reaction_calculation_sheet(wb, result, language, decomposed)
        cases = wb.create_sheet(
            "Cas déterminants" if language == "fr" else "Governing cases"
        )
        cases.append(
            [
                "x (m)",
                "Side / Côté",
                "Effect / Effet",
                "Min/Max",
                "Value / Valeur",
                "Case / Cas",
                "Axles / Essieux",
                "DLA factor / Facteur CMD",
                "Load factor / Facteur de charge",
                "Axle factor / Facteur d’essieu",
                "Front axle x / x essieu avant (m)",
                "Direction",
            ]
        )
        nx = len(result["x"])
        for effect, offset in (("V", 0), ("M", nx), ("D", 2 * nx)):
            for i, x in enumerate(result["x"]):
                for sense in ("min", "max"):
                    case = result["case_" + sense][offset + i]
                    cases.append(
                        [
                            x,
                            result["sides"][i],
                            effect,
                            sense,
                            result[sense][effect][i],
                            case["case"],
                            (
                                "spans/travées "
                                + ", ".join(map(str, case["spans"]))
                                + f" · s = {case['loaded_length']:.2f} m"
                                + f" · p = {case['intensity']:.3f} kPa"
                                if case["case"] == "pedestrian"
                                else "–".join(map(str, case["axles"]))
                            ),
                            case["factor"],
                            result["model"]["live"].get("factor", 1),
                            (
                                # v1.05: per-span axle factor, by station.
                                result["model"]["live"]["axle_factors"][
                                    result["span_ids"][i]
                                ]
                                if result["model"]["live"].get("axle_per_span")
                                else result["model"]["live"].get("axle_factor", 1)
                            ),
                            case["position"],
                            case["direction"],
                            case.get("reduction", 1.0),
                            case.get("second_position"),
                            case.get("gap"),
                        ]
                    )
        for column, label in enumerate(
            ["Réduction / Reduction", "x₂ (m)", "Entre camions / Clear gap (m)"], 13
        ):
            cases.cell(1, column, label)
        # Range columns preserve the original station/reaction column positions.
        for column, (key, unit) in enumerate(
            (("V", "kN"), ("M", "kN·m"), ("D", "mm")), 14
        ):
            ws.cell(1, column, f"Δ{key} ({unit})")
            for row, station in enumerate(result["table"], 2):
                ws.cell(row, column, station[f"{key}_max"] - station[f"{key}_min"])
    if model.distribution.enabled:
        distribution_sheet(wb, model, language)
    meta = wb.create_sheet("Modèle" if language == "fr" else "Model")
    meta.append(["QuickerBridge", APP_VERSION])
    # v0.9.96: model name and export date (also in the file name).
    info = info or {}
    fr = language == "fr"
    meta.append(["Nom du modèle" if fr else "Model name", info.get("name") or ""])
    meta.append(["Date d’export" if fr else "Export date", info.get("exported") or ""])
    meta.append(["Warning / Avertissement", WARNING[language]])
    meta.append(["Version", f"QuickerBridge {APP_VERSION} · {RELEASE_DATE} · {AUTHOR}"])
    if thermal:
        thermal_input = result["model"]["thermal"]
        imposed = thermal_input.get("imposed", "thermal")
        if imposed == "thermal":
            meta.append(
                [
                    "Load case / Cas",
                    "Thermal gradient only / Gradient thermique seulement",
                ]
            )
            meta.append(["ΔT = Ttop − Tbottom (°C)", thermal_input["delta_T"]])
            meta.append(["α (10⁻⁶/°C)", thermal_input["alpha_micro"]])
            meta.append(
                ["Thermal depth / Hauteur thermique (mm)", thermal_input["depth"]]
            )
        else:
            meta.append(
                [
                    "Load case / Cas",
                    "Slab shrinkage only / Retrait de la dalle seulement"
                    if imposed == "shrinkage"
                    else "Slab creep only / Fluage de la dalle seulement",
                ]
            )
            if imposed == "creep":
                meta.append(["φ", thermal_input["creep_phi"]])
                meta.append(["σc (MPa)", thermal_input["creep_stress"]])
            meta.append(
                [
                    "Slab shortening / Raccourcissement de la dalle (10⁻⁶)",
                    result["meta"].get("slab_strain"),
                ]
            )
            meta.append(
                [
                    "Long-term section / Section à long terme",
                    f"{thermal_input['modular_factor']:g}n",
                ]
            )
        meta.append(
            ["Imposed curvature / Courbure imposée (1/m)", result["meta"]["curvature"]]
        )
    else:
        vehicle = result["model"]["live"]["vehicle"]
        dynamic_reference = (
            "CAN/CSA S6-25 · 3.8.4.5.3"
            if vehicle in ("CL625", "CL750QC")
            else "AASHTO LRFD · 33% on axles"
            if vehicle in ("HL93Truck", "HL93Tandem")
            else "None / Aucun"
            if vehicle in ("Cooper", "Maintenance")
            else "User selection / Choix utilisateur"
        )
        live = result["model"]["live"]
        if (
            live.get("speed_control")
            and live.get("dynamic")
            and vehicle not in ("Cooper", "Maintenance")
        ):
            # v1.05: S6-25 14.9.3 controlled speed.
            speed = {"le10": 0.30, "le25": 0.50, "le40": 0.75, "gt40": 1.00}
            dynamic_reference += f" · S6-25 14.9.3 × {speed[live['speed']]:.2f}"
        meta.append(["Dynamic allowance / CMD", dynamic_reference])
        meta.append(
            [
                "Live factors / Facteurs de surcharge",
                f"load/charge = {result['model']['live'].get('factor', 1)}; "
                "axle/essieu = "
                + (
                    ", ".join(
                        f"T{k + 1} {f:g}" for k, f in enumerate(live["axle_factors"])
                    )
                    if live.get("axle_per_span")
                    else f"{live.get('axle_factor', 1)}"
                ),
            ]
        )
        meta.append(
            [
                "Dead factors / Facteurs permanents",
                "; ".join(
                    f"{load['name']} = {load.get('factor', 1)}"
                    for load in result["model"]["dead"]
                ),
            ]
        )
        self_weight = result["model"].get("self_weight", {})
        meta.append(
            [
                "Girder self-weight / Poids propre des poutres",
                (
                    f"applied/appliqué · steel/acier 77 kN/m³ +{self_weight['steel_increase']} % · "
                    f"NEBT +{self_weight['nebt_increase']} % · factor/facteur = {self_weight['factor']}"
                    if self_weight.get("apply")
                    else "not applied / non appliqué"
                ),
            ]
        )
    if result.get("ft"):
        ft = result["ft"]
        meta.append(
            [
                "FT S6-25 (par zone / per zone)",
                f"{ft['girder']} · {ft['state']} · "
                + "; ".join(
                    f"{z['x0']:.2f}–{z['x1']:.2f} m M×{z['FT_M']:.3f} V×{z['FT_V']:.3f}"
                    for z in ft["zones"]
                )
                + " · whole live load (trucks and lane) / toute la surcharge (camions et voie): "
                "V × FT shear, M and δ × FT moment; R: one lane / une voie; "
                "exterior girder: dead-load V × Fs / poutre ext. : V permanent × Fs",
            ]
        )
    simple = [
        str(i + 1) for i, s in enumerate(result["model"]["spans"]) if s.get("simple")
    ]
    if simple:
        meta.append(
            [
                "Isostatic spans / Travées isostatiques",
                ", ".join(simple)
                + " (moment releases at both ends / rotules aux deux extrémités)",
            ]
        )
    meta.append(
        [
            "Scope / Portée",
            "1-D Euler–Bernoulli; one lane / une voie; gross homogeneous I-section / section en I homogène brute",
        ]
    )
    if not single:
        meta.append(
            [
                "Factors / Facteurs",
                "Code dynamic/lane factors and the user load/axle factors are applied separately.",
            ]
        )
        meta.append(
            [
                "Calculation sheets / Feuilles de calcul",
                "D and L raw (unfactored; L includes the dynamic allowance and the "
                "lane fractions), then αD, αL, k, FT, then Md = αD·D, "
                "Ml = αL·FT·[k·(L − Lr) + Lr] and Md + Ml (= Stations). k and the "
                "DLA act on the axles only, never on the distributed load Lr. / "
                "D et L bruts (non pondérés; L inclut le CMD et les fractions de "
                "voie), puis αD, αL, k, FT, puis Md, Ml et Md + Ml (= Stations). "
                "k et le CMD ne s’appliquent qu’aux essieux, jamais à la charge "
                "répartie Lr.",
            ]
        )
        extent = result["model"]["live"].get("lane_extent", "spans")
        meta.append(
            [
                "Lane / Voie",
                {
                    "full": "Companion UDL over the full bridge length / "
                    "charge répartie sur tout le pont.",
                    "spans": "Companion UDL on the spans that increase each effect "
                    "(S6 C3.8.4.1) / charge répartie sur les travées qui augmentent "
                    "chaque effet.",
                    "influence": "Companion UDL on the parts of each influence line "
                    "that increase the effect (S6 C3.8.4.1) / charge répartie sur les "
                    "parties de la ligne d’influence qui augmentent l’effet.",
                }[extent],
            ]
        )
        if result["model"]["live"].get("source") == "pedestrian":
            ped = result["model"].get("pedestrian", {})
            width = (result.get("vehicle") or {}).get("pedestrian_width")
            meta.append(
                [
                    "Pedestrian load / Charge piétonnière (S6-25 3.8.9)",
                    "p = 4.25 (0.5 + √(5/s)) ≤ 4.25 kPa; "
                    f"width / largeur = {width if width is None else round(width, 3)} m; "
                    "every combination of loaded spans / toutes les combinaisons "
                    "de travées chargées"
                    + (
                        "; or maintenance vehicle, not concomitant / ou véhicule "
                        "d’entretien, non concomitant"
                        if ped.get("maintenance")
                        else ""
                    ),
                ]
            )
        live = result["model"]["live"]
        if vehicle == "CL625" and live.get("evaluation", "design") != "design":
            level = live["evaluation"]
            w = 625
            q = {"A": 9, "B": 8, "CD": 7}[live.get("road_class", "A")]
            meta.append(
                [
                    "Evaluation / Évaluation (S6-25 14.9.1)",
                    f"Level / Niveau {level}: CL{level}-W, W = {w} kN "
                    f"({ {'1': 5, '2': 4, '3': 3}[level]} axles / essieux); "
                    f"lane / voie: 80 % axles + q = {q} kN/m "
                    f"(road class / classe de route "
                    f"{live.get('road_class', 'A').replace('CD', 'C/D')}).",
                ]
            )
        if (
            vehicle == "CL750QC"
            and model.live.mtq_auto
            and (live.get("evaluation", "design") == "design")
        ):
            meta.append(
                [
                    "MTQ automatic fraction / Fraction MTQ automatique",
                    "CL-750-QC lane case, MTQ A2023-05: axles at 63 % for M+ outside the M− zones of the "
                    "supports, V, single span and reactions without deck continuity; 80 % for M−, M+ in the "
                    "M− zones, reactions at continuous piers and deflections.",
                ]
            )
        if vehicle in ("HL93Truck", "HL93Tandem") and model.live.two_trucks:
            meta.append(
                [
                    "HL-93 · 90% · two trucks / deux camions",
                    "Supplementary lane case for M− around interior piers and interior vertical R only; "
                    "90% trucks + full-deck lane; 14 ft axle spacings; ≥50 ft clear headway; "
                    "truck centres in adjacent spans. FHWA-HIF-16-002 Vol.20 §6.2.1.",
                ]
            )
        meta.append(
            [
                "Envelope / Enveloppe",
                "Each station/effect can have a different governing arrangement. Reactions are reported once per support.",
            ]
        )
    meta.append(["PyCBA", result["meta"]["pycba"]])
    if not thermal:
        meta.append(["Travel step / Pas (m)", result["meta"]["travel_step"]])
    meta.append(["Model JSON", json.dumps(model.model_dump(), ensure_ascii=False)])
    for index, sheet in enumerate(wb):
        sheet.freeze_panes = (
            "D2"
            if sheet is ws
            else "D2"
            if sheet is calc.get("R")
            else "G2"
            if sheet in calc.values()
            else "A2"
        )
        sheet.sheet_properties.pageSetUpPr.fitToPage = True
        sheet.page_setup.orientation = "landscape"
        sheet.page_setup.paperSize = sheet.PAPERSIZE_A4
        sheet.page_setup.fitToWidth = 1
        sheet.page_setup.fitToHeight = 0
        sheet.print_title_rows = "1:1"
        sheet.sheet_properties.tabColor = (
            "008378" if sheet in calc.values() else "102D41"
        )
        if sheet is not meta and sheet.max_row > 1:
            table = Table(displayName=f"QBTable{index+1}", ref=sheet.dimensions)
            table.tableStyleInfo = TableStyleInfo(
                name="TableStyleMedium2", showRowStripes=True
            )
            sheet.add_table(table)
        for cell in sheet[1]:
            cell.fill = PatternFill("solid", fgColor="102D41")
            cell.font = Font(name="Arial", size=10, color="FFFFFF", bold=True)
            cell.alignment = Alignment(
                wrap_text=True, vertical="center", horizontal="center"
            )
            cell.border = Border(right=Side(style="thin", color="FFFFFF"))
        sheet.row_dimensions[1].height = 42
        for column in sheet.columns:
            header = str(column[0].value or "")
            sheet.column_dimensions[column[0].column_letter].width = min(
                32, max(14, len(header) * 0.7)
            )
            for cell in column[1:]:
                cell.font = Font(name="Arial", size=10, color="19384B")
                cell.alignment = Alignment(
                    vertical="center",
                    horizontal="right"
                    if isinstance(cell.value, (float, int))
                    else "left",
                )
                if isinstance(cell.value, (float, int)):
                    cell.number_format = "#,##0.000"
                    if header in (
                        "Span",
                        "Travée",
                        "Station",
                        "Support",
                        "Appui",
                    ):
                        cell.number_format = "0"
                    elif "(kN" in header or header.startswith("Δ"):
                        cell.number_format = "#,##0.00"
                if isinstance(cell.value, str) and cell.value.startswith(
                    ("=", "+", "-", "@")
                ):
                    cell.value = "'" + cell.value
        sheet.sheet_view.showGridLines = False
    meta.column_dimensions["A"].width = 36
    meta.column_dimensions["B"].width = 96
    for row in meta.iter_rows(min_row=2):
        row[1].alignment = Alignment(wrap_text=True, vertical="top")
        text = str(row[1].value or "")
        meta.row_dimensions[row[0].row].height = min(
            60, 16 * max(1, (len(text) + 90) // 91)
        )
    buffer = BytesIO()
    wb.save(buffer)
    return buffer.getvalue()
