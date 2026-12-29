import time
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

BASE_URL = "http://127.0.0.1:8000"

def test_donation_checksum_fix():
    print("==================================================================")
    print("      VALIDATING DONATION ADDRESS CHECKSUM FIX IN CHROME          ")
    print("==================================================================")

    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--window-size=1440,900")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")

    driver = webdriver.Chrome(options=options)
    wait = WebDriverWait(driver, 10)

    try:
        # Step 1: Login as Donor
        print("\n[STEP 1] Logging into Donor Dashboard...")
        driver.get(f"{BASE_URL}/donor-login")
        driver.execute_script("localStorage.setItem('dt_theme', 'light');")
        time.sleep(0.5)

        email_input = wait.until(EC.element_to_be_clickable((By.ID, "email")))
        email_input.click()
        email_input.clear()
        email_input.send_keys("donor@test.com")

        pass_input = driver.find_element(By.ID, "password")
        pass_input.click()
        pass_input.clear()
        pass_input.send_keys("1234")

        submit_btn = driver.find_element(By.ID, "submitBtn")
        driver.execute_script("arguments[0].click();", submit_btn)

        wait.until(EC.url_to_be(f"{BASE_URL}/donor"))
        time.sleep(1.5)
        print(" -> Successfully loaded /donor")

        # Step 2: Test Ethers Address Normalization directly in the page's JS runtime
        print("\n[STEP 2] Testing Ethers Address Normalization on the problem address...")
        problem_addr = "0x71C836066B324DeD011f01F0bF73e5B054Af8e05"
        
        js_result = driver.execute_script(f"""
            const badAddr = "{problem_addr}";
            let rawEthersError = null;
            try {{
                ethers.utils.getAddress(badAddr);
            }} catch (e) {{
                rawEthersError = e.message;
            }}

            // Test our fix: lowercase first, then getAddress
            let fixedAddr = null;
            let fixError = null;
            try {{
                fixedAddr = ethers.utils.getAddress(badAddr.toLowerCase());
            }} catch (e) {{
                fixError = e.message;
            }}

            return {{
                rawEthersError: rawEthersError,
                fixedAddr: fixedAddr,
                fixError: fixError
            }};
        """)

        print(" -> Raw Ethers Error with bad checksum:", js_result["rawEthersError"])
        assert "bad address checksum" in js_result["rawEthersError"], "Raw address should have thrown bad address checksum"
        print(" -> Fixed Address using getAddress(badAddr.toLowerCase()):", js_result["fixedAddr"])
        assert js_result["fixError"] is None, f"Fix should not error: {js_result['fixError']}"
        assert js_result["fixedAddr"] is not None
        print(" PASS: Address normalization converts bad mixed-case address into valid EIP-55 checksum cleanly!")

        # Step 3: Open Donation Modal on the Clean Water campaign
        print("\n[STEP 3] Opening Donation Modal...")
        wait.until(EC.presence_of_element_located((By.XPATH, "//button[contains(., 'Donate Sepolia ETH')]")))
        donate_btn = driver.find_element(By.XPATH, "//button[contains(., 'Donate Sepolia ETH')]")
        driver.execute_script("arguments[0].click();", donate_btn)
        time.sleep(1)

        modal = driver.find_element(By.ID, "donationModal")
        assert "hidden" not in modal.get_attribute("class")
        
        modal_addr = driver.find_element(By.ID, "modalWalletAddress").text
        print(" -> Displayed Recipient Address in modal:", modal_addr)
        assert len(modal_addr) == 42, "Recipient address must be 42 characters"
        assert modal_addr.startswith("0x")

        # Step 4: Verify clicking send donation doesn't fail on checksum
        print("\n[STEP 4] Testing donation send button behavior...")
        driver.find_element(By.ID, "donationAmount").clear()
        driver.find_element(By.ID, "donationAmount").send_keys("0.05")

        send_btn = driver.find_element(By.ID, "sendDonationBtn")
        driver.execute_script("arguments[0].click();", send_btn)
        time.sleep(1)

        # Check toast or error message in modal
        status_text = driver.find_element(By.ID, "modalTxStatusText").text
        print(" -> Transaction Status Text:", status_text)
        # Without MetaMask extension installed in headless chrome, it catches window.ethereum error, but NOT "bad address checksum"
        assert "bad address checksum" not in status_text.lower(), "Should NOT throw bad address checksum error!"

        screenshot_path = "C:/Users/moham/.gemini/antigravity/brain/0b7ca7c9-fc84-4826-a688-3283e9154e03/screenshot_donation_checksum_fixed.png"
        driver.save_screenshot(screenshot_path)
        print(" Saved screenshot to:", screenshot_path)

        print("\n ALL CHROME DONATION TESTS PASSED SUCCESSFULLY!")

    finally:
        driver.quit()

if __name__ == "__main__":
    test_donation_checksum_fix()
