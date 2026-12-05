"""FastAPI application exposing Kundli generation, timeframe search, and filtered matchmaking."""

from __future__ import annotations

import hashlib
import json
import os
import secrets
import smtplib
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from email.message import EmailMessage
from typing import List, Optional

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from kundli_engine.ephemeris import generate_kundli
from kundli_engine.matcher import match_kundlis
from kundli_engine.models import KundliChart
from kundli_engine.panchang_verifier import verify_kundli_with_provider
from kundli_engine.temporal_search import TimeframeSearchResponse, search_compatible_timeframes

from .database import get_db, init_db
from .db_models import BlockedUser, DirectMessage, MatchInterest, UserProfile
from .schemas import (
    BlockUserRequest,
    ChatMessageResponse,
    ChatSendRequest,
    DeleteAccountRequest,
    FindMatchesResponse,
    GenerateKundliRequest,
    GenerateKundliResponse,
    InterestRequest,
    InterestResponse,
    KundliCompareRequest,
    KundliCompareResponse,
    MatchedPartnerResult,
    PartnerFilterCriteria,
    PersonalMatchRequest,
    PinResetConfirmRequest,
    PinResetRequest,
    TimeframeSearchRequest,
    UserDetailResponse,
    UserRegisterRequest,
    UserSummary,
    VerifyPanchangRequest,
)

try:
    load_dotenv()
    load_dotenv(dotenv_path=os.path.expanduser("~/.env"))
except (PermissionError, OSError):
    pass


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="Kundli Matchmaker API",
    description=(
        "Vedic Kundli generation, Panchang verification, Reverse Timeframe Compatibility Search, "
        "and preference-filtered matrimonial/dating matchmaking."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

_BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_FIGURES_DIR = os.path.join(_BASE_DIR, "figures")
_STATIC_DIR = os.path.join(_BASE_DIR, "static")
if os.path.isdir(_FIGURES_DIR):
    app.mount("/figures", StaticFiles(directory=_FIGURES_DIR), name="figures")


@app.get("/", include_in_schema=False)
def frontend_index():
    return FileResponse(os.path.join(_STATIC_DIR, "index.html"))


@app.get("/stats/ashtakoot-distribution")
def get_ashtakoot_distribution():
    summary_path = os.path.join(_BASE_DIR, "results", "ashtakoot_statistical_study.json")
    if os.path.isfile(summary_path):
        with open(summary_path, "r", encoding="utf-8") as f:
            return json.load(f)
    from kundli_engine.statistical_study import run_statistical_study

    return run_statistical_study(save_dir=_BASE_DIR)


def _compute_age_years(birth_utc_iso: str, ref_utc: Optional[datetime] = None) -> int:
    now = ref_utc or datetime.now(timezone.utc)
    dob = datetime.fromisoformat(birth_utc_iso)
    if dob.tzinfo is None:
        dob = dob.replace(tzinfo=timezone.utc)
    years = now.year - dob.year - ((now.month, now.day) < (dob.month, dob.day))
    return max(0, years)


def _mask_email(email: str) -> str:
    if "@" not in email:
        return "***"
    local, domain = email.split("@", 1)
    prefix = local[:2] if len(local) > 2 else local[:1]
    return f"{prefix}***@{domain}"


def _to_user_summary(row: UserProfile, mask_email: bool = False) -> UserSummary:
    return UserSummary(
        id=row.id,
        full_name=row.full_name,
        email=_mask_email(row.email) if mask_email else row.email,
        gender=row.gender,
        age_years=_compute_age_years(row.birth_utc_iso),
        birth_datetime_local=row.birth_datetime_local,
        place_name=row.place_name,
        city=row.city,
        state=row.state,
        country=row.country,
        height_cm=row.height_cm,
        religion=row.religion,
        community=row.community,
        mother_tongue=row.mother_tongue,
        education=row.education,
        profession=row.profession,
        annual_income_lpa=row.annual_income_lpa,
        diet=row.diet,
        marital_status=row.marital_status,
        bio=row.bio,
        moon_rashi_name=row.moon_rashi_name,
        moon_nakshatra_name=row.moon_nakshatra_name,
        moon_pada=row.moon_pada,
        lagna_rashi_name=row.lagna_rashi_name,
        nadi=row.nadi,
        gana=row.gana,
        effective_manglik=row.effective_manglik,
        manglik_severity=row.manglik_severity,
        panchang_verified=row.panchang_verified,
        verification_provider=row.verification_provider,
        created_at=row.created_at,
    )


@app.get("/health")
def health(db: Session = Depends(get_db)) -> dict:
    user_count = db.query(func.count(UserProfile.id)).scalar() or 0
    return {"status": "ok", "registered_users": user_count}


@app.post("/kundli/generate", response_model=GenerateKundliResponse)
async def api_generate_kundli(req: GenerateKundliRequest) -> GenerateKundliResponse:
    chart = generate_kundli(req.birth)
    verification = None
    if req.verify_with_provider:
        verification = await verify_kundli_with_provider(
            req.birth, provider=req.verify_with_provider, local_chart=chart
        )
    return GenerateKundliResponse(kundli=chart, verification=verification)


@app.post("/panchang/verify")
async def api_verify_panchang(req: VerifyPanchangRequest):
    chart = generate_kundli(req.birth)
    return await verify_kundli_with_provider(
        req.birth, provider=req.provider, local_chart=chart
    )


@app.post("/timeframe/search", response_model=TimeframeSearchResponse)
def api_timeframe_search(req: TimeframeSearchRequest) -> TimeframeSearchResponse:
    if req.min_age > req.max_age:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="min_age must be <= max_age",
        )
    return search_compatible_timeframes(
        user_birth=req.birth,
        user_gender=req.user_gender,
        partner_gender=req.partner_gender,
        min_age=req.min_age,
        max_age=req.max_age,
        min_guna_score=req.min_guna_score,
        allow_dosha_cancellations=req.allow_dosha_cancellations,
        require_manglik_match=req.require_manglik_match,
        include_intraday_lagna_windows=req.include_intraday_lagna_windows,
        max_windows=req.max_windows,
        reference_date=req.reference_date,
        custom_start_date=req.custom_start_date,
        custom_end_date=req.custom_end_date,
    )


