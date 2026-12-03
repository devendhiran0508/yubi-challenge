"""Data shapes shared by every part of the auditor."""
from datetime import date
from decimal import Decimal
from enum import Enum

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator


class Strict(BaseModel):
    # Reject unknown fields, and stop objects changing after validation.
    model_config = ConfigDict(extra="forbid", frozen=True)


class Speaker(str, Enum):
    AGENT = "agent"
    CUSTOMER = "customer"


class Severity(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class Turn(Strict):
    speaker: Speaker
    text: str


class Customer(Strict):
    customer_id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    amount_due: Decimal = Field(ge=0)  # Decimal, never float, for money
    due_date: date
    opted_out_at: AwareDatetime | None = None


class Call(Strict):
    call_id: str = Field(min_length=1)
    started_at: AwareDatetime  # a timezone is mandatory
    customer: Customer
    turns: tuple[Turn, ...] = Field(min_length=1)
    # Index of the turn where identity was confirmed; None means never.
    identity_verified_turn: int | None = Field(default=None, ge=0)

    @model_validator(mode="after")
    def verified_turn_exists(self):
        v = self.identity_verified_turn
        if v is not None and v >= len(self.turns):
            raise ValueError("identity_verified_turn is outside the transcript")
        return self


class Violation(Strict):
    call_id: str
    rule_id: str
    severity: Severity
    message: str
    turn_index: int | None = None  # None for call-level rules such as timing
    evidence: str = ""
    confidence: float = Field(default=1.0, ge=0, le=1)  # 1.0 for hard rules