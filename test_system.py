import os
import io
import hashlib
from fastapi.testclient import TestClient
from main import app
from database import SessionLocal, User, Campaign, ExpenseProof, DonationTransaction

def test_full_system():
    client = TestClient(app)

    print("=== TEST 1: Admin & Initial Seed Verification ===")
    # Login Admin
    res = client.post("/api/auth/login", json={"email": "admin@system.com", "password": "admin123"})
    assert res.status_code == 200, f"Admin login failed: {res.text}"
    admin_data = res.json()
    assert admin_data["user"]["role"] == "admin"
    assert admin_data["user"]["is_approved"] is True
    print("PASS: Admin authentication verified.")

    print("\n=== TEST 2: User Registration & Approval Logic ===")
    # Register Donor -> Must be auto-approved
    donor_email = "newdonor@crypto.org"
    res = client.post("/api/auth/register", json={
        "name": "Bob Donor",
        "email": donor_email,
        "password": "pass123donor",
        "role": "donor",
        "wallet_address": "0x1111111111111111111111111111111111111111"
    })
    assert res.status_code == 201, f"Donor reg failed: {res.text}"
    donor_user = res.json()["user"]
    assert donor_user["is_approved"] is True, "Donor must be auto-approved (is_approved=True)!"
    print(f"PASS: Donor auto-approved: is_approved={donor_user['is_approved']}")

    # Register NGO -> Must start as pending (is_approved = False)
    ngo_email = "newcharity@ngo.org"
    res = client.post("/api/auth/register", json={
        "name": "Save Wildlife Initiative",
        "email": ngo_email,
        "password": "pass123wildlife",
        "role": "ngo",
        "wallet_address": "0x2222222222222222222222222222222222222222"
    })
    assert res.status_code == 201, f"NGO reg failed: {res.text}"
    ngo_user = res.json()["user"]
    assert ngo_user["is_approved"] is False, "NGO must start as pending (is_approved=False)!"
    print(f"PASS: NGO registered with pending status: is_approved={ngo_user['is_approved']}")

    print("\n=== TEST 3: NGO Permissions & Admin Approval Workflow ===")
    # Unapproved NGO attempts to create campaign -> Should be blocked (403)
    res = client.post("/api/campaigns", json={
        "ngo_id": ngo_user["id"],
        "title": "Wildlife Medical Units",
        "description": "Mobile veterinary vans for endangered rhinos.",
        "target_eth": 5.0,
        "wallet_address": "0x2222222222222222222222222222222222222222"
    })
    assert res.status_code == 403, "Unapproved NGO must not be allowed to create campaigns"
    print("PASS: Unapproved NGO blocked from creating campaigns.")

    # Admin approves NGO
    res = client.post(f"/api/admin/ngos/{ngo_user['id']}/approve")
    assert res.status_code == 200, f"Admin approval failed: {res.text}"
    print("PASS: Admin approved NGO.")

    # Now approved NGO creates campaign -> Should succeed (201)
    res = client.post("/api/campaigns", json={
        "ngo_id": ngo_user["id"],
        "title": "Wildlife Medical Units",
        "description": "Mobile veterinary vans for endangered rhinos.",
        "target_eth": 5.0,
        "wallet_address": "0x2222222222222222222222222222222222222222"
    })
    assert res.status_code == 201, f"Campaign creation failed: {res.text}"
    campaign_id = res.json()["campaign"]["id"]
    print(f"PASS: Approved NGO successfully created campaign ID={campaign_id}.")

    print("\n=== TEST 4: Expense Upload & AI Fraud Engine Evaluation ===")
    # 4a: Upload Routine Bill (Amount: $230) -> Should AUTO-APPROVE (< 20% risk)
    file_bytes_1 = b"OFFICIAL RECEIPT #1001: 50x Field Medical First Aid Kits. Date: 2026-10-19"
    res1 = client.post("/api/expenses", data={
        "ngo_id": ngo_user["id"],
        "campaign_id": campaign_id,
        "amount": 230.0,
        "vendor_name": "MediCare Supplies Co",
        "vendor_code": "MED-SUPP-4421",
        "description": "Standard first-aid supplies"
    }, files={"file": ("receipt_1001.pdf", io.BytesIO(file_bytes_1), "application/pdf")})
    assert res1.status_code == 200, f"Expense upload 1 failed: {res1.text}"
    data1 = res1.json()
    assert data1["status"] == "AUTO_APPROVED", f"Expected AUTO_APPROVED, got: {data1}"
    assert data1["risk_score"] < 20.0, f"Risk score must be < 20%, got {data1['risk_score']}"
    print(f"PASS: Routine bill AUTO-APPROVED! Risk: {data1['risk_score']}%, Status: {data1['status']}")

    # 4b: Duplicate Hash Check -> Upload EXACT same file bytes -> Should REJECT_DUPLICATE
    res2 = client.post("/api/expenses", data={
        "ngo_id": ngo_user["id"],
        "campaign_id": campaign_id,
        "amount": 230.0,
        "vendor_name": "MediCare Supplies Co",
        "vendor_code": "MED-SUPP-4421",
        "description": "Attempting to claim the exact same bill again"
    }, files={"file": ("duplicate_receipt.pdf", io.BytesIO(file_bytes_1), "application/pdf")})
    assert res2.status_code == 200, f"Expense upload 2 failed: {res2.text}"
    data2 = res2.json()
    assert data2["status"] == "REJECTED_DUPLICATE", f"Expected REJECTED_DUPLICATE, got {data2}"
    assert data2["risk_score"] == 100.0, "Duplicate hash must set risk_score to 100.0"
    print(f"PASS: Duplicate file blocked! Status: {data2['status']}, SHA-256 Collision Caught.")

    # 4c: Suspicious Bill (Amount: $18,000 round sum) -> Should FLAGGED_FOR_ADMIN (>= 20% risk)
    file_bytes_3 = b"INVOICE #9999: Emergency Drone Fleet Overhaul. Amount: $18,000.00"
    res3 = client.post("/api/expenses", data={
        "ngo_id": ngo_user["id"],
        "campaign_id": campaign_id,
        "amount": 18000.0,
        "vendor_name": "Apex Aero Logistics",
        "vendor_code": "APEX-AERO-X99",
        "description": "Fleet overhaul invoice"
    }, files={"file": ("drone_invoice_9999.pdf", io.BytesIO(file_bytes_3), "application/pdf")})
    assert res3.status_code == 200, f"Expense upload 3 failed: {res3.text}"
    data3 = res3.json()
    assert data3["status"] == "FLAGGED_FOR_ADMIN", f"Expected FLAGGED_FOR_ADMIN, got: {data3}"
    assert data3["risk_score"] >= 20.0, f"Risk score must be >= 20%, got {data3['risk_score']}"
    flagged_proof_id = data3["proof_id"]
    print(f"PASS: High-risk bill FLAGGED_FOR_ADMIN! Risk: {data3['risk_score']}%, Status: {data3['status']}")

    print("\n=== TEST 5: Admin Review of Flagged Invoice ===")
    # Admin inspects flagged invoices list
    res_flagged = client.get("/api/admin/flagged-expenses")
    assert res_flagged.status_code == 200
    flagged_list = res_flagged.json()
    assert any(f["id"] == flagged_proof_id for f in flagged_list), "Flagged invoice should be in admin queue"
    print(f"PASS: Found {len(flagged_list)} flagged invoice(s) in Admin review queue.")

    # Admin reviews and approves the flagged bill
    res_review = client.post(f"/api/admin/expenses/{flagged_proof_id}/review", json={
        "action": "APPROVE",
        "admin_notes": "Emergency exception verified with NGO director via satellite call."
    })
    assert res_review.status_code == 200
    assert res_review.json()["status"] == "ADMIN_APPROVED"
    print("PASS: Admin manually reviewed and approved flagged bill.")

    print("\n=== TEST 6: Sepolia On-Chain Donation Recording ===")
    mock_tx_hash = "0x" + hashlib.sha256(b"sepolia_sample_tx_12345").hexdigest()
    res_donation = client.post("/api/donations", json={
        "donor_id": donor_user["id"],
        "campaign_id": campaign_id,
        "donor_address": donor_user["wallet_address"],
        "recipient_address": "0x2222222222222222222222222222222222222222",
        "amount_eth": 0.5,
        "tx_hash": mock_tx_hash,
        "network": "Sepolia"
    })
    assert res_donation.status_code == 201, f"Donation recording failed: {res_donation.text}"
    assert res_donation.json()["new_raised_total"] == 0.5
    print("PASS: Sepolia ETH donation recorded and campaign balance updated.")

    print("\n=== TEST 7: Donor Transparency Ledger ===")
    # Public approved expenses endpoint should return AUTO_APPROVED and ADMIN_APPROVED, but NOT REJECTED_DUPLICATE
    res_approved = client.get("/api/expenses/approved")
    assert res_approved.status_code == 200
    approved_list = res_approved.json()
    statuses = [p["status"] for p in approved_list]
    assert "REJECTED_DUPLICATE" not in statuses, "Rejected duplicates must not appear on donor approved ledger"
    assert "AUTO_APPROVED" in statuses, "Auto-approved proofs must appear"
    assert "ADMIN_APPROVED" in statuses, "Admin-approved proofs must appear"
    print(f"PASS: Donor transparency ledger contains {len(approved_list)} verified proofs (all either AUTO_APPROVED or ADMIN_APPROVED).")

    print("\n=== ALL TESTS PASSED SUCCESSFULLY! ===")

if __name__ == "__main__":
    test_full_system()
