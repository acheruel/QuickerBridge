"""Standard vehicle definitions and the code-specific moving-load cases."""

from itertools import combinations

import numpy as np
import pycba as cba

from .models import LiveLoad
from .sections import self_weight_pieces


CANADIAN_VEHICLES = {"CL625", "CL750QC"}
HL93_VEHICLES = {"HL93Truck", "HL93Tandem"}
# v1.05: S6-25 14.9.3, DLA multiplier of a permit vehicle at controlled speed.
SPEED_DLA = {"le10": 0.30, "le25": 0.50, "le40": 0.75, "gt40": 1.00}
FULL_VEHICLES = HL93_VEHICLES | {"Cooper", "Maintenance"}

# v0.9.97: S6-25 Section 14 evaluation loads (Figure 14.1): CL-W truck,
# level 1 all five axles, level 2 axles 1-4 (0.76 W), level 3 axles 1-3
# (0.48 W). Lane load q by road class (14.9.1.7), with 80 % of the axles of
# the level. v0.9.98: CL-625 only (W = 625 kN); classes C and D share q.
CLW_AXLES = (0.08, 0.2, 0.2, 0.28, 0.24)
CLW_SPACINGS = (3.6, 1.2, 6.6, 6.6)
EVALUATION_AXLES = {"1": 5, "2": 4, "3": 3}
EVALUATION_LANE = {"A": 9.0, "B": 8.0, "CD": 7.0}  # q, kN/m


def evaluation_active(live: LiveLoad) -> bool:
    """A Section 14 evaluation level applies (CL-625 only, v0.9.98)."""
    return live.vehicle == "CL625" and live.evaluation != "design"


def evaluation_vehicle(live: LiveLoad):
    """CLi-W axle loads (kN) and spacings (m) of the evaluation level."""
    w = 625.0
    n = EVALUATION_AXLES[live.evaluation]
    return [round(f * w, 6) for f in CLW_AXLES[:n]], list(CLW_SPACINGS[: n - 1])


def vehicle_data(live: LiveLoad, rear_spacing: float | None = None):
    """Return the nominal PyCBA axle pattern in kN and m.

    ``rear_spacing`` is used only by the variable-spacing HL-93 truck.  Its
    range is enveloped by :func:`vehicle_variants` during an analysis.
    """
    if evaluation_active(live):
        veh = cba.Vehicle(*reversed(evaluation_vehicle(live)))
    elif live.vehicle == "CL625":
        veh = cba.VehicleLibrary.CA.get_cl625()
    elif live.vehicle == "CL750QC":
        veh = cba.VehicleLibrary.CA.get_cl750qc()
    elif live.vehicle == "HL93Truck":
        veh = cba.VehicleLibrary.US.get_hl93_truck(rear_spacing or 4.3)
    elif live.vehicle == "HL93Tandem":
        veh = cba.VehicleLibrary.US.get_hl93_tandem()
    elif live.vehicle == "Cooper":
        veh = cba.VehicleLibrary.US.get_cooper(live.cooper_e)
    elif live.vehicle == "Maintenance":
        veh = cba.Vehicle([2.0], [24.0, 56.0])
    else:
        veh = cba.Vehicle(live.spacings, live.weights)
    return np.asarray(veh.axw, float), np.asarray(veh.axle_coords, float)


def speed_multiplier(live: LiveLoad) -> float:
    """S6-25 14.9.3 multiplier of the DLA (1 when the option is off)."""
    return SPEED_DLA[live.speed] if live.speed_control else 1.0


def dynamic_factor(
    ids, enabled=True, canadian=True, vehicle: str | None = None, speed=1.0
):
    """Return the vehicle dynamic allowance without altering nominal weights.

    ``speed`` multiplies the allowance only (S6-25 14.9.3): 1 + k DLA.
    """
    if not enabled:
        return 1.0
    if vehicle in HL93_VEHICLES:
        # AASHTO LRFD HL-93: IM = 33% on truck/tandem point loads only.
        factor = 1.33
    elif vehicle in {"Cooper", "Maintenance"}:
        return 1.0
    elif len(ids) == 1:
        factor = 1.4
    elif len(ids) == 2 or (canadian and tuple(ids) == (1, 2, 3)):
        factor = 1.3
    else:
        factor = 1.25
    if speed == 1.0:
        return factor
    return 1.0 + speed * (factor - 1.0)


