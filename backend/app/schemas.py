from typing import Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, StrictInt, StrictStr, field_validator


class CaptureIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    amount: StrictInt = Field(gt=0)
    account_id: StrictInt
    merchant: StrictStr | None = None
    note: StrictStr | None = None
    category_id: StrictInt | None = None
    occurred_at: AwareDatetime | None = None


class CategoryIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: StrictStr = Field(min_length=1, max_length=60)


class OpeningBalanceIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    amount: StrictInt = Field(gt=0)
    occurred_at: AwareDatetime | None = None


class TransferIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    from_account_id: StrictInt
    to_account_id: StrictInt
    amount: StrictInt = Field(gt=0)
    occurred_at: AwareDatetime | None = None


class LiabilityPaymentIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    from_account_id: StrictInt
    amount: StrictInt = Field(gt=0)
    occurred_at: AwareDatetime | None = None


class SnapshotIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    real_amount: StrictInt
    checked_at: AwareDatetime | None = None
    note: StrictStr | None = None


class AdjustmentIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    snapshot_id: StrictInt
    reason: StrictStr = Field(min_length=1, max_length=500)
    confirm: Literal[True]
    expected_diff: StrictInt

    @field_validator("reason")
    @classmethod
    def _reason_not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("alasan wajib diisi")
        return v


class MerchantIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: StrictStr = Field(min_length=1, max_length=120)
    default_category_id: StrictInt | None = None


class MerchantPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")

    default_category_id: StrictInt | None


class AliasIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    alias: StrictStr = Field(min_length=1, max_length=120)
    merchant_id: StrictInt
