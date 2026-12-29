import time
import os
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

BASE_URL = "http://127.0.0.1:8000"

def test_donor_and_admin_in_chrome():
    print("==================================================================")
    print("      VALIDATING DONOR METAMASK & ADMIN REJECTED BILLS IN CHROME ")
    print("==================================================================")

    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--window-size=1440,900")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")

    driver = webdriver.Chrome(options=options)
    wait = WebDriverWait(driver, 10)

    try:
        # =====================================================================
        # 1. TEST DONOR PAGE METAMASK CONNECTION BUTTON
        # =====================================================================
        print("\n[TEST 1] Testing Donor Dashboard & MetaMask Connection Button...")
        driver.get(f"{BASE_URL}/donor-login")
        driver.execute_script("localStorage.setItem('dt_theme', 'light');")
        wait.until(EC.presence_of_element_located((By.ID, "email"))).send_keys("donor@test.com")
        driver.find_element(By.ID, "password").send_keys("1234")
        driver.find_element(By.ID, "submitBtn").click()

        wait.until(EC.url_to_be(f"{BASE_URL}/donor"))
        time.sleep(1.5)

        # Verify Navbar MetaMask button exists
        nav_wallet_btn = driver.find_element(By.ID, "connectWalletBtn")
        assert nav_wallet_btn is not None
        print(" -> Found Navbar Connect MetaMask button:", nav_wallet_btn.text)

        # Verify Dedicated On-Page MetaMask Connection Card & Button
        page_wallet_btn = driver.find_element(By.ID, "pageConnectWalletBtn")
        assert page_wallet_btn is not None
        status_badge = driver.find_element(By.ID, "walletCardStatusBadge")
        print(" -> Found Page Connect MetaMask button:", page_wallet_btn.text)
        print(" -> Initial Wallet Status Badge:", status_badge.text)

        # Click the page MetaMask button
        driver.execute_script("arguments[0].click();", page_wallet_btn)
        time.sleep(1)

        # Check toast or prompt notification
        toast = driver.find_element(By.ID, "toast")
        print(" -> Toast on clicking MetaMask button:", toast.text)
        assert len(toast.text) > 0, "Toast message should notify user of MetaMask prompt status"

        driver.save_screenshot("C:/BlockChain/screenshot_donor_metamask_button.png")
        print(" Saved: screenshot_donor_metamask_button.png")
        print(" PASS: Donor Page MetaMask connection button verified successfully.")

        # =====================================================================
        # 2. TEST ADMIN REJECTED BILLS FEATURE
        # =====================================================================
        print("\n[TEST 2] Testing Admin Page Rejected Bills Tab & Inspection...")
        driver.get(f"{BASE_URL}/admin-login")
        driver.execute_script("localStorage.clear(); sessionStorage.clear();")
        time.sleep(1)

        email_input = wait.until(EC.element_to_be_clickable((By.ID, "email")))
        email_input.click()
        email_input.clear()
        email_input.send_keys("admin@test.com")

        pass_input = driver.find_element(By.ID, "password")
        pass_input.click()
        pass_input.clear()
        pass_input.send_keys("1234")

        submit_btn = driver.find_element(By.ID, "submitBtn")
        driver.execute_script("arguments[0].click();", submit_btn)

        wait.until(EC.url_to_be(f"{BASE_URL}/admin"))
        time.sleep(2)

        # Verify Rejected Bills Stat Card
        stat_rejected = driver.find_element(By.ID, "statRejectedExpenses").text
        print(" -> Stat Card 'Rejected Bills' count:", stat_rejected)
        assert int(stat_rejected) > 0, "Rejected bills count should be greater than 0"

        # Verify Dedicated 'Rejected Bills' Tab Button
        tab_btn = driver.find_element(By.ID, "tabBtn-rejected")
        tab_count = driver.find_element(By.ID, "tabCountRejected").text
        print(f" -> Found 'Rejected Bills' Tab (Badge: {tab_count})")
        assert int(tab_count) > 0

        # Click 'Rejected Bills' Tab
        driver.execute_script("arguments[0].click();", tab_btn)
        time.sleep(1)

        # Verify section-rejected is visible
        sec_rejected = driver.find_element(By.ID, "section-rejected")
        assert "hidden" not in sec_rejected.get_attribute("class")

        # Verify table rendered rows
        rows = driver.find_elements(By.CSS_SELECTOR, "#rejectedTableBody tr")
        print(f" -> Rendered {len(rows)} rejected bill rows in table.")
        assert len(rows) > 0

        driver.save_screenshot("C:/BlockChain/screenshot_admin_rejected_tab.png")
        print(" Saved: screenshot_admin_rejected_tab.png")

        # Click 'Inspect' on the first rejected bill
        print(" -> Clicking 'Inspect' on first rejected bill...")
        inspect_btn = driver.find_element(By.CSS_SELECTOR, "#rejectedTableBody button")
        driver.execute_script("arguments[0].click();", inspect_btn)
        time.sleep(1.5)

        # Verify Modal is visible
        modal = driver.find_element(By.ID, "adminBillModal")
        assert "hidden" not in modal.get_attribute("class")

        claimed_amount = driver.find_element(By.ID, "modalClaimedAmount").text
        risk_score = driver.find_element(By.ID, "modalRiskScore").text
        filename = driver.find_element(By.ID, "modalFilename").text
        print(f" -> Modal opened for rejected bill!")
        print(f"    Amount: {claimed_amount} | Risk Score: {risk_score} | File: {filename}")

        driver.save_screenshot("C:/BlockChain/screenshot_admin_inspect_rejected_modal.png")
        print(" Saved: screenshot_admin_inspect_rejected_modal.png")
        print(" PASS: Admin successfully viewed rejected bills list and inspected bill document.")

        print("\n ALL CHROME TESTS PASSED SUCCESSFULLY!")

    finally:
        driver.quit()

if __name__ == "__main__":
    test_donor_and_admin_in_chrome()
