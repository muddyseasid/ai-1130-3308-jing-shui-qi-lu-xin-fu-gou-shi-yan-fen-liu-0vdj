from .contracts import RolloutQuota

from .dispatch import handoff


def calculate(request: RolloutQuota) -> dict:
    allocation_health = request.allocation_health
    experiment_revision = request.experiment_revision
    enabled = request.enabled
    quota = request.quota
    unknown_homes = request.unknown_homes
    if quota < 0:
        raise ValueError("negative quota")
    health = allocation_health["status"]
    if not enabled:
        status = "HOLD_DISABLED_EXPERIMENT"
    elif health == "BALANCED":
        status = "OPEN_SUBSCRIPTION_QUOTA"
    elif health == "RATIO_MISMATCH":
        status = "FREEZE_SRM_MISMATCH"
    else:
        status = "WAIT_FOR_EXPOSURE"
    outcome = {
        "decision": status,
        "outbound_quota": quota if status == "OPEN_SUBSCRIPTION_QUOTA" else 0,
        "experiment": experiment_revision,
        "allocation": allocation_health,
        "unallocated": unknown_homes,
    }
    outcome["handoff"] = handoff(request, outcome)
    return outcome


def review(request: RolloutQuota, output: dict) -> dict:
    if not (0 <= output["outbound_quota"] <= request.quota):
        raise ValueError("rollout_quota" + " 结果无法与业务输入对账")
    result = {
        "released_filter_count": output["outbound_quota"],
        "holdback_units": request.quota - output["outbound_quota"],
        "unmatched_households": len(output["unallocated"]),
    }
    return result