@app.post("/users/register", response_model=UserDetailResponse, status_code=status.HTTP_201_CREATED)
async def api_register_user(
    req: UserRegisterRequest,
    db: Session = Depends(get_db),
) -> UserDetailResponse:
    existing = db.query(UserProfile).filter(UserProfile.email == req.email.lower()).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"User with email '{req.email}' is already registered.",
        )

    chart = generate_kundli(req.birth)
    verification = None
    verified = False
    ver_provider = None
    ver_note = None
    if req.verify_with_provider:
        verification = await verify_kundli_with_provider(
            req.birth, provider=req.verify_with_provider, local_chart=chart
        )
        verified = verification.status == "verified"
        ver_provider = verification.provider
        ver_note = verification.message

    row = UserProfile(
        full_name=req.full_name,
        email=req.email.lower(),
        gender=req.gender.lower(),
        birth_datetime_local=req.birth.birth_datetime_local.isoformat(),
        birth_utc_iso=chart.birth_utc.isoformat(),
        timezone_name=req.birth.timezone_name,
        latitude=req.birth.latitude,
        longitude=req.birth.longitude,
        place_name=req.birth.place_name,
        ayanamsha=req.birth.ayanamsha,
        node_mode=req.birth.node_mode,
        height_cm=req.height_cm,
        city=req.city,
        state=req.state,
        country=req.country,
        religion=req.religion,
        community=req.community,
        mother_tongue=req.mother_tongue,
        education=req.education,
        profession=req.profession,
        annual_income_lpa=req.annual_income_lpa,
        diet=req.diet,
        marital_status=req.marital_status,
        smoking=req.smoking,
        drinking=req.drinking,
        bio=req.bio,
        moon_longitude=chart.planets["Moon"].longitude,
        moon_rashi_idx=chart.moon_rashi_idx,
        moon_rashi_name=chart.moon_rashi_name,
        moon_nakshatra_idx=chart.moon_nakshatra_idx,
        moon_nakshatra_name=chart.moon_nakshatra_name,
        moon_pada=chart.moon_pada,
        lagna_rashi_idx=chart.lagna.rashi_idx,
        lagna_rashi_name=chart.lagna.rashi_name,
        nadi=chart.nadi,
        gana=chart.gana,
        yoni=chart.yoni,
        varna=chart.varna,
        vashya=chart.vashya,
        effective_manglik=chart.manglik.effective_manglik,
        manglik_severity=chart.manglik.severity,
        kundli_json=chart.model_dump_json(),
        panchang_verified=verified,
        verification_provider=ver_provider,
        verification_note=ver_note,
        pin_hash=hashlib.sha256(f"{req.email.lower()}:{req.pin}".encode()).hexdigest(),
        photos_json=json.dumps(req.photos[:3]) if req.photos else "[]",
    )
    db.add(row)
    db.commit()
    db.refresh(row)

    return UserDetailResponse(
        profile=_to_user_summary(row),
        kundli=chart,
        verification=verification,
    )


