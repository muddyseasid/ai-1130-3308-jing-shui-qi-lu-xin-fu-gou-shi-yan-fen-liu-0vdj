from copy import deepcopy

import pytest
from repair_split.allocation_balance.service import execute, inspect, schema
from repair_split.allocation_balance.contracts import StageInputError


from conftest import value_at


BASE_INPUT = {
    "deduped_exposures": [
        {"home": "A16", "group": "control", "entry": "app", "at": 9},
        {"home": "B22", "group": "control", "entry": "app", "at": 9},
        {"home": "C13", "group": "offer", "entry": "web", "at": 9},
        {"home": "D02", "group": "control", "entry": "web", "at": 9},
        {"home": "E09", "group": "control", "entry": "app", "at": 9},
        {"home": "G19", "group": "control", "entry": "app", "at": 9},
        {"home": "H14", "group": "offer", "entry": "app", "at": 9},
    ],
    "allocation": 0.5,
    "minimum_sample": 6,
    "srm_cutoff": 6.635,
}


@pytest.fixture
def inputs():
    return deepcopy(BASE_INPUT)


def test_allocation_balance_reference(inputs):
    payload = execute(inputs)
    assert value_at(payload, "allocation_health.status") == "BALANCED"
    assert value_at(payload, "allocation_health.size") == 7


def test_no_exposure_has_a_distinct_unavailable_srm_state(inputs):
    amendment = {"deduped_exposures": []}
    inputs.update(amendment)
    payload = execute(inputs)
    assert value_at(payload, "allocation_health.chi_square") == 0
    assert value_at(payload, "allocation_health.status") == "WAIT_SAMPLE"


def test_receipt_covers_only_relevant_fields(inputs):
    first = inspect(inputs)
    unrelated = {**inputs, "unused_field_from_other_stage": [8, 3, 1]}
    second = inspect(unrelated)
    assert first == second
    assert first["data"] == execute(inputs)
    assert len(first["input_sha256"]) == 64
    assert len(first["output_sha256"]) == 64
    assert first["stage"] == "allocation_balance"


def test_schema_identifies_missing_inputs(inputs):
    del inputs["deduped_exposures"]
    with pytest.raises(StageInputError) as problem:
        inspect(inputs)
    assert problem.value.fields[0]["field"] == "deduped_exposures"
    assert "deduped_exposures" in schema()["required"]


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