def axle_groups(live: LiveLoad):
    weights, offsets = vehicle_data(live)
    if live.vehicle in FULL_VEHICLES:
        ids = list(range(1, len(weights) + 1))
        return [
            {
                "axles": ids,
                "factor": dynamic_factor(
                    ids, live.dynamic, False, live.vehicle, speed_multiplier(live)
                ),
                "mask": np.ones(len(weights)),
            }
        ]
    groups = []
    for n in range(1, len(weights) + 1):
        for ids in combinations(range(1, len(weights) + 1), n):
            mask = np.array([i + 1 in ids for i in range(len(weights))], float)
            factor = dynamic_factor(
                ids,
                live.dynamic,
                live.vehicle in CANADIAN_VEHICLES,
                live.vehicle,
                speed_multiplier(live),
            )
            groups.append({"axles": list(ids), "factor": factor, "mask": mask})
    return groups


def vehicle_variants(live: LiveLoad):
    """Nominal axle patterns to include in one envelope.

    PyCBA defines the HL-93 rear axle spacing as variable from 4.3 to 9.0 m.
    QuickerBridge checks that full permitted range in 0.25 m increments.
    """
    if live.vehicle != "HL93Truck":
        weights, offsets = vehicle_data(live)
        return [(weights, offsets, {})]
    spacings = np.unique(np.r_[np.arange(4.3, 9.0, 0.25), 9.0])
    return [
        (*vehicle_data(live, float(spacing)), {"rear_spacing": float(spacing)})
        for spacing in spacings
    ]


def lane_parameters(live: LiveLoad):
    """Return the companion UDL and placement used by the selected model.

    The lane load always covers the whole bridge length (``full``): S6:19
    3.8.3.1.3 "bumper-to-bumper" case, a truck with axles at 80 % superimposed
    on a 9 kN/m UDL; the MTQ CL-750-QC (12.6 kN/m) works the same way. This
    matches PyCBA's ``run_load_model(..., w_lane=...)`` companion UDL.
    ``CL750QC`` returns the manual ``lane_fraction``; with ``mtq_auto`` the
    engine picks 63 % or 80 % per response instead (``mtq_lane_fractions``).
    An evaluation level (S6-25 14.9.1.7) takes q of the road class and 80 %.
    """
    if evaluation_active(live):
        return EVALUATION_LANE[live.road_class], 0.8, "full"
    if live.vehicle == "CL625":
        return 9.0, 0.8, "full"
    if live.vehicle == "CL750QC":
        return 12.6, live.lane_fraction, "full"
    if live.vehicle in HL93_VEHICLES:
        return 9.3, 1.0, "full"
    if live.vehicle == "Cooper":
        # PyCBA documents E/10 kip/ft, i.e. about 1.46 E kN/m.
        return live.cooper_e / 10 * 4.4482216 / 0.3048, 1.0, "full"
    if live.vehicle == "Maintenance":
        return 0.0, 1.0, "none"
    return live.lane_w, live.lane_fraction, "full"


def lane_axle_factor(live: LiveLoad, truck_factor: float, record=None) -> float:
    """Point-load factor in a companion-lane case; the UDL is never amplified.

    A record carrying ``fraction`` (MTQ automatic 63 % / 80 %) overrides the
    manual ``lane_fraction`` so that a click on an extreme reproduces it.
    """
    if record is not None and record.get("fraction") is not None:
        return float(record["fraction"])
    _, fraction, _ = lane_parameters(live)
    return truck_factor if live.vehicle in HL93_VEHICLES else fraction


def self_weight_intervals(model, starts=None):
    """Girder self-weight with its type allowance, as permanent-load intervals.

    ``input_w`` includes the allowance (it is real weight, hence also mass);
    ``w`` additionally includes the self-weight load factor.
    """
    settings = model.self_weight
    if not settings.apply:
        return []
    if starts is None:
        starts = np.r_[0, np.cumsum([s.length for s in model.spans])]
    out = []
    for i, a, b, w, section in self_weight_pieces(model):
        increase = (
            settings.nebt_increase
            if section.kind == "nebt"
            else settings.steel_increase
        )
        weight = w * (1 + increase / 100)
        out.append(
            {
                "span": i,
                "a": a,
                "b": b,
                "start": float(starts[i] + a),
                "end": float(starts[i] + b),
                "w": weight * settings.factor,
                "input_w": weight,
                "factor": settings.factor,
                "name": f"Self-weight / Poids propre {section.name}",
                "self_weight": True,
            }
        )
    return out


def dead_intervals(model):
    starts = np.r_[0, np.cumsum([s.length for s in model.spans])]
    intervals = self_weight_intervals(model, starts)
    for load in model.dead:
        for i, span in enumerate(model.spans):
            if load.span in (-1, i) and load.w:
                a = load.start * span.length
                b = load.end * span.length
                intervals.append(
                    {
                        "span": i,
                        "a": a,
                        "b": b,
                        "start": starts[i] + a,
                        "end": starts[i] + b,
                        "w": load.w * load.factor,
                        "input_w": load.w,
                        "factor": load.factor,
                        "name": load.name,
                    }
                )
    return intervals
