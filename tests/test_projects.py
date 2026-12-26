"""Project files: round trips, rejected files and every older schema."""

import json
from pathlib import Path

import pytest

from quickerbridge import engine
from quickerbridge.engine import analyse
from quickerbridge.models import (
    DeadLoad,
    LiveLoad,
    Model,
    Resistance,
    Section,
    Span,
    ThermalLoad,
    Zone,
    default_model,
)
from quickerbridge.presets import presets
from quickerbridge.projects import SCHEMA_VERSION, create_project, validate_project


def thermal_model(spans=(10,), **thermal):
    return Model(
        spans=[Span(length=length) for length in spans],
        supports=["pin"] + ["roller"] * len(spans),
        sections=[Section(kind="ei", EI=180_000)],
        load_mode="thermal",
        thermal=ThermalLoad(**({"depth": 1800, "depth_source": "manual"} | thermal)),
    )


EI = 2.0e6  # kN m²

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


def dead_only(spans, supports, sections=None, w=0.0, **extra):
    data = {
        "spans": [{"length": L} for L in spans],
        "supports": supports,
        "dead": [{"w": w}] if w else [],
        "load_mode": "dead",
        **extra,
    }
    if sections:
        data["sections"] = sections
    return Model.model_validate(data)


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


ROOT = Path(__file__).resolve().parents[1]

FILES = sorted((ROOT / "tests" / "bridgesketch").glob("*.quickerbridge.json"))


def test_project_round_trips_constant_ei_and_five_span_custom_nonprismatic():
    constant = thermal_model()
    constant.load_mode = "dead"
    complex_model = Model(
        spans=[Span(length=10 + i) for i in range(5)],
        supports=["pin"] + ["roller"] * 5,
        sections=[Section(), Section(depth=2400)],
        nonprismatic=True,
        live=LiveLoad(vehicle="custom", weights=[80] * 7, spacings=[1.2] * 6),
    )
    for span in complex_model.spans:
        span.zones = [
            Zone(end=0.5, section=0, end_section=1, profile="linear"),
            Zone(end=1, section=1),
        ]
    for name, model in (("Constant EI", constant), ("Five spans", complex_model)):
        payload = create_project(model, name)
        reopened = validate_project(json.dumps(payload))
        assert reopened["model"] == model.model_dump(mode="json")


def test_project_rejects_wrong_format_version_and_unknown_fields():
    for mutate in [
        lambda p: p.update(format="WrongFormat"),
        lambda p: p.update(schema_version=SCHEMA_VERSION + 1),
        lambda p: p.update(unknown=True),
        lambda p: p["model"].update(unknown=True),
    ]:
        project = create_project(thermal_model(), "Example")
        mutate(project)
        with pytest.raises(ValueError):
            validate_project(json.dumps(project))


def test_project_rejects_malformed_and_oversized_files():
    with pytest.raises(ValueError, match="project.invalid_json"):
        validate_project("{")
    with pytest.raises(ValueError, match="project.too_large"):
        validate_project("x" * (1024 * 1024 + 1))


def test_project_round_trip_with_fixed_supports_and_plates():
    model = Model(
        supports=["fixed", "pin", "fixed"],
        nonprismatic=True,
        sections=[Section(), Section(name="S2", depth=1800, top_width=600)],
    )
    model.spans[0].zones = [
        Zone(end=0.8, section=0),
        Zone(end=1, section=0, end_section=1, profile="parabolic", plates="deep"),
    ]
    model.spans[1].zones = [
        Zone(end=0.2, section=1, end_section=0, profile="parabolic", plates="deep"),
        Zone(end=1, section=0),
    ]
    project = create_project(model, "Integral")
    assert project["schema_version"] == SCHEMA_VERSION
    reopened = validate_project(json.dumps(project))
    assert reopened["model"] == model.model_dump(mode="json")
    # v0.4 (schema 2) files still open: no plates key, default "start".
    old = json.loads(json.dumps(project))
    old["schema_version"] = 2
    for span in old["model"]["spans"]:
        for zone in span["zones"]:
            zone.pop("plates")
    old["model"]["supports"] = ["roller", "pin", "roller"]
    assert (
        validate_project(json.dumps(old))["model"]["spans"][0]["zones"][1]["plates"]
        == "start"
    )


