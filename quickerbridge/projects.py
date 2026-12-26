"""Versioned QuickerBridge project-file serialization and validation."""

from datetime import datetime, timezone
import json

from pydantic import BaseModel, ConfigDict, Field

from .models import Model
from .version import APP_VERSION


FORMAT = "QuickerBridgeProject"
SCHEMA_VERSION = 23
MAX_PROJECT_BYTES = 1024 * 1024


class ProjectFile(BaseModel):
    model_config = ConfigDict(extra="forbid")

    format: str
    schema_version: int
    app_version: str
    name: str = Field(min_length=1, max_length=120)
    saved_at: datetime
    model: Model


def create_project(model: Model, name: str, saved_at: datetime | None = None) -> dict:
    saved_at = saved_at or datetime.now(timezone.utc)
    project = ProjectFile(
        format=FORMAT,
        schema_version=SCHEMA_VERSION,
        app_version=APP_VERSION,
        name=name.strip() or "QuickerBridge project",
        saved_at=saved_at,
        model=model,
    )
    return project.model_dump(mode="json")


def validate_project(text: str) -> dict:
    if len(text.encode("utf-8")) > MAX_PROJECT_BYTES:
        raise ValueError("project.too_large")
    try:
        raw = json.loads(text)
    except (json.JSONDecodeError, TypeError) as error:
        raise ValueError("project.invalid_json") from error
    if not isinstance(raw, dict) or raw.get("format") != FORMAT:
        raise ValueError("project.format")
    version = raw.get("schema_version")
    if not isinstance(version, int) or version > SCHEMA_VERSION:
        raise ValueError("project.version")
    if version <= 6 and isinstance(raw.get("model"), dict):
        # v0.9 offered one enveloped FT ("effect"); zones replace it in v0.9.1.
        distribution = raw["model"].get("distribution")
        if isinstance(distribution, dict):
            distribution.pop("effect", None)
    if version < 10 and isinstance(raw.get("model"), dict):
        model = raw["model"]
        # v0.9.6 (schema 9) stored the stress stages globally; they are now
        # one choice per permanent load, the self-weight on the girder alone.
        stress = model.pop("stress", None)
        if isinstance(stress, dict) and stress.get("dead") == "steel":
            for load in model.get("dead") or []:
                if isinstance(load, dict):
                    load.setdefault("stage", "steel")
        # The thermal reference depth now comes from the sections; older
        # projects keep the depth they were saved with.
        if isinstance(model.get("thermal"), dict):
            model["thermal"].setdefault("depth_source", "manual")
    if version < 14 and isinstance(raw.get("model"), dict):
        model = raw["model"]
        # v0.9.97: the pedestrian load uses the S6-25 expression only (the
        # editable a, b, p min, p max of v0.9.96 are gone) and the lane UDL
        # is always placed on the spans that increase each effect.
        pedestrian = model.get("pedestrian")
        if isinstance(pedestrian, dict):
            for key in ("a", "b", "p_min", "p_max"):
                pedestrian.pop(key, None)
        if isinstance(model.get("live"), dict):
            model["live"]["lane_extent"] = "spans"
    if isinstance(raw.get("model"), dict):
        # v0.9.5 briefly had a constant support section (support_length); it
        # overrode the non-prismatic zones and was removed in v0.9.6.
        raw["model"].pop("support_length", None)
    if version < 17 and isinstance(raw.get("model"), dict):
        raw["model"]["precision"] = "auto"
    if version == 22 and isinstance(raw.get("model"), dict):
        # v1.08 could check a double bearing stiffener with the Eurocode; since
        # v1.09 the program follows S6 only. Ft = 0 at the ends is the safe side.
        resistance = raw["model"].get("resistance")
        if isinstance(resistance, dict):
            resistance.pop("end_post_spacing", None)
            resistance.pop("end_post_area", None)
            if resistance.get("end_panel") == "post":
                resistance["end_panel"] = "free"
    if version < 5 and isinstance(raw.get("model"), dict):
        # Before v0.8.6 the girder self-weight was never added automatically;
        # older projects keep the results they were saved with.
        raw["model"].setdefault("self_weight", {"apply": False})
    if version == 1:
        # Earlier tapered projects interpolated every plate dimension and E.
        # Upgrade only when depth-only interpolation preserves that model.
        model = Model.model_validate(raw.get("model"))
        if model.nonprismatic:
            for span in model.spans:
                for zone in span.zones:
                    if zone.profile == "constant":
                        continue
                    a = model.sections[zone.section]
                    b = model.sections[
                        zone.end_section
                        if zone.end_section is not None
                        else zone.section
                    ]
                    if any(
                        getattr(a, key) != getattr(b, key)
                        for key in (
                            "E",
                            "top_width",
                            "top_thickness",
                            "web_thickness",
                            "bottom_width",
                            "bottom_thickness",
                            "inertia_modifier",
                        )
                    ):
                        raise ValueError("project.legacy_taper")
        raw["schema_version"] = SCHEMA_VERSION
    elif 2 <= version < SCHEMA_VERSION:
        # v0.4 files: zones without ``plates`` keep the start-section
        # convention, which is the default. Pin/roller supports are unchanged.
        raw["schema_version"] = SCHEMA_VERSION
        # v0.5-v0.7 files have no ``modal`` block: the defaults apply.
        # Schema 4 files have no isostatic spans (``simple`` defaults false).
        # Schema 12 and older: the lane UDL takes the new default extent
        # (loaded spans, v0.9.96) and the live load stays the vehicle.
        # Schema 13 and older: no evaluation level (design loads) and no
        # resistance block (defaults).
        # Schema 14 (v0.9.97): the resistance inputs Mf, Vf, φ and bar fy are
        # dropped (efforts from the analysis), road classes C and D become
        # "CD", and a CL-750-QC evaluation level returns to design loads
        # (models.Resistance / models.LiveLoad validators).
        # Schema 15 (v0.9.98): no deck joint (disabled default); a section
        # without composite inertia and M = 1 becomes "girder alone", a
        # multiplier M != 1 stays as entered ("manual", legacy); the
        # resistance compares permanent + live effects (models.Section).
        # Schema 16 (v0.9.99): "standard" / "fine" precision becomes the
        # automatic mesh of v1.0 (engine.mesh); a hinged deck joint is kept.
        # Schema 17 (v1.0 to v1.03): Le of fixed ends from Figure 5.1 d) and
        # no Le entered by hand (models.Distribution defaults).
        # Schema 18 (v1.04): one axle factor for every span and no controlled
        # speed (models.LiveLoad defaults, v1.05).
        # Schema 19 (v1.05): no drawn section (v1.06).
        # Schema 20 (v1.06): no built-up girder, automatic mesh of the drawn
        # sections, Ft = 0 in the end panels (models defaults, v1.07: the only
        # change of result, required by S6-25 10.10.5.1).
        # Schema 21 (v1.07): the manual axle factor now applies to the lane
        # load too, like FT (engine.live_scale, v1.08); results of a lane case
        # with a factor other than 1 change. No end post (models defaults).
    elif version != SCHEMA_VERSION:
        raise ValueError("project.version")
    return ProjectFile.model_validate(raw).model_dump(mode="json")
