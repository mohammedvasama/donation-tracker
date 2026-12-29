import requests
import uuid

BASE_URL = "http://127.0.0.1:8000"

def test_bill_reading():
    print("==================================================================")
    print("      TESTING AI BILL READING & FRAUD DETECTION ENGINE           ")
    print("==================================================================")
    
    # Check diagnostics to verify model architecture and 11 features
    diag = requests.get(f"{BASE_URL}/api/ai/diagnostics").json()
    print("AI Model Edition:", diag["model_architecture"])
    print("Evaluated Bill Features:", diag["features_evaluated"])
    print("Feature Importances:", diag["feature_importance_percent"])
    assert len(diag["features_evaluated"]) == 11
    
    # 1. Test Uploading a Legitimate Relief Bill
    print("\n[TEST 1] Uploading Legitimate Relief Bill ($180.00)...")
    legit_bill_content = f"""
    Apex Water Solutions & Relief
    Invoice #: INV-2026-WELLS
    Tax ID: 88-9120912
    Date: 2026-10-22
    Billed To: GreenEarth Relief
    
    Description:
    - 60x Solar Well Water Filter Cartridges: $180.00
    
    Total Amount: $180.00
    Random UUID: {uuid.uuid4().hex}
    """.encode("utf-8")
    
    res1 = requests.post(f"{BASE_URL}/api/expenses", data={
        "ngo_id": 8,
        "campaign_id": 1,
        "amount": 180.00,
        "vendor_name": "Apex Water Solutions",
        "vendor_code": "APEX-WATER-01",
        "description": "Solar water purification filters"
    }, files={
        "file": ("apex_invoice.txt", legit_bill_content, "text/plain")
    })
    
    data1 = res1.json()
    print("Status:", data1["status"])
    print("AI Risk Score:", data1["risk_score"], "%")
    print("Bill Reading Details:", data1["bill_reading"])
    print("Risk Factors / Explanations:", data1["risk_factors"])
    assert data1["status"] == "AUTO_APPROVED"
    assert data1["risk_score"] < 20.0
    assert data1["bill_reading"]["extracted_amount"] == 180.0
    assert not data1["bill_reading"]["amount_mismatch"]
    print(" PASS: Legitimate bill successfully read, verified, and auto-approved!")

    # 2. Test Uploading a Fraudulent Bill (Severe Mismatch & Suspicious Keywords)
    print("\n[TEST 2] Uploading Fraudulent Bill (Claimed $14,000 vs Bill $1,200 with Luxury terms)...")
    fraud_bill_content = f"""
    Luxury Global Retail
    Receipt #: LUX-9012
    Date: 2026-10-22
    
    Items:
    - 10x VIP Casino Resort Vouchers & Luxury Gift Card: $1,200.00
    
    Total: $1,200.00
    Random UUID: {uuid.uuid4().hex}
    """.encode("utf-8")
    
    res2 = requests.post(f"{BASE_URL}/api/expenses", data={
        "ngo_id": 8,
        "campaign_id": 1,
        "amount": 14000.00,  # Huge mismatch! Claimed 14,000 vs Bill 1,200
        "vendor_name": "Luxury Global Retail",
        "vendor_code": "LUX-RETAIL-99",
        "description": "Supplies"
    }, files={
        "file": ("suspicious_receipt.txt", fraud_bill_content, "text/plain")
    })
    
    data2 = res2.json()
    print("Status:", data2["status"])
    print("AI Risk Score:", data2["risk_score"], "%")
    print("Bill Reading Details:", data2["bill_reading"])
    print("Risk Factors / Explanations:", data2["risk_factors"])
    assert data2["status"] == "FLAGGED_FOR_ADMIN"
    assert data2["risk_score"] >= 20.0
    assert data2["bill_reading"]["amount_mismatch"] is True
    assert "gift card" in data2["bill_reading"]["suspicious_terms"] or "luxury" in data2["bill_reading"]["suspicious_terms"]
    print(" PASS: Fraudulent bill with mismatch and suspicious keywords read, detected, and flagged for admin audit!")

    print("\n ALL BILL READING & FRAUD TESTS PASSED SUCCESSFULLY!")

if __name__ == "__main__":
    test_bill_reading()
