from copy import deepcopy

import pytest
from repair_split.rollout_quota.service import execute, inspect, schema
from repair_split.rollout_quota.contracts import StageInputError


from conftest import value_at


BASE_INPUT = {
    "allocation_health": {
        "observed": [2, 5],
        "expected": [3.5, 3.5],
        "chi_square": 1.28571429,
        "status": "BALANCED",
        "size": 7,
        "method": "exact_binomial",
        "probability": 0.453125,
    },
    "experiment_revision": "refill-hh-4",
    "enabled": True,
    "quota": 200,
    "unknown_homes": [],
}


@pytest.fixture
def inputs():
    return deepcopy(BASE_INPUT)


def test_rollout_quota_reference(inputs):
    payload = execute(inputs)
    assert value_at(payload, "decision") == "OPEN_SUBSCRIPTION_QUOTA"
    assert value_at(payload, "outbound_quota") == 200


def test_executable_release_never_reuses_previous_experiment_health(inputs):
    amendment = {"enabled": False}
    inputs.update(amendment)
    payload = execute(inputs)
    assert value_at(payload, "decision") == "HOLD_DISABLED_EXPERIMENT"
    assert value_at(payload, "outbound_quota") == 0


def test_invalid_group_balance_cannot_receive_any_quota(inputs):
    amendment = {"allocation_health": {"status": "RATIO_MISMATCH"}}
    inputs.update(amendment)
    payload = execute(inputs)
    assert value_at(payload, "decision") == "FREEZE_SRM_MISMATCH"
    assert value_at(payload, "outbound_quota") == 0


def test_receipt_covers_only_relevant_fields(inputs):
    first = inspect(inputs)
    unrelated = {**inputs, "unused_field_from_other_stage": [8, 3, 1]}
    second = inspect(unrelated)
    assert first == second
    assert first["data"] == execute(inputs)
    assert len(first["input_sha256"]) == 64
    assert len(first["output_sha256"]) == 64
    assert first["stage"] == "rollout_quota"


def test_schema_identifies_missing_inputs(inputs):
    del inputs["allocation_health"]
    with pytest.raises(StageInputError) as problem:
        inspect(inputs)
    assert problem.value.fields[0]["field"] == "allocation_health"
    assert "allocation_health" in schema()["required"]


def test_stage_observations_are_present_and_stable(inputs):
    stage_record = inspect(inputs)
    assert stage_record["observations"]
    assert stage_record["observations"] == inspect(inputs)["observations"]


def test_stage_never_mutates_the_request(inputs):
    pristine = deepcopy(inputs)
    first = execute(inputs)
    second = execute(inputs)
    assert inputs == pristine
    assert first == second
    assert first is not second
