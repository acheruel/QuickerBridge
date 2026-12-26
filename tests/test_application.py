"""Local server, browser actions and interface files."""

import base64
import json
import re
import runpy
import time
from io import BytesIO
from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient
from openpyxl import load_workbook

from quickerbridge.browser import _results, dispatch
from quickerbridge.engine import analyse
from quickerbridge.models import Model, Section, Span, ThermalLoad, Zone
from quickerbridge.projects import SCHEMA_VERSION, create_project, validate_project
from quickerbridge.sections import properties, span_ei
from quickerbridge.server import app


def thermal_model(spans=(10,), **thermal):
    return Model(
        spans=[Span(length=length) for length in spans],
        supports=["pin"] + ["roller"] * len(spans),
        sections=[Section(kind="ei", EI=180_000)],
        load_mode="thermal",
        thermal=ThermalLoad(**({"depth": 1800, "depth_source": "manual"} | thermal)),
    )


ROOT = Path(__file__).resolve().parents[1]

BUILD = runpy.run_path(str(ROOT / "build_portable.py"))


def test_local_api_jobs_snapshot_exports_and_validation():
    with TestClient(app) as client:
        assert client.get("/").status_code == 200
        assert client.get("/api/health").json()["app"] == "QuickerBridge"
        assert (
            client.post(
                "/api/jobs", json={}, headers={"Origin": "https://example.com"}
            ).status_code
            == 403
        )
        model = client.get("/api/defaults").json()
        invalid = {**model, "supports": ["pin"]}
        assert client.post("/api/jobs", json=invalid).status_code == 422
        model["load_mode"] = "dead"
        response = client.post("/api/jobs", json=model)
        assert response.status_code == 200
        key = response.json()["id"]
        deadline = time.monotonic() + 20
        while time.monotonic() < deadline:
            result = client.get("/api/jobs/" + key).json()
            if result["status"] in ("complete", "error"):
                break
            time.sleep(0.01)
        assert result["status"] == "complete"
        snap = client.post("/api/snapshot", json={"job": key, "index": 0}).json()
        assert len(snap["R"]) == 3
        assert len(snap["plot"]["x"]) >= len(snap["x"])
        assert client.get(f"/api/export/{key}/csv?lang=fr").content.startswith(
            b"\xef\xbb\xbf"
        )
        book = client.get(f"/api/export/{key}/xlsx?lang=fr")
        assert book.status_code == 200
        assert "Réactions" in load_workbook(BytesIO(book.content)).sheetnames
        assert client.get(f"/api/export/{key}/xlsx?lang=xx").status_code == 422


def test_direct_ei_benchmark_and_browser_excel():
    m = Model(
        spans=[Span(length=10)],
        supports=["pin", "roller"],
        sections=[Section(kind="ei", EI=2_000_000)],
        load_mode="dead",
    )
    assert properties(m.sections[0]) == dict(
        A=None, I=None, centroid=None, EI=2_000_000, w=None
    )
    assert span_ei(m, 0) == 2_000_000
    r = json.loads(
        dispatch(
            json.dumps(
                dict(action="analyse", data=dict(job="test", model=m.model_dump()))
            )
        )
    )
    assert max(r["max"]["M"]) == pytest.approx(10 * 10**2 / 8)
    assert max(r["max"]["D"]) == pytest.approx(
        1000 * 5 * 10 * 10**4 / (384 * 2_000_000), rel=1e-4
    )
    encoded = json.loads(
        dispatch(json.dumps(dict(action="excel", data=dict(job="test", lang="fr"))))
    )
    wb = load_workbook(BytesIO(base64.b64decode(encoded)))
    from quickerbridge.version import APP_VERSION

    assert wb["Modèle"]["B1"].value == APP_VERSION
    assert wb["Stations"]["I2"].value == pytest.approx(50)  # single R column
    m.spans[0].zones = [Zone(end=1, section=0, profile="linear")]
    m.nonprismatic = True
    with pytest.raises(ValueError, match="constant_ei_zone"):
        Model.model_validate(m.model_dump())


def test_browser_dispatch_validates_project_and_matches_native_thermal():
    model = thermal_model(spans=(10, 10))
    project = create_project(model, "Browser boundary")
    reopened = json.loads(
        dispatch(
            json.dumps(
                {"action": "validate_project", "data": {"text": json.dumps(project)}}
            )
        )
    )
    browser_result = json.loads(
        dispatch(
            json.dumps(
                {
                    "action": "analyse",
                    "data": {"job": "thermal-test", "model": reopened["model"]},
                }
            )
        )
    )
    np.testing.assert_allclose(
        browser_result["values"]["M"], analyse(model)["values"]["M"]
    )


