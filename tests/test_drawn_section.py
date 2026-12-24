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
    assert {"isym", "imono", "riveted"} <= set(examples) == {*REFERENCE, "slab"}
    for name in REFERENCE:  # the slab on girders is checked by hand below
        example = examples[name]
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


# v1.07 — element size, slab on girders, alignment, bridge sections -------------


def _node(script):
    """Value printed (JSON) by a script using the geometry module as ``g``."""
    node = shutil.which("node")
    if node is None:
        pytest.skip("Node is not installed")
    path = json.dumps(str(ROOT / "dist" / "designer-geometry.js"))
    run = subprocess.run(
        [node, "-e", f"const g=require({path});{script}"],
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(run.stdout)


def test_element_size_converges_and_is_limited():
    outline = [shape(plate(0, 0, 60, 200))]
    runs = [outlines_properties(outline, size) for size in (60, 20, 6)]
    # Saint-Venant torsion of a 200 × 60 rectangle, series solution.
    odd = np.arange(1, 60, 2)
    series = (np.tanh(odd * np.pi * 200 / 120) / odd**5).sum()
    exact = 200 * 60**3 / 3 * (1 - 192 * 60 / (np.pi**5 * 200) * series)
    errors = [abs(run["J"] / exact - 1) for run in runs]
    assert errors[0] > errors[1] > errors[2]
    assert errors[2] < 1e-5
    counts = [run["mesh"]["elements"] for run in runs]
    assert counts[0] < counts[1] < counts[2]
    assert runs[2]["mesh"]["size_mm"] == 6
    automatic = outlines_properties(outline)["mesh"]
    assert automatic["size_mm"] == automatic["auto_size_mm"]
    with pytest.raises(ValueError, match="drawn.mesh:"):
        outlines_properties(outline, 0.5)


def test_slab_on_four_girders_by_hand():
    outlines = _node(
        "console.log(JSON.stringify(g.dsOutlines(g.dsSlabParts(g.DS_SLAB))))"
    )
    out = outlines_properties(outlines)
    n = 28000 / 200000
    # (area, centroid from the bottom, own inertia), steel then concrete.
    pieces = [
        (b * h, y + h / 2, b * h**3 / 12, k)
        for b, h, y, k in (
            (600, 50, 0, 4),
            (14, 1125, 50, 4),
            (350, 25, 1175, 4),
            (350, 50, 1200, 4 * n),
            (10000, 200, 1250, n),
        )
    ]
    area = sum(k * a for a, _, _, k in pieces)
    ybar = sum(k * a * y for a, y, _, k in pieces) / area
    inertia = sum(k * (i + a * (y - ybar) ** 2) for a, y, i, k in pieces)
    assert out["pieces"] == 1
    assert out["A"] == pytest.approx(area, rel=1e-9)
    assert out["centroid"][1] == pytest.approx(ybar, rel=1e-9)
    assert out["Ix"] == pytest.approx(inertia, rel=1e-9)
    # J of the parts one by one: b t³ / 3 less the ends (0.63 t), slab first.
    # Joined to the haunches and the top flanges, the slab is stiffer.
    shear = (28000 / 1.2) / (200000 / 1.3)
    thin = sum(
        k * (b - 0.63 * t) * t**3 / 3
        for b, t, k in (
            (10000, 200, shear),
            (350, 50, 4 * shear),
            (600, 50, 4),
            (1125, 14, 4),
            (350, 25, 4),
        )
    )
    assert out["J_loose"] == pytest.approx(thin, rel=0.002)
    assert out["J_loose"] < out["J"] < 1.5 * out["J_loose"]


def test_slab_generator_with_unequal_spacings_and_girders():
    parts = _node(
        "const a=g.dsPart('isection',{dims:{h:900}}),"
        "b=g.dsPart('riveted',{x:1,dims:{ot:6,ob:6}});"
        "console.log(JSON.stringify(g.dsSlabParts({n:3,spacings:[2000,3000],"
        "left:800,right:1000,t:220,haunch:0,E:28000,same:false},[a,b])))"
    )
    girders, slab = parts[:3], parts[3]
    assert len(parts) == 4
    assert [p["x"] for p in girders] == [-2500, -500, 2500]
    # Tops at the same level, under the slab.
    assert girders[0]["y"] + 900 == girders[1]["y"] + 1206 == slab["y"]
    assert slab["dims"] == {"b": 6800, "h": 220}
    assert slab["x"] - 3400 == -2500 - 800


def test_alignment_and_exact_contact():
    out = _node(
        "const p=[g.dsPart('isection',{dims:{h:1000,tw:10,bt:300,tt:20,bb:400,"
        "tb:20}}),g.dsPart('rect',{x:900,y:300,dims:{b:12,h:400}}),"
        "g.dsPart('rect',{x:30,y:2000,dims:{b:200,h:15}})],"
        "at=i=>g.dsBoxOf([p[i]]),o={};"
        "g.dsGlueParts(p,[1],[0],'right');o.web=at(1);"
        "g.dsGlueParts(p,[2],[0],'top');o.top=at(2);"
        "g.dsGlueParts(p,[2],[0],'bottom',true);o.below=at(2);"
        "g.dsAlignParts(p,[2],[0],'left');o.left=at(2);"
        "g.dsAlignParts(p,[2],[0],'cy');o.cy=at(2);"
        "console.log(JSON.stringify(o))"
    )
    assert out["web"] == [5, 300, 17, 700]  # between the flanges: on the web
    assert out["top"] == [-70, 1000, 130, 1015]  # x kept
    assert out["below"] == [-100, -15, 100, 0]
    assert out["left"] == [-200, -15, 0, 0]
    assert out["cy"] == [-200, 492.5, 0, 507.5]


def test_drawings_exported_as_bridge_girders():
    out = _node(
        "const ex=id=>g.DS_EXAMPLES.find(e=>e.id===id).parts(),"
        "r=g.dsPart('riveted',{x:40,dims:{hw:1828.8,tw:7.938,a:127,b:76.2,"
        "t:9.525,ot:6.35,ob:6.35}}),f=x=>g.dsToBridge(x);"
        "console.log(JSON.stringify({imono:f(ex('imono')),riveted:f([r]),"
        "split:f(g.dsExplode(r)),plates:f(g.dsExplode(ex('imono')[0])),"
        "deck:f(ex('slab')),composite:f(ex('composite')),box:f(ex('box')),"
        "back:g.dsFromBridge({...f([r]).girders[0].fields,E:200})}))"
    )
    fields = out["imono"]["girders"][0]["fields"]
    assert out["plates"]["girders"][0]["fields"] == fields
    assert (fields["top_width"], fields["bottom_thickness"]) == (350, 50)
    riveted = out["riveted"]["girders"][0]["fields"]
    assert out["split"]["girders"][0]["fields"] == riveted
    assert out["back"][0]["dims"]["hw"] == 1828.8
    section = Section(**fields)
    assert section.depth == 1200 and section.built_up is None
    section = Section(**riveted)
    assert section.depth == pytest.approx(1841.5)
    assert section.built_up.leg_out == 127 and section.built_up.leg_web == 76.2
    assert [g["slab"]["width"] for g in out["deck"]["girders"]] == [2500] * 4
    assert out["composite"]["girders"][0]["slab"]["haunch"] == 50
    assert out["box"] == {"girders": [], "reason": "shape"}