@app.get("/users", response_model=List[UserSummary])
def api_list_users(
    skip: int = 0,
    limit: int = 50,
    name: Optional[str] = None,
    db: Session = Depends(get_db),
) -> List[UserSummary]:
    q = db.query(UserProfile)
    if name and name.strip():
        q = q.filter(UserProfile.full_name.ilike(f"%{name.strip()}%"))
    rows = q.offset(skip).limit(limit).all()
    return [_to_user_summary(r, mask_email=True) for r in rows]


@app.get("/users/{user_id}", response_model=UserDetailResponse)
def api_get_user(user_id: int, db: Session = Depends(get_db)) -> UserDetailResponse:
    row = db.query(UserProfile).filter(UserProfile.id == user_id).first()
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    chart = KundliChart.model_validate_json(row.kundli_json)
    return UserDetailResponse(profile=_to_user_summary(row, mask_email=True), kundli=chart)


@app.post("/matches/kundli-compare", response_model=KundliCompareResponse)
def api_compare_kundlis(
    req: KundliCompareRequest,
    db: Session = Depends(get_db),
) -> KundliCompareResponse:
    gender_a = req.gender_a
    gender_b = req.gender_b

    if req.user_id_a is not None:
        row_a = db.query(UserProfile).filter(UserProfile.id == req.user_id_a).first()
        if not row_a:
            raise HTTPException(status_code=404, detail=f"User {req.user_id_a} not found")
        chart_a = KundliChart.model_validate_json(row_a.kundli_json)
        gender_a = gender_a or row_a.gender
    elif req.birth_a is not None:
        chart_a = generate_kundli(req.birth_a)
    else:
        raise HTTPException(status_code=422, detail="Provide user_id_a or birth_a")

    if req.user_id_b is not None:
        row_b = db.query(UserProfile).filter(UserProfile.id == req.user_id_b).first()
        if not row_b:
            raise HTTPException(status_code=404, detail=f"User {req.user_id_b} not found")
        chart_b = KundliChart.model_validate_json(row_b.kundli_json)
        gender_b = gender_b or row_b.gender
    elif req.birth_b is not None:
        chart_b = generate_kundli(req.birth_b)
    else:
        raise HTTPException(status_code=422, detail="Provide user_id_b or birth_b")

    res = match_kundlis(
        chart_a,
        chart_b,
        gender_a=gender_a,
        gender_b=gender_b,
        allow_dosha_cancellations=req.allow_dosha_cancellations,
    )
    return KundliCompareResponse(chart_a=chart_a, chart_b=chart_b, ashtakoota=res)


