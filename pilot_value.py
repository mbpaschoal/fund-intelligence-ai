"""Repeatable v7 pilot value and change-management simulation."""

from copy import deepcopy
from dataclasses import asdict, dataclass, replace
from decimal import Decimal
import json


MONTHS = 12
ONCE = ("implementation", "integration", "training")
MONTHLY = ("infrastructure", "maintenance", "supervision", "support", "license")
# All costs are invented BRL amounts. Supervision is program oversight.
# Per-case review and rework are counted only in the handling time.
COSTS = {
    "family_office": {
        "build": (2000, 1000, 1200, 50, 200, 200, 100, 0),
        "contract": (700, 1200, 600, 50, 50, 175, 50, 1250),
    },
    "institutional": {
        "build": (10000, 5400, 2100, 200, 1100, 800, 500, 0),
        "contract": (3500, 6500, 2000, 100, 350, 800, 200, 4500),
    },
}


@dataclass(frozen=True)
class Profile:
    buyer: str
    budget_owner: str
    current_system: str
    exceptions: tuple[str, ...]
    volume: int
    hourly_brl: int
    downside_limit_brl: int


PROFILES = {
    "family_office": Profile(
        "Managing partner", "Finance director", "Spreadsheet with source links",
        ("Duplicate notice", "Missing statement page"), 180, 70, 5000,
    ),
    "institutional": Profile(
        "Head of investment operations", "CFO", "Simulated ERP close with manual exception queue",
        ("Partial settlement across periods", "Currency mismatch"), 900, 95, 35000,
    ),
}

ROLE_TRAINING = {
    "analyst": {
        "en": "Open the sample, check the source and send the exception for review.",
        "pt-BR": "Abra o exemplo, confira a fonte e encaminhe a exceção para revisão.",
    },
    "reviewer": {
        "en": "Check amount, currency and settlement. Reject any item with missing evidence.",
        "pt-BR": "Confira valor, moeda e liquidação. Rejeite itens sem evidência.",
    },
    "operations_lead": {
        "en": "Compare the exception queue and export with the approved close checklist.",
        "pt-BR": "Compare a fila de exceções e a exportação com o checklist de fechamento aprovado.",
    },
}

TARGETS = {
    "activation_rate": 0.75,
    "repeat_rate_among_activated": 0.75,
    "maximum_payback_months": 12,
    "mandatory_review": True,
    "quality_matches": 1.0,
}

PHASES = (
    {
        "phase": "diagnose",
        "owner": "Operations lead",
        "depends_on": "None",
        "exit": "Freeze source set, workload baseline, stop limits and owner assignment.",
        "communication": "Review the baseline and fallback internally with the budget owner.",
    },
    {
        "phase": "shadow_close",
        "owner": "Deployment engineer",
        "depends_on": "diagnose",
        "exit": "Run both workflows on equivalent lots. Require evidence and a human reviewer.",
        "communication": "Show the close checklist and offer the role-specific dry run.",
    },
    {
        "phase": "adversity_rehearsal",
        "owner": "Security reviewer",
        "depends_on": "shadow_close",
        "exit": "Suspend the affected flow, reconcile restored output and pass a manual close.",
        "communication": "Rehearse internal handoff to operations and engineering without sending messages.",
    },
    {
        "phase": "decision",
        "owner": "Operations lead and independent reviewer",
        "depends_on": "adversity_rehearsal",
        "exit": "Require operational, adoption and economic gates and budget-owner sign-off.",
        "communication": "Record the reviewer judgment and budget decision in the simulation.",
    },
)


