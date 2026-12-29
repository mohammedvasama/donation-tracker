import time
import requests
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

BASE_URL = "http://127.0.0.1:8000"

def test_ngo_wallet_integration():
    print("==================================================================")
    print("         VALIDATING NGO METAMASK & ON-CHAIN FUNDS IN CHROME       ")
    print("==================================================================")

    # 1. Test API endpoint for linking wallet
    print("\n[STEP 1] Testing PUT /api/auth/user/{user_id}/wallet API...")
    test_wallet = "0x71C8401e2019b048F8641940C272974c4E94a852"
    r = requests.put(f"{BASE_URL}/api/auth/user/8/wallet", json={"wallet_address": test_wallet})
    print("API Response status:", r.status_code, r.json())
    assert r.status_code == 200
    assert r.json()["success"] is True

    # 2. Test in Chrome Browser
    print("\n[STEP 2] Testing NGO Dashboard in Chrome Browser...")
    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--window-size=1440,900")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")

    driver = webdriver.Chrome(options=options)
    wait = WebDriverWait(driver, 10)

    try:
        driver.get(f"{BASE_URL}/ngo-login")
        driver.execute_script("localStorage.setItem('dt_theme', 'light');")
        time.sleep(0.5)

        email_input = wait.until(EC.element_to_be_clickable((By.ID, "email")))
        email_input.click()
        email_input.clear()
        email_input.send_keys("ngo@test.com")

        pass_input = driver.find_element(By.ID, "password")
        pass_input.click()
        pass_input.clear()
        pass_input.send_keys("1234")

        submit_btn = driver.find_element(By.ID, "submitBtn")
        driver.execute_script("arguments[0].click();", submit_btn)

        wait.until(EC.url_to_be(f"{BASE_URL}/ngo"))
        time.sleep(1.5)

        # Check Navbar Connect MetaMask button
        nav_wallet_btn = driver.find_element(By.ID, "connectWalletBtn")
        assert nav_wallet_btn is not None
        print(" -> Found Navbar Connect MetaMask button:", nav_wallet_btn.text)

        # Check On-Page NGO Web3 Wallet Card
        page_wallet_btn = driver.find_element(By.ID, "pageConnectWalletBtn")
        assert page_wallet_btn is not None
        status_badge = driver.find_element(By.ID, "walletCardStatusBadge")
        print(" -> Found On-Page Connect MetaMask button:", page_wallet_btn.text)
        print(" -> Initial Wallet Status Badge:", status_badge.text)

        # Check Stats card for Wallet Balance
        stat_bal = driver.find_element(By.ID, "statWalletBalance")
        print(" -> Found Wallet Sepolia Balance Stat Card:", stat_bal.text)

        # Click the Connect MetaMask button
        driver.execute_script("arguments[0].click();", page_wallet_btn)
        time.sleep(0.8)

        toast = driver.find_element(By.ID, "toast")
        print(" -> Toast on clicking MetaMask button:", toast.text)
        assert len(toast.text) > 0

        # Simulate connected wallet in browser
        driver.execute_script(f"""
            handleAccountsChanged(['{test_wallet}']);
        """)
        time.sleep(1)

        # Check updated status badge and sync badge
        updated_badge = driver.find_element(By.ID, "walletCardStatusBadge").text
        sync_badge = driver.find_element(By.ID, "walletSyncBadge").text
        addr_disp = driver.find_element(By.ID, "walletAddressDisplay").text
        print(" -> After connection - Status:", updated_badge)
        print(" -> Sync Badge:", sync_badge)
        print(" -> Displayed Address:", addr_disp)
        assert "Connected" in updated_badge
        assert addr_disp.lower() == test_wallet.lower()

        driver.save_screenshot("C:/BlockChain/screenshot_ngo_metamask_connected.png")
        print(" Saved screenshot: screenshot_ngo_metamask_connected.png")

        # Test Campaign Modal with connected wallet
        launch_btn = driver.find_element(By.ID, "openNewCampaignBtn")
        driver.execute_script("arguments[0].click();", launch_btn)
        time.sleep(0.5)

        camp_wallet_val = driver.find_element(By.ID, "newCampWallet").get_attribute("value")
        print(" -> Campaign modal prefilled wallet:", camp_wallet_val)
        assert camp_wallet_val.lower() == test_wallet.lower()

        driver.save_screenshot("C:/BlockChain/screenshot_ngo_campaign_modal_wallet.png")
        print(" Saved screenshot: screenshot_ngo_campaign_modal_wallet.png")

        print("\n ALL NGO WALLET TESTS PASSED SUCCESSFULLY!")

    finally:
        driver.quit()

if __name__ == "__main__":
    test_ngo_wallet_integration()
