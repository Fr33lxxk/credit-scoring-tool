from pydantic import BaseModel, ConfigDict, Field


class ScoreInput(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)

    missedPayments12m: int = Field(ge=0, le=20)
    utilisationPct: float = Field(ge=0, le=100)
    creditAgeYears: float = Field(ge=0, le=100)
    hardInquiries12m: int = Field(ge=0, le=50)
    annualIncome: float = Field(gt=0)
    totalDebt: float = Field(ge=0)
