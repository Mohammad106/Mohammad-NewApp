"""
Signal Scout AI — Business Logic
Handles: AI job parsing · Contractor matching · Twilio SMS dispatch · Contract generation
"""

from __future__ import annotations

import os
import json
import uuid
import logging
from datetime import datetime
from typing import Optional

import httpx
from dotenv import load_dotenv

from models import (
    Job, Contractor, Contract, JobParseResult,
    ContractorMatchResult, SMSDispatchResult,
    Specialty, Urgency, EscrowStatus, ContractStatus,
)
import database as db

load_dotenv()
logger = logging.getLogger(__name__)

OPENAI_API_KEY   = os.getenv("OPENAI_API_KEY", "")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
TWILIO_SID       = os.getenv("TWILIO_ACCOUNT_SID", "")
TWILIO_AUTH      = os.getenv("TWILIO_AUTH_TOKEN", "")
TWILIO_FROM      = os.getenv("TWILIO_FROM_NUMBER", "")
BASE_URL         = os.getenv("BASE_URL", "http://localhost:8000")

USE_DEMO_MODE    = os.getenv("DEMO_MODE", "true").lower() == "true"  # skip real API calls


# ═══════════════════════════════════════════════
#  1. AI JOB PARSER
# ═══════════════════════════════════════════════

PARSE_SYSTEM_PROMPT = """You are a home-services dispatcher AI.
Given a homeowner's problem description, extract:
- job_type: one of [plumbing, hvac, electrical, carpentry, roofing, landscaping, general]
- urgency: one of [low, medium, high, emergency]
- estimated_materials: a short plain-English list of likely materials needed
- ai_summary: a crisp 2-sentence professional summary suitable for sending to a contractor

Respond ONLY with a JSON object and nothing else. No markdown fences."""


async def parse_job_with_ai(description: str) -> JobParseResult:
    """Call an LLM to extract structured data from a free-text job description."""

    if USE_DEMO_MODE:
        return _demo_parse(description)

    prompt = f"Homeowner description:\n\"\"\"\n{description}\n\"\"\""

    # Try Anthropic first, fall back to OpenAI
    if ANTHROPIC_API_KEY:
        return await _parse_via_anthropic(prompt)
    elif OPENAI_API_KEY:
        return await _parse_via_openai(prompt)
    else:
        logger.warning("No LLM API key set — using demo parser.")
        return _demo_parse(description)


def _demo_parse(description: str) -> JobParseResult:
    """Heuristic-based fallback parser for demo / offline use."""
    desc_lower = description.lower()

    if any(w in desc_lower for w in ["pipe", "leak", "drain", "toilet", "faucet", "water"]):
        job_type = Specialty.PLUMBING
    elif any(w in desc_lower for w in ["ac", "air", "heat", "hvac", "cool", "furnace"]):
        job_type = Specialty.HVAC
    elif any(w in desc_lower for w in ["electric", "outlet", "breaker", "wire", "circuit"]):
        job_type = Specialty.ELECTRICAL
    elif any(w in desc_lower for w in ["roof", "shingle", "gutter"]):
        job_type = Specialty.ROOFING
    elif any(w in desc_lower for w in ["deck", "cabinet", "wood", "door", "floor"]):
        job_type = Specialty.CARPENTRY
    elif any(w in desc_lower for w in ["lawn", "tree", "grass", "garden", "landscape"]):
        job_type = Specialty.LANDSCAPING
    else:
        job_type = Specialty.GENERAL

    if any(w in desc_lower for w in ["emergency", "flood", "fire", "burst", "no power"]):
        urgency = Urgency.EMERGENCY
    elif any(w in desc_lower for w in ["urgent", "asap", "today", "immediately"]):
        urgency = Urgency.HIGH
    elif any(w in desc_lower for w in ["soon", "week", "few days"]):
        urgency = Urgency.MEDIUM
    else:
        urgency = Urgency.LOW

    materials_map = {
        Specialty.PLUMBING: "PVC pipe fittings, pipe tape, shut-off valve, caulk",
        Specialty.HVAC: "Filter, refrigerant, capacitor, thermostat",
        Specialty.ELECTRICAL: "Wire connectors, circuit breaker, electrical tape, outlets",
        Specialty.ROOFING: "Shingles, roofing nails, underlayment, flashing",
        Specialty.CARPENTRY: "Lumber, screws, sandpaper, wood stain/paint",
        Specialty.LANDSCAPING: "Mulch, topsoil, fertilizer, plants/seed",
        Specialty.GENERAL: "Hardware, fasteners, patching compound, primer",
    }

    return JobParseResult(
        job_type=job_type,
        urgency=urgency,
        estimated_materials=materials_map.get(job_type, "Standard hardware supplies"),
        ai_summary=(
            f"Homeowner requires {job_type.value} services. "
            f"Urgency assessed as {urgency.value}. "
            "Please review the job details and confirm your availability."
        ),
    )


