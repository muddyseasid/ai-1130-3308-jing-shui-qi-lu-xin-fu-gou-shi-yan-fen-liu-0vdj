from collections.abc import Mapping
from typing import Self

from pydantic import (
    BaseModel,
    ConfigDict,
    JsonValue,
    StrictBool,
    StrictInt,
    StrictStr,
    ValidationError,
    model_validator,
)


from typing_extensions import NotRequired, TypedDict


POLICY = "只计符合保修范围且已知的首次家庭到访，并单独统计未分配到访。"
STAGE = "surface_exposures"


class ArrivalsRow(TypedDict):
    at: StrictInt
    device: StrictStr
    home: StrictStr


class SurfaceExposures(BaseModel):
    model_config = ConfigDict(extra="ignore", strict=True, allow_inf_nan=False)

    arrivals: list[ArrivalsRow]
    household_assignment: dict[str, JsonValue]
    as_of: StrictInt

    @model_validator(mode="after")
    def check_business_contract(self) -> Self:
        if any(not entry["home"] or not entry["device"] for entry in self.arrivals):
            raise ValueError("到访日志须包含家庭和终端")
        if any(group not in {"offer", "control"} for group in self.household_assignment.values()):
            raise ValueError("观察中的家庭分组不受支持")
        return self


class StageInputError(ValueError):
    def __init__(self, fields: list[dict[str, str]]):
        self.stage = STAGE
        self.fields = fields
        super().__init__(f"{STAGE} 输入无效：" + "、".join(field["field"] for field in fields))


def decode(values: Mapping) -> SurfaceExposures:
    try:
        return SurfaceExposures.model_validate(values)
    except ValidationError as error:
        issues = []
        for failure in error.errors(include_input=False, include_context=False, include_url=False):
            key = ".".join(str(piece) for piece in failure["loc"])
            issues.append({"field": key, "kind": failure["type"]})
        raise StageInputError(issues) from error


def inventory() -> dict:
    model = SurfaceExposures.model_json_schema()
    return dict(
        stage=STAGE,
        policy=POLICY,
        fields=model["properties"],
        required=model["required"],
        definitions=model.get("$defs", {}),
    )