def paired_lots(profile_name, *, lose_evidence=False):
    """Run scripted work records for matched lots in alternating order."""
    specifications = {
        "family_office": (((24, 6, 3), (9, 7, 3)), ((26, 6, 5), (11, 7, 3))),
        "institutional": (((30, 9, 5), (11, 9, 4)), ((36, 9, 7), (15, 11, 6))),
    }
    activities = ("handling", "review", "rework")
    records = []
    for index, exception in enumerate(PROFILES[profile_name].exceptions):
        expected = {"disposition": "hold_for_review", "source_linked": True}
        workflow_times = dict(zip(("manual", "assisted"), specifications[profile_name][index]))
        order = list(workflow_times) if index == 0 else list(reversed(workflow_times))
        observations = {}
        for workflow in order:
            times = workflow_times[workflow]
            result = {
                "disposition": "hold_for_review",
                "source_linked": (workflow == "manual" or index == 0 or not lose_evidence),
            }
            observations[workflow] = {
                "minutes": dict(zip(activities, times)),
                "total_minutes": sum(times),
                "result": result,
            }
        records.append({
            "id": f"{profile_name}-{index + 1}",
            "exception": exception,
            "items_per_workflow": 1,
            "expected": expected,
            "order": order,
            "observations": observations,
        })
    return records


def _adoption(profile_name, *, support_delayed=False):
    # Role and attendance are invented. Follow-up is a second simulated close.
    roles = ["analyst", "reviewer", "operations_lead", "analyst"]
    statuses = ["repeated", "repeated", "activated", "declined"]
    if profile_name == "institutional":
        roles += ["analyst", "reviewer"]
        statuses += ["repeated", "repeated"]
    if support_delayed:
        statuses[1] = "trained"
    events = [
        {"actor": f"user-{index}", "role": role, "status": status,
         "trained": status != "declined", "declined": status == "declined",
         "completed_first_close": status in ("activated", "repeated"),
         "completed_second_close": status == "repeated"}
        for index, (role, status) in enumerate(zip(roles, statuses), start=1)
    ]
    activated = sum(event["completed_first_close"] for event in events)
    repeated = sum(event["completed_second_close"] for event in events)
    return {
        "events": events,
        "invited": len(events),
        "trained": sum(event["trained"] for event in events),
        "declined": sum(event["declined"] for event in events),
        "activated": activated,
        "repeated": repeated,
        "activation_rate": activated / len(events),
        "repeat_rate_among_activated": repeated / activated,
        "decline_reason": "Analyst prefers the established close worksheet.",
        "response": {
            "en": "Offer assisted practice. Preserve the manual close and record the reason.",
            "pt-BR": "Ofereça prática assistida. Preserve o fechamento manual e registre o motivo.",
        },
        "error_recovery": {
            "en": "Use the keyboard to reopen the exception. If access fails, ask operations to take over manually.",
            "pt-BR": "Use o teclado para reabrir a exceção. Se o acesso falhar, peça à operação para assumir manualmente.",
        },
    }


@dataclass(frozen=True)
class Case:
    volume: int
    adoption: Decimal
    net_minutes: int
    hourly_brl: int
    conversion: Decimal


def _cost_plan(costs):
    return {
        "once_brl": dict(zip(ONCE, costs[:len(ONCE)])),
        "monthly_brl": dict(zip(MONTHLY, costs[len(ONCE):])),
    }


def _economics(case, cost_plan, baseline_minutes):
    hours = Decimal(case.volume * case.net_minutes) * case.adoption * MONTHS / 60
    capacity = hours * case.hourly_brl
    # Negative time savings are lost capacity and incur the full labor cost.
    realizable = capacity * case.conversion if capacity >= 0 else capacity
    initial = sum(cost_plan["once_brl"].values())
    recurring = sum(cost_plan["monthly_brl"].values())
    cost = initial + MONTHS * recurring
    monthly_net = realizable / MONTHS - recurring
    net = realizable - cost
    ratio = net / cost if cost else None
    payback = Decimal(initial) / monthly_net if monthly_net > 0 else None
    if initial == 0 and monthly_net == 0:
        payback = Decimal(0)

    def external(value):
        return float(value.quantize(Decimal("0.000001")))

    return {
        "assumptions": {
            **asdict(case),
            "adoption": float(case.adoption),
            "conversion": float(case.conversion),
            "manual_minutes_per_item": baseline_minutes,
            "assisted_minutes_per_item": baseline_minutes - case.net_minutes,
        },
        "costs": cost_plan,
        "baseline_handling_cost_brl": external(
            Decimal(case.volume * baseline_minutes * case.hourly_brl * MONTHS) / 60
        ),
        "hours_released": external(hours),
        "capacity_brl": external(capacity),
        "realizable_brl": external(realizable),
        "monthly_net_recurring_brl": external(monthly_net),
        "total_incremental_cost_brl": cost,
        "net_brl": external(net),
        "roi": None if ratio is None else external(ratio),
        "payback_months": None if payback is None else external(payback),
    }


