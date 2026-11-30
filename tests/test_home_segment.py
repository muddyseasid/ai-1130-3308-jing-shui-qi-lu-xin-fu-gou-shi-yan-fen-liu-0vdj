from copy import deepcopy

import pytest
from repair_split.home_segment.service import execute, inspect, schema
from repair_split.home_segment.contracts import StageInputError


from conftest import value_at


BASE_INPUT = {
    "households": [
        {"key": "A16", "plan": "active", "valid_since": 1},
        {"key": "B22", "plan": "active", "valid_since": 2},
        {"key": "C13", "plan": "active", "valid_since": 2},
        {"key": "D02", "plan": "active", "valid_since": 3},
        {"key": "E09", "plan": "active", "valid_since": 4},
        {"key": "F91", "plan": "expired", "valid_since": 1},
        {"key": "G19", "plan": "active", "valid_since": 3},
        {"key": "H14", "plan": "active", "valid_since": 3},
    ],
    "as_of": 12,
}


@pytest.fixture
def inputs():
    return deepcopy(BASE_INPUT)


def test_home_segment_reference(inputs):
    payload = execute(inputs)
    assert value_at(payload, "inactive_homes") == ["F91"]
    assert value_at(payload, "active_homes.0") == "A16"


def test_future_household_status_cannot_leak_into_the_split(inputs):
    amendment = {"as_of": 1}
    inputs.update(amendment)
    payload = execute(inputs)
    assert value_at(payload, "active_homes") == ["A16"]
    assert value_at(payload, "inactive_homes") == ["F91"]


def test_receipt_covers_only_relevant_fields(inputs):
    first = inspect(inputs)
    unrelated = {**inputs, "unused_field_from_other_stage": [8, 3, 1]}
    second = inspect(unrelated)
    assert first == second
    assert first["data"] == execute(inputs)
    assert len(first["input_sha256"]) == 64
    assert len(first["output_sha256"]) == 64
    assert first["stage"] == "home_segment"


def test_schema_identifies_missing_inputs(inputs):
    del inputs["households"]
    with pytest.raises(StageInputError) as problem:
        inspect(inputs)
    assert problem.value.fields[0]["field"] == "households"
    assert "households" in schema()["required"]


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