def test_browser_dispatch_and_project_roundtrip():
    m = Model.model_validate({**Model().model_dump(), "modal": {"modes": 6}})
    value = json.loads(
        dispatch(json.dumps({"action": "modal", "data": {"model": m.model_dump()}}))
    )
    assert value["kind"] == "modal" and len(value["modes"]) == 6
    project = create_project(m, "modes")
    reopened = validate_project(json.dumps(project))
    assert reopened["schema_version"] == SCHEMA_VERSION
    assert reopened["model"]["modal"]["modes"] == 6
    old = json.loads(json.dumps(project))
    old["schema_version"] = 3
    del old["model"]["modal"]
    assert validate_project(json.dumps(old))["model"]["modal"]["mass_source"] == "dead"


def test_comparison_keeps_current_job_and_export_uses_current_modal_settings():
    m = Model.model_validate(
        {"spans": [{"length": 10}], "supports": ["pin", "roller"], "load_mode": "dead"}
    )
    request = lambda action, data: json.loads(
        dispatch(json.dumps({"action": action, "data": data}))
    )
    request("analyse", {"model": m.model_dump(), "job": "feedback-current"})
    current = _results["feedback-current"]
    for length in (12, 14, 16, 18):
        other = m.model_copy(deep=True)
        other.spans[0].length = length
        result = request("compare", {"model": other.model_dump()})
        assert result["x"][-1] == length
    assert _results["feedback-current"] is current
    encoded = request(
        "excel",
        {
            "job": "feedback-current",
            "lang": "fr",
            "modal": {"mass_source": "custom", "mass": 35, "modes": 3},
        },
    )
    wb = load_workbook(BytesIO(base64.b64decode(encoded)))
    assert "Modes" not in wb.sheetnames
    metadata = dict(wb["Modèle"].iter_rows(values_only=True))
    assert json.loads(metadata["Model JSON"])["modal"]["mass"] == 35


def test_browser_dispatch_works_without_openpyxl():
    # A blocked PyPI download must not stop the analysis: openpyxl is optional
    # in the browser and is imported only when an Excel export is requested.
    import subprocess
    import sys

    code = (
        "import sys, json; sys.modules['openpyxl'] = None\n"
        "from quickerbridge.browser import dispatch\n"
        "from quickerbridge.models import Model\n"
        "r = json.loads(dispatch(json.dumps({'action': 'analyse', 'data': "
        "{'model': Model(load_mode='dead').model_dump(), 'job': 'x'}})))\n"
        "assert r['kind'] == 'mechanical'\n"
        "try:\n"
        "    dispatch(json.dumps({'action': 'excel', 'data': {'job': 'x'}}))\n"
        "except ImportError:\n"
        "    print('excel-unavailable')\n"
    )
    out = subprocess.run(
        [sys.executable, "-c", code], capture_output=True, text=True, check=True
    )
    assert "excel-unavailable" in out.stdout


def test_index_lists_build_files_in_order():
    html = (ROOT / "dist" / "index.html").read_text(encoding="utf-8")
    scripts = re.findall(r'<script src="\./([^"]+)" defer></script>', html)
    styles = re.findall(r'<link rel="stylesheet" href="\./([^"]+)">', html)
    assert tuple(scripts) == BUILD["SCRIPTS"]
    assert tuple(styles) == BUILD["STYLES"]


def test_every_app_script_is_strict():
    for name in BUILD["APP_SCRIPTS"]:
        text = (ROOT / "dist" / name).read_text(encoding="utf-8")
        assert text.startswith('"use strict";'), name


def test_each_javascript_function_has_one_definition():
    # v1.09: a module follows another one with qbOn(event, fn) (js/core.js); it
    # never replaces nor redefines its functions.
    text = {
        name: (ROOT / "dist" / name).read_text(encoding="utf-8")
        for name in BUILD["APP_SCRIPTS"] + BUILD["MODULES"]
        if not name.startswith("vendor/")
    }
    defined = [
        name
        for source in text.values()
        for name in re.findall(r"^(?:async )?function (\w+)", source, re.M)
    ]
    assert len(defined) > 400
    assert sorted(defined) == sorted(set(defined))
    replaced = re.compile(
        rf"(?<![\w.$])({'|'.join(defined)})\s*=\s*(?:async )?function"
    )
    assert {k: m for k, v in text.items() if (m := replaced.findall(v))} == {}
    # Every event listened to is emitted somewhere.
    source = "\n".join(text.values())
    heard = set(re.findall(r"qbOn\('([\w-]+)'", source))
    assert heard and heard <= set(re.findall(r"qbEmit\('([\w-]+)'", source))
