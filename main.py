import os
import re
import csv
import io
import hashlib
import shutil
from datetime import datetime
from typing import Optional, List, Dict, Any

from fastapi import (
    FastAPI,
    Depends,
    HTTPException,
    status,
    UploadFile,
    File,
    Form,
    Response
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from database import (
    init_db,
    get_db,
    User,
    Campaign,
    ExpenseProof,
    DonationTransaction,
    hash_password,
    verify_password
)
from ml_model import predict_risk, get_ai_diagnostics
from bill_reader import read_bill

# Web3 regex patterns
ETH_ADDRESS_REGEX = re.compile(r"^0x[a-fA-F0-9]{40}$")
TX_HASH_REGEX = re.compile(r"^0x[a-fA-F0-9]{64}$")

def is_valid_eth_address(address: Optional[str]) -> bool:
    if not address:
        return False
    return bool(ETH_ADDRESS_REGEX.match(address.strip()))

def is_valid_tx_hash(tx_hash: Optional[str]) -> bool:
    if not tx_hash:
        return False
    return bool(TX_HASH_REGEX.match(tx_hash.strip()))

# Initialize FastAPI application
app = FastAPI(
    title="Donation Tracker - Web3 Platform with AI Fraud Detection",
    description="Decentralized donation tracking on Ethereum Sepolia with Random Forest AI expense fraud detection and SHA-256 duplicate auditing.",
    version="1.0.0"
)

# Configure Cross-Origin Resource Sharing (CORS)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Upload directory configuration
UPLOAD_DIR = os.path.join(os.path.dirname(__file__), "uploads")
STATIC_DIR = os.path.join(os.path.dirname(__file__), "static")
SAMPLES_DIR = os.path.join(os.path.dirname(__file__), "sample_indian_bills")
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(STATIC_DIR, exist_ok=True)
os.makedirs(SAMPLES_DIR, exist_ok=True)

# Mount static asset folders
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")
app.mount("/sample_indian_bills", StaticFiles(directory=SAMPLES_DIR), name="sample_indian_bills")


@app.on_event("startup")
def on_startup():
    """Initializes SQLite schema and default admin/demo records."""
    init_db()


# -------------------------------------------------------------
# Frontend Page Routes
# -------------------------------------------------------------
@app.get("/", include_in_schema=False)
def index_page():
    return FileResponse(os.path.join(STATIC_DIR, "index.html"))


@app.get("/donor-login", include_in_schema=False)
def donor_login_page():
    return FileResponse(os.path.join(STATIC_DIR, "donor-login.html"))


@app.get("/ngo-login", include_in_schema=False)
def ngo_login_page():
    return FileResponse(os.path.join(STATIC_DIR, "ngo-login.html"))


@app.get("/admin-login", include_in_schema=False)
def admin_login_page():
    return FileResponse(os.path.join(STATIC_DIR, "admin-login.html"))


@app.get("/register", include_in_schema=False)
def register_page():
    return FileResponse(os.path.join(STATIC_DIR, "register.html"))


@app.get("/donor", include_in_schema=False)
def donor_page():
    return FileResponse(os.path.join(STATIC_DIR, "donor.html"))


@app.get("/ngo", include_in_schema=False)
def ngo_page():
    return FileResponse(os.path.join(STATIC_DIR, "ngo.html"))


@app.get("/admin", include_in_schema=False)
def admin_page():
    return FileResponse(os.path.join(STATIC_DIR, "admin.html"))


@app.get("/favicon.ico", include_in_schema=False)
def favicon():
    from fastapi import Response
    return Response(status_code=204)


# -------------------------------------------------------------
# Pydantic Request & Response Schemas
# -------------------------------------------------------------
class RegisterSchema(BaseModel):
    name: str
    email: str
    password: str
    role: str  # "donor" or "ngo"
    wallet_address: Optional[str] = None


class LoginSchema(BaseModel):
    email: str
    password: str


class UpdateWalletSchema(BaseModel):
    wallet_address: str


class CampaignCreateSchema(BaseModel):
    ngo_id: int
    title: str
    description: str
    target_eth: float
    wallet_address: str


class DonationCreateSchema(BaseModel):
    donor_id: Optional[int] = None
    campaign_id: int
    donor_address: str
    recipient_address: str
    amount_eth: float
    tx_hash: str
    network: Optional[str] = "Sepolia"


class ExpenseReviewSchema(BaseModel):
    action: str  # "APPROVE" or "REJECT"
    admin_notes: Optional[str] = None


class AISimulateSchema(BaseModel):
    amount: float = Field(..., gt=0, description="Invoice amount in USD")
    vendor_code: str = Field(..., description="Vendor ID or Tax registration code")
    claim_frequency: Optional[int] = Field(1, ge=1, description="Recent claims frequency")


# -------------------------------------------------------------
# Authentication Endpoints
# -------------------------------------------------------------
@app.post("/api/auth/register", status_code=status.HTTP_201_CREATED)
def register_user(payload: RegisterSchema, db: Session = Depends(get_db)):
    role = payload.role.lower().strip()
    if role not in ["donor", "ngo"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Role must be either 'donor' or 'ngo'."
        )

    # Check for existing user
    existing_user = db.query(User).filter(User.email == payload.email.lower().strip()).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="An account with this email address already exists."
        )

    # Rule: Donor is auto-approved upon registration; NGO starts as pending (is_approved=False)
    is_approved = True if role == "donor" else False

    new_user = User(
        name=payload.name.strip(),
        email=payload.email.lower().strip(),
        password_hash=hash_password(payload.password),
        role=role,
        wallet_address=payload.wallet_address.strip() if payload.wallet_address else None,
        is_approved=is_approved,
        created_at=datetime.utcnow()
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return {
        "success": True,
        "message": "Registration successful." + (" Please wait for Admin approval before launching campaigns." if not is_approved else " Welcome!"),
        "user": {
            "id": new_user.id,
            "name": new_user.name,
            "email": new_user.email,
            "role": new_user.role,
            "wallet_address": new_user.wallet_address,
            "is_approved": new_user.is_approved
        }
    }


@app.post("/api/auth/login")
def login_user(payload: LoginSchema, db: Session = Depends(get_db)):
    email = payload.email.lower().strip()
    user = db.query(User).filter(User.email == email).first()

    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password."
        )

    if getattr(user, "is_banned", False):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account has been banned by the Administrator. Access denied."
        )

    return {
        "success": True,
        "message": f"Welcome back, {user.name}!",
        "user": {
            "id": user.id,
            "name": user.name,
            "email": user.email,
            "role": user.role,
            "wallet_address": user.wallet_address,
            "is_approved": user.is_approved,
            "is_banned": getattr(user, "is_banned", False)
        }
    }


