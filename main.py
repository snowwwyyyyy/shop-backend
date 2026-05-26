from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from database import get_db, init_db
from datetime import datetime
import sqlite3
import os

app = FastAPI(title="Bagul Bandhu Saraf API")

# Allow your website to call this API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Replace with your domain after launch e.g. ["https://bagulbandhu.com"]
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── ADMIN SECRET ──
# Change this to something only you know
ADMIN_SECRET = os.getenv("ADMIN_SECRET", "bbs_admin_2025")

# ── MODELS ──
class RatesUpdate(BaseModel):
    secret: str
    gold22k: str
    gold18k: str
    silver: str

class RepairBooking(BaseModel):
    name: str
    phone: str
    repair_type: str
    date: str
    note: str = ""

class Subscriber(BaseModel):
    phone: str
    name: str = ""

# ── STARTUP ──
@app.on_event("startup")
def startup():
    init_db()

# ── ROUTES ──

@app.get("/")
def root():
    return {"status": "Bagul Bandhu Saraf API is live 🪙"}

# Get current gold rates — public
@app.get("/rates")
def get_rates(db: sqlite3.Connection = Depends(get_db)):
    row = db.execute("SELECT * FROM rates ORDER BY updated_at DESC LIMIT 1").fetchone()
    if not row:
        return {
            "gold22k": "—",
            "gold18k": "—",
            "silver": "—",
            "updated_at": None
        }
    return {
        "gold22k": row["gold22k"],
        "gold18k": row["gold18k"],
        "silver": row["silver"],
        "updated_at": row["updated_at"]
    }

# Update gold rates — admin only
@app.post("/rates")
def update_rates(data: RatesUpdate, db: sqlite3.Connection = Depends(get_db)):
    if data.secret != ADMIN_SECRET:
        raise HTTPException(status_code=403, detail="Invalid admin secret")
    
    now = datetime.now().strftime("%d %b %Y, %I:%M %p")
    db.execute(
        "INSERT INTO rates (gold22k, gold18k, silver, updated_at) VALUES (?, ?, ?, ?)",
        (data.gold22k, data.gold18k, data.silver, now)
    )
    db.commit()
    return {"success": True, "updated_at": now}

# Save repair booking
@app.post("/repairs")
def book_repair(data: RepairBooking, db: sqlite3.Connection = Depends(get_db)):
    db.execute(
        "INSERT INTO repairs (name, phone, repair_type, date, note, created_at) VALUES (?, ?, ?, ?, ?, ?)",
        (data.name, data.phone, data.repair_type, data.date, data.note, datetime.now().isoformat())
    )
    db.commit()
    return {"success": True, "message": "Repair booking saved"}

# Get all repair bookings — admin only
@app.get("/repairs")
def get_repairs(secret: str, db: sqlite3.Connection = Depends(get_db)):
    if secret != ADMIN_SECRET:
        raise HTTPException(status_code=403, detail="Invalid admin secret")
    rows = db.execute("SELECT * FROM repairs ORDER BY created_at DESC").fetchall()
    return [dict(r) for r in rows]

# Save alert subscriber
@app.post("/subscribers")
def add_subscriber(data: Subscriber, db: sqlite3.Connection = Depends(get_db)):
    try:
        db.execute(
            "INSERT INTO subscribers (phone, name, created_at) VALUES (?, ?, ?)",
            (data.phone, data.name, datetime.now().isoformat())
        )
        db.commit()
        return {"success": True, "message": "Subscribed for alerts"}
    except sqlite3.IntegrityError:
        return {"success": True, "message": "Already subscribed"}

# Get all subscribers — admin only
@app.get("/subscribers")
def get_subscribers(secret: str, db: sqlite3.Connection = Depends(get_db)):
    if secret != ADMIN_SECRET:
        raise HTTPException(status_code=403, detail="Invalid admin secret")
    rows = db.execute("SELECT * FROM subscribers ORDER BY created_at DESC").fetchall()
    return [dict(r) for r in rows]
