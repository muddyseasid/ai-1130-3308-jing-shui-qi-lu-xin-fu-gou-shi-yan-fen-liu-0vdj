from copy import deepcopy

import pytest
from repair_split.filter_bucket.service import execute, inspect, schema
from repair_split.filter_bucket.contracts import StageInputError


from conftest import value_at


BASE_INPUT = {
    "active_homes": ["A16", "B22", "C13", "D02", "E09", "G19", "H14"],
    "revision": "refill-hh-4",
    "allocation": 0.5,
    "enabled": True,
}


@pytest.fixture
def inputs():
    return deepcopy(BASE_INPUT)


def test_filter_bucket_reference(inputs):
    payload = execute(inputs)
    assert value_at(payload, "household_assignment.A16") == "control"
    assert value_at(payload, "bucket_threshold") == 9223372036854775808


def test_duplicate_home_preserves_the_same_sticky_assignment(inputs):
    amendment = {"active_homes": ["A16", "A16", "B22"]}
    inputs.update(amendment)
    payload = execute(inputs)
    assert value_at(payload, "household_assignment.A16") == "control"


def test_receipt_covers_only_relevant_fields(inputs):
    first = inspect(inputs)
    unrelated = {**inputs, "unused_field_from_other_stage": [8, 3, 1]}
    second = inspect(unrelated)
    assert first == second
    assert first["data"] == execute(inputs)
    assert len(first["input_sha256"]) == 64
    assert len(first["output_sha256"]) == 64
    assert first["stage"] == "filter_bucket"


def test_schema_identifies_missing_inputs(inputs):
    del inputs["active_homes"]
    with pytest.raises(StageInputError) as problem:
        inspect(inputs)
    assert problem.value.fields[0]["field"] == "active_homes"
    assert "active_homes" in schema()["required"]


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
