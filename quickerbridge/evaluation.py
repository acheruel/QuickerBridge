"""Live load capacity factor F of the steel girders, CSA S6 Section 14 (v1.09).

At every station, for the moment and for the shear (14.15.2.1):

    F = (U Rr − Σ αD D − Σ αA A) / (αL L (1 + ID))

* Rr: factored resistance of ``resistance.py`` (Section 10, φ included);
* U: resistance adjustment factor (14.14.2), entered or read in Table 14.10
  for the failure mode of the station (``moment_u``, ``shear_u``);
* D: factored permanent effects of the analysis; L: the rest of the envelope,
  so the factored live load with its dynamic load allowance and its transverse
  fraction. Both as analysed: the program does not choose the load factors.

The moment resistance may depend on the moment itself (Frd of 10.10.4.4, class
3 composite section in M−). F is then the live load multiplier at which the
effect reaches U Rr computed *for that effect*: D + F L = U Rr(D + F L).
Combined moment and shear (10.10.5.2, webs relying on the tension field) follow
14.15.4 by iteration: 0.727 Mf/(U Mr) + 0.455 Vf/(U Vr) = 1.

F < 0: the permanent loads alone exceed U Rr. F is None where the live load has
no effect. Posting (14.17) and the mean load method (14.15.2.3) are not covered.
"""

from .models import Resistance
from .resistance import (
    end_panels,
    moment_check,
    simply_supported,
    station_bases,
    unbraced_segments,
)

# Table 14.10, structural steel (φ of 10.5.7) and slab on steel girder.
U_TABLE = {
    "plastic": 1.00,
    "yield": 1.06,
    "ltb_inelastic": 1.04,
    "ltb_elastic": 0.96,
    "composite": 0.96,
    "shear_stocky": 1.02,
    "shear_tension": 1.03,
}
# 14.14.2: "Where no value for U is specified in Table 14.10 ..., U = 1.0".
U_OTHER = 1.00
# Below this share of the largest live effect, the live load does nothing here.
NO_EFFECT = 1e-6


def moment_u(kind: str, m: dict):
    """(category, U) of a moment resistance of ``section_resistance``."""
    if kind == "composite":
        return "composite", U_TABLE["composite"]
    case = m["ltb"]["case"]
    if case == "plateau":
        category = "plastic" if m["class"] <= 2 else "yield"
    else:
        category = "ltb_" + case
    if m.get("frd") and U_TABLE[category] > U_OTHER:
        # Class 4 web (10.10.4.4): not in the table.
        return "slender", U_OTHER
    return category, U_TABLE[category]


def shear_u(v: dict):
    """(category, U) of a shear resistance of ``resistance.shear``."""
    if v["case"] == "a":
        return "shear_stocky", U_TABLE["shear_stocky"]
    if v["tension_field"]:
        return "shear_tension", U_TABLE["shear_tension"]
    return "shear_slender", U_OTHER  # web buckling, no tension field


def largest_multiplier(usage, high: float) -> float:
    """Largest F in [0, high] with ``usage(F) <= 1``; usage(0) <= 1 < usage(high)."""
    low = 0.0
    for _ in range(60):
        mid = (low + high) / 2
        if usage(mid) <= 1:
            low = mid
        else:
            high = mid
    return low


def moment_factor(m: dict, u: float, dead: float, live: float, mfd: float = 0.0):
    """(F, Rr at F) for a moment of one sign (kN·m).

    ``dead`` is negative when the permanent load relieves this sign, ``live``
    is > 0, ``mfd`` is the part of ``dead`` carried by the girder alone.
    """

    def capacity(f):
        return moment_check(m, max(dead + f * live, 0.0), mfd)["Mr"]

    mr = capacity(0.0)
    f = (u * mr - dead) / live
    if f <= 0 or not (m.get("frd") or m.get("method") == "elastic"):
        return f, mr

    def usage(k):
        cap = u * capacity(k)
        effect = dead + k * live
        return effect / cap if cap > 0 else 2.0

    while usage(f) <= 1:  # the resistance grew with the moment
        f *= 1.5
        if f > 1e6:
            return f, capacity(f)
    f = largest_multiplier(usage, f)
    return f, capacity(f)