def test_spring_validation_and_project_round_trip():
    with pytest.raises(ValueError):
        spring_beam(["spring", "pin"], [])
    with pytest.raises(ValueError):
        spring_beam(["spring", "pin"], [0, 0])
    model = spring_beam(["spring", "roller"], [4.5e5, 0])
    project = create_project(model, "Spring")
    assert validate_project(json.dumps(project))["model"] == model.model_dump(
        mode="json"
    )


# --- Older schemas ------------------------------------------------------------


def test_old_taper_projects_are_not_silently_reinterpreted():
    m = Model(nonprismatic=True, sections=[Section(), Section(depth=1800)])
    m.spans[0].zones = [Zone(end=1, section=0, end_section=1, profile="linear")]
    project = create_project(m, "Earlier model")
    project["schema_version"] = 1
    assert validate_project(json.dumps(project))["schema_version"] == SCHEMA_VERSION
    project["model"]["sections"][1]["top_width"] = 600
    with pytest.raises(ValueError, match="project.legacy_taper"):
        validate_project(json.dumps(project))
    project["schema_version"] = 2
    assert (
        validate_project(json.dumps(project))["model"]["sections"][1]["top_width"]
        == 600
    )


@pytest.mark.self_weight
def test_old_projects_keep_results_and_new_projects_apply_self_weight():
    project = create_project(dead_only([20], ["pin", "roller"], w=10), "Old")
    project["schema_version"] = 4
    del project["model"]["self_weight"]
    for span in project["model"]["spans"]:
        del span["simple"]
    reopened = validate_project(json.dumps(project))
    assert reopened["schema_version"] == SCHEMA_VERSION
    assert reopened["model"]["self_weight"]["apply"] is False
    fresh = validate_project(json.dumps(create_project(Model(), "New")))
    assert fresh["model"]["self_weight"]["apply"] is True


def test_distribution_changes_the_analysis_only_when_applied_and_round_trips():
    plain = bridge(enabled=False)
    on = bridge()
    assert analyse(plain)["max"]["M"] == analyse(on)["max"]["M"]
    assert analyse(on)["ft"] is None
    reopened = validate_project(json.dumps(create_project(on, "FT")))
    assert reopened["schema_version"] == SCHEMA_VERSION
    assert reopened["model"]["distribution"]["skew"] == 17.7
    old = create_project(plain, "Old")
    old["schema_version"] = 5
    del old["model"]["distribution"]
    assert (
        validate_project(json.dumps(old))["model"]["distribution"]["enabled"] is False
    )
    # v0.9 files carried an enveloped "effect"; it is dropped in v0.9.1.
    v09 = create_project(on, "v0.9")
    v09["schema_version"] = 6
    v09["model"]["distribution"]["effect"] = "max"
    assert "effect" not in validate_project(json.dumps(v09))["model"]["distribution"]


@pytest.mark.self_weight
def test_support_section_removed_and_old_files_open():
    # v0.9.6: the constant support section (v0.9.5) overrode the user's zones;
    # it is removed and schema-8 files that carry it still open.
    m = default_model()
    assert "support_length" not in m.model_dump()
    project = create_project(m, "p")
    assert project["schema_version"] == SCHEMA_VERSION
    project["schema_version"] = 8
    project["model"]["support_length"] = 400
    assert "support_length" not in validate_project(json.dumps(project))["model"]


