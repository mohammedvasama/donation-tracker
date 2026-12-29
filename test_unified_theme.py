import time
import os
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

def test_unified_theme():
    chrome_options = Options()
    chrome_options.add_argument("--headless=new")
    chrome_options.add_argument("--window-size=1400,900")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    
    driver = webdriver.Chrome(options=chrome_options)
    wait = WebDriverWait(driver, 10)
    
    try:
        # 1. Test Donor Flow
        print("Testing Donor Page...")
        driver.get("http://127.0.0.1:8000/donor-login")
        wait.until(EC.presence_of_element_located((By.ID, "email"))).send_keys("donor@test.com")
        driver.find_element(By.ID, "password").send_keys("1234")
        driver.find_element(By.ID, "submitBtn").click()
        
        wait.until(EC.url_to_be("http://127.0.0.1:8000/donor"))
        time.sleep(2) # wait for API data to render
        driver.save_screenshot("C:/BlockChain/screenshot_donor_unified.png")
        print("Donor screenshot saved.")
        
        # Verify title & brand
        assert "Donation Tracker" in driver.title
        body_class = driver.find_element(By.TAG_NAME, "body").get_attribute("class")
        assert "bg-[#f0f2f5]" in body_class
        print("Donor page verified successfully.")
        
        # 2. Test NGO Flow
        print("Testing NGO Page...")
        driver.get("http://127.0.0.1:8000/ngo-login")
        time.sleep(1)
        email_el = wait.until(EC.presence_of_element_located((By.ID, "email")))
        email_el.clear()
        email_el.send_keys("ngo@test.com")
        pwd_el = driver.find_element(By.ID, "password")
        pwd_el.clear()
        pwd_el.send_keys("1234")
        driver.find_element(By.ID, "submitBtn").click()
        
        try:
            wait.until(EC.url_to_be("http://127.0.0.1:8000/ngo"))
        except Exception as e:
            alert = driver.find_element(By.ID, "alertBox").text
            print(f"NGO login failed. Current URL: {driver.current_url}. Alert text: {alert}")
            raise e
        time.sleep(2)
        driver.save_screenshot("C:/BlockChain/screenshot_ngo_unified.png")
        print("NGO screenshot saved.")
        
        assert "Donation Tracker" in driver.title
        body_class = driver.find_element(By.TAG_NAME, "body").get_attribute("class")
        assert "bg-[#f0f2f5]" in body_class
        print("NGO page verified successfully.")
        
        # 3. Test Admin Flow
        print("Testing Admin Page...")
        driver.get("http://127.0.0.1:8000/admin-login")
        wait.until(EC.presence_of_element_located((By.ID, "email"))).send_keys("admin@test.com")
        driver.find_element(By.ID, "password").send_keys("1234")
        driver.find_element(By.ID, "submitBtn").click()
        
        wait.until(EC.url_to_be("http://127.0.0.1:8000/admin"))
        time.sleep(2)
        driver.save_screenshot("C:/BlockChain/screenshot_admin_unified.png")
        print("Admin screenshot saved.")
        
        assert "Donation Tracker" in driver.title
        body_class = driver.find_element(By.TAG_NAME, "body").get_attribute("class")
        assert "bg-[#f0f2f5]" in body_class
        
        # Check Donor & NGO directories exist
        donor_table = driver.find_element(By.ID, "donorsTableBody")
        ngo_table = driver.find_element(By.ID, "ngosTableBody")
        assert donor_table is not None
        assert ngo_table is not None
        print("Admin page verified successfully: Donors & NGOs directories loaded.")
        
        print("\nALL PAGES VERIFIED WITH UNIFIED THEME!")
        
    finally:
        driver.quit()

if __name__ == "__main__":
    test_unified_theme()
