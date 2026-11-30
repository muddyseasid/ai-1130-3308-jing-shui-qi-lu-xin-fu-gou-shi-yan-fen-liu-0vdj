from .contracts import HomeSegment
from collections import defaultdict


def calculate(request: HomeSegment) -> dict:
    households = request.households
    as_of = request.as_of
    versions = defaultdict(dict)
    for row in households:
        effective = row["valid_since"]
        home = row["key"]
        state = row["plan"]
        if not home or state not in {"active", "expired", "paused"}:
            raise ValueError("invalid membership record")
        if effective <= as_of and versions[home].setdefault(effective, state) != state:
            raise ValueError("conflicting household membership")
    qualified = []
    excluded = []
    for home, timeline in sorted(versions.items()):
        target = qualified if timeline[max(timeline)] == "active" else excluded
        target.append(home)
    return {"active_homes": qualified, "inactive_homes": excluded}


def review(request: HomeSegment, output: dict) -> dict:
    if not (set(output["active_homes"]).isdisjoint(output["inactive_homes"])):
        raise ValueError("home_segment" + " 结果无法与业务输入对账")
    result = {
        "eligible_filter_homes": len(output["active_homes"]),
        "expired_or_paused_homes": len(output["inactive_homes"]),
        "future_entitlement_versions": sum(
            row["valid_since"] > request.as_of for row in request.households
        ),
    }
    unresolved_entitlement = {
        entry["key"] for entry in request.households if entry["valid_since"] > request.as_of
    }
    newest_visible_eligibility = max(
        (
            entry["valid_since"]
            for entry in request.households
            if entry["key"] in output["active_homes"] and entry["valid_since"] <= request.as_of
        ),
        default=None,
    )
    result["homes_with_future_changes"] = sorted(unresolved_entitlement)
    result["newest_known_active_entitlement"] = newest_visible_eligibility
    return result
