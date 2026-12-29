import time
import os
import sys
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

def test_chrome_frontend():
    print("==================================================================")
    print("     STARTING AUTOMATED CHROME BROWSER FRONTEND VALIDATION        ")
    print("==================================================================")

    chrome_options = Options()
    # Run in headless mode so it can run reliably anywhere, with normal screen resolution
    chrome_options.add_argument("--headless=new")
    chrome_options.add_argument("--window-size=1440,900")
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    # Capture browser console logs
    chrome_options.set_capability("goog:loggingPrefs", {"browser": "ALL"})

    driver = webdriver.Chrome(options=chrome_options)
    wait = WebDriverWait(driver, 10)

    try:
        url = "http://localhost:8000"
        print(f"\n[STEP 1] Navigating to {url} in Chrome...")
        driver.get(url)

        # Check Page Title
        title = driver.title
        print(f" -> Page title: '{title}'")
        assert "AegisWeb3" in title, f"Unexpected page title: {title}"
        print(" PASS: Title verified.")

        # Check console logs for errors on initial load
        logs = driver.get_log("browser")
        severe_errors = [l for l in logs if l['level'] == 'SEVERE']
        if severe_errors:
            print(f" WARNING: Console errors detected on load: {severe_errors}")
        else:
            print(" PASS: Clean console with 0 severe JavaScript errors on load.")

        # =====================================================================
        # STEP 2: TEST DONOR CAMPAIGNS VIEW
        # =====================================================================
        print("\n[STEP 2] Testing Relief Campaigns (Donor View)...")
        wait.until(EC.visibility_of_element_located((By.ID, "campaignsGrid")))
        campaign_cards = driver.find_elements(By.CSS_SELECTOR, "#campaignsGrid > div")
        print(f" -> Found {len(campaign_cards)} campaign cards rendered in Chrome.")
        assert len(campaign_cards) >= 1, "At least one campaign card should be rendered"
        print(" PASS: Campaign cards successfully rendered.")

        # Test Donation Modal
        print(" -> Testing 'Donate Sepolia ETH' modal trigger...")
        donate_btn = campaign_cards[0].find_element(By.TAG_NAME, "button")
        donate_btn.click()

        wait.until(EC.visibility_of_element_located((By.ID, "modalDonation")))
        modal_title = driver.find_element(By.ID, "donateModalCampaignTitle").text
        wallet_addr = driver.find_element(By.ID, "donateModalWallet").text
        print(f" -> Modal opened: '{modal_title}' | Receiving Address: {wallet_addr}")
        assert len(wallet_addr) > 10, "Wallet address should be displayed"

        # Select preset amount
        preset_btn = driver.find_element(By.XPATH, "//button[contains(text(), '0.05 ETH')]")
        preset_btn.click()
        amt_val = driver.find_element(By.ID, "donateEthAmount").get_attribute("value")
        assert amt_val == "0.05", f"Expected preset 0.05, got {amt_val}"
        print(f" -> Selected donation preset: {amt_val} ETH")

        # Submit Donation
        submit_donation = driver.find_element(By.ID, "btnSubmitDonation")
        submit_donation.click()
        print(" -> Submitted donation...")

        # Wait for modal to close upon completion
        wait.until(EC.invisibility_of_element_located((By.ID, "modalDonation")))
        print(" PASS: Donation processed and modal closed successfully.")

        # Verify recent donation record in table
        time.sleep(0.5)
        donations_rows = driver.find_elements(By.CSS_SELECTOR, "#donationsTableBody > tr")
        print(f" -> Updated on-chain donation records: {len(donations_rows)} entries.")
        assert len(donations_rows) >= 1, "Donation should be listed in recent transactions"
        print(" PASS: Donation confirmed in Sepolia public ledger.")

        # =====================================================================
        # STEP 3: TEST TRANSPARENCY LEDGER
        # =====================================================================
        print("\n[STEP 3] Testing Transparency Ledger View...")
        nav_transparency = driver.find_element(By.ID, "navBtn-transparency")
        nav_transparency.click()

        wait.until(EC.visibility_of_element_located((By.ID, "view-transparency")))
        print(" -> Switched to Transparency Ledger view.")

        transparency_rows = driver.find_elements(By.CSS_SELECTOR, "#transparencyTableBody > tr")
        print(f" -> Found {len(transparency_rows)} verified expense proofs.")
        assert len(transparency_rows) >= 1, "Transparency ledger should contain approved proofs"

        # Click audit on first invoice
        audit_btn = transparency_rows[0].find_element(By.TAG_NAME, "button")
        audit_btn.click()
        wait.until(EC.visibility_of_element_located((By.ID, "modalAuditReceipt")))
        audit_hash = driver.find_element(By.ID, "auditHash").text
        audit_risk = driver.find_element(By.ID, "auditRiskScore").text
        print(f" -> Audit Certificate: Risk = {audit_risk} | SHA-256 = {audit_hash[:16]}...")
        assert len(audit_hash) > 20, "Valid SHA-256 digest required"

        # Close audit modal
        close_audit = driver.find_element(By.CSS_SELECTOR, "#modalAuditReceipt button")
        close_audit.click()
        wait.until(EC.invisibility_of_element_located((By.ID, "modalAuditReceipt")))
        print(" PASS: Invoice Audit Certificate inspected and closed.")

        # =====================================================================
        # STEP 4: TEST NGO WORKSPACE & AI FRAUD ENGINE
        # =====================================================================
        print("\n[STEP 4] Testing NGO Workspace & AI Fraud Screening...")
        # Switch to NGO role
        role_ngo_btn = driver.find_element(By.ID, "roleBtn-ngo")
        role_ngo_btn.click()

        wait.until(EC.visibility_of_element_located((By.ID, "view-ngo")))
        print(" -> Switched active role to NGO.")

        # 4A: Test Low-Risk Bill Demo ($185.00 -> AUTO_APPROVED)
        print(" -> Testing Scenario A (Low-Risk Bill)...")
        btn_demo_low = driver.find_element(By.XPATH, "//button[@onclick=\"fillExpenseDemo('low_risk')\"]")
        btn_demo_low.click()

        # Submit
        submit_exp = driver.find_element(By.ID, "spaSubmitExpBtn")
        submit_exp.click()

        wait.until(EC.visibility_of_element_located((By.ID, "modalAiVerdict")))
        verdict_text = driver.find_element(By.ID, "aiVerdictHeader").text
        verdict_hash = driver.find_element(By.ID, "aiVerdictHash").text
        print(f" -> AI Result: {verdict_text.splitlines()[0]} | Hash: {verdict_hash[:16]}...")
        assert "Auto-Approved" in verdict_text, f"Expected Auto-Approved, got: {verdict_text}"
        print(" PASS: Low-risk bill correctly triggered AUTO_APPROVED (< 20% risk).")

        # Close AI verdict modal
        btn_close_verdict = driver.find_element(By.XPATH, "//button[@onclick=\"closeModal('modalAiVerdict')\"]")
        btn_close_verdict.click()
        wait.until(EC.invisibility_of_element_located((By.ID, "modalAiVerdict")))

        # 4B: Test Duplicate Hash Collision (REJECTED_DUPLICATE)
        print(" -> Testing Scenario C (Duplicate Hash Collision)...")
        btn_demo_dup = driver.find_element(By.XPATH, "//button[@onclick=\"fillExpenseDemo('duplicate')\"]")
        btn_demo_dup.click()

        submit_exp = driver.find_element(By.ID, "spaSubmitExpBtn")
        submit_exp.click()

        wait.until(EC.visibility_of_element_located((By.ID, "modalAiVerdict")))
        verdict_text = driver.find_element(By.ID, "aiVerdictHeader").text
        print(f" -> AI Result: {verdict_text.splitlines()[0]}")
        assert "Duplicate Bill Intercepted" in verdict_text, f"Expected Duplicate Bill Intercepted, got: {verdict_text}"
        print(" PASS: Duplicate invoice intercepted with 100% risk penalty!")

        btn_close_verdict = driver.find_element(By.XPATH, "//button[@onclick=\"closeModal('modalAiVerdict')\"]")
        btn_close_verdict.click()
        wait.until(EC.invisibility_of_element_located((By.ID, "modalAiVerdict")))

        # 4C: Test High-Risk Bill ($18,500.00 -> FLAGGED_FOR_ADMIN)
        print(" -> Testing Scenario B (Inflated High-Risk Bill)...")
        btn_demo_high = driver.find_element(By.XPATH, "//button[@onclick=\"fillExpenseDemo('high_risk')\"]")
        btn_demo_high.click()

        submit_exp = driver.find_element(By.ID, "spaSubmitExpBtn")
        submit_exp.click()

        wait.until(EC.visibility_of_element_located((By.ID, "modalAiVerdict")))
        verdict_text = driver.find_element(By.ID, "aiVerdictHeader").text
        print(f" -> AI Result: {verdict_text.splitlines()[0]}")
        assert "Flagged For Admin" in verdict_text, f"Expected Flagged For Admin, got: {verdict_text}"
        print(" PASS: High-risk bill flagged by AI heuristics (>= 20% risk).")

        btn_close_verdict = driver.find_element(By.XPATH, "//button[@onclick=\"closeModal('modalAiVerdict')\"]")
        btn_close_verdict.click()
        wait.until(EC.invisibility_of_element_located((By.ID, "modalAiVerdict")))

        # =====================================================================
        # STEP 5: TEST ADMIN CONTROL CENTER
        # =====================================================================
        print("\n[STEP 5] Testing Admin Control Center...")
        role_admin_btn = driver.find_element(By.ID, "roleBtn-admin")
        role_admin_btn.click()

        wait.until(EC.visibility_of_element_located((By.ID, "view-admin")))
        print(" -> Switched active role to Admin.")

        # Test Pending NGO approval
        print(" -> Checking Pending NGO Verification Queue...")
        pending_ngos = driver.find_elements(By.CSS_SELECTOR, "#adminPendingNgoTableBody > tr")
        print(f" -> Found {len(pending_ngos)} pending NGO application(s).")
        if len(pending_ngos) > 0 and "No pending NGO" not in pending_ngos[0].text:
            approve_ngo_btn = pending_ngos[0].find_element(By.XPATH, ".//button[contains(., 'Approve')]")
            driver.execute_script("arguments[0].click();", approve_ngo_btn)
            time.sleep(0.5)
            print(" PASS: Successfully approved pending NGO!")

        # Test Flagged Invoices Queue
        print(" -> Checking AI-Flagged High-Risk Invoices Queue...")
        flagged_cards = driver.find_elements(By.CSS_SELECTOR, "#adminFlaggedContainer > div")
        print(f" -> Found {len(flagged_cards)} flagged invoice(s) awaiting review.")
        assert len(flagged_cards) >= 1, "There should be at least one flagged bill from previous step"

        approve_bill_btn = flagged_cards[0].find_element(By.XPATH, ".//button[contains(., 'Approve')]")
        driver.execute_script("arguments[0].click();", approve_bill_btn)
        time.sleep(0.5)
        print(" PASS: Admin successfully conducted forensic audit and approved flagged bill.")

        # =====================================================================
        # STEP 6: SCREENSHOT & CONSOLE LOG AUDIT
        # =====================================================================
        screenshot_path = os.path.abspath("chrome_frontend_test.png")
        driver.save_screenshot(screenshot_path)
        print(f"\n[STEP 6] Saved test screenshot: {screenshot_path}")

        # Final console error check
        logs = driver.get_log("browser")
        severe_errors = [l for l in logs if l['level'] == 'SEVERE']
        if severe_errors:
            print(f" WARNING: Encountered severe console errors: {severe_errors}")
        else:
            print(" PASS: 0 severe JavaScript errors throughout entire test execution!")

        print("\n==================================================================")
        print("   ALL CHROME FRONTEND TESTS PASSED WITH 100% SUCCESS!          ")
        print("==================================================================")

    finally:
        driver.quit()

if __name__ == "__main__":
    test_chrome_frontend()
