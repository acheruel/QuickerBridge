"""JSON boundary shared by the browser worker and native regression tests.

One function per action (``ACTIONS``). Modules used by one window only are
imported by its action, on first use.
"""

import base64
import json

from .models import Model, default_model
from .engine import analyse, influence, position_record, snapshot, traverse
from .projects import validate_project

_results = {}


def dispatch(raw: str) -> str:
    request = json.loads(raw)
    action = ACTIONS.get(request["action"])
    if action is None:
        raise ValueError("unknown.action")
    return json.dumps(action(request.get("data", {})), allow_nan=False)


def _mechanical(data, error):
    """Result of the job, refused with ``error`` when it is an imposed
    deformation (no moving load, no resistance)."""
    result = _results[data["job"]]
    if result.get("kind") == "thermal":
        raise ValueError(error)
    return result


def _model_with_slabs(result, data):
    """Model of the result with the slabs of the page (one per section, or
    None): display-only data, they never trigger an analysis."""
    from .models import CompositeSlab

    model = Model.model_validate(result["model"])
    composites = data.get("composites")
    if composites is not None:
        for section, slab in zip(model.sections, composites):
            section.composite = (
                None if slab is None else CompositeSlab.model_validate(slab)
            )
    return model


def _index(data, result, error):
    index = data.get("index")
    if index is None:
        return None
    if not 0 <= int(index) < len(result["x"]):
        raise ValueError(error)
    return int(index)


def _defaults(data):
    return default_model().model_dump()


def _validate_project(data):
    return validate_project(data["text"])


def _analyse(data):
    value = analyse(Model.model_validate(data["model"]))
    _results[data["job"]] = value
    for key in list(_results)[:-3]:
        del _results[key]
    return value


def _compare(data):
    return analyse(Model.model_validate(data["model"]))


def _stress(data):
    from .engine import stress_all, stress_at

    result = _mechanical(data, "thermal.stress")
    index = _index(data, result, "stress.request") or 0
    model = _model_with_slabs(result, data)
    if data.get("all"):
        return stress_all(model, result)
    return stress_at(model, result, index)


def _section_properties(data):
    from .models import Section
    from .section_props import section_properties

    return section_properties(Section.model_validate(data["section"]))


def _drawn_section(data):
    # v1.06: section designer (outlines from the page, back to front).
    from .drawn_section import outlines_properties

    return outlines_properties(data["outlines"], data.get("mesh_size"))


def _resistance(data):
    """Every station of the analysis, or the calculation sheet at ``index``."""
    from .models import Resistance
    from .resistance import resistance_all

    result = _mechanical(data, "thermal.resistance")
    index = _index(data, result, "resistance.request")
    settings = Resistance.model_validate(data["settings"])
    return resistance_all(_model_with_slabs(result, data), result, settings, index)


def _evaluation(data):
    """v1.09: live load capacity factor F at every station (S6 14.15)."""
    from .evaluation import evaluation_all
    from .models import Resistance

    result = _mechanical(data, "thermal.resistance")
    settings = Resistance.model_validate(data["settings"])
    return evaluation_all(_model_with_slabs(result, data), result, settings)


def _axle_factor(data):
    from .distribution import truck_fraction

    return truck_fraction(Model.model_validate(data["model"]))


def _modal(data):
    from .modal import analyse_modal

    return analyse_modal(Model.model_validate(data["model"]))


def _influence(data):
    result = _mechanical(data, "thermal.snapshot")
    index, nx = int(data.get("index", 0)), len(result["x"])
    support = data.get("support")
    return influence(
        Model.model_validate(result["model"]),
        index,
        None if support is None else int(support),
        result["case_max"][nx + index] if 0 <= index < nx else None,
        result["case_min"][nx + index] if 0 <= index < nx else None,
    )


def _traverse(data):
    result = _mechanical(data, "thermal.snapshot")
    direction = data.get("direction", "forward")
    if direction not in ("forward", "reverse"):
        raise ValueError("vehicle.direction")
    model = Model.model_validate(result["model"])
    return traverse(model, direction, int(data.get("frames", 60)))


def _snapshot(data):
    result = _mechanical(data, "thermal.snapshot")
    model = Model.model_validate(result["model"])
    index, sense = data.get("index", 0), data.get("sense", "max")
    if sense not in ("min", "max") or not 0 <= index < len(result["case_max"]):
        raise ValueError("result.index")
    record = result["case_" + sense][index]
    if data.get("position") is not None:
        position, direction = data["position"], data.get("direction", "forward")
        if not -1200 <= position <= 1200 or direction not in ("forward", "reverse"):
            raise ValueError("vehicle.position")
        record = position_record(model, position, direction)
    return snapshot(model, record, index, sense)


def _excel(data):
    # openpyxl is optional in the browser: a blocked download must not prevent
    # the analysis from starting.
    from .exports import excel_bytes
    from .models import Distribution, ModalSettings

    result = _results[data["job"]]
    language = data.get("lang", "fr")
    if language not in ("en", "fr"):
        raise ValueError("language")
    model = Model.model_validate(result["model"])
    # Neither changes the analysis: export the current settings.
    if "modal" in data:
        model.modal = ModalSettings.model_validate(data["modal"])
    if "distribution" in data:
        model.distribution = Distribution.model_validate(data["distribution"])
    info = {
        "name": str(data.get("name") or "")[:120],
        "exported": str(data.get("exported") or "")[:40],
    }
    return base64.b64encode(excel_bytes(result, language, model, info)).decode("ascii")


ACTIONS = {
    "defaults": _defaults,
    "validate_project": _validate_project,
    "analyse": _analyse,
    "compare": _compare,
    "stress": _stress,
    "section_properties": _section_properties,
    "drawn_section": _drawn_section,
    "resistance": _resistance,
    "evaluation": _evaluation,
    "axle_factor": _axle_factor,
    "modal": _modal,
    "influence": _influence,
    "traverse": _traverse,
    "snapshot": _snapshot,
    "excel": _excel,
}
