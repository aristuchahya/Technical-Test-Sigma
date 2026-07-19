"""Data validation utilities using Pydantic."""

from __future__ import annotations

from pydantic import BaseModel, Field, field_validator


class ProgressRecord(BaseModel):
    """Validated progress record schema."""

    project_code: str = Field(..., min_length=1, max_length=50)
    discipline: str = Field(..., min_length=1, max_length=100)
    week: int = Field(..., ge=1, le=53)
    year: int = Field(..., ge=2020, le=2100)
    plan: float = Field(..., ge=0, le=100)
    recovery: float = Field(..., ge=0, le=100)
    actual: float = Field(..., ge=0, le=100)
    weight_factor: float = Field(..., ge=0, le=1)

    @field_validator("discipline")
    @classmethod
    def discipline_must_be_valid(cls, v: str) -> str:
        valid = {"ENGINEERING", "PROCUREMENT", "CONSTRUCTION", "COMMISSIONING", "OVERALL"}
        if v.upper() not in valid:
            raise ValueError(f"Invalid discipline: {v}. Must be one of {valid}")
        return v.upper()

    @field_validator("actual")
    @classmethod
    def actual_within_range(cls, v: float) -> float:
        if v < 0 or v > 100:
            raise ValueError(f"Actual progress must be between 0 and 100, got {v}")
        return v


def validate_record(record: dict) -> ProgressRecord:
    """Validate a single progress record."""
    return ProgressRecord(**record)


def validate_dataframe(df) -> list[dict]:
    """Validate all records in a DataFrame, returning list of errors."""
    errors = []
    for idx, row in df.iterrows():
        try:
            ProgressRecord(**row.to_dict())
        except Exception as e:
            errors.append({"row": idx, "error": str(e)})
    return errors
