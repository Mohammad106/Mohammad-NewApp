"""
Signal Scout AI — SQLite Database Layer
Uses aiosqlite for async access via FastAPI.
"""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Optional

DB_PATH = Path("signal_scout.db")


# ─────────────────────────────────────────────
# Schema
# ─────────────────────────────────────────────

SCHEMA_SQL = """
-- Jobs table
CREATE TABLE IF NOT EXISTS jobs (
    id TEXT PRIMARY KEY,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    homeowner_name TEXT NOT NULL,
    homeowner_phone TEXT NOT NULL,
    homeowner_address TEXT NOT NULL,
    homeowner_zip TEXT NOT NULL,
    description TEXT NOT NULL,
    photo_url TEXT,
    budget_min REAL NOT NULL,
    budget_max REAL NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending',
    job_type TEXT,
    urgency TEXT,
    estimated_materials TEXT,
    ai_summary TEXT,
    accepted_contractor_id TEXT
);

-- Contractors table
CREATE TABLE IF NOT EXISTS contractors (
    id TEXT PRIMARY KEY,
    created_at TEXT NOT NULL,
    business_name TEXT NOT NULL,
    owner_name TEXT NOT NULL,
    phone TEXT NOT NULL,
    email TEXT NOT NULL,
    address TEXT NOT NULL,
    zip_code TEXT NOT NULL,
    specialties TEXT NOT NULL,  -- JSON array
    license_number TEXT,
    insurance_provider TEXT,
    rating REAL DEFAULT 5.0,
    completed_jobs INTEGER DEFAULT 0,
    response_time_hours REAL DEFAULT 24.0,
    service_radius_miles REAL DEFAULT 25.0,
    verified BOOLEAN DEFAULT FALSE
);

-- Contracts table
CREATE TABLE IF NOT EXISTS contracts (
    id TEXT PRIMARY KEY,
    created_at TEXT NOT NULL,
    job_id TEXT NOT NULL,
    contractor_id TEXT NOT NULL,
    agreed_price REAL NOT NULL,
    platform_fee REAL NOT NULL,
    contractor_payout REAL NOT NULL,
    escrow_status TEXT NOT NULL DEFAULT 'pending',
    contract_text TEXT NOT NULL,
    FOREIGN KEY (job_id) REFERENCES jobs (id),
    FOREIGN KEY (contractor_id) REFERENCES contractors (id)
);
"""


# ─────────────────────────────────────────────
# Database Connection
# ─────────────────────────────────────────────

