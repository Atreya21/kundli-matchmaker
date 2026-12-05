"""SQLAlchemy ORM model for registered users with precomputed Kundli attributes."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import Boolean, Column, DateTime, Float, Integer, String, Text

from .database import Base


class UserProfile(Base):
    """Registered user profile with indexed Vedic Kundli and matrimonial/dating filter columns."""

    __tablename__ = "user_profiles"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    full_name = Column(String(120), nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)
    gender = Column(String(20), index=True, nullable=False)

    # Exact birth details
    birth_datetime_local = Column(String(64), nullable=False)
    birth_utc_iso = Column(String(64), nullable=False, index=True)
    timezone_name = Column(String(64), nullable=False, default="Asia/Kolkata")
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    place_name = Column(String(120), nullable=True)
    ayanamsha = Column(String(20), nullable=False, default="lahiri")
    node_mode = Column(String(10), nullable=False, default="mean")

    # Filterable matrimonial / dating preferences
    height_cm = Column(Integer, nullable=True, index=True)
    city = Column(String(100), nullable=True, index=True)
    state = Column(String(100), nullable=True, index=True)
    country = Column(String(100), nullable=False, default="India", index=True)
    religion = Column(String(60), nullable=True, index=True)
    community = Column(String(80), nullable=True, index=True)
    mother_tongue = Column(String(60), nullable=True, index=True)
    education = Column(String(120), nullable=True, index=True)
    profession = Column(String(120), nullable=True, index=True)
    annual_income_lpa = Column(Float, nullable=True, index=True)
    diet = Column(String(40), nullable=True, index=True)
    marital_status = Column(String(40), nullable=False, default="Never Married", index=True)
    smoking = Column(String(30), nullable=True)
    drinking = Column(String(30), nullable=True)
    bio = Column(Text, nullable=True)

    # Precomputed Kundli fields for O(1) SQL pre-filtering
    moon_longitude = Column(Float, nullable=False)
    moon_rashi_idx = Column(Integer, nullable=False, index=True)
    moon_rashi_name = Column(String(40), nullable=False)
    moon_nakshatra_idx = Column(Integer, nullable=False, index=True)
    moon_nakshatra_name = Column(String(40), nullable=False)
    moon_pada = Column(Integer, nullable=False)
    lagna_rashi_idx = Column(Integer, nullable=False, index=True)
    lagna_rashi_name = Column(String(40), nullable=False)
    nadi = Column(String(20), nullable=False, index=True)
    gana = Column(String(20), nullable=False, index=True)
    yoni = Column(String(20), nullable=False)
    varna = Column(String(20), nullable=False)
    vashya = Column(String(20), nullable=False)
    effective_manglik = Column(Boolean, nullable=False, index=True)
    manglik_severity = Column(String(20), nullable=False)
    kundli_json = Column(Text, nullable=False)

    # Panchang verification metadata
    panchang_verified = Column(Boolean, nullable=False, default=False, index=True)
    verification_provider = Column(String(40), nullable=True)
    verification_note = Column(Text, nullable=True)

    # Personal access PIN hash (protects personal matches and chat)
    pin_hash = Column(String(128), nullable=True)
    photos_json = Column(Text, nullable=True)
    reset_otp_hash = Column(String(128), nullable=True)

    created_at = Column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))


class MatchInterest(Base):
    """Directed match interest/acceptance; mutual rows unlock chat."""

    __tablename__ = "match_interests"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    from_user_id = Column(Integer, nullable=False, index=True)
    to_user_id = Column(Integer, nullable=False, index=True)
    created_at = Column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))


class BlockedUser(Base):
    """User safety block/unmatch relationship."""

    __tablename__ = "blocked_users"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    blocker_id = Column(Integer, nullable=False, index=True)
    blocked_id = Column(Integer, nullable=False, index=True)
    created_at = Column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))


class DirectMessage(Base):
    """In-app chat message between two mutually matched registered users."""

    __tablename__ = "direct_messages"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    sender_id = Column(Integer, nullable=False, index=True)
    receiver_id = Column(Integer, nullable=False, index=True)
    body = Column(Text, nullable=False)
    created_at = Column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
