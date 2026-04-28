"""
DEBUG SCRIPT: Test caption posting with detailed logging
This will help identify exactly where the caption is being lost
"""
import time
import os
import json
import random
import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.common.action_chains import ActionChains

# Test caption (shorter for debugging)
TEST_CAPTION = """🔥 TEST POST - Caption Verification
This is a test to ensure captions are properly saved.
Line 3 of test caption.
✅ If you see this, the caption worked!"""

def test_caption_posting():
    # Load credentials
    creds_file = "account_credentials.json"
    if not os.path.exists(creds_file):
        print("[!] No credentials found. Run main.py first.")
        return
    
    with open(creds_file, "r") as f:
        data = json.load(f)
    email = data.get("email")
    password = data.get("password")
    
    # Get image
    upload_dir = "uploads"
    image_files = [f for f in os.listdir(upload_dir) if f.lower().endswith(('.png', '.jpg', '.jpeg'))]
    if not image_files:
        print("[!] No image found in uploads/")
        return
    image_path = os.path.join(upload_dir, image_files[0])
    
    print(f"[*] Testing caption for: {email}")
    print(f"[*] Using image: {image_path}")
    
    options = uc.ChromeOptions()
    options.add_argument('--window-size=1280,800')
    driver = uc.Chrome(options=options)
    wait = WebDriverWait(driver, 15)
    
    try:
        # Login
        print("[*] Logging in...")
        driver.get("https://www.instagram.com/accounts/login/")
        time.sleep(4)
        
        username_input = wait.until(EC.element_to_be_clickable((By.XPATH, "//input[@name='username']")))
        password_input = driver.find_element(By.XPATH, "//input[@name='password']")
        
        username_input.send_keys(email)
        time.sleep(1)
        password_input.send_keys(password)
        time.sleep(1)
        password_input.send_keys(Keys.ENTER)
        
        wait.until(EC.presence_of_element_located((By.XPATH, "//*[@aria-label='Home']")))
        print("[*] Logged in!")
        time.sleep(3)
        
        # Dismiss popups
        try:
            not_now = driver.find_element(By.XPATH, "//button[contains(., 'Not now') or contains(., 'Not Now')]")
            not_now.click()
            time.sleep(2)
        except:
            pass
        
        # Navigate home
        driver.get("https://www.instagram.com/")
        time.sleep(3)
        
        # Click Create
        print("[*] Clicking Create...")
        create_btn = wait.until(EC.element_to_be_clickable((By.XPATH, "//*[@aria-label='New post']")))
        create_btn.click()
        time.sleep(2)
        
        # Upload image
        print("[*] Uploading image...")
        file_input = driver.find_element(By.CSS_SELECTOR, "input[type='file']")
        driver.execute_script("arguments[0].style.display='block';", file_input)
        file_input.send_keys(os.path.abspath(image_path))
        time.sleep(5)
        
        # Click Next (Crop)
        print("[*] Clicking Next (Crop)...")
        next_btn = wait.until(EC.element_to_be_clickable((By.XPATH, "//button[normalize-space(.)='Next']")))
        next_btn.click()
        time.sleep(3)
        
        # Click Next (Filters)
        print("[*] Clicking Next (Filters)...")
        next_btn = wait.until(EC.element_to_be_clickable((By.XPATH, "//button[normalize-space(.)='Next']")))
        next_btn.click()
        time.sleep(3)
        
        # ADD CAPTION - DETAILED LOGGING
        print("\n" + "="*60)
        print("CAPTION TESTING - DETAILED LOGGING")
        print("="*60)
        
        caption_area = wait.until(EC.element_to_be_clickable((By.XPATH, "//div[@role='textbox']")))
        
        print("[1] Caption field found")
        driver.save_screenshot("logs/step1_caption_field_found.png")
        
        # Click and focus
        caption_area.click()
        time.sleep(1)
        print("[2] Caption field clicked and focused")
        driver.save_screenshot("logs/step2_caption_focused.png")
        
        # Type caption character by character
        print("[3] Typing caption...")
        for char in TEST_CAPTION:
            caption_area.send_keys(char)
            time.sleep(0.03)
        
        time.sleep(2)
        print("[4] Caption typed")
        driver.save_screenshot("logs/step3_caption_typed.png")
        
        # Check caption content
        caption_content = driver.execute_script("return arguments[0].textContent;", caption_area)
        print(f"[5] Caption in field: {len(caption_content)} chars")
        print(f"    First 50 chars: {caption_content[:50]}")
        
        # Trigger blur
        driver.execute_script("arguments[0].blur();", caption_area)
        time.sleep(1)
        print("[6] Blur event triggered")
        driver.save_screenshot("logs/step4_after_blur.png")
        
        # Click away
        try:
            img = driver.find_element(By.XPATH, "//div[@role='dialog']//img")
            img.click()
            time.sleep(1)
            print("[7] Clicked away from caption")
            driver.save_screenshot("logs/step5_clicked_away.png")
        except:
            pass
        
        # Wait for backend sync
        print("[8] Waiting 5 seconds for Instagram backend sync...")
        time.sleep(5)
        
        # Re-check caption
        caption_area_check = driver.find_element(By.XPATH, "//div[@role='textbox']")
        caption_content_after = driver.execute_script("return arguments[0].textContent;", caption_area_check)
        print(f"[9] Caption after wait: {len(caption_content_after)} chars")
        print(f"    First 50 chars: {caption_content_after[:50]}")
        driver.save_screenshot("logs/step6_before_share.png")
        
        if len(caption_content_after) < 10:
            print("[!] ERROR: Caption disappeared!")
        else:
            print("[✓] Caption still present")
        
        # DON'T CLICK SHARE - Just wait for manual inspection
        print("\n" + "="*60)
        print("TEST PAUSED - DO NOT CLICK SHARE YET")
        print("="*60)
        print("Please check the browser window:")
        print("1. Is the caption visible in the text field?")
        print("2. Check all screenshots in logs/ folder")
        print("\nWhen ready to test Share, press Enter...")
        input()
        
        # Now click Share
        print("[10] Looking for Share button...")
        share_btns = driver.find_elements(By.XPATH, "//div[@role='button' and normalize-space(.)='Share']")
        print(f"[10] Found {len(share_btns)} Share buttons")
        
        for idx, btn in enumerate(share_btns):
            loc = btn.location
            print(f"     Button {idx+1}: x={loc['x']}, y={loc['y']}")
        
        # Click the top-right Share button
        for btn in share_btns:
            if btn.location['y'] < 150 and btn.location['x'] > 600:
                print(f"[11] Clicking Share button at x={btn.location['x']}, y={btn.location['y']}")
                driver.execute_script("arguments[0].click();", btn)
                break
        
        # Wait for post confirmation
        print("[12] Waiting for post confirmation...")
        WebDriverWait(driver, 30).until(EC.presence_of_element_located((By.XPATH,
            "//*[contains(text(), 'Your post has been shared')] | //img[@alt='Animated checkmark']"
        )))
        print("[✓] Post shared!")
        driver.save_screenshot("logs/step7_post_shared.png")
        
        print("\n" + "="*60)
        print("TEST COMPLETE")
        print("="*60)
        print("Now check your Instagram profile:")
        print("1. Go to your profile")
        print("2. Open the latest post")
        print("3. Check if the caption is there")
        print("\nPress Enter to close browser...")
        input()
        
    except Exception as e:
        import traceback
        print(f"[!] Error: {e}")
        traceback.print_exc()
        driver.save_screenshot("logs/error.png")
        input("Press Enter to close...")
    
    finally:
        driver.quit()

if __name__ == "__main__":
    if not os.path.exists('logs'):
        os.makedirs('logs')
    test_caption_posting()
