import time
import requests
import uuid
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

BASE_URL = "http://127.0.0.1:8000"

def test_features():
    print("==================================================================")
    print("      TESTING DUPLICATE BLOCKING & ADMIN ALL-BILLS FEATURES       ")
    print("==================================================================")
    
    # 1. API TEST: Upload a bill, then upload identical bill -> MUST be REJECTED_DUPLICATE
    print("\n[TEST 1] Verifying Duplicate Invoice Rejection...")
    unique_content = f"BILL-CONTENT-TEST-{uuid.uuid4().hex}".encode("utf-8")
    
    r1 = requests.post(f"{BASE_URL}/api/expenses", data={
        "ngo_id": 8,
        "campaign_id": 1,
        "amount": 195.0,
        "vendor_name": "Sanitation Logistics",
        "vendor_code": "SANITATION-01",
        "description": "Clean water barrels"
    }, files={
        "file": ("sanitation_bill.txt", unique_content, "text/plain")
    })
    data1 = r1.json()
    print("First upload status:", data1["status"])
    self_id = data1.get("proof_id")
    
    # Re-upload identical file bytes
    r2 = requests.post(f"{BASE_URL}/api/expenses", data={
        "ngo_id": 8,
        "campaign_id": 1,
        "amount": 195.0,
        "vendor_name": "Sanitation Logistics",
        "vendor_code": "SANITATION-01",
        "description": "Clean water barrels"
    }, files={
        "file": ("sanitation_copy.txt", unique_content, "text/plain")
    })
    data2 = r2.json()
    print("Second upload status:", data2["status"], "| Risk:", data2["risk_score"])
    assert data2["status"] == "REJECTED_DUPLICATE"
    assert data2["risk_score"] == 100.0
    assert data2["success"] is False
    print(" PASS: Duplicate invoice successfully caught and rejected with 100% fraud risk!")

    # 2. CHROME BROWSER TEST
    print("\n[TEST 2] Testing in Chrome Browser...")
    opts = Options()
    opts.add_argument("--headless=new")
    opts.add_argument("--window-size=1440,900")
    opts.add_argument("--no-sandbox")
    opts.add_argument("--disable-dev-shm-usage")
    driver = webdriver.Chrome(options=opts)
    wait = WebDriverWait(driver, 10)

    try:
        driver.get(f"{BASE_URL}/admin-login")
        driver.execute_script("localStorage.setItem('dt_theme', 'light');")
        wait.until(EC.presence_of_element_located((By.ID, "email"))).send_keys("admin@test.com")
        driver.find_element(By.ID, "password").send_keys("1234")
        driver.find_element(By.ID, "submitBtn").click()
        wait.until(EC.url_to_be(f"{BASE_URL}/admin"))
        time.sleep(1.5)

        # A. Test 'All Bills Ledger' Tab (Feature 1)
        print("\n-> Testing 'All Bills Ledger' Tab (Seeing each & every bill, including auto-approved)...")
        driver.find_element(By.ID, "tabBtn-allbills").click()
        time.sleep(1)

        tab_count = driver.find_element(By.ID, "tabCountAllBills").text
        print(f"Total bills in All Bills Ledger: {tab_count}")
        assert int(tab_count) > 0, "All Bills ledger should list all bills"

        # Check table rows exist
        rows = driver.find_elements(By.CSS_SELECTOR, "#allBillsTableBody tr")
        print(f"Rendered {len(rows)} bill rows in All Bills table.")
        driver.save_screenshot("C:/BlockChain/screenshot_admin_all_bills_tab.png")
        print(" Saved: screenshot_admin_all_bills_tab.png")

        # Test filter button: Click 'Auto-Approved' filter
        print("-> Testing filter by 'Auto-Approved'...")
        driver.find_element(By.ID, "filterBtn-AUTO_APPROVED").click()
        time.sleep(0.5)
        auto_rows = driver.find_elements(By.CSS_SELECTOR, "#allBillsTableBody tr")
        print(f"Filtered to {len(auto_rows)} Auto-Approved bills.")

        # Click 'Inspect' on an Auto-Approved bill
        print("-> Clicking 'Inspect' on Auto-Approved bill...")
        driver.find_element(By.XPATH, "//button[contains(., 'Inspect')]").click()
        time.sleep(1)

        modal = driver.find_element(By.ID, "adminBillModal")
        assert "hidden" not in modal.get_attribute("class")
        print(" Modal opened for Auto-Approved bill!")
        driver.save_screenshot("C:/BlockChain/screenshot_admin_inspect_auto_approved_modal.png")
        print(" Saved: screenshot_admin_inspect_auto_approved_modal.png")

        # Close modal
        driver.find_element(By.XPATH, "//button[contains(., 'Cancel')]").click()
        time.sleep(0.5)

        # B. Test 'High-Risk Bills' Tab (Feature 2)
        print("\n-> Testing 'High-Risk Bills' Tab (AI Risk Score >= 20% visible for manual audit)...")
        driver.find_element(By.ID, "tabBtn-flagged").click()
        time.sleep(1)

        flagged_count = driver.find_element(By.ID, "tabCountFlagged").text
        print(f"Total high-risk bills in audit queue: {flagged_count}")
        assert int(flagged_count) > 0

        driver.save_screenshot("C:/BlockChain/screenshot_admin_high_risk_tab.png")
        print(" Saved: screenshot_admin_high_risk_tab.png")

        # Inspect high risk bill
        view_btn = driver.find_element(By.XPATH, "//button[contains(., 'View Uploaded Bill')]")
        driver.execute_script("arguments[0].click();", view_btn)
        time.sleep(1)

        risk_score_text = driver.find_element(By.ID, "modalRiskScore").text
        print(f" High-risk bill modal opened! Risk Score: {risk_score_text}")
        driver.save_screenshot("C:/BlockChain/screenshot_admin_inspect_high_risk_modal.png")
        print(" Saved: screenshot_admin_inspect_high_risk_modal.png")

        print("\n ALL ADMIN BILL AUDITING AND DUPLICATE DETECTION TESTS PASSED IN CHROME!")

    finally:
        driver.quit()

if __name__ == "__main__":
    test_features()
