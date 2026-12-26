import re
from datetime import UTC, datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator

DestinationCountry = Literal["saudi_arabia", "uae", "qatar", "malaysia", "singapore"]


class CandidateCreateRequest(BaseModel):
    """Validated inbound payload for registering a manpower candidate."""

    full_name: str = Field(..., min_length=2, max_length=100, examples=["Rahim Uddin"])
    phone: str = Field(..., examples=["01711-223344"])
    passport_no: str = Field(..., examples=["A12345678"])
    age: int = Field(..., ge=18, le=65)
    trade: str = Field(..., min_length=2, max_length=50, examples=["welder"])
    destination_country: DestinationCountry
    expected_salary_bdt: int = Field(..., gt=0, examples=[65000])
    medical_cleared: bool = False

    @field_validator("full_name", "trade")
    @classmethod
    def normalize_whitespace(cls, value: str) -> str:
        cleaned = " ".join(value.split())
        if not cleaned:
            raise ValueError("Field cannot be blank or whitespace only")
        return cleaned

    @field_validator("phone")
    @classmethod
    def normalize_bd_phone(cls, value: str) -> str:
        digits = re.sub(r"\D", "", value)
        if digits.startswith("01") and len(digits) == 11:
            return f"88{digits}"
        if digits.startswith("8801") and len(digits) == 13:
            return digits
        raise ValueError("Phone must be a valid 11-digit Bangladesh mobile number (01XXXXXXXXX)")

    @field_validator("passport_no")
    @classmethod
    def validate_passport_format(cls, value: str) -> str:
        normalized = value.strip().upper()
        if not re.fullmatch(r"[A-Z]{1,2}\d{7,8}", normalized):
            raise ValueError("Passport must be 1-2 uppercase letters followed by 7-8 digits")
        return normalized

    @model_validator(mode="after")
    def check_country_specific_rules(self) -> "CandidateCreateRequest":
        if self.destination_country == "saudi_arabia" and self.age < 21:
            raise ValueError("Minimum age for Saudi Arabia work visas is 21")
        if self.destination_country == "singapore" and not self.medical_cleared:
            raise ValueError("Singapore demands require medical_cleared=True at intake")
        return self


class CandidateResponse(BaseModel):
    """Typed outbound API response."""

    id: int
    tenant_id: str
    full_name: str
    phone: str
    passport_no: str
    age: int
    trade: str
    destination_country: DestinationCountry
    expected_salary_bdt: int
    medical_cleared: bool
    created_at: datetime


class HealthResponse(BaseModel):
    status: Literal["ok"]
    app_name: str
    environment: str
    tenant: str