def get_db_connection():
    """Get a synchronous SQLite connection."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


# ─────────────────────────────────────────────
# Initialization
# ─────────────────────────────────────────────

def init_db():
    """Initialize the database with schema and seed data."""
    conn = get_db_connection()
    try:
        conn.executescript(SCHEMA_SQL)
        seed_contractors(conn)
        conn.commit()
    finally:
        conn.close()


def seed_contractors(conn):
    """Seed the database with sample contractors."""
    contractors = [
        {
            "id": "contractor_001",
            "created_at": datetime.utcnow().isoformat(),
            "business_name": "Ace Plumbing & Drain",
            "owner_name": "Mike Johnson",
            "phone": "+15551234567",
            "email": "mike@aceplumbing.com",
            "address": "123 Main St",
            "zip_code": "10001",
            "specialties": json.dumps(["plumbing", "drainage"]),
            "license_number": "PL123456",
            "insurance_provider": "State Farm",
            "rating": 4.8,
            "completed_jobs": 150,
            "response_time_hours": 2.0,
            "service_radius_miles": 20.0,
            "verified": True,
        },
        {
            "id": "contractor_002",
            "created_at": datetime.utcnow().isoformat(),
            "business_name": "Green Thumb Landscaping",
            "owner_name": "Sarah Davis",
            "phone": "+15552345678",
            "email": "sarah@greenthumb.com",
            "address": "456 Oak Ave",
            "zip_code": "10002",
            "specialties": json.dumps(["landscaping", "gardening"]),
            "license_number": "LA789012",
            "insurance_provider": "Allstate",
            "rating": 4.9,
            "completed_jobs": 200,
            "response_time_hours": 4.0,
            "service_radius_miles": 30.0,
            "verified": True,
        },
        {
            "id": "contractor_003",
            "created_at": datetime.utcnow().isoformat(),
            "business_name": "Spark Electric",
            "owner_name": "Tom Wilson",
            "phone": "+15553456789",
            "email": "tom@sparkelectric.com",
            "address": "789 Pine Rd",
            "zip_code": "10003",
            "specialties": json.dumps(["electrical", "wiring"]),
            "license_number": "EL345678",
            "insurance_provider": "Geico",
            "rating": 4.7,
            "completed_jobs": 120,
            "response_time_hours": 3.0,
            "service_radius_miles": 25.0,
            "verified": True,
        },
        {
            "id": "contractor_004",
            "created_at": datetime.utcnow().isoformat(),
            "business_name": "Handy Home Repairs",
            "owner_name": "Lisa Brown",
            "phone": "+15554567890",
            "email": "lisa@handyhome.com",
            "address": "321 Elm St",
            "zip_code": "10004",
            "specialties": json.dumps(["general_repairs", "maintenance"]),
            "license_number": "GR567890",
            "insurance_provider": "Progressive",
            "rating": 4.6,
            "completed_jobs": 180,
            "response_time_hours": 6.0,
            "service_radius_miles": 15.0,
            "verified": True,
        },
        {
            "id": "contractor_005",
            "created_at": datetime.utcnow().isoformat(),
            "business_name": "Roof Masters",
            "owner_name": "David Lee",
            "phone": "+15555678901",
            "email": "david@roofmasters.com",
            "address": "654 Cedar Ln",
            "zip_code": "10005",
            "specialties": json.dumps(["roofing", "gutters"]),
            "license_number": "RF678901",
            "insurance_provider": "Liberty Mutual",
            "rating": 4.8,
            "completed_jobs": 90,
            "response_time_hours": 8.0,
            "service_radius_miles": 40.0,
            "verified": True,
        },
        {
            "id": "contractor_006",
            "created_at": datetime.utcnow().isoformat(),
            "business_name": "Clean Sweep Services",
            "owner_name": "Jennifer Garcia",
            "phone": "+15556789012",
            "email": "jennifer@cleansweep.com",
            "address": "987 Birch Dr",
            "zip_code": "10006",
            "specialties": json.dumps(["cleaning", "carpet"]),
            "license_number": "CL789012",
            "insurance_provider": "Farmers",
            "rating": 4.5,
            "completed_jobs": 250,
            "response_time_hours": 1.0,
            "service_radius_miles": 10.0,
            "verified": True,
        },
        {
            "id": "contractor_007",
            "created_at": datetime.utcnow().isoformat(),
            "business_name": "HVAC Heroes",
            "owner_name": "Robert Martinez",
            "phone": "+15557890123",
            "email": "robert@hvacheroes.com",
            "address": "147 Maple Ave",
            "zip_code": "10007",
            "specialties": json.dumps(["hvac", "heating", "cooling"]),
            "license_number": "HV890123",
            "insurance_provider": "Nationwide",
            "rating": 4.9,
            "completed_jobs": 160,
            "response_time_hours": 2.5,
            "service_radius_miles": 35.0,
            "verified": True,
        },
        {
            "id": "contractor_008",
            "created_at": datetime.utcnow().isoformat(),
            "business_name": "Paint Pros",
            "owner_name": "Emily Taylor",
            "phone": "+15558901234",
            "email": "emily@paintpros.com",
            "address": "258 Spruce St",
            "zip_code": "10008",
            "specialties": json.dumps(["painting", "interior", "exterior"]),
            "license_number": "PT901234",
            "insurance_provider": "USAA",
            "rating": 4.7,
            "completed_jobs": 140,
            "response_time_hours": 5.0,
            "service_radius_miles": 20.0,
            "verified": True,
        },
    ]

    for contractor in contractors:
        conn.execute("""
            INSERT OR IGNORE INTO contractors (
                id, created_at, business_name, owner_name, phone, email, address, zip_code,
                specialties, license_number, insurance_provider, rating, completed_jobs,
                response_time_hours, service_radius_miles, verified
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            contractor["id"], contractor["created_at"], contractor["business_name"],
            contractor["owner_name"], contractor["phone"], contractor["email"],
            contractor["address"], contractor["zip_code"], contractor["specialties"],
            contractor["license_number"], contractor["insurance_provider"],
            contractor["rating"], contractor["completed_jobs"], contractor["response_time_hours"],
            contractor["service_radius_miles"], contractor["verified"],
        ))


