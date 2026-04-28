import time
import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

def run():
    options = uc.ChromeOptions()
    options.add_argument('--window-size=1280,800')
    driver = uc.Chrome(options=options)
    try:
        driver.get("https://www.instagram.com/accounts/emailsignup/")
        time.sleep(5)
        WebDriverWait(driver, 15).until(EC.presence_of_element_located((By.TAG_NAME, 'input')))

        # Find the span with text "Day"
        day_spans = driver.find_elements(By.XPATH, "//span[normalize-space(text())='Day']")
        print(f"Found {len(day_spans)} span(s) with text 'Day'")
        for i, s in enumerate(day_spans):
            # Walk up ancestors and print their tag + role
            print(f"\n--- Span {i} ---")
            for level in range(1, 6):
                try:
                    anc = driver.execute_script(
                        f"return arguments[0]{ '.parentElement' * level };", s
                    )
                    tag = anc.tag_name
                    role = anc.get_attribute('role')
                    aria = anc.get_attribute('aria-label')
                    cls  = anc.get_attribute('class')[:60] if anc.get_attribute('class') else ''
                    print(f"  Level +{level}: <{tag}> role={role} aria={aria} class={cls}")
                except:
                    break

        driver.save_screenshot("dob_debug.png")
    finally:
        driver.quit()

if __name__ == "__main__":
    run()
