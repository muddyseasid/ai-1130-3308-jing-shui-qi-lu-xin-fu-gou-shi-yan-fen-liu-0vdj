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


POLICY = "按时点选保修资格，后到或相同生效时点的冲突记录不覆盖有效权益。"
STAGE = "home_segment"


class HouseholdsRow(TypedDict):
    key: StrictStr
    plan: StrictStr
    valid_since: StrictInt


class HomeSegment(BaseModel):
    model_config = ConfigDict(extra="ignore", strict=True, allow_inf_nan=False)

    households: list[HouseholdsRow]
    as_of: StrictInt

    @model_validator(mode="after")
    def check_business_contract(self) -> Self:
        if self.as_of < 0:
            raise ValueError("锁定保修日序不可为负")
        if any(record["valid_since"] < 0 for record in self.households):
            raise ValueError("保修记录有错误日序")
        return self


class StageInputError(ValueError):
    def __init__(self, fields: list[dict[str, str]]):
        self.stage = STAGE
        self.fields = fields
        super().__init__(f"{STAGE} 输入无效：" + "、".join(field["field"] for field in fields))


def decode(values: Mapping) -> HomeSegment:
    try:
        return HomeSegment.model_validate(values)
    except ValidationError as error:
        issues = []
        for failure in error.errors(include_input=False, include_context=False, include_url=False):
            key = ".".join(str(piece) for piece in failure["loc"])
            issues.append({"field": key, "kind": failure["type"]})
        raise StageInputError(issues) from error


def inventory() -> dict:
    model = HomeSegment.model_json_schema()
    return dict(
        stage=STAGE,
        policy=POLICY,
        fields=model["properties"],
        required=model["required"],
        definitions=model.get("$defs", {}),
    )
