import time
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

BASE_URL = "http://127.0.0.1:8000"

def test_sepolia_balance_resolution():
    print("==================================================================")
    print("      VALIDATING SEPOLIA RPC BALANCE RESOLUTION IN CHROME         ")
    print("==================================================================")

    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--window-size=1440,900")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")

    driver = webdriver.Chrome(options=options)
    wait = WebDriverWait(driver, 10)

    try:
        driver.get(f"{BASE_URL}/donor-login")
        driver.execute_script("localStorage.setItem('dt_theme', 'light');")
        time.sleep(0.5)

        email = wait.until(EC.element_to_be_clickable((By.ID, "email")))
        email.click()
        email.send_keys("donor@test.com")
        password = driver.find_element(By.ID, "password")
        password.click()
        password.send_keys("1234")
        driver.find_element(By.ID, "submitBtn").click()

        wait.until(EC.url_to_be(f"{BASE_URL}/donor"))
        time.sleep(1.5)

        # Set user's actual account from the screenshot
        test_account = "0x9fEc0Fb29582DD9c9b18DfFb573dA137df775973"
        
        # Open donation modal
        donate_btn = wait.until(EC.element_to_be_clickable((By.XPATH, "//button[contains(., 'Donate Sepolia ETH')]")))
        driver.execute_script("arguments[0].click();", donate_btn)
        time.sleep(1)

        # Execute balance update with test account (simulating Sepolia resolution)
        print("\n[STEP 1] Testing live balance resolution for:", test_account)
        driver.execute_script(f"""
            currentAccount = '{test_account}';
            document.getElementById('donationAmount').value = '0.0001';
            updateModalDonorBalance();
        """)
        
        # Wait up to 5 seconds for Sepolia RPC fetch to complete
        time.sleep(3.5)

        bal_text = driver.find_element(By.ID, "modalDonorBalance").text
        print(" -> Resolved Sepolia Balance on UI:", bal_text)
        assert "0.06" in bal_text, f"Expected 0.0600 ETH, got: {bal_text}"

        alert_box = driver.find_element(By.ID, "modalInsufficientFundsBox")
        is_hidden = "hidden" in alert_box.get_attribute("class")
        print(" -> Insufficient Funds Alert Hidden:", is_hidden)
        assert is_hidden is True, "Insufficient funds alert should NOT be visible when user has 0.06 ETH and donates 0.0001 ETH"

        screenshot_path = "C:/Users/moham/.gemini/antigravity/brain/0b7ca7c9-fc84-4826-a688-3283e9154e03/screenshot_sepolia_balance_resolved.png"
        driver.save_screenshot(screenshot_path)
        print(" Saved screenshot to:", screenshot_path)

        print("\n SEPOLIA BALANCE TEST PASSED WITH 100% SUCCESS!")

    finally:
        driver.quit()

if __name__ == "__main__":
    test_sepolia_balance_resolution()