def _apply_ci_in_filter(query, column, values: Optional[List[str]]):
    if values:
        lowered = [v.strip().lower() for v in values if v.strip()]
        if lowered:
            query = query.filter(func.lower(column).in_(lowered))
    return query


def _authenticate_user(db: Session, email: str, pin: str) -> UserProfile:
    user = db.query(UserProfile).filter(func.lower(UserProfile.email) == email.strip().lower()).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or PIN")
    expected = hashlib.sha256(f"{user.email.lower()}:{pin}".encode()).hexdigest()
    if user.pin_hash and user.pin_hash != expected:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or PIN")
    return user


def _blocked_partner_ids(db: Session, user_id: int) -> set:
    rows = (
        db.query(BlockedUser)
        .filter(or_(BlockedUser.blocker_id == user_id, BlockedUser.blocked_id == user_id))
        .all()
    )
    out = set()
    for r in rows:
        out.add(r.blocked_id if r.blocker_id == user_id else r.blocker_id)
    return out


def _is_mutual_match(db: Session, user_a_id: int, user_b_id: int) -> bool:
    if user_b_id in _blocked_partner_ids(db, user_a_id):
        return False
    a_likes_b = (
        db.query(MatchInterest)
        .filter(MatchInterest.from_user_id == user_a_id, MatchInterest.to_user_id == user_b_id)
        .first()
        is not None
    )
    b_likes_a = (
        db.query(MatchInterest)
        .filter(MatchInterest.from_user_id == user_b_id, MatchInterest.to_user_id == user_a_id)
        .first()
        is not None
    )
    return a_likes_b and b_likes_a


@app.post("/matches/interest", response_model=InterestResponse)
def api_express_interest(req: InterestRequest, db: Session = Depends(get_db)) -> InterestResponse:
    me = _authenticate_user(db, req.email, req.pin)
    if me.id == req.target_user_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot like yourself")
    target = db.query(UserProfile).filter(UserProfile.id == req.target_user_id).first()
    if not target:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Target user not found")
    if target.id in _blocked_partner_ids(db, me.id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="User is blocked")

    existing = (
        db.query(MatchInterest)
        .filter(MatchInterest.from_user_id == me.id, MatchInterest.to_user_id == target.id)
        .first()
    )
    if not existing:
        db.add(MatchInterest(from_user_id=me.id, to_user_id=target.id))
        db.commit()

    mutual = _is_mutual_match(db, me.id, target.id)
    msg = (
        f"Mutual match confirmed with {target.full_name}! Chat is now unlocked."
        if mutual
        else f"Interest sent to {target.full_name}. Chat unlocks once they accept too."
    )
    return InterestResponse(from_user_id=me.id, to_user_id=target.id, mutual=mutual, message=msg)


@app.post("/matches/block")
def api_block_user(req: BlockUserRequest, db: Session = Depends(get_db)):
    me = _authenticate_user(db, req.email, req.pin)
    if me.id == req.target_user_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot block yourself")
    existing = (
        db.query(BlockedUser)
        .filter(BlockedUser.blocker_id == me.id, BlockedUser.blocked_id == req.target_user_id)
        .first()
    )
    if not existing:
        db.add(BlockedUser(blocker_id=me.id, blocked_id=req.target_user_id))
    db.query(MatchInterest).filter(
        or_(
            (MatchInterest.from_user_id == me.id) & (MatchInterest.to_user_id == req.target_user_id),
            (MatchInterest.from_user_id == req.target_user_id) & (MatchInterest.to_user_id == me.id),
        )
    ).delete(synchronize_session=False)
    db.commit()
    return {"status": "blocked", "target_user_id": req.target_user_id}


