from .contracts import FilterBucket
from hashlib import blake2b
from decimal import Decimal


def calculate(request: FilterBucket) -> dict:
    active_homes = request.active_homes
    revision = request.revision
    allocation = request.allocation
    enabled = request.enabled
    if not revision.strip() or not 0 < allocation < 1:
        raise ValueError("invalid allocation revision")
    namespace = revision.encode()
    cutoff = int(Decimal(str(allocation)) * (1 << 64))
    assignment = {}
    for home in sorted(set(active_homes)):
        hashed = blake2b(namespace + b"\0" + home.encode(), digest_size=8).digest()
        coordinate = int.from_bytes(hashed, "big")
        assignment[home] = "offer" if enabled and coordinate < cutoff else "control"
    return {
        "household_assignment": assignment,
        "experiment_revision": revision,
        "bucket_threshold": cutoff,
    }


def review(request: FilterBucket, output: dict) -> dict:
    if not (set(output["household_assignment"]) == set(request.active_homes)):
        raise ValueError("filter_bucket" + " 结果无法与业务输入对账")
    result = {
        "treatment_assignments": sum(
            group == "offer" for group in output["household_assignment"].values()
        ),
        "control_assignments": sum(
            group == "control" for group in output["household_assignment"].values()
        ),
        "allocation_switch": request.enabled,
    }
    return result