async def _parse_via_anthropic(prompt: str) -> JobParseResult:
    headers = {
        "x-api-key": ANTHROPIC_API_KEY,
        "anthropic-version": "2023-06-01",
        "content-type": "application/json",
    }
    payload = {
        "model": "claude-opus-4-20250514",
        "max_tokens": 512,
        "system": PARSE_SYSTEM_PROMPT,
        "messages": [{"role": "user", "content": prompt}],
    }
    async with httpx.AsyncClient(timeout=30) as client:
        r = await client.post("https://api.anthropic.com/v1/messages",
                              headers=headers, json=payload)
        r.raise_for_status()
        text = r.json()["content"][0]["text"]
        return JobParseResult(**json.loads(text))


async def _parse_via_openai(prompt: str) -> JobParseResult:
    headers = {
        "Authorization": f"Bearer {OPENAI_API_KEY}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": "gpt-4o-mini",
        "messages": [
            {"role": "system", "content": PARSE_SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.2,
    }
    async with httpx.AsyncClient(timeout=30) as client:
        r = await client.post("https://api.openai.com/v1/chat/completions",
                              headers=headers, json=payload)
        r.raise_for_status()
        text = r.json()["choices"][0]["message"]["content"]
        return JobParseResult(**json.loads(text))


# ═══════════════════════════════════════════════
#  2. CONTRACTOR MATCHING
# ═══════════════════════════════════════════════

def score_contractor(contractor: dict, job: dict) -> float:
    """
    Composite score (0–100) weighting:
      - Specialty match     : 40 pts
      - ZIP coverage        : 25 pts
      - Rating              : 20 pts (rating/5 * 20)
      - Verified badge      : 10 pts
      - Availability        : 5 pts
    """
    score = 0.0

    specialty     = contractor.get("specialty", "")
    secondary_raw = contractor.get("secondary_specialties", "[]")
    zips_raw      = contractor.get("zip_codes_served", "[]")

    try:
        secondary = json.loads(secondary_raw) if isinstance(secondary_raw, str) else secondary_raw
    except Exception:
        secondary = []
    try:
        zips = json.loads(zips_raw) if isinstance(zips_raw, str) else zips_raw
    except Exception:
        zips = []

    # Specialty
    job_type = job.get("job_type", "general")
    if specialty == job_type:
        score += 40
    elif job_type in secondary:
        score += 20
    elif specialty == "general" or job_type == "general":
        score += 10

    # ZIP coverage
    homeowner_zip = job.get("homeowner_zip", "")
    if homeowner_zip in zips:
        score += 25

    # Rating (0–5 → 0–20)
    rating = contractor.get("rating", 0.0)
    score += (rating / 5.0) * 20

    # Verified
    if contractor.get("is_verified", 0):
        score += 10

    # Available
    if contractor.get("is_available", 0):
        score += 5

    return round(score, 2)


def match_contractors(job: dict, top_n: int = 3) -> list[ContractorMatchResult]:
    """Return the top N contractors scored for this job."""
    all_contractors = db.list_contractors()
    scored = []
    for c in all_contractors:
        s = score_contractor(c, job)
        scored.append((c, s))

    scored.sort(key=lambda x: x[1], reverse=True)
    results = []
    for c_dict, score in scored[:top_n]:
        contractor = Contractor(**{
            **c_dict,
            "secondary_specialties": json.loads(c_dict.get("secondary_specialties", "[]")),
            "zip_codes_served": json.loads(c_dict.get("zip_codes_served", "[]")),
            "is_verified": bool(c_dict.get("is_verified", 0)),
            "is_available": bool(c_dict.get("is_available", 0)),
        })
        results.append(ContractorMatchResult(contractor=contractor, score=score))
    return results


# ═══════════════════════════════════════════════
#  3. TWILIO SMS DISPATCH
# ═══════════════════════════════════════════════

def build_sms_message(job: dict, accept_url: str) -> str:
    urgency_emoji = {"low": "🟢", "medium": "🟡", "high": "🔴", "emergency": "🚨"}.get(
        job.get("urgency", "medium"), "🟡"
    )
    budget_range = f"${job.get('budget_min', 0):.0f}–${job.get('budget_max', 0):.0f}"
    return (
        f"📡 Signal Scout AI — New Job Alert\n"
        f"{urgency_emoji} Urgency: {job.get('urgency', 'medium').upper()}\n"
        f"🔧 Type: {job.get('job_type', 'general').title()}\n"
        f"📍 ZIP: {job.get('homeowner_zip', 'N/A')}\n"
        f"💰 Budget: {budget_range}\n"
        f"📋 {job.get('ai_summary', job.get('description', ''))[:120]}\n"
        f"✅ Accept: {accept_url}"
    )


def send_sms(to_phone: str, message: str, job_id: str, contractor_id: str) -> dict:
    """Send an SMS via Twilio. In DEMO_MODE, simulate the send."""
    if USE_DEMO_MODE or not all([TWILIO_SID, TWILIO_AUTH, TWILIO_FROM]):
        fake_sid = f"DEMO_{uuid.uuid4().hex[:12].upper()}"
        logger.info(f"[DEMO SMS] → {to_phone}: {message[:60]}…")
        db.log_sms(job_id, contractor_id, to_phone, message, fake_sid, "demo_sent")
        return {"sid": fake_sid, "status": "demo_sent"}

    import urllib.parse, base64, urllib.request

    url = f"https://api.twilio.com/2010-04-01/Accounts/{TWILIO_SID}/Messages.json"
    data = urllib.parse.urlencode({
        "To": to_phone, "From": TWILIO_FROM, "Body": message
    }).encode()
    credentials = base64.b64encode(f"{TWILIO_SID}:{TWILIO_AUTH}".encode()).decode()
    req = urllib.request.Request(url, data=data,
                                  headers={"Authorization": f"Basic {credentials}"})
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            result = json.loads(resp.read())
            sid = result.get("sid", "unknown")
            db.log_sms(job_id, contractor_id, to_phone, message, sid, "sent")
            return {"sid": sid, "status": "sent"}
    except Exception as e:
        logger.error(f"Twilio error: {e}")
        db.log_sms(job_id, contractor_id, to_phone, message, "", "failed")
        return {"sid": "", "status": "failed", "error": str(e)}


def dispatch_sms_to_contractors(job: dict, matches: list[ContractorMatchResult]) -> SMSDispatchResult:
    """Send SMS to each matched contractor and record results."""
    for match in matches:
        c = match.contractor
        accept_url = f"{BASE_URL}/jobs/{job['id']}/accept?contractor_id={c.id}"
        message = build_sms_message(job, accept_url)
        result = send_sms(c.phone, message, job["id"], c.id)
        match.sms_sent = result.get("status") in ("sent", "demo_sent")

    return SMSDispatchResult(
        job_id=job["id"],
        contractors_notified=matches,
    )


# ═══════════════════════════════════════════════
#  4. CONTRACT GENERATION
# ═══════════════════════════════════════════════

CONTRACT_TEMPLATE = """
SERVICE CONTRACT — SIGNAL SCOUT AI

Date: {date}
Contract ID: {contract_id}

PARTIES:
  Homeowner : {homeowner_name}
  Contractor: {contractor_name}

JOB DETAILS:
  Type      : {job_type}
  Urgency   : {urgency}
  Address   : {homeowner_address}
  Description: {description}

FINANCIAL TERMS:
  Agreed Price    : ${agreed_price:.2f}
  Platform Fee (5%): ${platform_fee:.2f}
  Contractor Payout: ${contractor_payout:.2f}

PAYMENT & ESCROW:
  Funds are held in escrow by Signal Scout AI until the homeowner confirms
  satisfactory completion of work. Release is triggered within 48 hours of
  homeowner sign-off or automatically 7 days after work-completed status.

SCOPE OF WORK:
  {ai_summary}

  Estimated Materials: {estimated_materials}

TERMS & CONDITIONS:
  1. Contractor agrees to complete work within the agreed timeline.
  2. Any scope changes require written (SMS/in-app) mutual consent.
  3. Disputes must be reported within 72 hours of job completion.
  4. Signal Scout AI acts solely as a platform and payment intermediary.

SIGNATURES:
  Homeowner  : {homeowner_name} [digital acceptance]
  Contractor : {contractor_name} [SMS acceptance]
""".strip()


async def generate_contract(job: dict, contractor: dict, agreed_price: float) -> Contract:
    """Create and persist a Contract, optionally enriched with an AI-generated body."""
    now = datetime.utcnow()
    contract_id = str(uuid.uuid4())
    platform_fee = round(agreed_price * 0.05, 2)
    contractor_payout = round(agreed_price - platform_fee, 2)

    # Build contract text (template — could be LLM-enhanced here)
    contract_text = CONTRACT_TEMPLATE.format(
        date=now.strftime("%B %d, %Y"),
        contract_id=contract_id,
        homeowner_name=job.get("homeowner_name", ""),
        contractor_name=contractor.get("name", ""),
        job_type=job.get("job_type", "general").title(),
        urgency=job.get("urgency", "medium").title(),
        homeowner_address=job.get("homeowner_address", ""),
        description=job.get("description", ""),
        agreed_price=agreed_price,
        platform_fee=platform_fee,
        contractor_payout=contractor_payout,
        ai_summary=job.get("ai_summary", ""),
        estimated_materials=job.get("estimated_materials", ""),
    )

    contract_data = {
        "id": contract_id,
        "created_at": now.isoformat(),
        "updated_at": now.isoformat(),
        "job_id": job["id"],
        "contractor_id": contractor["id"],
        "homeowner_name": job["homeowner_name"],
        "contractor_name": contractor["name"],
        "agreed_price": agreed_price,
        "platform_fee_pct": 0.05,
        "escrow_status": EscrowStatus.PENDING,
        "contract_status": ContractStatus.DRAFT,
        "contract_text": contract_text,
    }
    db.insert_contract(contract_data)

    # Advance job to accepted
    db.update_job_status(job["id"], "accepted", contractor["id"])

    return Contract(**contract_data)


# ═══════════════════════════════════════════════
#  5. ESCROW LIFECYCLE HELPERS
# ═══════════════════════════════════════════════

def fund_escrow(contract_id: str) -> dict:
    now = datetime.utcnow().isoformat()
    db.update_contract_escrow(contract_id, EscrowStatus.FUNDED,
                               funded_at=now, contract_status=ContractStatus.ACTIVE)
    db.update_job_status(
        db.get_contract(contract_id)["job_id"], "funded"
    )
    return {"message": "Escrow funded. Contractor notified.", "contract_id": contract_id}


def complete_work(contract_id: str) -> dict:
    now = datetime.utcnow().isoformat()
    db.update_contract_escrow(contract_id, EscrowStatus.COMPLETED,
                               work_completed_at=now)
    db.update_job_status(
        db.get_contract(contract_id)["job_id"], "completed"
    )
    return {"message": "Work marked complete. Awaiting homeowner approval.", "contract_id": contract_id}


def release_funds(contract_id: str) -> dict:
    now = datetime.utcnow().isoformat()
    db.update_contract_escrow(contract_id, EscrowStatus.RELEASED,
                               funds_released_at=now, contract_status=ContractStatus.CLOSED)
    db.update_job_status(
        db.get_contract(contract_id)["job_id"], "released"
    )
    return {"message": "Funds released to contractor. Job closed.", "contract_id": contract_id}