@pytest.mark.self_weight
def test_stress_stages_are_saved_with_the_project():
    # Audit P2, v0.9.6 form: the stage is a choice of each permanent load,
    # saved with it; the self-weight is always on the girder alone.
    m = default_model()
    m.dead[0].stage = "steel"
    reopened = validate_project(json.dumps(create_project(m, "p")))
    assert reopened["model"]["dead"][0]["stage"] == "steel"
    assert reopened["schema_version"] == SCHEMA_VERSION
    # Schema 9 files: a global "dead on steel" choice moves to every load.
    old = create_project(default_model(), "p")
    old["schema_version"] = 9
    old["model"]["stress"] = {"self_weight": "steel", "dead": "steel"}
    for load in old["model"]["dead"]:
        load.pop("stage")
    out = validate_project(json.dumps(old))["model"]
    assert "stress" not in out and out["dead"][0]["stage"] == "steel"


@pytest.mark.self_weight
def test_old_projects_keep_the_manual_thermal_depth():
    old = create_project(Model(), "p")
    old["schema_version"] = 9
    old["model"]["thermal"].pop("depth_source")
    old["model"]["thermal"]["depth"] = 1800
    out = validate_project(json.dumps(old))["model"]["thermal"]
    assert out["depth_source"] == "manual" and out["depth"] == 1800


@pytest.mark.self_weight
def test_schema_11_nebt_project_keeps_its_modulus():
    project = create_project(default_model(), "old")
    project["schema_version"] = 11
    section = project["model"]["sections"][0]
    for key in ("stiffness_input", "I_direct", "fc", "unit_weight", "inertia_source"):
        section.pop(key)
    section.update(kind="nebt", E=28)
    project["model"]["nonprismatic"] = False
    for span in project["model"]["spans"]:
        span["zones"] = []
    opened = validate_project(json.dumps(project))
    assert opened["model"]["sections"][0]["E"] == 28
    assert opened["model"]["sections"][0]["stiffness_input"] == "modulus"


def test_project_schema_13_round_trip():
    # v0.9.97: schema 14; a schema-13 file is read with the lane UDL on the
    # spans (no choice any more) and without the old formula parameters.
    m = Model()
    m.live.source = "pedestrian"
    m.live.lane_extent = "influence"
    m.pedestrian.maintenance = True
    text = json.dumps(create_project(m, "piétons"))
    data = validate_project(text)
    assert data["schema_version"] == SCHEMA_VERSION
    assert data["model"]["live"]["source"] == "pedestrian"
    assert data["model"]["pedestrian"]["maintenance"] is True
    old = json.loads(text)
    old["schema_version"] = 12
    del old["model"]["pedestrian"]
    del old["model"]["live"]["source"]
    del old["model"]["live"]["lane_extent"]
    data = validate_project(json.dumps(old))
    assert data["model"]["live"]["lane_extent"] == "spans"
    assert data["model"]["live"]["source"] == "vehicle"


def test_schema_14_migration():
    m = Model()
    text = json.dumps(create_project(m, "v0.9.96"))
    old = json.loads(text)
    old["schema_version"] = 13
    old["model"]["pedestrian"].update(a=5, b=30, p_min=1.6, p_max=4)
    old["model"]["live"]["lane_extent"] = "full"
    for key in ("evaluation", "road_class"):
        del old["model"]["live"][key]
    del old["model"]["resistance"]
    data = validate_project(json.dumps(old))
    assert data["schema_version"] == SCHEMA_VERSION
    assert set(data["model"]["pedestrian"]) == {"width_source", "width", "maintenance"}
    assert data["model"]["live"]["lane_extent"] == "spans"
    assert data["model"]["live"]["evaluation"] == "design"
    assert data["model"]["resistance"]["stiffener_spacing"] == 3000