# ─────────────────────────────────────────────
# Jobs CRUD
# ─────────────────────────────────────────────

def insert_job(job_data: dict):
    """Insert a new job."""
    conn = get_db_connection()
    try:
        conn.execute("""
            INSERT INTO jobs (
                id, created_at, updated_at, homeowner_name, homeowner_phone,
                homeowner_address, homeowner_zip, description, photo_url,
                budget_min, budget_max, status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            job_data["id"], job_data["created_at"], job_data["updated_at"],
            job_data["homeowner_name"], job_data["homeowner_phone"],
            job_data["homeowner_address"], job_data["homeowner_zip"],
            job_data["description"], job_data["photo_url"],
            job_data["budget_min"], job_data["budget_max"], job_data["status"],
        ))
        conn.commit()
    finally:
        conn.close()


def update_job_ai_fields(job_id: str, ai_data: dict):
    """Update job with AI-parsed fields."""
    conn = get_db_connection()
    try:
        conn.execute("""
            UPDATE jobs SET
                job_type = ?, urgency = ?, estimated_materials = ?, ai_summary = ?,
                updated_at = ?
            WHERE id = ?
        """, (
            ai_data["job_type"], ai_data["urgency"], ai_data["estimated_materials"],
            ai_data["ai_summary"], datetime.utcnow().isoformat(), job_id,
        ))
        conn.commit()
    finally:
        conn.close()


def update_job_status(job_id: str, status: str, contractor_id: Optional[str] = None):
    """Update job status and optionally accepted contractor."""
    conn = get_db_connection()
    try:
        if contractor_id:
            conn.execute("""
                UPDATE jobs SET status = ?, accepted_contractor_id = ?, updated_at = ?
                WHERE id = ?
            """, (status, contractor_id, datetime.utcnow().isoformat(), job_id))
        else:
            conn.execute("""
                UPDATE jobs SET status = ?, updated_at = ? WHERE id = ?
            """, (status, datetime.utcnow().isoformat(), job_id))
        conn.commit()
    finally:
        conn.close()


def get_job(job_id: str) -> Optional[dict]:
    """Get a job by ID."""
    conn = get_db_connection()
    try:
        row = conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def list_jobs() -> list[dict]:
    """List all jobs."""
    conn = get_db_connection()
    try:
        rows = conn.execute("SELECT * FROM jobs ORDER BY created_at DESC").fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


# ─────────────────────────────────────────────
# Contractors CRUD
# ─────────────────────────────────────────────

def list_contractors() -> list[dict]:
    """List all contractors."""
    conn = get_db_connection()
    try:
        rows = conn.execute("SELECT * FROM contractors ORDER BY rating DESC").fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


# ─────────────────────────────────────────────
# Contracts CRUD
# ─────────────────────────────────────────────

def insert_contract(contract_data: dict):
    """Insert a new contract."""
    conn = get_db_connection()
    try:
        conn.execute("""
            INSERT INTO contracts (
                id, created_at, job_id, contractor_id, agreed_price,
                platform_fee, contractor_payout, escrow_status, contract_text
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            contract_data["id"], contract_data["created_at"], contract_data["job_id"],
            contract_data["contractor_id"], contract_data["agreed_price"],
            contract_data["platform_fee"], contract_data["contractor_payout"],
            contract_data["escrow_status"], contract_data["contract_text"],
        ))
        conn.commit()
    finally:
        conn.close()


def update_contract_escrow_status(contract_id: str, status: str):
    """Update contract escrow status."""
    conn = get_db_connection()
    try:
        conn.execute("""
            UPDATE contracts SET escrow_status = ? WHERE id = ?
        """, (status, contract_id))
        conn.commit()
    finally:
        conn.close()


def get_contract(contract_id: str) -> Optional[dict]:
    """Get a contract by ID."""
    conn = get_db_connection()
    try:
        row = conn.execute("SELECT * FROM contracts WHERE id = ?", (contract_id,)).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def list_contracts() -> list[dict]:
    """List all contracts."""
    conn = get_db_connection()
    try:
        rows = conn.execute("SELECT * FROM contracts ORDER BY created_at DESC").fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()
