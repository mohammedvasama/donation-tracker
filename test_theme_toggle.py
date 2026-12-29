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

def test_theme_toggle_donor():
    print("\n[TEST 1] Testing Light/Dark Theme toggle on Donor Dashboard...", flush=True)
    driver = create_driver()
    try:
        driver.get("http://127.0.0.1:8000/donor-login")
        driver.execute_script("localStorage.setItem('dt_theme', 'light');")
        WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.ID, "email"))).send_keys("donor@test.com")
        driver.find_element(By.ID, "password").send_keys("1234")
        driver.find_element(By.ID, "submitBtn").click()
        WebDriverWait(driver, 10).until(EC.url_to_be("http://127.0.0.1:8000/donor"))
        time.sleep(1.5)
        
        # 1. Verify initial Light mode
        is_dark = driver.execute_script("return document.documentElement.classList.contains('dark');")
        assert not is_dark, "Initial theme should be light mode"
        driver.save_screenshot("C:/BlockChain/screenshot_donor_light.png")
        print(" Saved: screenshot_donor_light.png", flush=True)
        
        # 2. Click Theme Toggle button -> Switch to Dark Mode
        toggle_btn = driver.find_element(By.CSS_SELECTOR, ".theme-toggle-btn")
        driver.execute_script("arguments[0].click();", toggle_btn)
        time.sleep(1)
        
        is_dark = driver.execute_script("return document.documentElement.classList.contains('dark');")
        assert is_dark, "Theme should now be dark mode"
        label_text = driver.find_element(By.CSS_SELECTOR, ".theme-toggle-label").text
        assert label_text == "Light", f"Expected toggle label 'Light', got '{label_text}'"
        driver.save_screenshot("C:/BlockChain/screenshot_donor_dark.png")
        print(" Saved: screenshot_donor_dark.png (Dark Mode active!)", flush=True)
        
        # 3. Click again -> Switch back to Light Mode
        driver.execute_script("arguments[0].click();", toggle_btn)
        time.sleep(0.5)
        is_dark = driver.execute_script("return document.documentElement.classList.contains('dark');")
        assert not is_dark, "Theme should toggle back to light mode"
        print(" PASS: Donor dashboard successfully toggled between Light and Dark mode.", flush=True)
    finally:
        driver.quit()

def test_theme_toggle_ngo():
    print("\n[TEST 2] Testing Light/Dark Theme toggle on NGO Dashboard...", flush=True)
    driver = create_driver()
    try:
        driver.get("http://127.0.0.1:8000/ngo-login")
        driver.execute_script("localStorage.setItem('dt_theme', 'light');")
        WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.ID, "email"))).send_keys("ngo@test.com")
        driver.find_element(By.ID, "password").send_keys("1234")
        driver.find_element(By.ID, "submitBtn").click()
        WebDriverWait(driver, 10).until(EC.url_to_be("http://127.0.0.1:8000/ngo"))
        time.sleep(1.5)
        
        # Capture light screenshot
        driver.save_screenshot("C:/BlockChain/screenshot_ngo_light.png")
        print(" Saved: screenshot_ngo_light.png", flush=True)
        
        # Click Toggle button -> Dark Mode
        toggle_btn = driver.find_element(By.CSS_SELECTOR, ".theme-toggle-btn")
        driver.execute_script("arguments[0].click();", toggle_btn)
        time.sleep(1)
        
        is_dark = driver.execute_script("return document.documentElement.classList.contains('dark');")
        assert is_dark, "NGO theme should now be dark mode"
        driver.save_screenshot("C:/BlockChain/screenshot_ngo_dark.png")
        print(" Saved: screenshot_ngo_dark.png (Dark Mode active!)", flush=True)
        print(" PASS: NGO dashboard successfully toggled between Light and Dark mode.", flush=True)
    finally:
        driver.quit()

def test_theme_toggle_admin():
    print("\n[TEST 3] Testing Light/Dark Theme toggle on Admin Dashboard...", flush=True)
    driver = create_driver()
    try:
        driver.get("http://127.0.0.1:8000/admin-login")
        driver.execute_script("localStorage.setItem('dt_theme', 'light');")
        WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.ID, "email"))).send_keys("admin@test.com")
        driver.find_element(By.ID, "password").send_keys("1234")
        driver.find_element(By.ID, "submitBtn").click()
        WebDriverWait(driver, 10).until(EC.url_to_be("http://127.0.0.1:8000/admin"))
        time.sleep(1.5)
        
        # Capture light screenshot
        driver.save_screenshot("C:/BlockChain/screenshot_admin_light.png")
        print(" Saved: screenshot_admin_light.png", flush=True)
        
        # Click Toggle button -> Dark Mode
        toggle_btn = driver.find_element(By.CSS_SELECTOR, ".theme-toggle-btn")
        driver.execute_script("arguments[0].click();", toggle_btn)
        time.sleep(1)
        
        is_dark = driver.execute_script("return document.documentElement.classList.contains('dark');")
        assert is_dark, "Admin theme should now be dark mode"
        driver.save_screenshot("C:/BlockChain/screenshot_admin_dark.png")
        print(" Saved: screenshot_admin_dark.png (Dark Mode active!)", flush=True)
        
        # Switch to NGOs tab in Dark Mode
        driver.find_element(By.ID, "tabBtn-ngos").click()
        time.sleep(0.5)
        driver.save_screenshot("C:/BlockChain/screenshot_admin_dark_ngos.png")
        print(" Saved: screenshot_admin_dark_ngos.png", flush=True)
        
        print(" PASS: Admin dashboard successfully toggled between Light and Dark mode.", flush=True)
    finally:
        driver.quit()

def test_theme_toggle_gateway():
    print("\n[TEST 4] Testing Light/Dark Theme toggle on Portal Gateway...", flush=True)
    driver = create_driver()
    try:
        driver.get("http://127.0.0.1:8000/")
        driver.execute_script("localStorage.setItem('dt_theme', 'light');")
        time.sleep(0.5)
        driver.save_screenshot("C:/BlockChain/screenshot_gateway_light.png")
        print(" Saved: screenshot_gateway_light.png", flush=True)
        
        toggle_btn = driver.find_element(By.CSS_SELECTOR, ".theme-toggle-btn")
        driver.execute_script("arguments[0].click();", toggle_btn)
        time.sleep(0.5)
        
        is_dark = driver.execute_script("return document.documentElement.classList.contains('dark');")
        assert is_dark, "Gateway theme should now be dark mode"
        driver.save_screenshot("C:/BlockChain/screenshot_gateway_dark.png")
        print(" Saved: screenshot_gateway_dark.png", flush=True)
        print(" PASS: Gateway successfully toggled between Light and Dark mode.", flush=True)
    finally:
        driver.quit()

if __name__ == "__main__":
    test_theme_toggle_gateway()
    test_theme_toggle_donor()
    test_theme_toggle_ngo()
    test_theme_toggle_admin()
    print("\n ALL LIGHT / DARK THEME TESTS PASSED ACCROSS ALL DASHBOARDS IN CHROME!", flush=True)