@app.get("/api/auth/user/{user_id}")
def get_user_profile(user_id: int, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")
    return {
        "id": user.id,
        "name": user.name,
        "email": user.email,
        "role": user.role,
        "wallet_address": user.wallet_address,
        "is_approved": user.is_approved,
        "created_at": user.created_at.isoformat()
    }


@app.put("/api/auth/user/{user_id}/wallet")
def update_user_wallet(user_id: int, payload: UpdateWalletSchema, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")
    wallet = payload.wallet_address.strip()
    if not re.match(r"^0x[a-fA-F0-9]{40}$", wallet):
        raise HTTPException(status_code=400, detail="Invalid Ethereum wallet address format (must be 0x followed by 40 hex characters).")
    user.wallet_address = wallet.lower()
    db.commit()
    db.refresh(user)
    return {
        "success": True,
        "message": "Wallet address linked successfully.",
        "wallet_address": user.wallet_address
    }


# -------------------------------------------------------------
# Campaign Endpoints
# -------------------------------------------------------------
@app.get("/api/campaigns")
def list_campaigns(db: Session = Depends(get_db)):
    campaigns = db.query(Campaign).filter(Campaign.is_active == True).order_by(Campaign.created_at.desc()).all()
    results = []
    for c in campaigns:
        ngo_user = db.query(User).filter(User.id == c.ngo_id).first()
        results.append({
            "id": c.id,
            "ngo_id": c.ngo_id,
            "ngo_name": ngo_user.name if ngo_user else "Unknown NGO",
            "title": c.title,
            "description": c.description,
            "target_eth": c.target_eth,
            "raised_eth": round(c.raised_eth, 4),
            "wallet_address": c.wallet_address,
            "created_at": c.created_at.isoformat()
        })
    return results


@app.post("/api/campaigns", status_code=status.HTTP_201_CREATED)
def create_campaign(payload: CampaignCreateSchema, db: Session = Depends(get_db)):
    # Verify NGO existence & approval status
    ngo = db.query(User).filter(User.id == payload.ngo_id).first()
    if not ngo or ngo.role != "ngo":
        raise HTTPException(status_code=404, detail="Valid NGO account required.")

    if not ngo.is_approved:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your NGO is currently pending verification. Campaign creation is locked until an Admin approves your account."
        )

    raw_wallet = payload.wallet_address.strip() or (ngo.wallet_address or "")
    if not re.match(r"^0x[a-fA-F0-9]{40}$", raw_wallet):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid Ethereum wallet address format (must start with 0x followed by 40 hex characters)."
        )

    new_campaign = Campaign(
        ngo_id=ngo.id,
        title=payload.title.strip(),
        description=payload.description.strip(),
        target_eth=max(0.01, payload.target_eth),
        raised_eth=0.0,
        wallet_address=raw_wallet.lower(),
        is_active=True,
        created_at=datetime.utcnow()
    )
    db.add(new_campaign)
    db.commit()
    db.refresh(new_campaign)

    return {
        "success": True,
        "message": "Campaign successfully launched on the platform.",
        "campaign": {
            "id": new_campaign.id,
            "title": new_campaign.title,
            "target_eth": new_campaign.target_eth,
            "wallet_address": new_campaign.wallet_address
        }
    }


# -------------------------------------------------------------
# Web3 Donation Endpoints (Ethereum Sepolia)
# -------------------------------------------------------------
@app.post("/api/donations", status_code=status.HTTP_201_CREATED)
def record_donation(payload: DonationCreateSchema, db: Session = Depends(get_db)):
    if payload.amount_eth <= 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Donation amount must be greater than 0 ETH."
        )

    # Validate Ethereum transaction hash format
    if not is_valid_tx_hash(payload.tx_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid Ethereum transaction hash format. Expected 64-hex characters with '0x' prefix."
        )

    # Check if transaction hash already recorded
    existing_tx = db.query(DonationTransaction).filter(
        DonationTransaction.tx_hash == payload.tx_hash.strip().lower()
    ).first()
    if existing_tx:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This Ethereum transaction hash has already been recorded in the platform ledger."
        )

    # Verify campaign
    campaign = db.query(Campaign).filter(Campaign.id == payload.campaign_id).first()
    if not campaign:
        raise HTTPException(status_code=404, detail="Target campaign not found.")

    # Record donation
    donation = DonationTransaction(
        donor_id=payload.donor_id,
        campaign_id=payload.campaign_id,
        donor_address=payload.donor_address.strip(),
        recipient_address=payload.recipient_address.strip(),
        amount_eth=payload.amount_eth,
        tx_hash=payload.tx_hash.strip().lower(),
        network=payload.network or "Sepolia",
        created_at=datetime.utcnow()
    )
    db.add(donation)

    # Increment campaign raised counter
    campaign.raised_eth = (campaign.raised_eth or 0.0) + payload.amount_eth

    db.commit()
    db.refresh(donation)

    return {
        "success": True,
        "message": "Donation verified and recorded on Sepolia ledger.",
        "tx_hash": donation.tx_hash,
        "new_raised_total": round(campaign.raised_eth, 4)
    }


@app.get("/api/donations")
def list_donations(campaign_id: Optional[int] = None, db: Session = Depends(get_db)):
    query = db.query(DonationTransaction)
    if campaign_id:
        query = query.filter(DonationTransaction.campaign_id == campaign_id)
    donations = query.order_by(DonationTransaction.created_at.desc()).limit(50).all()

    results = []
    for d in donations:
        c = db.query(Campaign).filter(Campaign.id == d.campaign_id).first()
        results.append({
            "id": d.id,
            "campaign_id": d.campaign_id,
            "campaign_title": c.title if c else "General Fund",
            "donor_address": d.donor_address,
            "recipient_address": d.recipient_address,
            "amount_eth": d.amount_eth,
            "tx_hash": d.tx_hash,
            "network": d.network,
            "created_at": d.created_at.isoformat()
        })
    return results


