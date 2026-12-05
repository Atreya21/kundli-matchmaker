"""Pydantic request and response schemas for the Kundli Matchmaker API."""

from __future__ import annotations

from datetime import date, datetime
from typing import List, Literal, Optional
from pydantic import BaseModel, Field

from kundli_engine.models import AshtakootaResult, BirthDetails, KundliChart
from kundli_engine.panchang_verifier import PanchangVerificationResult, ProviderName


class GenerateKundliRequest(BaseModel):
    birth: BirthDetails
    verify_with_provider: Optional[ProviderName] = None


class GenerateKundliResponse(BaseModel):
    kundli: KundliChart
    verification: Optional[PanchangVerificationResult] = None


class VerifyPanchangRequest(BaseModel):
    birth: BirthDetails
    provider: ProviderName = "prokerala"


class TimeframeSearchRequest(BaseModel):
    birth: BirthDetails
    user_gender: Literal["male", "female", "other"] = "male"
    partner_gender: Optional[Literal["male", "female", "other"]] = None
    min_age: int = Field(default=24, ge=18, le=80)
    max_age: int = Field(default=28, ge=18, le=80)
    min_guna_score: float = Field(default=24.0, ge=0.0, le=36.0)
    allow_dosha_cancellations: bool = True
    require_manglik_match: bool = True
    include_intraday_lagna_windows: bool = True
    max_windows: int = Field(default=50, ge=1, le=200)
    reference_date: Optional[date] = None
    custom_start_date: Optional[date] = None
    custom_end_date: Optional[date] = None


class UserRegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=1, max_length=120)
    email: str = Field(..., min_length=3, max_length=255)
    pin: str = Field(default="0000", min_length=4, max_length=16)
    photos: List[str] = Field(default_factory=list, max_length=3)
    gender: Literal["male", "female", "other"]
    birth: BirthDetails

    # Matrimonial / Dating profile attributes
    height_cm: Optional[int] = Field(default=None, ge=100, le=250)
    city: Optional[str] = None
    state: Optional[str] = None
    country: str = "India"
    religion: Optional[str] = None
    community: Optional[str] = None
    mother_tongue: Optional[str] = None
    education: Optional[str] = None
    profession: Optional[str] = None
    annual_income_lpa: Optional[float] = Field(default=None, ge=0.0)
    diet: Optional[str] = None
    marital_status: str = "Never Married"
    smoking: Optional[str] = None
    drinking: Optional[str] = None
    bio: Optional[str] = None

    verify_with_provider: Optional[ProviderName] = None


class UserSummary(BaseModel):
    id: int
    full_name: str
    email: str
    gender: str
    age_years: int
    birth_datetime_local: str
    place_name: Optional[str]
    city: Optional[str]
    state: Optional[str]
    country: str
    height_cm: Optional[int]
    religion: Optional[str]
    community: Optional[str]
    mother_tongue: Optional[str]
    education: Optional[str]
    profession: Optional[str]
    annual_income_lpa: Optional[float]
    diet: Optional[str]
    marital_status: str
    bio: Optional[str]
    moon_rashi_name: str
    moon_nakshatra_name: str
    moon_pada: int
    lagna_rashi_name: str
    nadi: str
    gana: str
    effective_manglik: bool
    manglik_severity: str
    panchang_verified: bool
    verification_provider: Optional[str]
    created_at: datetime


class UserDetailResponse(BaseModel):
    profile: UserSummary
    kundli: KundliChart
    verification: Optional[PanchangVerificationResult] = None


class KundliCompareRequest(BaseModel):
    birth_a: Optional[BirthDetails] = None
    gender_a: Optional[Literal["male", "female", "other"]] = None
    birth_b: Optional[BirthDetails] = None
    gender_b: Optional[Literal["male", "female", "other"]] = None
    user_id_a: Optional[int] = None
    user_id_b: Optional[int] = None
    allow_dosha_cancellations: bool = True


