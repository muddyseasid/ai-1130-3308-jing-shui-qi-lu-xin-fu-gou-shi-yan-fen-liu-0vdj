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


POLICY = (
    "按家庭曝光计算 Pearson χ²，低期望频次采用双侧精确二项检验，对样本量不足与失配使用不同状态。"
)
STAGE = "allocation_balance"


class DedupedExposuresRow(TypedDict):
    at: StrictInt
    entry: StrictStr
    group: StrictStr
    home: StrictStr


class AllocationBalance(BaseModel):
    model_config = ConfigDict(extra="ignore", strict=True, allow_inf_nan=False)

    deduped_exposures: list[DedupedExposuresRow]
    allocation: float
    minimum_sample: StrictInt
    srm_cutoff: float

    @model_validator(mode="after")
    def check_business_contract(self) -> Self:
        if len({entry["home"] for entry in self.deduped_exposures}) != len(self.deduped_exposures):
            raise ValueError("样本比例中有重复家庭")
        if self.minimum_sample > 500_000:
            raise ValueError("请将长周期实验分窗观测")
        return self


class StageInputError(ValueError):
    def __init__(self, fields: list[dict[str, str]]):
        self.stage = STAGE
        self.fields = fields
        super().__init__(f"{STAGE} 输入无效：" + "、".join(field["field"] for field in fields))


def decode(values: Mapping) -> AllocationBalance:
    try:
        return AllocationBalance.model_validate(values)
    except ValidationError as error:
        issues = []
        for failure in error.errors(include_input=False, include_context=False, include_url=False):
            key = ".".join(str(piece) for piece in failure["loc"])
            issues.append({"field": key, "kind": failure["type"]})
        raise StageInputError(issues) from error


def inventory() -> dict:
    model = AllocationBalance.model_json_schema()
    return dict(
        stage=STAGE,
        policy=POLICY,
        fields=model["properties"],
        required=model["required"],
        definitions=model.get("$defs", {}),
    )
