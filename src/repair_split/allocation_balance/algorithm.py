from .contracts import AllocationBalance
from collections import Counter
from math import erfc, exp, fsum, lgamma, log, log1p, sqrt


def calculate(request: AllocationBalance) -> dict:
    deduped_exposures = request.deduped_exposures
    allocation = request.allocation
    minimum_sample = request.minimum_sample
    srm_cutoff = request.srm_cutoff
    if not 0 < allocation < 1 or minimum_sample < 1 or srm_cutoff <= 0:
        raise ValueError("invalid sample ratio policy")
    observed = Counter(row["group"] for row in deduped_exposures)
    if observed.keys() - {"offer", "control"}:
        raise ValueError("unknown assignment group")
    size = sum(observed.values())
    expected = [size * allocation, size * (1 - allocation)]
    counts = [observed["offer"], observed["control"]]
    stat = sum((count - target) ** 2 / target for count, target in zip(counts, expected) if target)
    method = "pearson"
    probability = erfc(sqrt(stat / 2)) if size else None
    if size and min(expected) < 5:
        method = "exact_binomial"
        log_total = lgamma(size + 1)
        log_offer, log_baseline = log(allocation), log1p(-allocation)

        def binomial_log_mass(offers):
            baseline = size - offers
            return (
                log_total
                - lgamma(offers + 1)
                - lgamma(baseline + 1)
                + offers * log_offer
                + baseline * log_baseline
            )

        observed_mass = binomial_log_mass(counts[0])
        masses = (binomial_log_mass(k) for k in range(size + 1))
        probability = min(
            1.0, fsum(exp(weight) for weight in masses if weight <= observed_mass + 1e-12)
        )
    if size < minimum_sample or min(expected) < 1:
        health = "WAIT_SAMPLE"
    elif probability <= erfc(sqrt(srm_cutoff / 2)):
        health = "RATIO_MISMATCH"
    else:
        health = "BALANCED"
    return {
        "allocation_health": {
            "observed": counts,
            "expected": expected,
            "chi_square": round(stat, 8),
            "status": health,
            "size": size,
            "method": method,
            "probability": round(probability, 8) if probability is not None else None,
        }
    }


def review(request: AllocationBalance, output: dict) -> dict:
    if not (sum(output["allocation_health"]["observed"]) == len(request.deduped_exposures)):
        raise ValueError("allocation_balance" + " 结果无法与业务输入对账")
    result = {
        "evaluated_households": output["allocation_health"]["size"],
        "expected_offer_size": output["allocation_health"]["expected"][0],
        "balance_statistic": output["allocation_health"]["chi_square"],
    }
    return result
