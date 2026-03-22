"""
Signal Scout AI — FastAPI Backend
Runs on: uvicorn main:app --reload --port 8000
"""

from __future__ import annotations

import uuid
import logging
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

import database as db
import logic

logging.basicConfig(level=logging.INFO, format="%(levelname)s │ %(name)s │ %(message)s")
logger = logging.getLogger(__name__)


# ─────────────────────────────────────────────
# App Bootstrap
# ─────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("📡 Signal Scout AI — starting up")
    db.init_db()
    logger.info("✅ Database initialised")
    yield
    logger.info("Signal Scout AI — shutting down")


app = FastAPI(
    title="Signal Scout AI",
    description="AI-powered marketplace connecting homeowners with local contractors.",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ─────────────────────────────────────────────
# Request Schemas
# ─────────────────────────────────────────────

class JobSubmitRequest(BaseModel):
    homeowner_name: str
    homeowner_phone: str
    homeowner_address: str
    homeowner_zip: str
    description: str
    budget_min: float
    budget_max: float
    photo_url: Optional[str] = None


class ContractCreateRequest(BaseModel):
    job_id: str
    contractor_id: str
    agreed_price: float


# ─────────────────────────────────────────────
# Health
# ─────────────────────────────────────────────

@app.get("/", tags=["Health"])
def root():
    return {"service": "Signal Scout AI", "status": "operational", "version": "0.1.0"}


@app.get("/health", tags=["Health"])
def health():
    return {"status": "ok", "timestamp": datetime.utcnow().isoformat()}


# ─────────────────────────────────────────────
# Jobs
# ─────────────────────────────────────────────

@app.post("/jobs", tags=["Jobs"], status_code=201)
async def submit_job(req: JobSubmitRequest):
    """
    Step 1 — Homeowner submits a job.
    Step 2 — AI parses the description.
    Step 3 — Top contractors are matched and notified via SMS.
    """
    job_id = str(uuid.uuid4())
    now = datetime.utcnow().isoformat()

    job_data = {
        "id": job_id,
        "created_at": now,
        "updated_at": now,
        "homeowner_name": req.homeowner_name,
        "homeowner_phone": req.homeowner_phone,
        "homeowner_address": req.homeowner_address,
        "homeowner_zip": req.homeowner_zip,
        "description": req.description,
        "photo_url": req.photo_url,
        "budget_min": req.budget_min,
        "budget_max": req.budget_max,
        "status": "pending",
    }
    db.insert_job(job_data)
    logger.info(f"Job created: {job_id}")

    # AI parsing
    try:
        parsed = await logic.parse_job_with_ai(req.description)
        parsed_dict = {
            "job_type": parsed.job_type.value if hasattr(parsed.job_type, "value") else parsed.job_type,
            "urgency": parsed.urgency.value if hasattr(parsed.urgency, "value") else parsed.urgency,
            "estimated_materials": parsed.estimated_materials,
            "ai_summary": parsed.ai_summary,
        }
        db.update_job_ai_fields(job_id, parsed_dict)
        job_data.update(parsed_dict)
        logger.info(f"AI parsed job {job_id}: type={parsed_dict['job_type']}, urgency={parsed_dict['urgency']}")
    except Exception as e:
        logger.error(f"AI parsing failed for {job_id}: {e}")

    # Contractor matching + SMS
    try:
        matches = logic.match_contractors(job_data, top_n=3)
        dispatch_result = logic.dispatch_sms_to_contractors(job_data, matches)
        db.update_job_status(job_id, "matched")

        notified = [
            {
                "contractor_name": m.contractor.business_name,
                "score": m.score,
                "sms_sent": m.sms_sent,
            }
            for m in matches
        ]
        logger.info(f"Dispatched to {len(matches)} contractors for job {job_id}")
    except Exception as e:
        logger.error(f"Dispatch failed for {job_id}: {e}")
        notified = []

    return {
        "job_id": job_id,
        "status": "matched",
        "ai_parse": job_data.get("ai_summary"),
        "contractors_notified": notified,
    }


@app.get("/jobs", tags=["Jobs"])
def list_jobs():
    return {"jobs": db.list_jobs()}


@app.get("/jobs/{job_id}", tags=["Jobs"])
def get_job(job_id: str):
    job = db.get_job(job_id)
    if not job:
        raise HTTPException(404, detail="Job not found")
    return job


@app.get("/jobs/{job_id}/accept", tags=["Jobs"])
def accept_job(job_id: str, contractor_id: str = Query(...)):
    """
    Contractor taps the SMS link → lands here → job marked accepted.
    In a real app this would be a proper UI page.
    """
    job = db.get_job(job_id)
    if not job:
        raise HTTPException(404, detail="Job not found")
    if job["status"] not in ("pending", "matched"):
        return {"message": "Job already taken or closed.", "status": job["status"]}

    db.update_job_status(job_id, "accepted", contractor_id)
    return {
        "message": f"✅ Job accepted! Please negotiate price and generate a contract.",
        "job_id": job_id,
        "contractor_id": contractor_id,
        "next_step": f"POST /contracts with job_id, contractor_id, agreed_price",
    }


# ─────────────────────────────────────────────
# Contractors
# ─────────────────────────────────────────────

@app.get("/contractors", tags=["Contractors"])
def list_contractors():
    return {"contractors": db.list_contractors()}


@app.get("/contractors/match", tags=["Contractors"])
def match_for_job(job_id: str = Query(...)):
    """Return top-3 scored contractors for a given job (no SMS sent)."""
    job = db.get_job(job_id)
    if not job:
        raise HTTPException(404, detail="Job not found")
    matches = logic.match_contractors(job, top_n=3)
    return {
        "job_id": job_id,
        "matches": [
            {"contractor": m.contractor.model_dump(), "score": m.score}
            for m in matches
        ],
    }


# ─────────────────────────────────────────────
# Contracts & Escrow
# ─────────────────────────────────────────────

@app.post("/contracts", tags=["Contracts & Escrow"], status_code=201)
async def create_contract(req: ContractCreateRequest):
    job = db.get_job(req.job_id)
    if not job:
        raise HTTPException(404, detail="Job not found")

    contractors = {c["id"]: c for c in db.list_contractors()}
    contractor = contractors.get(req.contractor_id)
    if not contractor:
        raise HTTPException(404, detail="Contractor not found")

    contract = await logic.generate_contract(job, contractor, req.agreed_price)
    return {
        "contract_id": contract.id,
        "escrow_status": contract.escrow_status,
        "agreed_price": contract.agreed_price,
        "platform_fee": contract.platform_fee,
        "contractor_payout": contract.contractor_payout,
        "contract_text": contract.contract_text,
    }


@app.get("/contracts", tags=["Contracts & Escrow"])
def list_contracts():
    return {"contracts": db.list_contracts()}


@app.get("/contracts/{contract_id}", tags=["Contracts & Escrow"])
def get_contract(contract_id: str):
    contract = db.get_contract(contract_id)
    if not contract:
        raise HTTPException(404, detail="Contract not found")
    return contract


@app.post("/contracts/{contract_id}/fund", tags=["Contracts & Escrow"])
def fund_escrow(contract_id: str):
    """Homeowner deposits funds into escrow."""
    contract = db.get_contract(contract_id)
    if not contract:
        raise HTTPException(404, detail="Contract not found")
    if contract["escrow_status"] != "pending":
        raise HTTPException(400, detail=f"Cannot fund — status is '{contract['escrow_status']}'")
    return logic.fund_escrow(contract_id)


@app.post("/contracts/{contract_id}/complete", tags=["Contracts & Escrow"])
def complete_work(contract_id: str):
    """Contractor marks work as done."""
    contract = db.get_contract(contract_id)
    if not contract:
        raise HTTPException(404, detail="Contract not found")
    if contract["escrow_status"] != "funded":
        raise HTTPException(400, detail=f"Work can only be completed from 'funded' state")
    return logic.complete_work(contract_id)


@app.post("/contracts/{contract_id}/release", tags=["Contracts & Escrow"])
def release_funds(contract_id: str):
    """Homeowner approves work → funds released to contractor."""
    contract = db.get_contract(contract_id)
    if not contract:
        raise HTTPException(404, detail="Contract not found")
    if contract["escrow_status"] != "completed":
        raise HTTPException(400, detail=f"Funds can only be released from 'completed' state")
    return logic.release_funds(contract_id)