def _alternatives(profile_name, paired_lot_records):
    profile = PROFILES[profile_name]
    baseline, assisted = (
        sum(row["observations"][workflow]["total_minutes"] for row in paired_lot_records)
        // len(paired_lot_records)
        for workflow in ("manual", "assisted")
    )
    base = Case(profile.volume, Decimal(".70"), baseline - assisted,
                profile.hourly_brl, Decimal(".50"))
    cases = {
        "conservative": replace(base, volume=base.volume * 3 // 4, adoption=Decimal(".45"),
                                net_minutes=base.net_minutes - 5, conversion=Decimal(".35")),
        "base": base,
        "optimistic": replace(base, volume=base.volume * 5 // 4, adoption=Decimal(".90"),
                              net_minutes=base.net_minutes + 3, conversion=Decimal(".65")),
    }
    price = COSTS[profile_name]
    economic_options = {
        "build": {name: _economics(case, _cost_plan(price["build"]), baseline)
                  for name, case in cases.items()},
        "contract": {
            name: _economics(replace(case, net_minutes=case.net_minutes + 1),
                             _cost_plan(price["contract"]), baseline)
            for name, case in cases.items()
        },
        "maintain": {
            name: _economics(replace(case, adoption=Decimal(0), net_minutes=0),
                             _cost_plan((0,) * 8), baseline)
            for name, case in cases.items()
        },
    }
    extremes = {
        "zero_adoption": _economics(replace(base, adoption=Decimal(0)),
                                    _cost_plan(price["build"]), baseline),
        "high_cost": _economics(base, _cost_plan(tuple(5 * cost for cost in price["build"])), baseline),
        "negative_gain": _economics(replace(base, net_minutes=-10),
                                    _cost_plan(price["build"]), baseline),
        "zero_cost": _economics(base, _cost_plan((0,) * 8), baseline),
        "zero_conversion": _economics(replace(base, conversion=Decimal(0)),
                                       _cost_plan(price["build"]), baseline),
    }
    return economic_options, extremes


def _investment(options, downside_limit_brl):
    gates = {}
    for option in ("build", "contract"):
        base = options[option]["base"]
        gates[option] = {
            "nonnegative_base_net": base["net_brl"] >= 0,
            "payback_within_horizon": (
                base["payback_months"] is not None
                and base["payback_months"] <= TARGETS["maximum_payback_months"]
            ),
            "downside_within_budget": options[option]["conservative"]["net_brl"] >= -downside_limit_brl,
        }
    qualified = [option for option, checks in gates.items() if all(checks.values())]
    choice = max(qualified, key=lambda option: options[option]["base"]["net_brl"], default="maintain")
    return {"choice": choice, "gates": gates}


def _matches_pair(record):
    expected = record.get("expected")
    observations = record.get("observations", {})
    return (
        bool(record.get("id"))
        and expected == {"disposition": "hold_for_review", "source_linked": True}
        and observations.keys() == {"manual", "assisted"}
        and all(observation.get("result") == expected for observation in observations.values())
    )


def _decision(investment, records, adoption, *, recoverable):
    results = {
        "quality": len(records) == 2 and len({r.get("id") for r in records}) == 2
                   and all(_matches_pair(record) for record in records),
        "activation": adoption["activation_rate"] >= TARGETS["activation_rate"],
        "repeat": adoption["repeat_rate_among_activated"] >= TARGETS["repeat_rate_among_activated"],
        "recovery_rehearsed": recoverable,
        "economic_case": investment["choice"] != "maintain",
    }
    if not results["quality"] or not results["recovery_rehearsed"] or not results["economic_case"]:
        action = "stop"
    elif not results["activation"] or not results["repeat"]:
        action = "correct"
    else:
        action = "expand"
    return {
        "action": action,
        "gates": results,
        "approvers": ["Operations lead", "Independent reviewer", "Budget owner"],
        "fallback": "Freeze assisted output. Reopen the prior approved manual close checklist.",
        "retest": "Replay the matched lots, source checks and signed manual close before resuming.",
    }


