import unittest
import requests
import uuid
import time
import os

BASE_URL = "http://127.0.0.1:8000"

class TestBackendSuite(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Health check
        res = requests.get(f"{BASE_URL}/api/health")
        assert res.status_code == 200, "Server must be running"

    def test_01_health_and_ai_diagnostics(self):
        """Verify system health, DB connection, and Random Forest diagnostics."""
        r = requests.get(f"{BASE_URL}/api/health")
        self.assertEqual(r.status_code, 200)
        data = r.json()
        self.assertEqual(data["status"], "online")
        self.assertEqual(data["database"]["status"], "healthy")
        self.assertTrue(data["ai_engine"]["is_trained"])

        diag = requests.get(f"{BASE_URL}/api/ai/diagnostics").json()
        self.assertTrue(diag["is_trained"])
        self.assertIn("Invoice Amount ($)", diag["feature_importance_percent"])
        self.assertEqual(diag["decision_threshold_percent"], 20.0)

    def test_02_auth_rules_and_approval_workflow(self):
        """Donor is auto-approved; NGO starts as pending."""
        unique_id = uuid.uuid4().hex[:6]
        
        # 1. Register Donor
        donor_email = f"donor_{unique_id}@test.com"
        r_donor = requests.post(f"{BASE_URL}/api/auth/register", json={
            "name": f"Donor {unique_id}",
            "email": donor_email,
            "password": "password123",
            "role": "donor",
            "wallet_address": "0x70997970C51812dc3A010C7d01b50e0d17dc79C8"
        })
        self.assertEqual(r_donor.status_code, 201)
        donor_data = r_donor.json()["user"]
        self.assertTrue(donor_data["is_approved"], "Donor must be auto-approved upon registration")

        # 2. Register NGO
        ngo_email = f"ngo_{unique_id}@test.com"
        r_ngo = requests.post(f"{BASE_URL}/api/auth/register", json={
            "name": f"NGO {unique_id}",
            "email": ngo_email,
            "password": "password123",
            "role": "ngo",
            "wallet_address": "0x3C44CdDdB6a900fa2b585dd299e03d12FA4293BC"
        })
        self.assertEqual(r_ngo.status_code, 201)
        ngo_data = r_ngo.json()["user"]
        self.assertFalse(ngo_data["is_approved"], "NGO must start as pending approval (is_approved=False)")

        # 3. Pending NGO cannot create campaigns
        r_camp = requests.post(f"{BASE_URL}/api/campaigns", json={
            "ngo_id": ngo_data["id"],
            "title": "Unauthorized Campaign",
            "description": "Testing permissions",
            "target_eth": 1.0,
            "wallet_address": "0x3C44CdDdB6a900fa2b585dd299e03d12FA4293BC"
        })
        self.assertEqual(r_camp.status_code, 403, "Pending NGO should be forbidden from creating campaigns")

        # 4. Admin approves NGO
        r_appr = requests.post(f"{BASE_URL}/api/admin/ngos/{ngo_data['id']}/approve")
        self.assertEqual(r_appr.status_code, 200)

        # 5. Approved NGO can now create campaigns
        r_camp_ok = requests.post(f"{BASE_URL}/api/campaigns", json={
            "ngo_id": ngo_data["id"],
            "title": f"Authorized Relief Initiative {unique_id}",
            "description": "Clean water project",
            "target_eth": 2.5,
            "wallet_address": "0x3C44CdDdB6a900fa2b585dd299e03d12FA4293BC"
        })
        self.assertEqual(r_camp_ok.status_code, 201)
        self.assertIn("campaign", r_camp_ok.json())

    def test_03_admin_keep_or_ban_enforcement(self):
        """Admin can toggle ban; banned users cannot log in."""
        unique_id = uuid.uuid4().hex[:6]
        email = f"badactor_{unique_id}@test.com"
        r = requests.post(f"{BASE_URL}/api/auth/register", json={
            "name": "Bad Actor",
            "email": email,
            "password": "password123",
            "role": "donor"
        })
        user_id = r.json()["user"]["id"]

        # Verify active login
        login_res = requests.post(f"{BASE_URL}/api/auth/login", json={"email": email, "password": "password123"})
        self.assertEqual(login_res.status_code, 200)

        # Admin bans user
        ban_res = requests.post(f"{BASE_URL}/api/admin/users/{user_id}/toggle-ban")
        self.assertEqual(ban_res.status_code, 200)
        self.assertTrue(ban_res.json()["is_banned"])

        # Banned login attempt should be blocked (403 Forbidden)
        blocked_login = requests.post(f"{BASE_URL}/api/auth/login", json={"email": email, "password": "password123"})
        self.assertEqual(blocked_login.status_code, 403)
        self.assertIn("banned", blocked_login.json()["detail"].lower())

        # Admin unbans user
        unban_res = requests.post(f"{BASE_URL}/api/admin/users/{user_id}/toggle-ban")
        self.assertEqual(unban_res.status_code, 200)
        self.assertFalse(unban_res.json()["is_banned"])

        # Login succeeds again
        restored_login = requests.post(f"{BASE_URL}/api/auth/login", json={"email": email, "password": "password123"})
        self.assertEqual(restored_login.status_code, 200)

    def test_04_web3_donations_ledger_validation(self):
        """Web3 transaction ledger validation, tx format check, duplicate detection."""
        # 1. Format validation test
        invalid_tx_res = requests.post(f"{BASE_URL}/api/donations", json={
            "campaign_id": 1,
            "donor_address": "0x70997970C51812dc3A010C7d01b50e0d17dc79C8",
            "recipient_address": "0x28C6c06298d514Db089934071355E5743bf21d60",
            "amount_eth": 0.5,
            "tx_hash": "invalid_tx_hash"
        })
        self.assertEqual(invalid_tx_res.status_code, 400)

        # 2. Valid tx record
        random_hash = "0x" + uuid.uuid4().hex + uuid.uuid4().hex
        valid_tx_res = requests.post(f"{BASE_URL}/api/donations", json={
            "campaign_id": 1,
            "donor_address": "0x70997970C51812dc3A010C7d01b50e0d17dc79C8",
            "recipient_address": "0x28C6c06298d514Db089934071355E5743bf21d60",
            "amount_eth": 0.25,
            "tx_hash": random_hash,
            "network": "Sepolia"
        })
        self.assertEqual(valid_tx_res.status_code, 201)

        # 3. Duplicate tx hash rejection
        duplicate_res = requests.post(f"{BASE_URL}/api/donations", json={
            "campaign_id": 1,
            "donor_address": "0x70997970C51812dc3A010C7d01b50e0d17dc79C8",
            "recipient_address": "0x28C6c06298d514Db089934071355E5743bf21d60",
            "amount_eth": 0.25,
            "tx_hash": random_hash
        })
        self.assertEqual(duplicate_res.status_code, 400)

        # 4. Web3 Explorer verification endpoint
        verify_res = requests.get(f"{BASE_URL}/api/web3/verify-tx/{random_hash}").json()
        self.assertTrue(verify_res["is_valid_format"])
        self.assertTrue(verify_res["is_recorded_in_ledger"])
        self.assertIn("sepolia.etherscan.io", verify_res["etherscan_url"])

    def test_05_expense_proof_ai_scoring_and_sha256_duplicates(self):
        """
        AI Fraud Detection Engine:
        a. SHA-256 duplicate collision -> REJECTED_DUPLICATE (100% risk)
        b. Small routine bill -> AUTO_APPROVED (<20% risk)
        c. Inflated round invoice -> FLAGGED_FOR_ADMIN (>=20% risk)
        """
        # Unique receipt file payload
        unique_content = f"INVOICE-DATA-{uuid.uuid4().hex}".encode("utf-8")
        
        # 1. Normal small bill ($120.00) -> AUTO_APPROVED
        files = {"file": ("receipt_routine.txt", unique_content, "text/plain")}
        data = {
            "ngo_id": 8,  # Verified Test NGO
            "campaign_id": 1,
            "amount": 120.00,
            "vendor_name": "Local Water Purification Co",
            "vendor_code": "VEND-WATER-99",
            "description": "50 filter cartridges for wells"
        }
        res_routine = requests.post(f"{BASE_URL}/api/expenses", data=data, files=files)
        self.assertEqual(res_routine.status_code, 200)
        routine_json = res_routine.json()
        self.assertEqual(routine_json["status"], "AUTO_APPROVED")
        self.assertLess(routine_json["risk_score"], 20.0)

        # 2. Duplicate submission with exact same file bytes -> REJECTED_DUPLICATE
        duplicate_files = {"file": ("receipt_copy.txt", unique_content, "text/plain")}
        res_duplicate = requests.post(f"{BASE_URL}/api/expenses", data=data, files=duplicate_files)
        self.assertEqual(res_duplicate.status_code, 200)
        dup_json = res_duplicate.json()
        self.assertEqual(dup_json["status"], "REJECTED_DUPLICATE")
        self.assertEqual(dup_json["risk_score"], 100.0)

        # 3. High risk inflated claim ($15,000.00) -> FLAGGED_FOR_ADMIN
        high_risk_content = f"SUSP-INVOICE-{uuid.uuid4().hex}".encode("utf-8")
        high_risk_files = {"file": ("inflated_bill.txt", high_risk_content, "text/plain")}
        high_risk_data = {
            "ngo_id": 8,
            "campaign_id": 1,
            "amount": 15000.00,
            "vendor_name": "Offshore Consulting LLC",
            "vendor_code": "OFFSHORE-001",
            "description": "Expedited strategy consulting"
        }
        res_high_risk = requests.post(f"{BASE_URL}/api/expenses", data=high_risk_data, files=high_risk_files)
        self.assertEqual(res_high_risk.status_code, 200)
        high_json = res_high_risk.json()
        self.assertEqual(high_json["status"], "FLAGGED_FOR_ADMIN")
        self.assertGreaterEqual(high_json["risk_score"], 20.0)

    def test_06_admin_directory_and_csv_exports(self):
        """Admin features: Donors list, NGO list, stats, and CSV exports."""
        # 1. Donors directory
        donors = requests.get(f"{BASE_URL}/api/admin/donors").json()
        self.assertIsInstance(donors, list)
        self.assertGreater(len(donors), 0)
        self.assertIn("name", donors[0])
        self.assertIn("is_banned", donors[0])

        # 2. NGOs directory
        ngos = requests.get(f"{BASE_URL}/api/admin/ngos").json()
        self.assertIsInstance(ngos, list)
        self.assertGreater(len(ngos), 0)
        self.assertIn("name", ngos[0])
        self.assertIn("is_approved", ngos[0])

        # 3. Admin stats
        stats = requests.get(f"{BASE_URL}/api/admin/stats").json()
        self.assertIn("total_donors", stats)
        self.assertIn("total_eth_raised", stats)
        self.assertIn("auto_approved_expenses", stats)

        # 4. CSV Exports
        r_donations_csv = requests.get(f"{BASE_URL}/api/admin/export/donations")
        self.assertEqual(r_donations_csv.status_code, 200)
        self.assertIn("text/csv", r_donations_csv.headers["content-type"])
        self.assertIn("Transaction ID", r_donations_csv.text)

        r_expenses_csv = requests.get(f"{BASE_URL}/api/admin/export/expenses")
        self.assertEqual(r_expenses_csv.status_code, 200)
        self.assertIn("text/csv", r_expenses_csv.headers["content-type"])
        self.assertIn("Proof ID", r_expenses_csv.text)

if __name__ == "__main__":
    unittest.main()