def station_factors(base, dead_m, live_m, dead_v, live_v, mfd, settings: Resistance):
    """F of one station: {"M", "V", "MV"}.

    ``live_m``, ``live_v``: (lowest, highest) factored live effects, <= 0 and
    >= 0. ``mfd``: girder-alone part of the permanent hogging moment.
    """
    out, moments = {}, []
    for key, sign, live in (
        ("positive", 1, live_m[1]),
        ("negative", -1, -live_m[0]),
    ):
        if key not in base:
            continue
        category, u = moment_u(base["kind"], base[key])
        u = settings.u_moment or u
        moments.append((base[key], u, sign * dead_m, live, mfd if sign < 0 else 0.0))
        if live <= 0:
            continue
        f, mr = moment_factor(*moments[-1])
        if "M" not in out or f < out["M"]["F"]:
            out["M"] = {
                "F": f,
                "sign": sign,
                "D": sign * dead_m,
                "L": live,
                "R": mr,
                "U": u,
                "category": category,
            }
    v = base["shear"]
    category, u = shear_u(v)
    u = settings.u_shear or u
    for sign, live in ((1, live_v[1]), (-1, -live_v[0])):
        if live <= 0:
            continue
        f = (u * v["Vr"] - sign * dead_v) / live
        if "V" not in out or f < out["V"]["F"]:
            out["V"] = {
                "F": f,
                "sign": sign,
                "D": sign * dead_v,
                "L": live,
                "R": v["Vr"],
                "U": u,
                "category": category,
            }
    if v["tension_field"] and "M" in out and "V" in out:
        out["MV"] = {"F": _interaction(moments, u * v["Vr"], dead_v, live_v)}
    return out


def _interaction(moments, ur_v, dead_v, live_v):
    """F of 0.727 Mf/(U Mr) + 0.455 Vf/(U Vr) = 1 (10.10.5.2, 14.15.4); 0 when
    the permanent loads alone exceed it."""

    def usage(f):
        rm = 0.0
        for m, u, dead, live, mfd in moments:
            effect = max(dead + f * live, 0.0)
            cap = u * moment_check(m, effect, mfd)["Mr"]
            rm = max(rm, effect / cap if cap > 0 else 2.0)
        vf = max(abs(dead_v + f * live_v[1]), abs(dead_v + f * live_v[0]))
        return 0.727 * rm + 0.455 * vf / ur_v

    if usage(0.0) > 1:
        return 0.0
    high = 1.0
    while usage(high) <= 1:
        high *= 2
    return largest_multiplier(usage, high)


def evaluation_all(model, result, settings: Resistance) -> dict:
    """F at every station, its terms, and the smallest values."""
    from .engine import stage_effects

    if result.get("kind") == "thermal":
        raise ValueError("thermal.resistance")
    if model.load_mode != "both":
        raise ValueError("evaluation.load_mode")
    negative = not simply_supported(model)
    segments = (
        unbraced_segments(model, result, settings) if settings.omega2_auto else None
    )
    panels = end_panels(model, result, settings)
    m_sw, m_dead_steel, _ = stage_effects(model, result)["M"]
    dead, high, low = result["dead"], result["max"], result["min"]
    effects = {
        k: [
            (lo - d, hi - d) for lo, hi, d in zip(low[k], high[k], dead[k], strict=True)
        ]
        for k in ("M", "V")
    }
    floor = {
        k: NO_EFFECT * max(max(-lo, hi) for lo, hi in pairs)
        for k, pairs in effects.items()
    }

    def live(k, i):
        lo, hi = effects[k][i]
        return (lo if lo < -floor[k] else 0.0, hi if hi > floor[k] else 0.0)

    rows = {"M": [], "V": [], "MV": []}
    for i, station in enumerate(
        station_bases(model, result, settings, negative, segments, panels)
    ):
        found = {}
        if station is not None:
            found = station_factors(
                station[2],
                dead["M"][i],
                live("M", i),
                dead["V"][i],
                live("V", i),
                max(-(m_sw[i] + m_dead_steel[i]), 0.0),
                settings,
            )
        for key, values in rows.items():
            values.append(found.get(key))
    summary = {}
    for key, values in rows.items():
        known = [(v["F"], i) for i, v in enumerate(values) if v]
        if known:
            f, i = min(known)
            summary[key] = {"F": f, "index": i, "x": result["x"][i]}
    return {
        "rows": rows,
        "summary": summary,
        "table": U_TABLE | {"other": U_OTHER},
        "has_negative": negative,
        # 14.8: a permanent load that relieves the live load needs the smallest
        # αD; the analysis uses one factor for the whole bridge.
        "relieving": sorted(
            {
                key
                for key in ("M", "V")
                for v in rows[key]
                if v and v["D"] < 0 and v["F"] < 1
            }
        ),
    }