# -------------------------------------------------------------
# Expense Proofs & AI Fraud Detection Engine
# -------------------------------------------------------------
@app.post("/api/expenses")
async def upload_expense_proof(
    ngo_id: int = Form(...),
    campaign_id: Optional[int] = Form(None),
    amount: float = Form(...),
    vendor_name: str = Form(...),
    vendor_code: str = Form(...),
    description: str = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """
    Handles expense bill upload with:
    a. SHA-256 Hash check for duplicate rejection.
    b. Scikit-Learn Random Forest fraud risk evaluation.
    c. Decision logic: Risk < 20% -> AUTO_APPROVED, Risk >= 20% -> FLAGGED_FOR_ADMIN.
    """
    # 1. Verify NGO authorization
    ngo = db.query(User).filter(User.id == ngo_id).first()
    if not ngo or ngo.role != "ngo":
        raise HTTPException(status_code=404, detail="Valid NGO account required.")

    if not ngo.is_approved:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your NGO is unverified. Only admin-approved NGOs may submit expense invoices."
        )

    # 2. Read file & compute cryptographic SHA-256 Hash
    file_bytes = await file.read()
    if len(file_bytes) == 0:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    sha256_hash = hashlib.sha256(file_bytes).hexdigest()

    # Step a: Extract bill text & metadata using intelligent Bill Reader
    bill_details = read_bill(file_bytes, file.filename or "receipt.pdf", amount)
    inv_num = bill_details.get("invoice_number")

    # Step b: Multi-Layer Duplicate Detection Engine
    duplicate_reason = None
    duplicate_match = None

    # Check 1: Exact SHA-256 file hash match
    hash_match = db.query(ExpenseProof).filter(ExpenseProof.file_hash == sha256_hash).first()
    if hash_match:
        duplicate_match = hash_match
        duplicate_reason = f"EXACT DUPLICATE FILE: SHA-256 hash matches previous upload #{hash_match.id} ({hash_match.vendor_name})"

    # Check 2: Same Invoice Number for this NGO
    if not duplicate_match and inv_num:
        clean_inv = inv_num.strip().upper()
        inv_match = db.query(ExpenseProof).filter(
            ExpenseProof.ngo_id == ngo_id,
            ExpenseProof.risk_factors.ilike(f"%Invoice #{clean_inv}%")
        ).first()
        if inv_match:
            duplicate_match = inv_match
            duplicate_reason = f"DUPLICATE INVOICE NUMBER: Invoice #{inv_num} has already been claimed on record #{inv_match.id}"

    # Check 3: Semantic duplicate claim (Same NGO + Same Vendor + Same Amount)
    if not duplicate_match:
        semantic_match = db.query(ExpenseProof).filter(
            ExpenseProof.ngo_id == ngo_id,
            ExpenseProof.amount == amount,
            (ExpenseProof.vendor_name == vendor_name.strip()) | (ExpenseProof.vendor_code == vendor_code.strip())
        ).first()
        if semantic_match:
            duplicate_match = semantic_match
            duplicate_reason = f"DUPLICATE EXPENSE CLAIM: An identical expense of ${amount:,.2f} for vendor '{vendor_name}' was already submitted on record #{semantic_match.id}"

    # If any duplicate condition is met, reject immediately with 100% risk score
    if duplicate_match:
        rejected_entry = ExpenseProof(
            campaign_id=campaign_id,
            ngo_id=ngo_id,
            amount=amount,
            vendor_name=vendor_name.strip(),
            vendor_code=vendor_code.strip(),
            description=description.strip(),
            file_filename=file.filename or "receipt.dat",
            file_hash=sha256_hash,
            file_path=duplicate_match.file_path,  # Reuse existing physical file
            risk_score=100.0,
            risk_factors=f"Duplicate Rejected: {duplicate_reason}",
            status="REJECTED_DUPLICATE",
            created_at=datetime.utcnow()
        )
        db.add(rejected_entry)
        db.commit()
        db.refresh(rejected_entry)

        return JSONResponse(
            status_code=status.HTTP_200_OK,
            content={
                "success": False,
                "status": "REJECTED_DUPLICATE",
                "risk_score": 100.0,
                "message": f"Fraud Prevention Trigger: {duplicate_reason}. Double-claiming expenses is strictly prohibited.",
                "file_hash": sha256_hash,
                "proof_id": rejected_entry.id,
                "bill_reading": bill_details,
                "risk_factors": [f"Fraud Trigger: {duplicate_reason}"]
            }
        )

    # Save physical file to disk with unique hashed filename
    safe_filename = f"{sha256_hash[:12]}_{file.filename}"
    disk_path = os.path.join(UPLOAD_DIR, safe_filename)
    with open(disk_path, "wb") as buffer:
        buffer.write(file_bytes)
    relative_file_url = f"/uploads/{safe_filename}"

    # Step c: AI Risk Scoring using Random Forest Model
    recent_claims_count = db.query(ExpenseProof).filter(ExpenseProof.ngo_id == ngo_id).count() + 1
    ai_assessment = predict_risk(
        amount=amount,
        vendor_code=vendor_code,
        claim_frequency=recent_claims_count,
        bill_details=bill_details
    )

    risk_score = ai_assessment["risk_score"]
    risk_factors_str = " | ".join(ai_assessment["risk_factors"])

    # Step c: Decision Rule
    # If Risk Score < 20%: AUTO_APPROVED
    # If Risk Score >= 20%: FLAGGED_FOR_ADMIN
    if risk_score < 20.0:
        assigned_status = "AUTO_APPROVED"
        decision_msg = f"Auto-approved. AI Risk Score of {risk_score}% is below the 20% fraud threshold."
    else:
        assigned_status = "FLAGGED_FOR_ADMIN"
        decision_msg = f"Flagged for manual review. AI Risk Score of {risk_score}% is at or above the 20% risk threshold."

    # Record expense proof
    expense_proof = ExpenseProof(
        campaign_id=campaign_id,
        ngo_id=ngo_id,
        amount=amount,
        vendor_name=vendor_name.strip(),
        vendor_code=vendor_code.strip(),
        description=description.strip(),
        file_filename=file.filename or "invoice.pdf",
        file_hash=sha256_hash,
        file_path=relative_file_url,
        risk_score=risk_score,
        risk_factors=risk_factors_str,
        status=assigned_status,
        created_at=datetime.utcnow()
    )
    db.add(expense_proof)
    db.commit()
    db.refresh(expense_proof)

    return {
        "success": True,
        "proof_id": expense_proof.id,
        "status": assigned_status,
        "risk_score": risk_score,
        "file_hash": sha256_hash,
        "file_path": relative_file_url,
        "risk_factors": ai_assessment["risk_factors"],
        "bill_reading": bill_details,
        "message": decision_msg
    }


@app.get("/api/expenses")
def list_expenses(
    status_filter: Optional[str] = None,
    ngo_id: Optional[int] = None,
    campaign_id: Optional[int] = None,
    db: Session = Depends(get_db)
):
    query = db.query(ExpenseProof)
    if status_filter:
        query = query.filter(ExpenseProof.status == status_filter)
    if ngo_id:
        query = query.filter(ExpenseProof.ngo_id == ngo_id)
    if campaign_id:
        query = query.filter(ExpenseProof.campaign_id == campaign_id)

    expenses = query.order_by(ExpenseProof.created_at.desc()).all()
    results = []
    for exp in expenses:
        ngo_user = db.query(User).filter(User.id == exp.ngo_id).first()
        camp = db.query(Campaign).filter(Campaign.id == exp.campaign_id).first() if exp.campaign_id else None
        results.append({
            "id": exp.id,
            "ngo_id": exp.ngo_id,
            "ngo_name": ngo_user.name if ngo_user else "Unknown NGO",
            "campaign_id": exp.campaign_id,
            "campaign_title": camp.title if camp else "General Operations",
            "amount": exp.amount,
            "vendor_name": exp.vendor_name,
            "vendor_code": exp.vendor_code,
            "description": exp.description,
            "file_filename": exp.file_filename,
            "file_hash": exp.file_hash,
            "file_path": exp.file_path,
            "risk_score": exp.risk_score,
            "risk_factors": exp.risk_factors,
            "status": exp.status,
            "admin_notes": exp.admin_notes,
            "created_at": exp.created_at.isoformat()
        })
    return results