def _maintenance(*, source_missing, adoption_below_target, export_requested):
    signals = {
        "source_missing": source_missing,
        "adoption_below_target": adoption_below_target,
        "additional_export": export_requested,
    }
    items = [
        {"id": "source_missing", "priority": 0, "owner": "Security reviewer",
         "trigger": "Missing evidence on a proposed close", "action": "Suspend and review source linkage",
         "acceptance": "All proposed close rows retain source evidence on replay"},
        {"id": "adoption_below_target", "priority": 2, "owner": "Operations lead",
         "trigger": "Activation below the target in the rehearsal", "action": "Repeat role training",
         "acceptance": "Rehearsal reaches the activation and repeat-use targets"},
        {"id": "additional_export", "priority": 3, "owner": "Deployment engineer",
         "trigger": "Optional additional format request", "action": "Defer unless export work remains material",
         "acceptance": "Existing source and review fields survive the candidate export"},
    ]
    return {
        "upgrade": "Pin candidate versions, review dependency licenses and notices, rehearse separately and keep the prior release ready for manual rollback.",
        "dependencies": "Python 3.12 standard library. No new package or bundled assets.",
        "support": "Operations lead handles intake and manual close; engineering handles replay; security handles evidence incidents.",
        "prioritization": "Rank evidence loss before adoption and optional export. Reassess after each retest.",
        "queue": sorted((item for item in items if signals[item["id"]]),
                        key=lambda item: item["priority"]),
    }


def report():
    """Return a JSON-serializable synthetic pilot report without external I/O."""
    profiles = {}
    for name, profile in PROFILES.items():
        paired = paired_lots(name)
        adoption = _adoption(name)
        options, extremes = _alternatives(name, paired)
        investment = _investment(options, profile.downside_limit_brl)
        profiles[name] = {
            "profile": asdict(profile),
            "paired_lots": paired,
            "adoption": adoption,
            "alternatives": options,
            "investment": investment,
            "extremes": extremes,
            "decision": _decision(investment, paired, adoption, recoverable=True),
            "counterexamples": {
                "evidence_loss": _decision(investment, paired_lots(name, lose_evidence=True),
                                           adoption, recoverable=True),
                "unrestored_batch": _decision(investment, paired, adoption, recoverable=False),
                "delayed_support": _decision(investment, paired, _adoption(name, support_delayed=True),
                                             recoverable=True),
            },
        }
    return {
        "classification": "synthetic_simulation",
        "version": "7-pilot",
        "horizon_months": MONTHS,
        "currency": "BRL",
        "actual_spend_brl": 0,
        "conversion_hypothesis": "Positive released capacity can displace a fraction of planned paid overtime. Lost capacity incurs its full labor cost.",
        "limits": "Times, prices, participation, quality outcomes and sign-offs are scripted. All values are scenario inputs or derived outputs. Each client remains a separate economic case.",
        "option_scope": {
            "build": "Internal assisted flow alongside the current close, with human review.",
            "contract": "Imaginary licensed platform with the same review gate. Costs and efficiency are invented.",
            "maintain": "Keep the current manual workflow and its baseline labor cost.",
        },
        "operating_phases": deepcopy(PHASES),
        "first_use": deepcopy(ROLE_TRAINING),
        "maintenance": {
            "multiple_signals": _maintenance(source_missing=True, adoption_below_target=True,
                                               export_requested=True),
            "evidence_restored": _maintenance(source_missing=False, adoption_below_target=True,
                                               export_requested=True),
        },
        "targets": TARGETS.copy(),
        "profiles": profiles,
    }


if __name__ == "__main__":
    print(json.dumps(report(), indent=2, allow_nan=False))