@app.post("/users/delete/me")
def api_delete_my_account(req: DeleteAccountRequest, db: Session = Depends(get_db)):
    me = _authenticate_user(db, req.email, req.pin)
    db.query(DirectMessage).filter(or_(DirectMessage.sender_id == me.id, DirectMessage.receiver_id == me.id)).delete(synchronize_session=False)
    db.query(MatchInterest).filter(or_(MatchInterest.from_user_id == me.id, MatchInterest.to_user_id == me.id)).delete(synchronize_session=False)
    db.query(BlockedUser).filter(or_(BlockedUser.blocker_id == me.id, BlockedUser.blocked_id == me.id)).delete(synchronize_session=False)
    db.delete(me)
    db.commit()
    return {"status": "deleted", "email": req.email}


@app.post("/auth/request-reset")
def api_request_pin_reset(req: PinResetRequest, db: Session = Depends(get_db)):
    user = db.query(UserProfile).filter(func.lower(UserProfile.email) == req.email.strip().lower()).first()
    if not user:
        return {"status": "sent_if_exists", "message": "If that email is registered, a 6-digit OTP was generated."}
    otp = str(secrets.randbelow(900000) + 100000)
    user.reset_otp_hash = hashlib.sha256(f"{user.email.lower()}:{otp}".encode()).hexdigest()
    db.commit()

    smtp_host = os.getenv("SMTP_HOST")
    smtp_user = os.getenv("SMTP_USER")
    smtp_pass = os.getenv("SMTP_PASS")
    if smtp_host and smtp_user and smtp_pass:
        try:
            msg = EmailMessage()
            msg["Subject"] = "Kundli Matchmaker — PIN Reset OTP"
            msg["From"] = smtp_user
            msg["To"] = user.email
            msg.set_content(f"Your 6-digit PIN reset OTP is: {otp}")
            with smtplib.SMTP(smtp_host, int(os.getenv("SMTP_PORT", "587")), timeout=10) as s:
                s.starttls()
                s.login(smtp_user, smtp_pass)
                s.send_message(msg)
            return {"status": "sent", "message": "6-digit OTP sent to your email."}
        except Exception:
            pass

    return {
        "status": "dev_otp_generated",
        "message": "SMTP not configured; returning OTP for local/demo reset.",
        "dev_otp": otp,
    }


@app.post("/auth/reset-pin")
def api_confirm_pin_reset(req: PinResetConfirmRequest, db: Session = Depends(get_db)):
    user = db.query(UserProfile).filter(func.lower(UserProfile.email) == req.email.strip().lower()).first()
    if not user or not user.reset_otp_hash:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired OTP")
    expected_otp = hashlib.sha256(f"{user.email.lower()}:{req.otp.strip()}".encode()).hexdigest()
    if user.reset_otp_hash != expected_otp:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired OTP")
    user.pin_hash = hashlib.sha256(f"{user.email.lower()}:{req.new_pin}".encode()).hexdigest()
    user.reset_otp_hash = None
    db.commit()
    return {"status": "pin_updated", "message": "Your PIN has been reset. You can now sign in."}


