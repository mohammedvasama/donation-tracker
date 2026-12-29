from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
import time

opts = Options()
opts.add_argument("--headless=new")
opts.set_capability("goog:loggingPrefs", {"browser": "ALL"})
driver = webdriver.Chrome(options=opts)

try:
    driver.get("http://127.0.0.1:8000/ngo-login")
    time.sleep(1)
    driver.find_element(By.ID, "email").send_keys("ngo@test.com")
    driver.find_element(By.ID, "password").send_keys("1234")
    driver.find_element(By.ID, "submitBtn").click()
    print("Clicked submit button.")
    
    for i in range(10):
        time.sleep(0.5)
        print(f"[{i*0.5}s] URL: {driver.current_url}")
        if driver.current_url.endswith("/ngo"):
            print("Successfully reached /ngo!")
            break
            
    print("AlertBox text:", driver.find_element(By.ID, "alertBox").text)
    print("SubmitBtn text:", driver.find_element(By.ID, "submitBtn").text)
    
    print("\nBrowser Console Logs:")
    for entry in driver.get_log("browser"):
        print(entry)
finally:
    driver.quit()
