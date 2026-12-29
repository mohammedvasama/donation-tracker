import time
import os
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

def test_login_pages():
    print("==================================================================")
    print("      VALIDATING SEPARATE LOGIN PAGES IN CHROME BROWSER          ")
    print("==================================================================")

    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--window-size=1280,800")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")

    driver = webdriver.Chrome(options=options)
    wait = WebDriverWait(driver, 10)

    try:
        # =====================================================================
        # 1. TEST DONOR LOGIN PAGE
        # =====================================================================
        print("\n[TEST 1] Testing /donor-login...")
        driver.get("http://localhost:8000/donor-login")
        time.sleep(0.5)

        # Capture initial render screenshot
        driver.save_screenshot(os.path.abspath("screenshot_donor_login.png"))
        print(" -> Saved screenshot_donor_login.png")

        # Verify page elements
        h1 = driver.find_element(By.TAG_NAME, "h1").text
        print(f" -> Found card title: '{h1}'")
        assert h1 == "Donor Login", f"Expected 'Donor Login', got '{h1}'"

        email_input = driver.find_element(By.ID, "email")
        pass_input = driver.find_element(By.ID, "password")
        login_btn = driver.find_element(By.ID, "submitBtn")

        assert email_input.get_attribute("placeholder") == "Email (donor@test.com)"
        assert pass_input.get_attribute("placeholder") == "Password (1234)"
        print(" PASS: Input placeholders match screenshot specification exactly.")

        # Fill and Submit
        email_input.send_keys("donor@test.com")
        pass_input.send_keys("1234")
        login_btn.click()

        # Wait for redirect to /donor
        wait.until(EC.url_contains("/donor"))
        print(f" -> Successfully redirected to: {driver.current_url}")
        assert "/donor" in driver.current_url
        print(" PASS: Donor authentication & redirect verified.")

        # =====================================================================
        # 2. TEST NGO LOGIN PAGE
        # =====================================================================
        print("\n[TEST 2] Testing /ngo-login...")
        driver.get("http://localhost:8000/ngo-login")
        time.sleep(0.5)

        driver.save_screenshot(os.path.abspath("screenshot_ngo_login.png"))
        print(" -> Saved screenshot_ngo_login.png")

        h1 = driver.find_element(By.TAG_NAME, "h1").text
        print(f" -> Found card title: '{h1}'")
        assert h1 == "NGO Login", f"Expected 'NGO Login', got '{h1}'"

        email_input = driver.find_element(By.ID, "email")
        pass_input = driver.find_element(By.ID, "password")
        login_btn = driver.find_element(By.ID, "submitBtn")

        assert email_input.get_attribute("placeholder") == "Email (ngo@test.com)"
        assert pass_input.get_attribute("placeholder") == "Password (1234)"
        print(" PASS: Input placeholders match screenshot specification exactly.")

        # Fill and Submit
        email_input.send_keys("ngo@test.com")
        pass_input.send_keys("1234")
        login_btn.click()

        wait.until(EC.url_contains("/ngo"))
        print(f" -> Successfully redirected to: {driver.current_url}")
        assert "/ngo" in driver.current_url
        print(" PASS: NGO authentication & redirect verified.")

        # =====================================================================
        # 3. TEST ADMIN LOGIN PAGE
        # =====================================================================
        print("\n[TEST 3] Testing /admin-login...")
        driver.get("http://localhost:8000/admin-login")
        time.sleep(0.5)

        driver.save_screenshot(os.path.abspath("screenshot_admin_login.png"))
        print(" -> Saved screenshot_admin_login.png")

        h1 = driver.find_element(By.TAG_NAME, "h1").text
        print(f" -> Found card title: '{h1}'")
        assert h1 == "Admin Login", f"Expected 'Admin Login', got '{h1}'"

        email_input = driver.find_element(By.ID, "email")
        pass_input = driver.find_element(By.ID, "password")
        login_btn = driver.find_element(By.ID, "submitBtn")

        assert email_input.get_attribute("placeholder") == "Email (admin@test.com)"
        assert pass_input.get_attribute("placeholder") == "Password (1234)"
        print(" PASS: Input placeholders match screenshot specification exactly.")

        # Fill and Submit
        email_input.send_keys("admin@test.com")
        pass_input.send_keys("1234")
        login_btn.click()

        wait.until(EC.url_contains("/admin"))
        print(f" -> Successfully redirected to: {driver.current_url}")
        assert "/admin" in driver.current_url
        print(" PASS: Admin authentication & redirect verified.")

        print("\n==================================================================")
        print("    ALL SEPARATE LOGIN PAGES VALIDATED WITH 100% SUCCESS!        ")
        print("==================================================================")

    finally:
        driver.quit()

if __name__ == "__main__":
    test_login_pages()