class KundliCompareResponse(BaseModel):
    chart_a: KundliChart
    chart_b: KundliChart
    ashtakoota: AshtakootaResult


class PartnerFilterCriteria(BaseModel):
    partner_gender: Optional[Literal["male", "female", "other"]] = None
    min_age: Optional[int] = Field(default=None, ge=18, le=100)
    max_age: Optional[int] = Field(default=None, ge=18, le=100)
    cities: Optional[List[str]] = None
    states: Optional[List[str]] = None
    countries: Optional[List[str]] = None
    religions: Optional[List[str]] = None
    communities: Optional[List[str]] = None
    mother_tongues: Optional[List[str]] = None
    educations: Optional[List[str]] = None
    professions: Optional[List[str]] = None
    diets: Optional[List[str]] = None
    marital_statuses: Optional[List[str]] = None
    min_height_cm: Optional[int] = Field(default=None, ge=100, le=250)
    max_height_cm: Optional[int] = Field(default=None, ge=100, le=250)
    min_income_lpa: Optional[float] = Field(default=None, ge=0.0)
    min_guna_score: float = Field(default=18.0, ge=0.0, le=36.0)
    manglik_mode: Literal["strict", "cancelled_ok", "ignore"] = "cancelled_ok"
    allow_dosha_cancellations: bool = True
    only_panchang_verified: bool = False
    limit: int = Field(default=25, ge=1, le=200)


class MatchedPartnerResult(BaseModel):
    partner: UserSummary
    ashtakoota: AshtakootaResult
    matches_optimal_nakshatra: bool
    rank_score: float
    photos: List[str] = Field(default_factory=list)
    i_liked: bool = False
    liked_me: bool = False
    is_mutual: bool = False


class FindMatchesResponse(BaseModel):
    seeker: UserSummary
    total_candidates_evaluated: int
    total_matches_returned: int
    matches: List[MatchedPartnerResult]


class InterestRequest(BaseModel):
    email: str = Field(..., min_length=3, max_length=255)
    pin: str = Field(..., min_length=4, max_length=16)
    target_user_id: int


class InterestResponse(BaseModel):
    from_user_id: int
    to_user_id: int
    mutual: bool
    message: str


class PersonalMatchRequest(BaseModel):
    email: str = Field(..., min_length=3, max_length=255)
    pin: str = Field(..., min_length=4, max_length=16)
    min_age: Optional[int] = Field(default=None, ge=18, le=80)
    max_age: Optional[int] = Field(default=None, ge=18, le=80)
    cities: Optional[List[str]] = None
    diets: Optional[List[str]] = None
    education_contains: Optional[str] = None
    min_guna_score: float = Field(default=18.0, ge=0.0, le=36.0)
    manglik_mode: Literal["strict", "cancelled_ok", "ignore"] = "cancelled_ok"
    allow_dosha_cancellations: bool = True
    limit: int = Field(default=25, ge=1, le=200)


class BlockUserRequest(BaseModel):
    email: str = Field(..., min_length=3, max_length=255)
    pin: str = Field(..., min_length=4, max_length=16)
    target_user_id: int


class DeleteAccountRequest(BaseModel):
    email: str = Field(..., min_length=3, max_length=255)
    pin: str = Field(..., min_length=4, max_length=16)


class PinResetRequest(BaseModel):
    email: str = Field(..., min_length=3, max_length=255)


class PinResetConfirmRequest(BaseModel):
    email: str = Field(..., min_length=3, max_length=255)
    otp: str = Field(..., min_length=6, max_length=6)
    new_pin: str = Field(..., min_length=4, max_length=16)


class ChatSendRequest(BaseModel):
    email: str = Field(..., min_length=3, max_length=255)
    pin: str = Field(..., min_length=4, max_length=16)
    receiver_id: int
    body: str = Field(..., min_length=1, max_length=2000)


class ChatMessageResponse(BaseModel):
    id: int
    sender_id: int
    sender_name: str
    receiver_id: int
    body: str
    created_at: datetime