@app.post("/matches/find/me", response_model=FindMatchesResponse)
def api_find_my_matches(req: PersonalMatchRequest, db: Session = Depends(get_db)) -> FindMatchesResponse:
    user = _authenticate_user(db, req.email, req.pin)
    filters = PartnerFilterCriteria(
        min_age=req.min_age,
        max_age=req.max_age,
        cities=req.cities,
        diets=req.diets,
        min_guna_score=req.min_guna_score,
        manglik_mode=req.manglik_mode,
        allow_dosha_cancellations=req.allow_dosha_cancellations,
        limit=req.limit,
    )
    res = api_find_matches(user.id, filters, db)
    blocked = _blocked_partner_ids(db, user.id)
    filtered_matches = [m for m in res.matches if m.partner.id not in blocked]
    if req.education_contains and req.education_contains.strip():
        needle = req.education_contains.strip().lower()
        filtered_matches = [
            m for m in filtered_matches if m.partner.education and needle in m.partner.education.lower()
        ]
    res.matches = filtered_matches
    res.total_matches_returned = len(filtered_matches)

    partner_ids = [m.partner.id for m in res.matches]
    photo_rows = (
        db.query(UserProfile.id, UserProfile.photos_json).filter(UserProfile.id.in_(partner_ids)).all()
        if partner_ids
        else []
    )
    photos_map = {}
    for pid, pjson in photo_rows:
        try:
            photos_map[pid] = json.loads(pjson) if pjson else []
        except Exception:
            photos_map[pid] = []

    i_liked_set = {
        r[0]
        for r in db.query(MatchInterest.to_user_id).filter(MatchInterest.from_user_id == user.id).all()
    }
    liked_me_set = {
        r[0]
        for r in db.query(MatchInterest.from_user_id).filter(MatchInterest.to_user_id == user.id).all()
    }
    for m in res.matches:
        m.partner.email = "private"
        m.photos = photos_map.get(m.partner.id, [])
        m.i_liked = m.partner.id in i_liked_set
        m.liked_me = m.partner.id in liked_me_set
        m.is_mutual = m.i_liked and m.liked_me
    return res


@app.post("/matches/find/{user_id}", response_model=FindMatchesResponse)
def api_find_matches(
    user_id: int,
    filters: PartnerFilterCriteria,
    db: Session = Depends(get_db),
) -> FindMatchesResponse:
    seeker_row = db.query(UserProfile).filter(UserProfile.id == user_id).first()
    if not seeker_row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Seeker user not found")

    seeker_chart = KundliChart.model_validate_json(seeker_row.kundli_json)

    # SQL-level filtering on demographics and preferences
    q = db.query(UserProfile).filter(UserProfile.id != user_id)

    target_gender = filters.partner_gender
    if not target_gender:
        if seeker_row.gender == "male":
            target_gender = "female"
        elif seeker_row.gender == "female":
            target_gender = "male"
    if target_gender:
        q = q.filter(UserProfile.gender == target_gender.lower())

    q = _apply_ci_in_filter(q, UserProfile.city, filters.cities)
    q = _apply_ci_in_filter(q, UserProfile.state, filters.states)
    q = _apply_ci_in_filter(q, UserProfile.country, filters.countries)
    q = _apply_ci_in_filter(q, UserProfile.religion, filters.religions)
    q = _apply_ci_in_filter(q, UserProfile.community, filters.communities)
    q = _apply_ci_in_filter(q, UserProfile.mother_tongue, filters.mother_tongues)
    q = _apply_ci_in_filter(q, UserProfile.education, filters.educations)
    q = _apply_ci_in_filter(q, UserProfile.profession, filters.professions)
    q = _apply_ci_in_filter(q, UserProfile.diet, filters.diets)
    q = _apply_ci_in_filter(q, UserProfile.marital_status, filters.marital_statuses)

    if filters.min_height_cm is not None:
        q = q.filter(UserProfile.height_cm >= filters.min_height_cm)
    if filters.max_height_cm is not None:
        q = q.filter(UserProfile.height_cm <= filters.max_height_cm)
    if filters.min_income_lpa is not None:
        q = q.filter(UserProfile.annual_income_lpa >= filters.min_income_lpa)
    if filters.only_panchang_verified:
        q = q.filter(UserProfile.panchang_verified.is_(True))

    candidates = q.all()
    evaluated = 0
    matched: List[MatchedPartnerResult] = []
    now_utc = datetime.now(timezone.utc)

    for cand in candidates:
        cand_age = _compute_age_years(cand.birth_utc_iso, ref_utc=now_utc)
        if filters.min_age is not None and cand_age < filters.min_age:
            continue
        if filters.max_age is not None and cand_age > filters.max_age:
            continue

        evaluated += 1
        cand_chart = KundliChart.model_validate_json(cand.kundli_json)
        res = match_kundlis(
            seeker_chart,
            cand_chart,
            gender_a=seeker_row.gender,
            gender_b=cand.gender,
            allow_dosha_cancellations=filters.allow_dosha_cancellations,
        )

        if res.effective_total < filters.min_guna_score:
            continue

        if filters.manglik_mode == "strict":
            if seeker_chart.manglik.is_manglik_lagna != cand_chart.manglik.is_manglik_lagna:
                continue
        elif filters.manglik_mode == "cancelled_ok":
            if not res.manglik_compatible:
                continue

        # Rank score prioritizes Guna total + Manglik compatibility + uncancelled Nadi
        nadi_bonus = 5.0 if (not res.nadi_dosha or res.nadi_dosha_cancelled) else 0.0
        manglik_bonus = 5.0 if res.manglik_compatible else 0.0
        rank_score = round(res.effective_total + nadi_bonus + manglik_bonus, 2)

        matched.append(
            MatchedPartnerResult(
                partner=_to_user_summary(cand, mask_email=True),
                ashtakoota=res,
                matches_optimal_nakshatra=(res.effective_total >= 24.0 and res.manglik_compatible),
                rank_score=rank_score,
            )
        )

    matched.sort(key=lambda m: (m.rank_score, m.ashtakoota.effective_total), reverse=True)
    limited = matched[: filters.limit]

    return FindMatchesResponse(
        seeker=_to_user_summary(seeker_row),
        total_candidates_evaluated=evaluated,
        total_matches_returned=len(limited),
        matches=limited,
    )


