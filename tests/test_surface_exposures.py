from copy import deepcopy

import pytest
from repair_split.surface_exposures.service import execute, inspect, schema
from repair_split.surface_exposures.contracts import StageInputError


from conftest import value_at


BASE_INPUT = {
    "arrivals": [
        {"home": "A16", "at": 9, "device": "app"},
        {"home": "A16", "at": 10, "device": "web"},
        {"home": "B22", "at": 9, "device": "app"},
        {"home": "C13", "at": 9, "device": "web"},
        {"home": "D02", "at": 9, "device": "web"},
        {"home": "E09", "at": 9, "device": "app"},
        {"home": "G19", "at": 9, "device": "app"},
        {"home": "H14", "at": 9, "device": "app"},
    ],
    "household_assignment": {
        "A16": "control",
        "B22": "control",
        "C13": "offer",
        "D02": "control",
        "E09": "control",
        "G19": "control",
        "H14": "offer",
    },
    "as_of": 12,
}


@pytest.fixture
def inputs():
    return deepcopy(BASE_INPUT)


def test_surface_exposures_reference(inputs):
    payload = execute(inputs)
    assert value_at(payload, "repeat_count") == 1
    assert value_at(payload, "deduped_exposures.0.entry") == "app"


def test_repeated_clients_are_not_two_experiment_participants(inputs):
    amendment = {
        "arrivals": [
            {"home": "A16", "at": 9, "device": "web"},
            {"home": "A16", "at": 8, "device": "app"},
        ]
    }
    inputs.update(amendment)
    payload = execute(inputs)
    assert value_at(payload, "repeat_count") == 1
    assert value_at(payload, "deduped_exposures.0.at") == 8


def test_receipt_covers_only_relevant_fields(inputs):
    first = inspect(inputs)
    unrelated = {**inputs, "unused_field_from_other_stage": [8, 3, 1]}
    second = inspect(unrelated)
    assert first == second
    assert first["data"] == execute(inputs)
    assert len(first["input_sha256"]) == 64
    assert len(first["output_sha256"]) == 64
    assert first["stage"] == "surface_exposures"


def test_schema_identifies_missing_inputs(inputs):
    del inputs["arrivals"]
    with pytest.raises(StageInputError) as problem:
        inspect(inputs)
    assert problem.value.fields[0]["field"] == "arrivals"
    assert "arrivals" in schema()["required"]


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