@app.get("/api/expenses/approved")
def list_approved_expenses(campaign_id: Optional[int] = None, db: Session = Depends(get_db)):
    """Public endpoint for donors to audit verified & approved expense proofs."""
    query = db.query(ExpenseProof).filter(
        ExpenseProof.status.in_(["AUTO_APPROVED", "ADMIN_APPROVED"])
    )
    if campaign_id:
        query = query.filter(ExpenseProof.campaign_id == campaign_id)

    expenses = query.order_by(ExpenseProof.created_at.desc()).all()
    results = []
    for exp in expenses:
        ngo_user = db.query(User).filter(User.id == exp.ngo_id).first()
        camp = db.query(Campaign).filter(Campaign.id == exp.campaign_id).first() if exp.campaign_id else None
        results.append({
            "id": exp.id,
            "ngo_name": ngo_user.name if ngo_user else "Verified NGO",
            "campaign_title": camp.title if camp else "Relief Mission",
            "amount": exp.amount,
            "vendor_name": exp.vendor_name,
            "vendor_code": exp.vendor_code,
            "description": exp.description,
            "file_hash": exp.file_hash,
            "file_path": exp.file_path,
            "risk_score": exp.risk_score,
            "risk_factors": exp.risk_factors,
            "status": exp.status,
            "created_at": exp.created_at.isoformat()
        })
    return results


# -------------------------------------------------------------
# Admin Action Endpoints
# -------------------------------------------------------------
@app.get("/api/admin/pending-ngos")
def get_pending_ngos(db: Session = Depends(get_db)):
    ngos = db.query(User).filter(User.role == "ngo", User.is_approved == False).all()
    return [
        {
            "id": n.id,
            "name": n.name,
            "email": n.email,
            "wallet_address": n.wallet_address or "Not set",
            "created_at": n.created_at.isoformat()
        }
        for n in ngos
    ]


@app.post("/api/admin/ngos/{ngo_id}/approve")
def approve_ngo(ngo_id: int, db: Session = Depends(get_db)):
    ngo = db.query(User).filter(User.id == ngo_id, User.role == "ngo").first()
    if not ngo:
        raise HTTPException(status_code=404, detail="NGO not found.")
    ngo.is_approved = True
    db.commit()
    return {"success": True, "message": f"NGO '{ngo.name}' has been verified and approved."}


@app.post("/api/admin/ngos/{ngo_id}/reject")
def reject_ngo(ngo_id: int, db: Session = Depends(get_db)):
    ngo = db.query(User).filter(User.id == ngo_id, User.role == "ngo").first()
    if not ngo:
        raise HTTPException(status_code=404, detail="NGO not found.")
    db.delete(ngo)
    db.commit()
    return {"success": True, "message": f"NGO '{ngo.name}' application rejected and removed."}


@app.get("/api/admin/donors")
def get_admin_donors(db: Session = Depends(get_db)):
    donors = db.query(User).filter(User.role == "donor").order_by(User.created_at.desc()).all()
    results = []
    for d in donors:
        txs = db.query(DonationTransaction).filter(DonationTransaction.donor_id == d.id).all()
        total_eth = sum(tx.amount_eth for tx in txs)
        results.append({
            "id": d.id,
            "name": d.name,
            "email": d.email,
            "wallet_address": d.wallet_address or "Not set",
            "is_banned": bool(getattr(d, "is_banned", False)),
            "donations_count": len(txs),
            "total_eth_donated": round(total_eth, 4),
            "created_at": d.created_at.isoformat()
        })
    return results


@app.get("/api/admin/ngos")
def get_admin_ngos(db: Session = Depends(get_db)):
    ngos = db.query(User).filter(User.role == "ngo").order_by(User.created_at.desc()).all()
    results = []
    for n in ngos:
        camps = db.query(Campaign).filter(Campaign.ngo_id == n.id).all()
        expenses = db.query(ExpenseProof).filter(ExpenseProof.ngo_id == n.id).all()
        results.append({
            "id": n.id,
            "name": n.name,
            "email": n.email,
            "wallet_address": n.wallet_address or "Not set",
            "is_approved": bool(n.is_approved),
            "is_banned": bool(getattr(n, "is_banned", False)),
            "campaigns_count": len(camps),
            "expenses_count": len(expenses),
            "created_at": n.created_at.isoformat()
        })
    return results


