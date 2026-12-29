import time
import os
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

def test_admin():
    print("==================================================================")
    print("    TESTING DONATION TRACKER ADMIN FEATURES IN CHROME            ")
    print("==================================================================")

    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--window-size=1400,900")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")

    driver = webdriver.Chrome(options=options)
    wait = WebDriverWait(driver, 10)

    try:
        # Step 1: Login as Admin
        print("\n[STEP 1] Navigating to http://localhost:8000/admin-login...")
        driver.get("http://localhost:8000/admin-login")
        time.sleep(0.5)

        driver.find_element(By.ID, "email").send_keys("admin@test.com")
        driver.find_element(By.ID, "password").send_keys("1234")
        driver.find_element(By.ID, "submitBtn").click()

        wait.until(lambda d: "/admin" in d.current_url and "/admin-login" not in d.current_url)
        print(" PASS: Successfully authenticated and redirected to /admin.")

        time.sleep(1)

        # Step 2: Verify Title and Brand
        title = driver.title
        print(f" -> Page title: '{title}'")
        assert "Donation Tracker" in title, f"Expected 'Donation Tracker' in title, got: {title}"
        print(" PASS: Title correctly branded as 'Donation Tracker'.")

        # Step 3: Test Donors Directory with Names & Keep/Ban
        print("\n[STEP 2] Testing Donors Directory (Names & Ban/Keep Toggle)...")
        wait.until(EC.visibility_of_element_located((By.ID, "donorsTableBody")))
        donor_rows = driver.find_elements(By.CSS_SELECTOR, "#donorsTableBody > tr")
        print(f" -> Found {len(donor_rows)} donor(s) listed.")
        assert len(donor_rows) >= 1, "At least one donor should be displayed in directory"

        donor_names = [r.find_element(By.CSS_SELECTOR, "td:nth-child(1)").text for r in donor_rows]
        print(f" -> Donor Names found: {donor_names}")

        # Save Screenshot of Donors Directory
        driver.save_screenshot(os.path.abspath("screenshot_admin_donors.png"))
        print(" -> Saved screenshot_admin_donors.png")

        # Click Ban on first donor
        ban_btn = donor_rows[0].find_element(By.XPATH, ".//button[contains(., 'Ban')]")
        driver.execute_script("arguments[0].click();", ban_btn)
        time.sleep(1)

        # Verify status is now Banned
        updated_donor_rows = driver.find_elements(By.CSS_SELECTOR, "#donorsTableBody > tr")
        first_row_text = updated_donor_rows[0].text
        print(f" -> First donor row status: {first_row_text}")
        assert "Banned" in first_row_text, "Donor should be marked as Banned"
        assert "Keep / Unban" in first_row_text, "Button should update to 'Keep / Unban'"
        print(" PASS: Donor successfully banned!")

        # Unban / Keep donor
        unban_btn = updated_donor_rows[0].find_element(By.XPATH, ".//button[contains(., 'Keep / Unban')]")
        driver.execute_script("arguments[0].click();", unban_btn)
        time.sleep(1)

        restored_donor_rows = driver.find_elements(By.CSS_SELECTOR, "#donorsTableBody > tr")
        assert "Active" in restored_donor_rows[0].text, "Donor should be restored to Active"
        print(" PASS: Donor successfully kept/unbanned and restored to Active status!")

        # Step 4: Test NGOs Directory with Names & Keep/Ban
        print("\n[STEP 3] Testing NGOs Directory (Names & Ban/Keep Toggle)...")
        tab_ngos = driver.find_element(By.ID, "tabBtn-ngos")
        driver.execute_script("arguments[0].click();", tab_ngos)
        time.sleep(1)

        wait.until(EC.visibility_of_element_located((By.ID, "section-ngos")))
        ngo_rows = driver.find_elements(By.CSS_SELECTOR, "#ngosTableBody > tr")
        print(f" -> Found {len(ngo_rows)} NGO(s) listed.")
        assert len(ngo_rows) >= 1, "At least one NGO should be displayed in directory"

        ngo_names = [r.find_element(By.CSS_SELECTOR, "td:nth-child(1)").text for r in ngo_rows]
        print(f" -> NGO Names found: {ngo_names}")

        # Save Screenshot of NGOs Directory
        driver.save_screenshot(os.path.abspath("screenshot_admin_ngos.png"))
        print(" -> Saved screenshot_admin_ngos.png")

        # Click Ban on first NGO
        ngo_ban_btn = ngo_rows[0].find_element(By.XPATH, ".//button[contains(., 'Ban')]")
        driver.execute_script("arguments[0].click();", ngo_ban_btn)
        time.sleep(1)

        updated_ngo_rows = driver.find_elements(By.CSS_SELECTOR, "#ngosTableBody > tr")
        print(f" -> NGO row status after ban: {updated_ngo_rows[0].text}")
        assert "Banned" in updated_ngo_rows[0].text, "NGO should be marked as Banned"
        print(" PASS: NGO successfully banned!")

        # Unban / Keep NGO
        ngo_unban_btn = updated_ngo_rows[0].find_element(By.XPATH, ".//button[contains(., 'Keep / Unban')]")
        driver.execute_script("arguments[0].click();", ngo_unban_btn)
        time.sleep(1)

        restored_ngo_rows = driver.find_elements(By.CSS_SELECTOR, "#ngosTableBody > tr")
        assert "Active" in restored_ngo_rows[0].text, "NGO should be restored to Active"
        print(" PASS: NGO successfully kept/unbanned and restored to Active status!")

        print("\n==================================================================")
        print("    ALL DONATION TRACKER ADMIN FEATURES PASSED WITH 100%!        ")
        print("==================================================================")

    finally:
        driver.quit()

if __name__ == "__main__":
    test_admin()
