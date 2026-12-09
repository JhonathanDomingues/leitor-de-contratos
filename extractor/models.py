from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field


class Party(BaseModel):
    role: str
    name: str
    document_type: Literal["CPF", "CNPJ"]
    document_masked: str
    document_valid: bool


class ContractData(BaseModel):
    parties: list[Party] = Field(default_factory=list)
    value_brl: Decimal | None = None
    start_date: date | None = None
    term_months: int | None = None
    penalty_percent: Decimal | None = None
    jurisdiction: str | None = None
    warnings: list[str] = Field(default_factory=list)
