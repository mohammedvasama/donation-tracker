# AegisWeb3: NGO Donation Tracking Platform with AI Fraud Detection

A lightweight Web3 NGO donation tracking platform built with **Python 3.10+ (FastAPI)**, **Scikit-Learn (Random Forest AI)**, **SQLite**, and **Ethereum Sepolia Testnet (Ethers.js v5)**.

---

## Key Features

1. **User Roles & Strict Approval Workflow:**
   - **Donor**: Automatically approved upon registration (`is_approved = True`). Connects MetaMask, donates Sepolia ETH directly to verified NGO wallets, and inspects verified public invoices.
   - **NGO**: Registered in pending state (`is_approved = False`). Must be reviewed and approved by Admin before creating fundraising campaigns or submitting spending bills.
   - **Admin**: Hardcoded system administrator (`admin@system.com` / `admin123`) to verify NGOs, inspect AI-flagged bills, and oversee platform integrity.

2. **Dual-Layer Fraud Detection Engine:**
   - **Cryptographic Hash Check (SHA-256)**: Real-time SHA-256 digest is computed on uploaded invoice receipts/PDFs. If an identical hash is found in the database, the submission is instantly rejected as `REJECTED_DUPLICATE` (Risk Score: 100%).
   - **Machine Learning Risk Scoring**: An internal **Scikit-Learn Random Forest Classifier** evaluates invoice metrics (invoice amount, vendor ID hash, submission velocity / frequency, and round-figure anomaly flags).
   - **Logic Rule**:
     - **Risk Score < 20%**: Marked as `AUTO_APPROVED` and instantly published on the public Donor Transparency Ledger.
     - **Risk Score >= 20%**: Marked as `FLAGGED_FOR_ADMIN` and routed to the Admin dashboard for manual audit.

3. **Web3 Ethereum Sepolia Integration:**
   - Vanilla JavaScript with **Ethers.js (v5)**.
   - Prompts MetaMask to send ETH directly to the NGO's verified receiving address on Ethereum Sepolia Testnet (`chainId: 0xaa36a7` / `11155111`).
   - Automatically tracks the transaction hash and updates the on-chain ledger in real-time.

---

## File Structure

```
c:\BlockChain\
├── main.py             # FastAPI entry point, CORS, static routes, and REST API
├── ml_model.py         # Embedded Scikit-Learn Random Forest AI Fraud Engine
├── database.py         # SQLAlchemy SQLite models (User, Campaign, ExpenseProof, Donation)
├── requirements.txt    # Python dependencies
├── test_system.py      # Automated integration and end-to-end test suite
├── uploads/            # Uploaded invoice files (hashed filenames)
├── static/
│   ├── index.html      # Login and Registration page with role switchers and demo presets
│   ├── donor.html      # Donor Dashboard (MetaMask Sepolia donations & transparent audit ledger)
│   ├── ngo.html        # NGO Dashboard (Campaign management & bill upload with AI verdict modal)
│   └── admin.html      # Admin Dashboard (NGO verification & AI high-risk review queue)
└── donations.db        # SQLite database (auto-created on startup)
```

---

## Quick Start Guide

### 1. Install Dependencies
```powershell
pip install -r requirements.txt
```

### 2. Launch FastAPI Server
```powershell
python -m uvicorn main:app --reload --host 0.0.0.0 --port 8000
```
Open your browser at: **[http://localhost:8000](http://localhost:8000)**

---

## Default Seed Accounts for Testing

| Role | Email | Password | Status | Notes |
|---|---|---|---|---|
| **Admin** | `admin@system.com` | `admin123` | Approved | Full administrative oversight |
| **Verified NGO** | `greenearth@ngo.org` | `ngo123` | Approved | Has active campaign, ready to upload bills |
| **Pending NGO** | `hopeshelter@ngo.org` | `hope123` | Pending | Locked until Admin approves in Admin panel |
| **Donor** | `donor@web3.com` | `donor123` | Approved | Instant access, MetaMask donations ready |

*(You can also click any of the 4 quick demo buttons directly on the login page!)*

---

## Running the Automated Test Suite

To verify all security rules, duplicate hash blocking, AI fraud score thresholds, and Web3 endpoints:
```powershell
python test_system.py
```
