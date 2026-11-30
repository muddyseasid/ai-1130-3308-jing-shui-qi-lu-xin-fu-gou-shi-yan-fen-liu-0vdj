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


POLICY = "以分流健康和活动开关签发当期配额，记录实际采用的实验版本。"
STAGE = "rollout_quota"


class RolloutQuota(BaseModel):
    model_config = ConfigDict(extra="ignore", strict=True, allow_inf_nan=False)

    allocation_health: dict[str, JsonValue]
    experiment_revision: StrictStr
    enabled: StrictBool
    quota: StrictInt
    unknown_homes: list[StrictStr]

    @model_validator(mode="after")
    def check_business_contract(self) -> Self:
        if self.quota > 100_000:
            raise ValueError("单轮订阅配额超过售后承载上限")
        if not self.experiment_revision.strip():
            raise ValueError("签发配额必须指定分流版本")
        return self


class StageInputError(ValueError):
    def __init__(self, fields: list[dict[str, str]]):
        self.stage = STAGE
        self.fields = fields
        super().__init__(f"{STAGE} 输入无效：" + "、".join(field["field"] for field in fields))


def decode(values: Mapping) -> RolloutQuota:
    try:
        return RolloutQuota.model_validate(values)
    except ValidationError as error:
        issues = []
        for failure in error.errors(include_input=False, include_context=False, include_url=False):
            key = ".".join(str(piece) for piece in failure["loc"])
            issues.append({"field": key, "kind": failure["type"]})
        raise StageInputError(issues) from error


def inventory() -> dict:
    model = RolloutQuota.model_json_schema()
    return dict(
        stage=STAGE,
        policy=POLICY,
        fields=model["properties"],
        required=model["required"],
        definitions=model.get("$defs", {}),
    )
