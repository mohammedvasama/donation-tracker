import time
import requests
import uuid
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

BASE_URL = "http://127.0.0.1:8000"

def test_admin_bill_viewer():
    print("==================================================================")
    print("   TESTING ADMIN UPLOADED BILL INSPECTION & APPROVAL/REJECT MODAL ")
    print("==================================================================")

    # 1. First ensure at least one flagged bill exists
    flagged = requests.get(f"{BASE_URL}/api/admin/flagged-expenses").json()
    if len(flagged) == 0:
        print("Creating a sample flagged high-risk bill for testing...")
        susp_content = f"""
        Offshore Medical Equities Ltd
        Invoice #: INV-FLAGGED-2026
        Tax ID: 99-8877665
        Date: 2026-10-23
        
        Items:
        - 10x Executive Medical Consultation & Resort Retreat: $5,500.00
        
        Total Due: $5,500.00
        Random UUID: {uuid.uuid4().hex}
        """.encode("utf-8")
        
        r = requests.post(f"{BASE_URL}/api/expenses", data={
            "ngo_id": 8,
            "campaign_id": 1,
            "amount": 16000.00,  # High mismatch
            "vendor_name": "Offshore Medical Equities",
            "vendor_code": "OFFSHORE-MED-99",
            "description": "Consulting and relief planning"
        }, files={
            "file": ("offshore_invoice.txt", susp_content, "text/plain")
        })
        print("Created flagged bill:", r.json()["status"], "Risk:", r.json()["risk_score"])

    # 2. Open Chrome with Selenium
    chrome_options = Options()
    chrome_options.add_argument("--headless=new")
    chrome_options.add_argument("--window-size=1440,900")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    
    driver = webdriver.Chrome(options=chrome_options)
    wait = WebDriverWait(driver, 10)
    
    try:
        print("\n[STEP 1] Logging into Admin Dashboard...")
        driver.get(f"{BASE_URL}/admin-login")
        driver.execute_script("localStorage.setItem('dt_theme', 'light');")
        wait.until(EC.presence_of_element_located((By.ID, "email"))).send_keys("admin@test.com")
        driver.find_element(By.ID, "password").send_keys("1234")
        driver.find_element(By.ID, "submitBtn").click()
        wait.until(EC.url_to_be(f"{BASE_URL}/admin"))
        time.sleep(1.5)
        
        print("\n[STEP 2] Switching to 'High-Risk Bills' Tab...")
        tab_btn = driver.find_element(By.ID, "tabBtn-flagged")
        tab_btn.click()
        time.sleep(1)
        
        # Verify flagged container has items
        cards = driver.find_elements(By.CSS_SELECTOR, "#flaggedContainer > div")
        print(f"Found {len(cards)} flagged bills in queue.")
        assert len(cards) > 0, "Expected at least one flagged bill card"
        
        # Find 'View Uploaded Bill' button
        view_btn = driver.find_element(By.XPATH, "//button[contains(., 'View Uploaded Bill')]")
        assert view_btn is not None
        print(" Found 'View Uploaded Bill' button on flagged bill card.")
        
        # 3. Click 'View Uploaded Bill' to open Modal
        print("\n[STEP 3] Clicking 'View Uploaded Bill' to inspect uploaded document...")
        driver.execute_script("arguments[0].click();", view_btn)
        time.sleep(1.5)
        
        modal = driver.find_element(By.ID, "adminBillModal")
        modal_classes = modal.get_attribute("class")
        assert "hidden" not in modal_classes, "Modal should be visible (hidden class removed)"
        
        # Check details in the modal
        claimed_amt = driver.find_element(By.ID, "modalClaimedAmount").text
        risk_score = driver.find_element(By.ID, "modalRiskScore").text
        viewer_html = driver.find_element(By.ID, "modalDocumentViewer").get_attribute("innerHTML")
        filename_text = driver.find_element(By.ID, "modalFilename").text
        
        print(f" Modal opened successfully!")
        print(f" -> Filename: {filename_text}")
        print(f" -> Claimed Amount: {claimed_amt}")
        print(f" -> AI Risk Score: {risk_score}")
        print(f" -> Document Viewer contains content: {len(viewer_html)} characters rendered.")
        assert len(viewer_html) > 20, "Document viewer should render document preview or text"
        
        # Save screenshot of Admin viewing the uploaded bill
        driver.save_screenshot("C:/BlockChain/screenshot_admin_bill_inspection_modal.png")
        print(" Saved: screenshot_admin_bill_inspection_modal.png")
        
        # 4. Fill in Admin Audit notes and click 'Approve Bill'
        print("\n[STEP 4] Entering Admin notes and approving from inside inspection modal...")
        notes_input = driver.find_element(By.ID, "modalAdminNotes")
        notes_input.clear()
        notes_input.send_keys("Admin audited invoice document; approved after manual verification.")
        
        approve_btn = driver.find_element(By.XPATH, "//button[contains(., 'Approve Bill')]")
        driver.execute_script("arguments[0].click();", approve_btn)
        time.sleep(2)
        
        # Verify modal closed
        modal_classes_after = modal.get_attribute("class")
        assert "hidden" in modal_classes_after, "Modal should be closed after decision"
        
        driver.save_screenshot("C:/BlockChain/screenshot_admin_bill_reviewed_success.png")
        print(" Saved: screenshot_admin_bill_reviewed_success.png")
        print(" PASS: Admin successfully inspected uploaded bill and submitted approval!")
        
        print("\n ALL ADMIN BILL INSPECTION AND APPROVAL TESTS PASSED IN CHROME!")
        
    finally:
        driver.quit()

if __name__ == "__main__":
    test_admin_bill_viewer()
