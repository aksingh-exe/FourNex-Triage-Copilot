from datetime import datetime, timezone
from pathlib import Path
import json
import sqlite3
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "fournex_demo.db"

app = FastAPI(title="FourNex Triage Copilot MVP", version="0.1.0")
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")


class CaseInput(BaseModel):
    patient_label: str = Field(default="Demo patient", max_length=60)
    age_years: float = Field(ge=0, le=120)
    symptoms: str = Field(min_length=1, max_length=2000)
    temperature_c: Optional[float] = Field(default=None, ge=30, le=45)
    respiratory_rate: Optional[int] = Field(default=None, ge=0, le=200)
    spo2: Optional[int] = Field(default=None, ge=0, le=100)
    dehydration_signs: list[str] = []
    wound_signs: list[str] = []
    danger_signs: list[str] = []
    category: str = "General"


def db():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    return con


def init_db():
    with db() as con:
        con.execute("""
            CREATE TABLE IF NOT EXISTS cases (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                patient_label TEXT NOT NULL,
                age_years REAL NOT NULL,
                category TEXT NOT NULL,
                symptoms TEXT NOT NULL,
                decision TEXT NOT NULL,
                reasons TEXT NOT NULL,
                safety_status TEXT NOT NULL
            )
        """)


init_db()


def build_demo_explanation(case: CaseInput, decision: str, reasons: list[str]) -> str:
    """Replace with Agnes AI only after obtaining its official API contract.

    This template is intentionally deterministic and is NOT represented as an AI diagnosis.
    """
    if decision == "ESCALATE":
        return (
            "Demo explanation: one or more danger-sign flags were selected. "
            "The safety rule forced ESCALATE. The explanation layer cannot lower this result."
        )
    if decision == "REFER":
        return (
            "Demo explanation: the selected case indicators match a referral trigger in this "
            "illustrative prototype. A qualified health professional must assess the person."
        )
    return (
        "Demo explanation: no configured danger or referral trigger was selected in this demo. "
        "This does not establish that the person is safe or that home treatment is appropriate. "
        "The health worker must follow approved local protocols and seek clinical advice when unsure."
    )


def triage(case: CaseInput):
    reasons = []
    # DEMO ONLY: these flags are illustrative UI inputs, not validated clinical criteria.
    danger = list(case.danger_signs)

    if "Unable to drink or breastfeed" in case.dehydration_signs:
        danger.append("Selected danger sign: unable to drink or breastfeed")
    if "Unconscious or unusually difficult to wake" in case.danger_signs:
        danger.append("Selected danger sign: altered responsiveness")
    if "Severe breathing difficulty" in case.danger_signs:
        danger.append("Selected danger sign: severe breathing difficulty")

    if danger:
        reasons.extend(danger)
        decision = "ESCALATE"
        safety_status = "RED FLAG — escalation forced by safety rule"
    else:
        referral_triggers = []
        if "Some dehydration signs" in case.dehydration_signs:
            referral_triggers.append("Selected dehydration concern")
        if "Spreading redness or swelling" in case.wound_signs:
            referral_triggers.append("Selected spreading redness or swelling")
        if "Pus or worsening wound" in case.wound_signs:
            referral_triggers.append("Selected pus or worsening wound")
        if referral_triggers:
            decision = "REFER"
            reasons.extend(referral_triggers)
            safety_status = "No configured red flag; referral trigger present"
        else:
            decision = "TREAT LOCALLY"
            reasons.append("No configured danger/referral flag was selected in this demo.")
            safety_status = "No configured red flag selected — human review still required"

    explanation = build_demo_explanation(case, decision, reasons)
    return {
        "decision": decision,
        "reasons": reasons,
        "safety_status": safety_status,
        "explanation": explanation,
        "disclaimer": "Demo only — not a diagnosis or clinical recommendation."
    }


@app.get("/")
def home():
    return FileResponse(BASE_DIR / "static" / "index.html")


@app.get("/api/health")
def health():
    return {"status": "ok", "mode": "local demo"}


@app.post("/api/triage")
def run_triage(case: CaseInput):
    result = triage(case)
    created = datetime.now(timezone.utc).isoformat()
    with db() as con:
        cur = con.execute(
            """INSERT INTO cases
            (created_at, patient_label, age_years, category, symptoms, decision, reasons, safety_status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                created, case.patient_label, case.age_years, case.category, case.symptoms,
                result["decision"], json.dumps(result["reasons"]), result["safety_status"]
            )
        )
        case_id = cur.lastrowid
    return {"case_id": case_id, "created_at": created, **result}


@app.get("/api/cases")
def get_cases():
    with db() as con:
        rows = con.execute(
            "SELECT * FROM cases ORDER BY id DESC LIMIT 100"
        ).fetchall()
    return [
        {
            "id": r["id"],
            "created_at": r["created_at"],
            "patient_label": r["patient_label"],
            "age_years": r["age_years"],
            "category": r["category"],
            "symptoms": r["symptoms"],
            "decision": r["decision"],
            "reasons": json.loads(r["reasons"]),
            "safety_status": r["safety_status"],
        }
        for r in rows
    ]


@app.get("/api/stats")
def stats():
    with db() as con:
        total = con.execute("SELECT COUNT(*) FROM cases").fetchone()[0]
        rows = con.execute(
            "SELECT decision, COUNT(*) AS count FROM cases GROUP BY decision"
        ).fetchall()
    counts = {"TREAT LOCALLY": 0, "REFER": 0, "ESCALATE": 0}
    for r in rows:
        counts[r["decision"]] = r["count"]
    return {"total": total, "counts": counts}


@app.delete("/api/cases")
def clear_cases():
    with db() as con:
        con.execute("DELETE FROM cases")
    return {"message": "Demo case history cleared"}
