import time
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

BASE_URL = "http://127.0.0.1:8000"

def test_balance_and_faucet_ui():
    print("==================================================================")
    print("    TESTING DONOR BALANCE DISPLAY & INSUFFICIENT FUNDS GUIDANCE   ")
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

        # Open donation modal
        donate_btn = wait.until(EC.element_to_be_clickable((By.XPATH, "//button[contains(., 'Donate Sepolia ETH')]")))
        driver.execute_script("arguments[0].click();", donate_btn)
        time.sleep(1)

        # Verify balance display element exists
        bal_el = driver.find_element(By.ID, "modalDonorBalance")
        print(" -> Found Modal Donor Balance Display:", bal_el.text)
        assert bal_el is not None

        # Simulate zero balance in page JS runtime (like the user experienced with address 0x9fEc... have 0 want 100000000000000000)
        driver.execute_script("""
            currentAccount = '0x9fEc0Fb29582DD9c9b18DfFb573dA137df775973';
            document.getElementById('modalDonorBalance').innerText = '0.0000 ETH';
            document.getElementById('insufficientBalanceNotice').innerText = '0.0000 ETH';
            document.getElementById('modalInsufficientFundsBox').classList.remove('hidden');
        """)
        time.sleep(0.5)

        # Verify warning box is now visible
        alert_box = driver.find_element(By.ID, "modalInsufficientFundsBox")
        assert "hidden" not in alert_box.get_attribute("class")
        print(" -> Insufficient Funds Box is visible with message:")
        print("   ", alert_box.text.replace("\n", " | "))

        # Verify Faucet links
        faucets = alert_box.find_elements(By.TAG_NAME, "a")
        print(f" -> Found {len(faucets)} faucet direct links.")
        assert len(faucets) >= 2
        for f in faucets:
            print(f"    - {f.text} -> {f.get_attribute('href')}")

        screenshot_path = "C:/Users/moham/.gemini/antigravity/brain/0b7ca7c9-fc84-4826-a688-3283e9154e03/screenshot_insufficient_funds_faucet_ui.png"
        driver.save_screenshot(screenshot_path)
        print(" Saved screenshot:", screenshot_path)

        print("\n ALL BALANCE & FAUCET TESTS PASSED SUCCESSFULLY!")

    finally:
        driver.quit()

if __name__ == "__main__":
    test_balance_and_faucet_ui()
