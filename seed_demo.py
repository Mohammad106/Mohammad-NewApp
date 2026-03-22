"""
Signal Scout AI — Demo Seeder
Run after starting the API to populate sample data for testing.

  python seed_demo.py
"""

import requests, json, time

API = "http://localhost:8000"

DEMO_JOBS = [
    {
        "homeowner_name": "Alice Thornton",
        "homeowner_phone": "+15550009999",
        "homeowner_address": "400 Oak Drive",
        "homeowner_zip": "90210",
        "description": "My kitchen faucet is dripping constantly and the pipe under the sink looks corroded. Urgent fix needed — the cabinet is already getting water damage.",
        "budget_min": 150,
        "budget_max": 450,
    },
    {
        "homeowner_name": "Bob Nguyen",
        "homeowner_phone": "+15550008888",
        "homeowner_address": "72 Sunset Blvd",
        "homeowner_zip": "90212",
        "description": "AC unit stopped cooling two days ago. Filter was just replaced. Likely a refrigerant issue or compressor problem. Need HVAC tech ASAP, it's 95°F outside.",
        "budget_min": 200,
        "budget_max": 800,
    },
    {
        "homeowner_name": "Carmen Rodriguez",
        "homeowner_phone": "+15550007777",
        "homeowner_address": "18 Palm Court",
        "homeowner_zip": "90211",
        "description": "Breaker keeps tripping in the living room. Three outlets are dead. Need a licensed electrician to diagnose and repair. Not an emergency but want it done this week.",
        "budget_min": 100,
        "budget_max": 350,
    },
]

print("📡 Signal Scout AI — Demo Seeder")
print("=" * 40)

for job in DEMO_JOBS:
    print(f"\nSubmitting job for {job['homeowner_name']}...")
    try:
        r = requests.post(f"{API}/jobs", json=job, timeout=20)
        r.raise_for_status()
        res = r.json()
        print(f"  ✅ Job ID: {res['job_id'][:8]}… | Status: {res['status']}")
        print(f"  🤖 AI: {res.get('ai_parse', '')[:80]}…")
        print(f"  📲 Contractors notified: {len(res.get('contractors_notified', []))}")
    except Exception as e:
        print(f"  ❌ Failed: {e}")
    time.sleep(0.5)

print("\n" + "=" * 40)
print("Done! Open the Streamlit app to see the results.")