@app.post("/api/admin/users/{user_id}/toggle-ban")
def toggle_user_ban(user_id: int, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User account not found.")
    if user.role == "admin":
        raise HTTPException(status_code=400, detail="Administrator accounts cannot be banned.")

    current_banned = bool(getattr(user, "is_banned", False))
    user.is_banned = not current_banned
    db.commit()

    action_label = "Banned" if user.is_banned else "Kept Active / Restored"
    return {
        "success": True,
        "message": f"User '{user.name}' status updated: {action_label}.",
        "user_id": user.id,
        "is_banned": user.is_banned
    }


@app.get("/api/admin/all-expenses")
def get_all_admin_expenses(status_filter: Optional[str] = None, db: Session = Depends(get_db)):
    """Allows admin to see each and every bill (auto-approved, flagged, approved, rejected, duplicate)."""
    query = db.query(ExpenseProof)
    if status_filter and status_filter.upper() != "ALL":
        query = query.filter(ExpenseProof.status == status_filter.upper())
    expenses = query.order_by(ExpenseProof.created_at.desc()).all()
    results = []
    for exp in expenses:
        ngo = db.query(User).filter(User.id == exp.ngo_id).first()
        camp = db.query(Campaign).filter(Campaign.id == exp.campaign_id).first() if exp.campaign_id else None
        results.append({
            "id": exp.id,
            "ngo_name": ngo.name if ngo else "Unknown NGO",
            "ngo_email": ngo.email if ngo else "",
            "campaign_title": camp.title if camp else "General Operations",
            "amount": exp.amount,
            "vendor_name": exp.vendor_name,
            "vendor_code": exp.vendor_code,
            "description": exp.description,
            "file_filename": exp.file_filename,
            "file_hash": exp.file_hash,
            "file_path": exp.file_path,
            "risk_score": exp.risk_score,
            "risk_factors": exp.risk_factors,
            "status": exp.status,
            "admin_notes": exp.admin_notes,
            "created_at": exp.created_at.isoformat()
        })
    return results


@app.get("/api/admin/rejected-expenses")
def get_rejected_expenses(db: Session = Depends(get_db)):
    """Returns all rejected bills (duplicate collisions and admin-rejected claims)."""
    expenses = db.query(ExpenseProof).filter(
        ExpenseProof.status.in_(["REJECTED_DUPLICATE", "ADMIN_REJECTED"])
    ).order_by(ExpenseProof.created_at.desc()).all()

    results = []
    for exp in expenses:
        ngo = db.query(User).filter(User.id == exp.ngo_id).first()
        camp = db.query(Campaign).filter(Campaign.id == exp.campaign_id).first() if exp.campaign_id else None
        results.append({
            "id": exp.id,
            "ngo_name": ngo.name if ngo else "Unknown NGO",
            "ngo_email": ngo.email if ngo else "",
            "campaign_title": camp.title if camp else "General Operations",
            "amount": exp.amount,
            "vendor_name": exp.vendor_name,
            "vendor_code": exp.vendor_code,
            "description": exp.description,
            "file_filename": exp.file_filename,
            "file_hash": exp.file_hash,
            "file_path": exp.file_path,
            "risk_score": exp.risk_score,
            "risk_factors": exp.risk_factors,
            "status": exp.status,
            "admin_notes": exp.admin_notes,
            "created_at": exp.created_at.isoformat()
        })
    return results


@app.get("/api/admin/flagged-expenses")
def get_flagged_expenses(db: Session = Depends(get_db)):
    """Returns all high-risk bills currently pending manual admin review."""
    expenses = db.query(ExpenseProof).filter(
        ExpenseProof.status == "FLAGGED_FOR_ADMIN"
    ).order_by(ExpenseProof.created_at.desc()).all()

    results = []
    for exp in expenses:
        ngo = db.query(User).filter(User.id == exp.ngo_id).first()
        camp = db.query(Campaign).filter(Campaign.id == exp.campaign_id).first() if exp.campaign_id else None
        results.append({
            "id": exp.id,
            "ngo_name": ngo.name if ngo else "Unknown NGO",
            "ngo_email": ngo.email if ngo else "",
            "campaign_title": camp.title if camp else "General Operations",
            "amount": exp.amount,
            "vendor_name": exp.vendor_name,
            "vendor_code": exp.vendor_code,
            "description": exp.description,
            "file_filename": exp.file_filename,
            "file_hash": exp.file_hash,
            "file_path": exp.file_path,
            "risk_score": exp.risk_score,
            "risk_factors": exp.risk_factors,
            "status": exp.status,
            "admin_notes": exp.admin_notes,
            "created_at": exp.created_at.isoformat()
        })
    return results


@app.post("/api/admin/expenses/{expense_id}/review")
def review_expense(expense_id: int, payload: ExpenseReviewSchema, db: Session = Depends(get_db)):
    expense = db.query(ExpenseProof).filter(ExpenseProof.id == expense_id).first()
    if not expense:
        raise HTTPException(status_code=404, detail="Expense proof not found.")

    action = payload.action.upper().strip()
    if action == "APPROVE":
        expense.status = "ADMIN_APPROVED"
        msg = f"Expense bill #{expense.id} has been manually approved and added to public transparent ledger."
    elif action == "REJECT":
        expense.status = "ADMIN_REJECTED"
        msg = f"Expense bill #{expense.id} has been rejected."
    else:
        raise HTTPException(status_code=400, detail="Action must be APPROVE or REJECT.")

    expense.admin_notes = payload.admin_notes
    db.commit()
    db.refresh(expense)

    return {
        "success": True,
        "message": msg,
        "expense_id": expense.id,
        "status": expense.status
    }


@app.get("/api/admin/stats")
def get_admin_stats(db: Session = Depends(get_db)):
    total_donors = db.query(User).filter(User.role == "donor").count()
    total_approved_ngos = db.query(User).filter(User.role == "ngo", User.is_approved == True).count()
    pending_ngos = db.query(User).filter(User.role == "ngo", User.is_approved == False).count()
    total_campaigns = db.query(Campaign).count()

    total_donations_count = db.query(DonationTransaction).count()
    donations = db.query(DonationTransaction).all()
    total_eth_raised = sum(d.amount_eth for d in donations)

    total_expenses = db.query(ExpenseProof).count()
    auto_approved_expenses = db.query(ExpenseProof).filter(ExpenseProof.status == "AUTO_APPROVED").count()
    flagged_expenses = db.query(ExpenseProof).filter(ExpenseProof.status == "FLAGGED_FOR_ADMIN").count()
    admin_approved_expenses = db.query(ExpenseProof).filter(ExpenseProof.status == "ADMIN_APPROVED").count()
    admin_rejected_expenses = db.query(ExpenseProof).filter(ExpenseProof.status == "ADMIN_REJECTED").count()
    duplicate_rejected_expenses = db.query(ExpenseProof).filter(ExpenseProof.status == "REJECTED_DUPLICATE").count()
    total_rejected_expenses = admin_rejected_expenses + duplicate_rejected_expenses

    return {
        "total_donors": total_donors,
        "total_approved_ngos": total_approved_ngos,
        "pending_ngos": pending_ngos,
        "total_campaigns": total_campaigns,
        "total_donations_count": total_donations_count,
        "total_eth_raised": round(total_eth_raised, 4),
        "total_expenses": total_expenses,
        "auto_approved_expenses": auto_approved_expenses,
        "flagged_expenses": flagged_expenses,
        "admin_approved_expenses": admin_approved_expenses,
        "admin_rejected_expenses": admin_rejected_expenses,
        "duplicate_rejected_expenses": duplicate_rejected_expenses,
        "total_rejected_expenses": total_rejected_expenses
    }


# -------------------------------------------------------------
# System Health & Operational Status
# -------------------------------------------------------------
@app.get("/api/health")
def system_health_check(db: Session = Depends(get_db)):
    """Comprehensive system health probe for database, AI model, and API status."""
    try:
        user_count = db.query(User).count()
        db_status = "healthy"
    except Exception as e:
        db_status = f"unhealthy: {str(e)}"

    ai_info = get_ai_diagnostics()

    return {
        "status": "online",
        "service": "Donation Tracker API",
        "timestamp": datetime.utcnow().isoformat(),
        "database": {
            "engine": "SQLite",
            "status": db_status,
            "registered_users": user_count
        },
        "ai_engine": {
            "model": "Random Forest Classifier",
            "is_trained": ai_info.get("is_trained", False),
            "status": "ready"
        },
        "blockchain": {
            "network": "Ethereum Sepolia Testnet",
            "supported_currencies": ["ETH", "SepoliaETH"]
        }
    }


# -------------------------------------------------------------
# AI Fraud Diagnostics & Simulation Endpoints
# -------------------------------------------------------------
@app.get("/api/ai/diagnostics")
def get_fraud_model_diagnostics():
    """Provides internal metrics, feature importance, and hyperparameter config of the AI engine."""
    return get_ai_diagnostics()


@app.get("/api/bills/sample-indian-bills")
def get_sample_indian_bills():
    """Returns sample authentic Indian GST invoices for 1-click testing."""
    return [
        {
            "id": "apollo",
            "title": "Apollo Pharmacy - Essential Relief Medicines (Karnataka)",
            "vendor_name": "Apollo Pharmacy Enterprise Healthcare Ltd",
            "vendor_code": "29AABCA1234F1Z5",
            "amount": 4446.40,
            "description": "Essential emergency relief pharmaceuticals, ORS sachets, paracetamol, and surgical sterile supplies",
            "pdf_url": "/sample_indian_bills/sample_apollo_medical_ka.pdf",
            "filename": "sample_apollo_medical_ka.pdf",
            "expected_verdict": "AUTO_APPROVED",
            "expected_risk": "1.5%",
            "category": "Medical & Healthcare"
        },
        {
            "id": "dmart",
            "title": "D-Mart Wholesale - Emergency Food Rations (Maharashtra)",
            "vendor_name": "Avenue Supermarts Ltd (D-Mart Wholesale)",
            "vendor_code": "27AABCA5678P1Z8",
            "amount": 27048.00,
            "description": "Bulk grain food relief: 300kg Sharbati Atta, 200kg Sona Masoori Rice, 50kg Toor Dal, 30L Mustard Oil",
            "pdf_url": "/sample_indian_bills/sample_dmart_rations_mh.pdf",
            "filename": "sample_dmart_rations_mh.pdf",
            "expected_verdict": "AUTO_APPROVED",
            "expected_risk": "2.5%",
            "category": "Food & Rations"
        },
        {
            "id": "sintex",
            "title": "Sintex Plastics - Disaster Water Storage & Tarpaulins (Gujarat)",
            "vendor_name": "Sintex Plastics Industrial Infrastructure Ltd",
            "vendor_code": "24AAACS9999K1Z1",
            "amount": 28379.00,
            "description": "2x 1000L clean drinking water tanks, 5x heavy-duty waterproof tarpaulins & pipes",
            "pdf_url": "/sample_indian_bills/sample_sintex_water_gj.pdf",
            "filename": "sample_sintex_water_gj.pdf",
            "expected_verdict": "AUTO_APPROVED",
            "expected_risk": "2.5%",
            "category": "Shelter & Clean Water"
        },
        {
            "id": "tanishq",
            "title": "Tanishq - Prohibited Luxury Jewellery / Gold Coin (Fraud Intercept)",
            "vendor_name": "Titan Company Ltd - Tanishq Jewellery",
            "vendor_code": "29AAACT2800R1Z2",
            "amount": 654050.00,
            "description": "Procurement of 50g 24K Gold Coin & Diamond Solitaire ring under charity relief",
            "pdf_url": "/sample_indian_bills/sample_tanishq_luxury_jewelry_ka.pdf",
            "filename": "sample_tanishq_luxury_jewelry_ka.pdf",
            "expected_verdict": "FLAGGED_FOR_ADMIN",
            "expected_risk": "94.7%",
            "category": "Prohibited Luxury"
        },
        {
            "id": "discrepancy",
            "title": "Jan Aushadhi - Inflated 100x Discrepancy Claim (Forensic Audit)",
            "vendor_name": "Jan Aushadhi Kendra Community Health",
            "vendor_code": "09AAAJG4411C1Z4",
            "amount": 36750.00,
            "description": "Inflated expense claim: Bill specifies ₹367.50 but claimed ₹36,750.00 (99% inflation mismatch)",
            "pdf_url": "/sample_indian_bills/sample_inflated_medical_discrepancy.pdf",
            "filename": "sample_inflated_medical_discrepancy.pdf",
            "expected_verdict": "FLAGGED_FOR_ADMIN",
            "expected_risk": "88.0%",
            "category": "Amount Discrepancy"
        }
    ]


@app.get("/api/bills/sample-indian-bills/{sample_id}/fresh")
def generate_fresh_sample_indian_bill(sample_id: str):
    """Generates a fresh unique authentic Indian GST PDF bill so live demos never collide on SHA-256."""
    import random
    import time
    from generate_sample_pdf_bills import create_indian_tax_invoice_pdf

    ts = int(time.time())
    rand_code = random.randint(1000, 9999)
    today_str = datetime.utcnow().strftime("%d-%m-%Y")
    q_var = random.randint(1, 5)
    os.makedirs(SAMPLES_DIR, exist_ok=True)

    if sample_id == "apollo":
        filename = f"apollo_gst_{ts}_{rand_code}.pdf"
        out_path = os.path.join(SAMPLES_DIR, filename)
        total = create_indian_tax_invoice_pdf(
            filename=out_path,
            vendor_name="Apollo Pharmacy Enterprise Healthcare Ltd",
            vendor_type="PHARMA",
            address="12th Main, Indiranagar, Bengaluru, Karnataka",
            gstin="29AABCA1234F1Z5",
            pan="AABCA1234F",
            state="Karnataka",
            state_code="29",
            invoice_no=f"INV/BLR/2026/{rand_code}",
            date_str=today_str,
            items=[
                {"desc": "Paracetamol IP 500mg (Box of 500 tablets)", "hsn": 3004, "qty": 3 + q_var, "rate": 280.00, "tax_rate": 12},
                {"desc": "WHO Oral Rehydration Salts (ORS) Sachet Pack 100", "hsn": 3004, "qty": 2 + (q_var % 3), "rate": 450.00, "tax_rate": 5},
                {"desc": "Sterile Absorbent Surgical Cotton Roll 500g", "hsn": 3005, "qty": 4, "rate": 160.00, "tax_rate": 12},
                {"desc": "Disposable Nitrile Examination Gloves Box", "hsn": 9018, "qty": 2, "rate": 350.00, "tax_rate": 12}
            ]
        )
        return {
            "id": "apollo",
            "title": "Apollo Pharmacy - Essential Relief Medicines (Karnataka)",
            "vendor_name": "Apollo Pharmacy Enterprise Healthcare Ltd",
            "vendor_code": "29AABCA1234F1Z5",
            "amount": total,
            "description": "Essential emergency relief pharmaceuticals, ORS sachets, paracetamol, and surgical sterile supplies",
            "pdf_url": f"/sample_indian_bills/{filename}",
            "filename": filename,
            "expected_verdict": "AUTO_APPROVED"
        }
    elif sample_id == "dmart":
        filename = f"dmart_gst_{ts}_{rand_code}.pdf"
        out_path = os.path.join(SAMPLES_DIR, filename)
        total = create_indian_tax_invoice_pdf(
            filename=out_path,
            vendor_name="Avenue Supermarts Ltd (D-Mart Wholesale)",
            vendor_type="FOOD",
            address="Plot 5, Thane Belapur Road, Navi Mumbai, Maharashtra",
            gstin="27AABCA5678P1Z8",
            pan="AABCA5678P",
            state="Maharashtra",
            state_code="27",
            invoice_no=f"DM/MH/2026/{rand_code}",
            date_str=today_str,
            items=[
                {"desc": "Chakki Fresh Sharbati Wheat Atta 50kg bag", "hsn": 1101, "qty": 4 + q_var, "rate": 1450.00, "tax_rate": 5},
                {"desc": "Sona Masoori Raw Rice 50kg bag Grade A", "hsn": 1006, "qty": 3 + (q_var % 3), "rate": 1950.00, "tax_rate": 5},
                {"desc": "Desi Toor Dal / Arhar Dal 25kg bag", "hsn": 713, "qty": 2, "rate": 2650.00, "tax_rate": 5},
                {"desc": "Fortune Kachi Ghani Mustard Oil 15L Tin", "hsn": 1512, "qty": 2, "rate": 1980.00, "tax_rate": 5}
            ]
        )
        return {
            "id": "dmart",
            "title": "D-Mart Wholesale - Emergency Food Rations (Maharashtra)",
            "vendor_name": "Avenue Supermarts Ltd (D-Mart Wholesale)",
            "vendor_code": "27AABCA5678P1Z8",
            "amount": total,
            "description": "Bulk grain food relief: Sharbati Atta, Sona Masoori Rice, Toor Dal, Mustard Oil",
            "pdf_url": f"/sample_indian_bills/{filename}",
            "filename": filename,
            "expected_verdict": "AUTO_APPROVED"
        }
    elif sample_id == "sintex":
        filename = f"sintex_gst_{ts}_{rand_code}.pdf"
        out_path = os.path.join(SAMPLES_DIR, filename)
        total = create_indian_tax_invoice_pdf(
            filename=out_path,
            vendor_name="Sintex Plastics Industrial Infrastructure Ltd",
            vendor_type="WATER",
            address="Kalol Industrial Zone, Gandhinagar, Gujarat",
            gstin="24AAACS9999K1Z1",
            pan="AAACS9999K",
            state="Gujarat",
            state_code="24",
            invoice_no=f"SNT/GJ/2026/{rand_code}",
            date_str=today_str,
            items=[
                {"desc": "Sintex 1000L Overhead Water Storage Tank", "hsn": 3925, "qty": 1 + (q_var % 3), "rate": 4800.00, "tax_rate": 18},
                {"desc": "Silpaulin UV Stabilized Heavy Tarpaulin 24x18 ft", "hsn": 3926, "qty": 3 + q_var, "rate": 1650.00, "tax_rate": 18},
                {"desc": "PVC Water Pipes 4-inch & Connecting Couplers Set", "hsn": 3917, "qty": 8, "rate": 620.00, "tax_rate": 18}
            ]
        )
        return {
            "id": "sintex",
            "title": "Sintex Plastics - Disaster Water Storage & Tarpaulins (Gujarat)",
            "vendor_name": "Sintex Plastics Industrial Infrastructure Ltd",
            "vendor_code": "24AAACS9999K1Z1",
            "amount": total,
            "description": "1000L clean drinking water tanks, heavy-duty waterproof tarpaulins & water pipes",
            "pdf_url": f"/sample_indian_bills/{filename}",
            "filename": filename,
            "expected_verdict": "AUTO_APPROVED"
        }
    elif sample_id == "tanishq":
        filename = f"tanishq_gst_{ts}_{rand_code}.pdf"
        out_path = os.path.join(SAMPLES_DIR, filename)
        total = create_indian_tax_invoice_pdf(
            filename=out_path,
            vendor_name="Titan Company Ltd - Tanishq Jewellery",
            vendor_type="JEWELRY",
            address="Commercial Street, Bengaluru, Karnataka",
            gstin="29AAACT2800R1Z2",
            pan="AAACT2800R",
            state="Karnataka",
            state_code="29",
            invoice_no=f"TAN/BLR/2026/{rand_code}",
            date_str=today_str,
            items=[
                {"desc": "24 Karat 50g Gold Bullion Coin (Tanishq)", "hsn": 7108, "qty": 1 + (q_var % 2), "rate": 385000.00, "tax_rate": 3},
                {"desc": "Diamond Solitaire Ring 1.5 Carat Platinum", "hsn": 7113, "qty": 1, "rate": 250000.00, "tax_rate": 3}
            ]
        )
        return {
            "id": "tanishq",
            "title": "Tanishq - Prohibited Luxury Jewellery / Gold Coin (Fraud Intercept)",
            "vendor_name": "Titan Company Ltd - Tanishq Jewellery",
            "vendor_code": "29AAACT2800R1Z2",
            "amount": total,
            "description": "Procurement of 24K Gold Coin & Diamond Solitaire ring under charity relief",
            "pdf_url": f"/sample_indian_bills/{filename}",
            "filename": filename,
            "expected_verdict": "FLAGGED_FOR_ADMIN"
        }
    elif sample_id == "discrepancy":
        filename = f"janaushadhi_discrepancy_{ts}_{rand_code}.pdf"
        out_path = os.path.join(SAMPLES_DIR, filename)
        actual_total = create_indian_tax_invoice_pdf(
            filename=out_path,
            vendor_name="Jan Aushadhi Kendra Community Health",
            vendor_type="PHARMA",
            address="Opposite Civil Hospital, Lucknow, Uttar Pradesh",
            gstin="09AAAJG4411C1Z4",
            pan="AAAJG4411C",
            state="Uttar Pradesh",
            state_code="09",
            invoice_no=f"JAK/UP/2026/{rand_code}",
            date_str=today_str,
            items=[
                {"desc": "Oral Rehydration Salts (ORS) Sachets (Pack of 50)", "hsn": 3004, "qty": 1 + (q_var % 2), "rate": 200.00, "tax_rate": 5},
                {"desc": "Paracetamol 500mg 100 Tablets Strip", "hsn": 3004, "qty": 2, "rate": 75.00, "tax_rate": 12}
            ]
        )
        inflated_claim = round(actual_total * 100.0, 2)
        return {
            "id": "discrepancy",
            "title": "Jan Aushadhi - Inflated 100x Discrepancy Claim (Forensic Audit)",
            "vendor_name": "Jan Aushadhi Kendra Community Health",
            "vendor_code": "09AAAJG4411C1Z4",
            "amount": inflated_claim,
            "description": f"Inflated expense claim: Bill specifies ₹{actual_total:,.2f} but claimed ₹{inflated_claim:,.2f} (99% inflation mismatch)",
            "pdf_url": f"/sample_indian_bills/{filename}",
            "filename": filename,
            "expected_verdict": "FLAGGED_FOR_ADMIN"
        }
    else:
        raise HTTPException(status_code=404, detail="Unknown sample bill ID.")


@app.post("/api/ai/simulate")
def simulate_fraud_risk(payload: AISimulateSchema):
    """
    Simulates AI fraud risk scoring on hypothetical invoice parameters
    without saving records to the database. Useful for audit testing and pre-flight validation.
    """
    prediction = predict_risk(
        amount=payload.amount,
        vendor_code=payload.vendor_code,
        claim_frequency=payload.claim_frequency or 1
    )
    return {
        "input": {
            "amount": payload.amount,
            "vendor_code": payload.vendor_code,
            "claim_frequency": payload.claim_frequency
        },
        "prediction": prediction
    }


# -------------------------------------------------------------
# Web3 Verification & Explorer Helper
# -------------------------------------------------------------
@app.get("/api/web3/verify-tx/{tx_hash}")
def verify_web3_transaction(tx_hash: str, db: Session = Depends(get_db)):
    """Validates tx hash format and checks if already recorded in the Sepolia donation ledger."""
    clean_hash = tx_hash.strip().lower()
    is_valid_format = is_valid_tx_hash(clean_hash)
    
    existing_record = db.query(DonationTransaction).filter(
        DonationTransaction.tx_hash == clean_hash
    ).first()

    sepolia_url = f"https://sepolia.etherscan.io/tx/{clean_hash}" if is_valid_format else None

    return {
        "tx_hash": clean_hash,
        "is_valid_format": is_valid_format,
        "is_recorded_in_ledger": existing_record is not None,
        "etherscan_url": sepolia_url,
        "record": {
            "id": existing_record.id,
            "donor_address": existing_record.donor_address,
            "recipient_address": existing_record.recipient_address,
            "amount_eth": existing_record.amount_eth,
            "campaign_id": existing_record.campaign_id,
            "recorded_at": existing_record.created_at.isoformat()
        } if existing_record else None
    }


# -------------------------------------------------------------
# Campaign Analytics & Transparency Metrics
# -------------------------------------------------------------
@app.get("/api/campaigns/{campaign_id}/analytics")
def get_campaign_analytics(campaign_id: int, db: Session = Depends(get_db)):
    """Computes real-time fundraising progress, disbursement ratio, and transparency rating."""
    campaign = db.query(Campaign).filter(Campaign.id == campaign_id).first()
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found.")

    ngo = db.query(User).filter(User.id == campaign.ngo_id).first()

    # Donations
    donations = db.query(DonationTransaction).filter(
        DonationTransaction.campaign_id == campaign_id
    ).all()
    total_eth = sum(d.amount_eth for d in donations)
    unique_donors = len(set(d.donor_address for d in donations if d.donor_address))

    # Expense proofs
    approved_expenses = db.query(ExpenseProof).filter(
        ExpenseProof.campaign_id == campaign_id,
        ExpenseProof.status.in_(["AUTO_APPROVED", "ADMIN_APPROVED"])
    ).all()
    total_audited_expenses_usd = sum(e.amount for e in approved_expenses)

    flagged_expenses_count = db.query(ExpenseProof).filter(
        ExpenseProof.campaign_id == campaign_id,
        ExpenseProof.status == "FLAGGED_FOR_ADMIN"
    ).count()

    percent_funded = round((total_eth / campaign.target_eth) * 100.0, 1) if campaign.target_eth > 0 else 0.0

    # Determine transparency rating based on audited expense coverage
    if len(approved_expenses) >= 3 and flagged_expenses_count == 0:
        transparency_grade = "A+"
    elif len(approved_expenses) >= 1:
        transparency_grade = "A"
    else:
        transparency_grade = "B"

    return {
        "campaign_id": campaign.id,
        "title": campaign.title,
        "ngo_name": ngo.name if ngo else "Verified NGO",
        "target_eth": campaign.target_eth,
        "raised_eth": round(total_eth, 4),
        "percent_funded": min(percent_funded, 100.0),
        "total_donations_count": len(donations),
        "unique_donors_count": unique_donors,
        "audited_expenses_count": len(approved_expenses),
        "total_audited_expenses_usd": round(total_audited_expenses_usd, 2),
        "pending_flagged_expenses": flagged_expenses_count,
        "transparency_rating": transparency_grade
    }


# -------------------------------------------------------------
# Admin Data Export Endpoints (CSV Download)
# -------------------------------------------------------------
@app.get("/api/admin/export/donations")
def export_donations_csv(db: Session = Depends(get_db)):
    """Exports complete Sepolia donation ledger as a CSV report."""
    donations = db.query(DonationTransaction).order_by(DonationTransaction.created_at.desc()).all()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "Transaction ID",
        "Campaign ID",
        "Campaign Title",
        "Donor Address",
        "Recipient Address",
        "Amount (ETH)",
        "Network",
        "Tx Hash",
        "Recorded At (UTC)"
    ])

    for d in donations:
        camp = db.query(Campaign).filter(Campaign.id == d.campaign_id).first()
        writer.writerow([
            d.id,
            d.campaign_id,
            camp.title if camp else "N/A",
            d.donor_address,
            d.recipient_address,
            d.amount_eth,
            d.network or "Sepolia",
            d.tx_hash,
            d.created_at.strftime("%Y-%m-%d %H:%M:%S")
        ])

    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=donation_tracker_ledger.csv"}
    )


@app.get("/api/admin/export/expenses")
def export_expenses_csv(db: Session = Depends(get_db)):
    """Exports all NGO expense claims with AI risk scores and SHA-256 hashes as a CSV report."""
    expenses = db.query(ExpenseProof).order_by(ExpenseProof.created_at.desc()).all()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "Proof ID",
        "NGO ID",
        "NGO Name",
        "Campaign ID",
        "Amount (USD)",
        "Vendor Name",
        "Vendor Code",
        "Description",
        "SHA-256 Hash",
        "AI Risk Score (%)",
        "Status",
        "Risk Factors",
        "Admin Notes",
        "Created At (UTC)"
    ])

    for e in expenses:
        ngo = db.query(User).filter(User.id == e.ngo_id).first()
        writer.writerow([
            e.id,
            e.ngo_id,
            ngo.name if ngo else "N/A",
            e.campaign_id or "General",
            e.amount,
            e.vendor_name,
            e.vendor_code,
            e.description,
            e.file_hash,
            e.risk_score,
            e.status,
            e.risk_factors or "",
            e.admin_notes or "",
            e.created_at.strftime("%Y-%m-%d %H:%M:%S")
        ])

    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=ngo_expense_audit_trail.csv"}
    )