def test_schema_15_migration_of_v0997_resistance():
    m = Model()
    text = json.dumps(create_project(m, "v0.9.97"))
    old = json.loads(text)
    old["schema_version"] = 14
    old["model"]["resistance"] = {
        "mode": "composite",
        "section": 0,
        "stiffened": False,
        "stiffener_spacing": 2500,
        "fy_bar": 400,
        "phi_s": 0.95,
        "phi_r": 0.9,
        "phi_c": 0.75,
        "mf_pos": 1000,
        "mf_neg": 0,
        "mf_neg_steel": 0,
        "vf": 10,
    }
    old["model"]["live"].update(vehicle="CL750QC", evaluation="3", road_class="D")
    data = validate_project(json.dumps(old))
    assert data["schema_version"] == SCHEMA_VERSION  # current schema
    assert data["model"]["resistance"] == {
        "effects": "both",
        "enabled": False,
        "types": [],
        "stiffened": False,
        "stiffener_spacing": 2500,
        "unbraced_length": 6000,
        "omega2_auto": False,  # v1.05 (schema 19, default off)
        "end_panel": "free",  # v1.07 (schema 21): 10.10.5.1, Ft = 0 at the ends
        "u_moment": None,  # v1.09 (schema 23): U of Table 14.10
        "u_shear": None,
    }
    assert data["model"]["live"]["evaluation"] == "design"
    assert data["model"]["live"]["road_class"] == "CD"
    with pytest.raises(Exception):
        Resistance.model_validate({"unknown": 1})


def test_schema_16_migration():
    old = json.loads(json.dumps(create_project(Model(), "v0.9.98")))
    old["schema_version"] = 15
    old["model"].pop("joint")
    old["model"]["resistance"].pop("effects")
    for s in old["model"]["sections"]:
        s["inertia_source"] = "manual"
        s["inertia_modifier"] = 1
    data = validate_project(json.dumps(old))
    assert data["schema_version"] == SCHEMA_VERSION  # 16, then 17 in v1.0
    assert data["model"]["joint"]["enabled"] is False
    assert data["model"]["resistance"]["effects"] == "both"
    assert {s["inertia_source"] for s in data["model"]["sections"]} == {"steel"}


def test_schema_17_migration():
    import json

    from quickerbridge.projects import SCHEMA_VERSION, create_project, validate_project

    old = json.loads(json.dumps(create_project(Model(), "v0.9.99")))
    old["schema_version"] = 16
    old["model"]["precision"] = "fine"
    old["model"]["joint"] = {"enabled": True, "x": 13, "kind": "hinge", "keep": "both"}
    data = validate_project(json.dumps(old))
    assert data["schema_version"] == SCHEMA_VERSION >= 17  # 18 in v1.04
    assert data["model"]["precision"] == "auto"
    assert data["model"]["joint"]["kind"] == "hinge"  # legacy joint kept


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


def test_old_project_without_new_fields_is_identical():
    model = Model()
    project = create_project(model, "old")
    project["schema_version"] = 18
    for key in ("axle_per_span", "axle_factors", "speed_control", "speed"):
        project["model"]["live"].pop(key)
    loaded = validate_project(json.dumps(project))
    assert loaded["schema_version"] == SCHEMA_VERSION
    again = Model.model_validate(loaded["model"])
    assert not again.live.axle_per_span and not again.live.speed_control
    a, b = analyse(model), analyse(again)
    assert a["max"] == b["max"] and a["min"] == b["min"]


def test_schema_22_double_bearing_stiffener_returns_to_s6():
    # v1.08 checked the end post with the Eurocode; v1.09 follows S6 only.
    project = create_project(Model(), "v1.08")
    project["schema_version"] = 22
    project["model"]["resistance"].update(
        end_panel="post", end_post_spacing=250, end_post_area=4000
    )
    loaded = validate_project(json.dumps(project))["model"]["resistance"]
    assert loaded["end_panel"] == "free"
    assert "end_post_spacing" not in loaded and "end_post_area" not in loaded


