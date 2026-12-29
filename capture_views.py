import os
import time
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By

def capture_all_views():
    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--window-size=1440,900")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")

    driver = webdriver.Chrome(options=options)
    try:
        driver.get("http://localhost:8000")
        time.sleep(1)

        # 1. Capture Donor Campaigns View
        driver.save_screenshot(os.path.abspath("view_1_donor_campaigns.png"))
        print("Captured view_1_donor_campaigns.png")

        # 2. Capture Transparency Ledger
        driver.find_element(By.ID, "navBtn-transparency").click()
        time.sleep(0.5)
        driver.save_screenshot(os.path.abspath("view_2_transparency_ledger.png"))
        print("Captured view_2_transparency_ledger.png")

        # 3. Capture NGO Workspace
        driver.find_element(By.ID, "roleBtn-ngo").click()
        time.sleep(0.5)
        driver.save_screenshot(os.path.abspath("view_3_ngo_workspace.png"))
        print("Captured view_3_ngo_workspace.png")

        # 4. Capture Metrics & Telemetry
        driver.find_element(By.ID, "navBtn-analytics").click()
        time.sleep(0.5)
        driver.save_screenshot(os.path.abspath("view_4_metrics_telemetry.png"))
        print("Captured view_4_metrics_telemetry.png")

    finally:
        driver.quit()

if __name__ == "__main__":
    capture_all_views()
