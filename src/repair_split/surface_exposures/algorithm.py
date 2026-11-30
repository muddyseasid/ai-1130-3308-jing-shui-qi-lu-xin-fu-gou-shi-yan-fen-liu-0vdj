from .contracts import SurfaceExposures


def calculate(request: SurfaceExposures) -> dict:
    arrivals = request.arrivals
    household_assignment = request.household_assignment
    as_of = request.as_of
    first = {}
    unknown = []
    repeated = 0
    for arrival in sorted(arrivals, key=lambda row: (row["at"], row["home"], row["device"])):
        if arrival["at"] > as_of:
            continue
        home = arrival["home"]
        if home not in household_assignment:
            unknown.append(home)
            continue
        if home in first:
            repeated += 1
            continue
        first[home] = {
            "home": home,
            "group": household_assignment[home],
            "entry": arrival["device"],
            "at": arrival["at"],
        }
    return {
        "deduped_exposures": list(first.values()),
        "unknown_homes": sorted(set(unknown)),
        "repeat_count": repeated,
    }


def review(request: SurfaceExposures, output: dict) -> dict:
    if not (
        len(output["deduped_exposures"])
        == len({row["home"] for row in output["deduped_exposures"]})
    ):
        raise ValueError("surface_exposures" + " 结果无法与业务输入对账")
    result = {
        "unique_household_exposures": len(output["deduped_exposures"]),
        "other_channel_repeats": output["repeat_count"],
        "attributions_outside_allocation": len(output["unknown_homes"]),
    }
    return result
