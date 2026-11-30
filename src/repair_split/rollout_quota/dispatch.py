from .contracts import RolloutQuota


def handoff(request: RolloutQuota, outcome: dict) -> dict:
    """实验运营单给出总配额、实际两组样本与失配方向供增长团队定位埋点。"""
    observed = outcome["allocation"].get("observed", [0, 0])
    expected = outcome["allocation"].get("expected", [0, 0])
    anticipated = {}
    for position, label in enumerate(("试用组", "对照组")):
        gap = observed[position] - expected[position]
        anticipated[label] = {
            "observed_households": observed[position],
            "expected_households": expected[position],
            "sample_delta": round(gap, 6),
            "under_target": gap < 0,
        }
    return {
        "revision_key": request.experiment_revision,
        "deliverable_subscriptions": outcome["outbound_quota"],
        "quota_suppressed": request.quota - outcome["outbound_quota"],
        "recorded_lanes": anticipated,
        "investigate_srm": outcome["decision"] == "FREEZE_SRM_MISMATCH",
    }