@app.post("/chat/send", response_model=ChatMessageResponse, status_code=status.HTTP_201_CREATED)
def api_send_chat(req: ChatSendRequest, db: Session = Depends(get_db)) -> ChatMessageResponse:
    sender = _authenticate_user(db, req.email, req.pin)
    if sender.id == req.receiver_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot message yourself")
    receiver = db.query(UserProfile).filter(UserProfile.id == req.receiver_id).first()
    if not receiver:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recipient not found")
    if not _is_mutual_match(db, sender.id, receiver.id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Chat unlocks only after both users accept the match.",
        )
    msg = DirectMessage(sender_id=sender.id, receiver_id=receiver.id, body=req.body.strip())
    db.add(msg)
    db.commit()
    db.refresh(msg)
    return ChatMessageResponse(
        id=msg.id,
        sender_id=msg.sender_id,
        sender_name=sender.full_name,
        receiver_id=msg.receiver_id,
        body=msg.body,
        created_at=msg.created_at,
    )


@app.get("/chat/thread/{partner_id}", response_model=List[ChatMessageResponse])
def api_get_chat_thread(
    partner_id: int,
    email: str,
    pin: str,
    db: Session = Depends(get_db),
) -> List[ChatMessageResponse]:
    me = _authenticate_user(db, email, pin)
    partner = db.query(UserProfile).filter(UserProfile.id == partner_id).first()
    if not partner:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Partner not found")
    if not _is_mutual_match(db, me.id, partner.id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Chat unlocks only after both users accept the match.",
        )
    rows = (
        db.query(DirectMessage)
        .filter(
            or_(
                (DirectMessage.sender_id == me.id) & (DirectMessage.receiver_id == partner.id),
                (DirectMessage.sender_id == partner.id) & (DirectMessage.receiver_id == me.id),
            )
        )
        .order_by(DirectMessage.created_at.asc(), DirectMessage.id.asc())
        .all()
    )
    name_map = {me.id: me.full_name, partner.id: partner.full_name}
    return [
        ChatMessageResponse(
            id=r.id,
            sender_id=r.sender_id,
            sender_name=name_map.get(r.sender_id, "User"),
            receiver_id=r.receiver_id,
            body=r.body,
            created_at=r.created_at,
        )
        for r in rows
    ]
