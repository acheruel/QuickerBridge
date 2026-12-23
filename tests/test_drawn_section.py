"""Section designer (v1.06): closed forms, sectionproperties and drawings."""

import json
import math
from pathlib import Path
import shutil
import subprocess

import numpy as np
import pytest

from quickerbridge.browser import dispatch
from quickerbridge.drawn_section import outlines_properties
from quickerbridge.models import DrawnPart, DrawnSection, Model, Section
from quickerbridge.projects import create_project, validate_project
from quickerbridge.section_props import steel_properties

ROOT = Path(__file__).resolve().parents[1]
REFERENCE = json.loads(
    (ROOT / "tests" / "section_designer" / "reference.json").read_text("utf-8")
)["sections"]
STEEL = {"E": 200_000, "nu": 0.3, "gamma": 77}
CONCRETE = {"E": 25_000, "nu": 0.2, "gamma": 24}


def shape(*rings, material=STEEL, void=False):
    return {"rings": [list(r) for r in rings], "void": void, **material}


def plate(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def disc(d, n=144):
    r = d / 2 * math.sqrt(2 * math.pi / (n * math.sin(2 * math.pi / n)))
    a = 2 * np.pi * np.arange(n) / n
    return [(r * math.cos(t), r * math.sin(t)) for t in a]


# --- Values --------------------------------------------------------------------


@pytest.mark.parametrize("name", REFERENCE)
def test_examples_match_sectionproperties(name):
    out = outlines_properties(REFERENCE[name]["outlines"])
    expected = REFERENCE[name]["expected"]
    # Quantities that are zero by symmetry are compared to a length or inertia.
    scale = {"Ixy": out["Ix"], "Cw": 1e-4 * out["Ix"] * out["A"]}
    scale |= dict.fromkeys(("ex", "ey", "beta_x", "beta_y"), out["rx"])
    for key, value in expected.items():
        size = max(abs(value), scale.get(key, 0))
        assert out[key] == pytest.approx(value, abs=1e-3 * size), key


def test_rectangle_and_shafts_match_closed_forms():
    b, h = 100, 200
    out = outlines_properties([shape(plate(0, 0, b, h))])
    assert out["A"] == pytest.approx(b * h)
    assert out["centroid"] == pytest.approx([50, 100])
    assert (out["Ix"], out["Iy"]) == pytest.approx((b * h**3 / 12, h * b**3 / 12))
    assert (out["Zx"], out["Zy"]) == pytest.approx((b * h**2 / 4, h * b**2 / 4))
    assert out["Sx_top"] == pytest.approx(b * h**2 / 6)
    assert out["perimeter"] == pytest.approx(600)
    assert out["weight"] == pytest.approx(0.02 * 77)
    # Saint-Venant series of the rectangle.
    series = sum(math.tanh(k * math.pi * h / 2 / b) / k**5 for k in range(1, 30, 2))
    exact = h * b**3 / 3 * (1 - 192 * b / math.pi**5 / h * series)
    assert out["J"] == pytest.approx(exact, rel=2e-4)
    # Solid shaft and tube: J is the polar inertia, no warping.
    tube = outlines_properties([shape(disc(200), disc(160))])
    assert tube["J"] == pytest.approx(math.pi * (200**4 - 160**4) / 32, rel=2e-3)
    assert tube["Cw"] == 0


def test_girder_matches_the_section_window():
    s = Section()  # 1200 mm monosymmetric girder, thin-wall J and Cw there
    y1, y2 = s.bottom_thickness, s.depth - s.top_thickness
    out = outlines_properties(
        [
            shape(plate(-s.bottom_width / 2, 0, s.bottom_width / 2, y1)),
            shape(plate(-s.web_thickness / 2, y1, s.web_thickness / 2, y2)),
            shape(plate(-s.top_width / 2, y2, s.top_width / 2, s.depth)),
        ]
    )
    ref = steel_properties(s)
    for key in ("A", "Ix", "Iy", "Zx"):
        assert out[key] == pytest.approx(ref[key], rel=1e-6), key
    assert out["pieces"] == 1
    assert out["J"] == pytest.approx(ref["J"], rel=0.05)
    assert out["Cw"] == pytest.approx(ref["Cw"], rel=0.01)
    # The larger flange attracts the shear centre and is in tension under M+.
    assert out["ey"] < 0 and out["beta_x"] < 0 and abs(out["ex"]) < 0.1


def test_rotated_drawing_keeps_the_principal_properties():
    angle = REFERENCE["angle"]["outlines"]
    c, s = math.cos(0.6), math.sin(0.6)
    turned = json.loads(json.dumps(angle))
    for o in turned:
        o["rings"] = [
            [(c * x - s * y + 900, s * x + c * y - 400) for x, y in ring]
            for ring in o["rings"]
        ]
    a, b = outlines_properties(angle), outlines_properties(turned)
    for key in ("A", "I1", "I2", "J", "Cw"):
        assert b[key] == pytest.approx(a[key], rel=1e-3), key
    assert b["angle"] - a["angle"] == pytest.approx(math.degrees(0.6), abs=0.01)
    # The shear centre turns with the section.
    x, y = a["shear_centre"]
    moved = [c * x - s * y + 900, s * x + c * y - 400]
    assert b["shear_centre"] == pytest.approx(moved, abs=0.1)


# --- Drawings ------------------------------------------------------------------


def test_front_part_wins_and_void_cuts_what_is_behind():
    web = shape(plate(-10, 0, 10, 300))
    out = outlines_properties([web, shape(plate(-50, 100, 50, 200))])
    assert out["A"] == pytest.approx(20 * 300 + 100 * 100 - 20 * 100)
    hole = shape(disc(60), void=True)
    slab = shape(plate(-100, -100, 100, 100))
    out = outlines_properties([slab, hole])
    assert out["A"] == pytest.approx(40_000 - math.pi * 900, rel=1e-3)
    assert out["perimeter"] == pytest.approx(800)  # outer edge only
    # A void behind the part cuts nothing.
    assert outlines_properties([hole, slab])["A"] == pytest.approx(40_000)


def test_disconnected_parts_have_no_torsion_result():
    out = outlines_properties(
        [shape(plate(0, 0, 100, 20)), shape(plate(0, 50, 100, 70))]
    )
    assert out["pieces"] == 2 and "J" not in out and "Cw" not in out
    assert out["Ix"] == pytest.approx(2 * (100 * 20**3 / 12 + 2000 * 25**2))


def test_built_up_girder_bonded_and_loose_torsion():
    out = outlines_properties(REFERENCE["riveted"]["outlines"])
    # Parts turning side by side: thin rectangles b t³ / 3 (upper value).
    thin = 1200 * 10**3 / 3 + 4 * (150 + 138) * 12**3 / 3
    assert 0.98 * thin < out["J_loose"] < thin
    assert out["J"] > 3 * out["J_loose"]


def test_composite_section_is_transformed_to_the_stiffest_material():
    steel, concrete = plate(-100, 0, 100, 20), plate(-100, 20, 100, 120)
    out = outlines_properties([shape(steel), shape(concrete, material=CONCRETE)])
    n = 200 / 25
    area = 4000 + 20_000 / n
    y = (4000 * 10 + 20_000 / n * 70) / area
    inertia = 200 * 20**3 / 12 + 4000 * (y - 10) ** 2
    inertia += (200 * 100**3 / 12 + 20_000 * (y - 70) ** 2) / n
    assert out["composite"] and out["Eref"] == 200_000 and "Zx" not in out
    assert out["A"] == pytest.approx(area)
    assert out["centroid"][1] == pytest.approx(y)
    assert out["Ix"] == pytest.approx(inertia)
    assert out["weight"] == pytest.approx(0.004 * 77 + 0.02 * 24)
    # Torsion follows G: same E, G 1.3 times larger in the second half.
    strips = [shape(plate(0, 0, 200, 8)), shape(plate(200, 0, 400, 8))]
    even = outlines_properties(strips)["J"]
    strips[1]["nu"] = 0.0
    assert outlines_properties(strips)["J"] == pytest.approx(1.15 * even, rel=0.01)


def test_impossible_drawings_are_reported():
    with pytest.raises(ValueError, match="drawn.empty"):
        outlines_properties([])
    with pytest.raises(ValueError, match="drawn.empty"):
        outlines_properties([shape(plate(0, 0, 9, 9), void=True)])
    with pytest.raises(ValueError, match="drawn.empty"):
        outlines_properties(
            [shape(plate(0, 0, 9, 9)), shape(plate(0, 0, 9, 9), void=True)]
        )
    with pytest.raises(ValueError, match="drawn.size"):
        outlines_properties([shape(disc(500, 3001))])


# --- Interface geometry and project file ----------------------------------------


@pytest.mark.skipif(not shutil.which("node"), reason="needs Node.js")
def test_ready_made_examples_and_their_separate_parts():
    code = """
    const g = require(process.argv[1]), out = {};
    for (const e of g.DS_EXAMPLES) {
      const parts = e.parts();
      out[e.id] = {
        errors: parts.map(g.dsPartError),
        whole: g.dsOutlines(parts),
        split: g.dsOutlines(parts.flatMap(p => g.dsExplode(p) || [p])),
      };
    }
    console.log(JSON.stringify(out));
    """
    path = ROOT / "dist" / "designer-geometry.js"
    run = subprocess.run(
        ["node", "-e", code, str(path)], capture_output=True, text=True, check=True
    )
    examples = json.loads(run.stdout)
    assert {"isym", "imono", "riveted"} <= set(examples) == set(REFERENCE)
    for name, example in examples.items():
        assert not any(example["errors"]), name
        rings = lambda items: [r for o in items for r in o["rings"]]  # noqa: E731
        for a, b in zip(
            rings(example["whole"]), rings(REFERENCE[name]["outlines"]), strict=True
        ):
            np.testing.assert_allclose(a, b, atol=1e-6)
        whole = outlines_properties(example["whole"])
        split = outlines_properties(example["split"])
        for key in ("A", "Ix", "Iy", "J", "Cw"):
            assert split[key] == pytest.approx(whole[key], rel=2e-3), (name, key)
    # Built-up girder: the angles stand 12 mm above the web plate.
    tops = [max(y for _, y in r) for r in rings(examples["riveted"]["whole"])]
    assert max(tops) - tops[0] == 12


def test_browser_action_and_project_round_trip():
    data = {"outlines": REFERENCE["isym"]["outlines"]}
    out = json.loads(dispatch(json.dumps({"action": "drawn_section", "data": data})))
    assert out["Ix"] == pytest.approx(2.959656e9)
    assert len(out["mesh"]["triangles"]) == 3 * out["elements"]
    model = Model()
    model.drawn_sections = [
        DrawnSection(
            name="Âme + cornières",
            parts=[
                DrawnPart(type="riveted", dims={"hw": 1200, "tw": 10}),
                DrawnPart(type="polygon", points=[(0, 0), (90, 0), (0, 60)], void=True),
            ],
        )
    ]
    project = create_project(model, "Section")
    reopened = validate_project(json.dumps(project))["model"]
    assert reopened == model.model_dump(mode="json")
    # v1.05 files (schema 19) have no drawn section.
    project["schema_version"] = 19
    del project["model"]["drawn_sections"]
    assert validate_project(json.dumps(project))["model"]["drawn_sections"] == []
    with pytest.raises(ValueError):
        DrawnPart(type="star")
