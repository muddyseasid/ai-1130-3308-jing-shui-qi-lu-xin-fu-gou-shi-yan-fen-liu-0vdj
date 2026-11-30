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


POLICY = "以实验版本和家庭键做 BLAKE2b 分桶，每个家庭只有一个展示组。"
STAGE = "filter_bucket"


class FilterBucket(BaseModel):
    model_config = ConfigDict(extra="ignore", strict=True, allow_inf_nan=False)

    active_homes: list[StrictStr]
    revision: StrictStr
    allocation: float
    enabled: StrictBool

    @model_validator(mode="after")
    def check_business_contract(self) -> Self:
        if len(self.revision.encode("utf-8")) > 96:
            raise ValueError("实验命名空间超长")
        if any(not key.strip() for key in self.active_homes):
            raise ValueError("家庭稳定键不可为空")
        return self


class StageInputError(ValueError):
    def __init__(self, fields: list[dict[str, str]]):
        self.stage = STAGE
        self.fields = fields
        super().__init__(f"{STAGE} 输入无效：" + "、".join(field["field"] for field in fields))


def decode(values: Mapping) -> FilterBucket:
    try:
        return FilterBucket.model_validate(values)
    except ValidationError as error:
        issues = []
        for failure in error.errors(include_input=False, include_context=False, include_url=False):
            key = ".".join(str(piece) for piece in failure["loc"])
            issues.append({"field": key, "kind": failure["type"]})
        raise StageInputError(issues) from error


def inventory() -> dict:
    model = FilterBucket.model_json_schema()
    return dict(
        stage=STAGE,
        policy=POLICY,
        fields=model["properties"],
        required=model["required"],
        definitions=model.get("$defs", {}),
    )