def test_schema_20_project_and_built_up_girder():
    # v1.06 file: none of the fields of v1.07; the plates stay plates.
    model = Model()
    project = create_project(model, "v1.06")
    project["schema_version"] = 20
    project["model"]["resistance"].pop("end_panel")
    for section in project["model"]["sections"]:
        section.pop("built_up")
    project["model"]["drawn_sections"] = [{"name": "I", "parts": []}]
    loaded = validate_project(json.dumps(project))
    assert loaded["schema_version"] == SCHEMA_VERSION
    again = Model.model_validate(loaded["model"])
    assert again.sections == model.sections and again.resistance == model.resistance
    # New file: angles, their flanges as plates, mesh size and slab inputs.
    section = Section(
        depth=1841.5,
        web_thickness=8,
        built_up={"leg_out": 127, "leg_web": 76.2, "thickness": 9.5, "gauge": 45},
    )
    drawn = {"name": "slab", "mesh_size": 12.5, "slab": {"spacing": [2500, 2500]}}
    new = Model(sections=[section], drawn_sections=[drawn])
    saved = json.loads(json.dumps(create_project(new, "v1.07")))
    assert saved["model"]["sections"][0]["top_width"] == 2 * 127 + 8
    assert Model.model_validate(validate_project(json.dumps(saved))["model"]) == new


# --- Examples and BridgeSketch 3D files ---------------------------------------


@pytest.mark.self_weight
def test_examples_are_valid_anonymous_and_without_ft():
    items = presets()
    assert len(items) == 4
    for item in items:
        model = Model.model_validate(item["model"])
        assert not model.distribution.enabled and not model.distribution.apply
        text = json.dumps(item, ensure_ascii=False).lower()
        for name in ("yamaska", "melocheville", "hyacinthe"):
            assert name not in text
        project = create_project(model, item["name"]["fr"])
        assert validate_project(json.dumps(project))["schema_version"] == SCHEMA_VERSION
    integral = Model.model_validate(items[2]["model"])
    assert engine.support_fixity(integral)[0] == pytest.approx(0.75, abs=0.01)


def test_bridgesketch_project_opens_and_solves():
    for path in FILES:
        project = validate_project(path.read_text(encoding="utf-8"))
        assert project["schema_version"] == SCHEMA_VERSION
        model = Model.model_validate(project["model"])
        assert len(model.supports) == len(model.spans) + 1
        result = analyse(model)
        assert result["meta"]["elapsed"] >= 0


def test_bridgesketch_nebt_bridge_keeps_what_was_sent():
    path = ROOT / "tests" / "bridgesketch" / "nebt-3-spans.quickerbridge.json"
    model = Model.model_validate(validate_project(path.read_text("utf-8"))["model"])
    assert [s.length for s in model.spans] == [30, 35, 30]
    assert all(s.simple for s in model.spans)  # precast girders: no continuity
    assert model.sections[0].kind == "nebt" and model.sections[0].nebt == "NEBT1600"
    ft = model.distribution
    assert ft.enabled and ft.apply and ft.bridge_type == "slab_on_girder"
    assert (ft.girders, ft.spacing, ft.overhang, ft.skew) == (5, 2.4, 1.2, 15)
    assert [load.stage for load in model.dead] == ["steel", "3n"]
    # Fields BridgeSketch 3D does not write take the QuickerBridge defaults.
    assert model.live.vehicle == "CL750QC" and model.self_weight.apply


def test_bridgesketch_haunched_steel_bridge_is_non_prismatic():
    path = ROOT / "tests" / "bridgesketch" / "steel-haunched.quickerbridge.json"
    model = Model.model_validate(validate_project(path.read_text("utf-8"))["model"])
    assert model.nonprismatic and [s.depth for s in model.sections] == [1300, 2200]
    assert model.sections[0].composite.effective_width == 2400
    assert [z.profile for z in model.spans[1].zones] == [
        "parabolic",
        "constant",
        "parabolic",
    ]
    assert not any(s.simple for s in model.spans)
