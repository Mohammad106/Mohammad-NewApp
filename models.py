"""
Signal Scout AI — Core Data Models
Defines Job, Contractor, and Contract schemas using Pydantic v2.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field, field_validator


# ─────────────────────────────────────────────
# Enumerations
# ─────────────────────────────────────────────

class JobStatus(str, Enum):
    PENDING   = "pending"
    MATCHED   = "matched"
    ACCEPTED  = "accepted"
    FUNDED    = "funded"
    COMPLETED = "completed"
    RELEASED  = "released"
    CANCELLED = "cancelled"


class Urgency(str, Enum):
    LOW      = "low"       # can wait days
    MEDIUM   = "medium"    # within 24 hours
    HIGH     = "high"      # within a few hours
    EMERGENCY = "emergency" # right now


class Specialty(str, Enum):
    PLUMBING    = "plumbing"
    HVAC        = "hvac"
    ELECTRICAL  = "electrical"
    CARPENTRY   = "carpentry"
    ROOFING     = "roofing"
    LANDSCAPING = "landscaping"
    GENERAL     = "general"


class ContractStatus(str, Enum):
    DRAFT     = "draft"
    ACTIVE    = "active"
    DISPUTED  = "disputed"
    CLOSED    = "closed"


class EscrowStatus(str, Enum):
    PENDING   = "pending"
    FUNDED    = "funded"
    COMPLETED = "completed"
    RELEASED  = "released"
    REFUNDED  = "refunded"


# ─────────────────────────────────────────────
# Job Model
# ─────────────────────────────────────────────

class Job(BaseModel):
    """Represents a homeowner's service request."""

    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    # Homeowner info
    homeowner_name: str
    homeowner_phone: str
    homeowner_address: str
    homeowner_zip: str

    # Raw problem description (what the user typed)
    description: str

    # Optional media
    photo_url: Optional[str] = None
    video_url: Optional[str] = None

    # Budget
    budget_min: float = Field(ge=0)
    budget_max: float = Field(ge=0)

    # AI-parsed fields (populated after LLM analysis)
    job_type: Optional[Specialty] = None
    urgency: Optional[Urgency] = None
    estimated_materials: Optional[str] = None
    ai_summary: Optional[str] = None

    # Workflow state
    status: JobStatus = JobStatus.PENDING
    assigned_contractor_id: Optional[str] = None

    @field_validator("budget_max")
    @classmethod
    def max_must_exceed_min(cls, v, info):
        data = info.data
        if "budget_min" in data and v < data["budget_min"]:
            raise ValueError("budget_max must be >= budget_min")
        return v

    def mark_updated(self) -> None:
        self.updated_at = datetime.utcnow()

    class Config:
        use_enum_values = True


# ─────────────────────────────────────────────
# Contractor Model
# ─────────────────────────────────────────────

class Contractor(BaseModel):
    """Represents a local service provider in the directory."""

    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    created_at: datetime = Field(default_factory=datetime.utcnow)

    name: str
    business_name: str
    phone: str
    email: Optional[str] = None

    specialty: Specialty
    secondary_specialties: list[Specialty] = Field(default_factory=list)

    zip_codes_served: list[str] = Field(default_factory=list)

    # Reputation
    rating: float = Field(ge=0.0, le=5.0, default=4.0)
    jobs_completed: int = Field(ge=0, default=0)
    is_verified: bool = False
    is_available: bool = True

    # SMS dispatch tracking
    sms_sent_at: Optional[datetime] = None
    last_active: Optional[datetime] = None

    @property
    def display_rating(self) -> str:
        return f"{'★' * round(self.rating)}{'☆' * (5 - round(self.rating))} ({self.rating:.1f})"

    class Config:
        use_enum_values = True


# ─────────────────────────────────────────────
# Contract Model
# ─────────────────────────────────────────────

class Contract(BaseModel):
    """Represents the agreement + escrow lifecycle between homeowner and contractor."""

    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    job_id: str
    contractor_id: str
    homeowner_name: str
    contractor_name: str

    # Financial
    agreed_price: float = Field(ge=0)
    platform_fee_pct: float = Field(default=0.05)  # 5 % platform cut
    escrow_status: EscrowStatus = EscrowStatus.PENDING

    # Computed at runtime (not stored)
    @property
    def platform_fee(self) -> float:
        return round(self.agreed_price * self.platform_fee_pct, 2)

    @property
    def contractor_payout(self) -> float:
        return round(self.agreed_price - self.platform_fee, 2)

    # Milestones
    funded_at: Optional[datetime] = None
    work_started_at: Optional[datetime] = None
    work_completed_at: Optional[datetime] = None
    funds_released_at: Optional[datetime] = None

    # AI-generated contract body
    contract_text: Optional[str] = None

    # Status
    contract_status: ContractStatus = ContractStatus.DRAFT

    # Dispute
    dispute_reason: Optional[str] = None

    def fund_escrow(self) -> None:
        self.escrow_status = EscrowStatus.FUNDED
        self.funded_at = datetime.utcnow()
        self.updated_at = datetime.utcnow()

    def mark_completed(self) -> None:
        self.escrow_status = EscrowStatus.COMPLETED
        self.work_completed_at = datetime.utcnow()
        self.updated_at = datetime.utcnow()

    def release_funds(self) -> None:
        self.escrow_status = EscrowStatus.RELEASED
        self.funds_released_at = datetime.utcnow()
        self.contract_status = ContractStatus.CLOSED
        self.updated_at = datetime.utcnow()

    def refund(self) -> None:
        self.escrow_status = EscrowStatus.REFUNDED
        self.contract_status = ContractStatus.CLOSED
        self.updated_at = datetime.utcnow()

    class Config:
        use_enum_values = True


# ─────────────────────────────────────────────
# Request / Response Schemas (FastAPI I/O)
# ─────────────────────────────────────────────

class JobCreateRequest(BaseModel):
    homeowner_name: str
    homeowner_phone: str
    homeowner_address: str
    homeowner_zip: str
    description: str
    budget_min: float
    budget_max: float
    photo_url: Optional[str] = None


class JobParseResult(BaseModel):
    """What the LLM returns after analyzing the job description."""
    job_type: Specialty
    urgency: Urgency
    estimated_materials: str
    ai_summary: str


class ContractorMatchResult(BaseModel):
    contractor: Contractor
    score: float
    sms_sent: bool = False


class SMSDispatchResult(BaseModel):
    job_id: str
    contractors_notified: list[ContractorMatchResult]
    dispatch_time: datetime = Field(default_factory=datetime.utcnow)
