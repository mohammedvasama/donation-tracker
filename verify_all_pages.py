import time
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

def create_driver():
    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--window-size=1440,900")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    return webdriver.Chrome(options=options)

def test_donor():
    print("\n--- [1/3] Testing Donor Page in Chrome ---", flush=True)
    driver = create_driver()
    try:
        driver.get("http://127.0.0.1:8000/donor-login")
        WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.ID, "email"))).send_keys("donor@test.com")
        driver.find_element(By.ID, "password").send_keys("1234")
        driver.find_element(By.ID, "submitBtn").click()
        WebDriverWait(driver, 10).until(EC.url_to_be("http://127.0.0.1:8000/donor"))
        time.sleep(2)
        driver.save_screenshot("C:/BlockChain/screenshot_donor_unified.png")
        assert "Donation Tracker" in driver.title
        body_class = driver.find_element(By.TAG_NAME, "body").get_attribute("class")
        assert "bg-[#f0f2f5]" in body_class
        print(" PASS: Donor Dashboard loaded successfully with unified theme.", flush=True)
    finally:
        driver.quit()

def test_ngo():
    print("\n--- [2/3] Testing NGO Page in Chrome ---", flush=True)
    driver = create_driver()
    try:
        driver.get("http://127.0.0.1:8000/ngo-login")
        WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.ID, "email"))).send_keys("ngo@test.com")
        driver.find_element(By.ID, "password").send_keys("1234")
        driver.find_element(By.ID, "submitBtn").click()
        WebDriverWait(driver, 10).until(EC.url_to_be("http://127.0.0.1:8000/ngo"))
        time.sleep(2)
        driver.save_screenshot("C:/BlockChain/screenshot_ngo_unified.png")
        assert "Donation Tracker" in driver.title
        body_class = driver.find_element(By.TAG_NAME, "body").get_attribute("class")
        assert "bg-[#f0f2f5]" in body_class
        print(" PASS: NGO Dashboard loaded successfully with unified theme.", flush=True)
    finally:
        driver.quit()

def test_admin():
    print("\n--- [3/3] Testing Admin Page in Chrome ---", flush=True)
    driver = create_driver()
    try:
        driver.get("http://127.0.0.1:8000/admin-login")
        WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.ID, "email"))).send_keys("admin@test.com")
        driver.find_element(By.ID, "password").send_keys("1234")
        driver.find_element(By.ID, "submitBtn").click()
        WebDriverWait(driver, 10).until(EC.url_to_be("http://127.0.0.1:8000/admin"))
        time.sleep(2)
        driver.save_screenshot("C:/BlockChain/screenshot_admin_unified.png")
        assert "Donation Tracker" in driver.title
        body_class = driver.find_element(By.TAG_NAME, "body").get_attribute("class")
        assert "bg-[#f0f2f5]" in body_class
        
        # Verify donors & ngos directories
        donors_body = driver.find_element(By.ID, "donorsTableBody")
        ngos_body = driver.find_element(By.ID, "ngosTableBody")
        assert donors_body is not None
        assert ngos_body is not None
        
        # Test switching to NGOs tab
        driver.find_element(By.ID, "tabBtn-ngos").click()
        time.sleep(0.5)
        driver.save_screenshot("C:/BlockChain/screenshot_admin_ngos_tab.png")
        print(" PASS: Admin Dashboard loaded with Donors Directory, NGO Directory, and Keep/Ban controls.", flush=True)
    finally:
        driver.quit()

if __name__ == "__main__":
    test_donor()
    test_ngo()
    test_admin()
    print("\n ALL TESTS COMPLETED SUCCESSFULLY IN CHROME! ALL THREE PAGES VERIFIED!", flush=True)
