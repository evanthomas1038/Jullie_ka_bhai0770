import time
import random
import os
import json
import warnings
from faker import Faker
import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.keys import Keys
from utils import get_gemini_response, get_all_emails, get_latest_image
from driver_cleanup import safe_quit_driver

# Suppress Windows handle cleanup warnings
warnings.filterwarnings("ignore", category=ResourceWarning)

BASE_DIR      = os.path.dirname(os.path.abspath(__file__))
ACCOUNTS_FILE = os.path.join(BASE_DIR, 'accounts.json')
PASSWORD      = "ComplexPass!2026"


def _cookies_path(email):
    """Unique cookie file per account — uses full email to prevent prefix collisions."""
    safe = email.replace('@', '_at_').replace('.', '_')
    return os.path.join(BASE_DIR, f"cookies_{safe}.pkl")


def load_accounts():
    if os.path.exists(ACCOUNTS_FILE):
        try:
            with open(ACCOUNTS_FILE, 'r') as f:
                content = f.read().strip()
                if content:
                    return json.loads(content)
        except Exception:
            pass
    return {}


def save_accounts(accounts):
    with open(ACCOUNTS_FILE, 'w') as f:
        json.dump(accounts, f, indent=2)
    print(f"[*] accounts.json saved ({len(accounts)} accounts).")


def signup_and_post(email):
    password = "ComplexPass!2026"
    
    options = uc.ChromeOptions()
    options.add_argument('--window-size=1280,800')
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    
    driver = None
    try:
        driver = uc.Chrome(options=options, version_main=147)
    except Exception as e:
        print(f"[!] Failed to start Chrome: {e}")
        raise

    try:
        print(f"[*] Navigating to Instagram signup for: {email}")
        driver.get("https://www.instagram.com/accounts/emailsignup/")
        time.sleep(4)

        wait = WebDriverWait(driver, 15)
        wait.until(EC.presence_of_element_located((By.TAG_NAME, 'input')))

        fake = Faker()
        full_name = fake.name()

        def human_type(element, text):
            element.click()
            time.sleep(random.uniform(0.1, 0.3))
            for char in text:
                element.send_keys(char)
                time.sleep(random.uniform(0.05, 0.15))
            time.sleep(random.uniform(0.2, 0.4))

        inputs = driver.find_elements(By.TAG_NAME, 'input')

        human_type(inputs[0], email)
        human_type(inputs[1], password)

        # ================================
        # 🔥 FINAL DOB FIX (REAL SOLUTION)
        # ================================

        month_idx = random.randint(1, 12)
        months_full = ["January","February","March","April","May","June",
                       "July","August","September","October","November","December"]
        month_text = months_full[month_idx - 1]
        day = str(random.randint(1, 28))
        year = str(random.randint(1985, 2004))

        print(f"[*] Setting DOB: {month_text} {day}, {year}")

        def fill_dob_dropdown(aria_label, option_text):
            # Find combobox by aria-label (confirmed from live DOM: role=combobox, aria-label=Select day/month/year)
            combobox = WebDriverWait(driver, 10).until(
                EC.element_to_be_clickable(
                    (By.XPATH, f"//div[@role='combobox' and @aria-label='{aria_label}']")
                )
            )
            driver.execute_script("arguments[0].scrollIntoView({block:'center'});", combobox)
            time.sleep(0.4)
            driver.execute_script("arguments[0].click();", combobox)
            time.sleep(1.5)  # wait for dropdown list to open

            # After clicking, a listbox appears — find the option by its text
            option = WebDriverWait(driver, 8).until(
                EC.presence_of_element_located(
                    (By.XPATH,
                     f"//div[@role='listbox']//div[@role='option' and normalize-space(.)='{option_text}']"
                     f" | //ul[@role='listbox']//li[normalize-space(.)='{option_text}']"
                     f" | //*[@role='option' and normalize-space(.)='{option_text}']")
                )
            )
            driver.execute_script("arguments[0].click();", option)
            time.sleep(0.8)

        try:
            fill_dob_dropdown('Select day', day)
            fill_dob_dropdown('Select month', month_text)
            fill_dob_dropdown('Select year', year)
            print("[*] DOB set successfully.")
        except Exception as e:
            print(f"[!] DOB failed: {e}")



        # ================================
        # REST UNCHANGED
        # ================================

        inputs = driver.find_elements(By.TAG_NAME, 'input')
        human_type(inputs[2], full_name)

        # CAPTCHA
        time.sleep(3)
        try:
            captcha_el = driver.find_element(By.CSS_SELECTOR, "img[src*='captcha']")
            if captcha_el.is_displayed():
                print("[*] CAPTCHA detected. Solving via Gemini...")
                if not os.path.exists('logs'):
                    os.makedirs('logs')
                captcha_el.screenshot("logs/captcha.png")
                solution = get_gemini_response("Solve this captcha. Only return the text.", "logs/captcha.png")
                print(f"[*] Gemini solved: {solution}")
                captcha_input = driver.find_element(By.NAME, "captcha_text")
                captcha_input.send_keys(solution)
                captcha_input.send_keys(Keys.ENTER)
        except:
            pass

        # Click Submit button
        time.sleep(1)
        submitted = False
        for xpath in [
            "//button[contains(translate(text(),'abcdefghijklmnopqrstuvwxyz','ABCDEFGHIJKLMNOPQRSTUVWXYZ'),'SUBMIT')]",
            "//button[contains(translate(text(),'abcdefghijklmnopqrstuvwxyz','ABCDEFGHIJKLMNOPQRSTUVWXYZ'),'SIGN UP')]",
            "//div[@role='button' and contains(normalize-space(.),'Submit')]",
            "//div[@role='button' and contains(normalize-space(.),'Sign up')]",
        ]:
            try:
                btn = WebDriverWait(driver, 5).until(EC.element_to_be_clickable((By.XPATH, xpath)))
                driver.execute_script("arguments[0].click();", btn)
                submitted = True
                print("[*] Submit clicked.")
                break
            except:
                continue
        if not submitted:
            print("[!] Could not find submit button - please click it manually in the browser.")


        # ── OTP / Confirmation Code ──────────────────────────────────────────
        print("[*] Waiting for Instagram to load the confirmation page...")

        # Wait until the URL changes away from the signup page (page transition)
        try:
            WebDriverWait(driver, 30).until(
                lambda d: "emailsignup" not in d.current_url
            )
            print(f"[*] Page changed to: {driver.current_url}")
        except:
            print("[*] URL did not change - confirmation may be on same page, continuing...")

        # Give the new page a moment to render
        time.sleep(2)

        # Take a screenshot so we can see what's on screen
        if not os.path.exists('logs'):
            os.makedirs('logs')
        driver.save_screenshot("logs/otp_page.png")

        # NOW ask user for the code (browser is on the right page)
        print("\n[*] ACTION REQUIRED")
        otp = input(f"Check your email ({email}) and enter the confirmation code here: ")

        try:
            from selenium.webdriver.common.action_chains import ActionChains

            # Find the FIRST visible input on the page (OTP page has only one input)
            # Instagram doesn't set placeholder as HTML attribute — find by position
            all_inputs = WebDriverWait(driver, 20).until(
                EC.presence_of_all_elements_located((By.TAG_NAME, 'input'))
            )
            otp_field = None
            for inp in all_inputs:
                try:
                    if inp.is_displayed() and inp.is_enabled():
                        otp_field = inp
                        break
                except:
                    continue

            if otp_field is None:
                raise Exception("No visible input found on confirmation page")

            # Scroll to it and click using ActionChains (more reliable than JS click)
            driver.execute_script("arguments[0].scrollIntoView({block:'center'});", otp_field)
            time.sleep(0.3)
            ActionChains(driver).move_to_element(otp_field).click().perform()
            time.sleep(0.4)

            # Type OTP character by character
            for char in str(otp).strip():
                otp_field.send_keys(char)
                time.sleep(random.uniform(0.08, 0.18))

            time.sleep(0.8)
            print(f"[*] OTP '{otp.strip()}' typed into confirmation field.")

            # Click Continue button using native .click()
            continue_btn = WebDriverWait(driver, 10).until(
                EC.element_to_be_clickable(
                    (By.XPATH, "//button[normalize-space(.)='Continue']"
                     " | //div[@role='button' and normalize-space(.)='Continue']")
                )
            )
            ActionChains(driver).move_to_element(continue_btn).click().perform()
            print("[*] Clicked Continue. Account confirmed!")
            time.sleep(3)

        except Exception as e:
            print(f"[!] Could not auto-fill OTP: {e}")
            print("[!] Please type the code manually in the browser, then press Enter here.")
            input("Press Enter to continue...")





        print("[*] Account signup complete!")
        time.sleep(3)

        # Save to accounts.json (multi-account store)
        accounts = load_accounts()
        accounts[email] = {
            "email":     email,
            "password":  password,
            "confirmed": True
        }
        save_accounts(accounts)
        print(f"[*] Saved: {email}")

        # Also keep account_credentials.json for backward compat
        with open("account_credentials.json", "w") as f:
            json.dump({"email": email, "password": password}, f, indent=2)
        print(f"[*] Email: {email} | Password: {password}")


    finally:
        print("\n[*] Signup complete. Closing browser...")
        safe_quit_driver(driver)
        time.sleep(2)


def login_and_save_cookies(email, password):
    """
    Open Instagram, login with email/password, save cookies, close browser.
    Called once per account after signup to pre-cache the session.
    """
    import pickle
    cookies_path = _cookies_path(email)

    options = uc.ChromeOptions()
    options.add_argument('--window-size=1280,800')
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    options.add_argument('--disable-notifications')
    options.add_argument('--disable-background-timer-throttling')
    options.add_argument('--disable-renderer-backgrounding')
    options.add_argument('--disable-backgrounding-occluded-windows')

    driver = None
    try:
        driver = uc.Chrome(options=options, version_main=147)
        wait = WebDriverWait(driver, 20)

        print(f"[*] Logging in to save cookies: {email}")
        driver.get("https://www.instagram.com/accounts/login/")
        time.sleep(random.uniform(3, 5))

        from selenium.webdriver.common.action_chains import ActionChains

        username_input = wait.until(EC.element_to_be_clickable(
            (By.XPATH, "//input[@name='username'] | //input[@type='text']")
        ))
        password_input = driver.find_element(
            By.XPATH, "//input[@name='password'] | //input[@type='password']"
        )

        def human_type(el, text):
            el.click()
            time.sleep(random.uniform(0.1, 0.3))
            for ch in text:
                el.send_keys(ch)
                time.sleep(random.uniform(0.05, 0.12))
            time.sleep(random.uniform(0.2, 0.4))

        human_type(username_input, email)
        time.sleep(random.uniform(0.5, 1.0))
        human_type(password_input, password)
        time.sleep(random.uniform(0.5, 1.0))
        password_input.send_keys(Keys.ENTER)
        print(f"[*] Login button clicked — waiting 60s for Instagram to process...")
        time.sleep(60)

        # Wait for home feed
        wait.until(EC.presence_of_element_located(
            (By.XPATH, "//*[@aria-label='Home'] | //svg[@aria-label='Home']")
        ))
        print(f"[*] Logged in: {email}")
        print(f"[*] Waiting 60s for session to settle before saving cookies...")
        time.sleep(60)

        # Save cookies
        with open(cookies_path, 'wb') as f:
            pickle.dump(driver.get_cookies(), f)
        print(f"[*] Cookies saved → {cookies_path}")

        # Also detect and store real ig_username
        try:
            profile_btn = WebDriverWait(driver, 8).until(
                EC.element_to_be_clickable((By.XPATH,
                    "//span[normalize-space(text())='Profile']/ancestor::a[@href]"
                ))
            )
            driver.execute_script("arguments[0].click();", profile_btn)
            time.sleep(3)
            real_username = driver.current_url.rstrip('/').split('/')[-1]
            bad = {'', 'accounts', 'explore', 'reels', 'direct', 'stories'}
            if real_username and real_username not in bad and 'instagram' not in real_username:
                accounts = load_accounts()
                accounts[email]['ig_username'] = real_username
                save_accounts(accounts)
                print(f"[*] ig_username stored: {real_username}")
        except Exception as e:
            print(f"[!] Could not detect ig_username: {e}")

    except Exception as e:
        print(f"[!] Login failed for {email}: {e}")
    finally:
        if driver:
            safe_quit_driver(driver)
        time.sleep(2)


def start_automation():
    emails = get_all_emails()
    if not emails:
        print("[!] No emails found in data/emails.txt")
        return

    print(f"[*] Found {len(emails)} email(s) to process.")

    # ── Per-email: signup → login+save cookies → verify cookies → next ────────
    for i, email in enumerate(emails, 1):
        print(f"\n{'='*55}")
        print(f"[*] Email {i}/{len(emails)}: {email}")
        print(f"{'='*55}")

        accounts = load_accounts()

        # Step 1: Signup (skip if already confirmed)
        if accounts.get(email, {}).get('confirmed'):
            print(f"[*] Already confirmed — skipping signup.")
        else:
            try:
                signup_and_post(email)
                accounts = load_accounts()  # reload after signup saved it
            except Exception as e:
                print(f"[!] Signup failed for {email}: {e}")
                continue

        # Step 2: Login with email/password and save cookies
        cookies_path = _cookies_path(email)
        if os.path.exists(cookies_path) and accounts.get(email, {}).get('ig_username'):
            print(f"[*] Cookies already saved for {email} — skipping login step.")
        else:
            try:
                login_and_save_cookies(email, accounts[email]['password'])
            except Exception as e:
                print(f"[!] Login/save-cookies failed for {email}: {e}")
                continue

        # Step 3: Verify cookie login works
        print(f"[*] Verifying cookie login for {email}...")
        try:
            import pickle
            options = uc.ChromeOptions()
            options.add_argument('--window-size=1280,800')
            options.add_argument('--no-sandbox')
            options.add_argument('--disable-dev-shm-usage')
            options.add_argument('--disable-notifications')
            verify_driver = uc.Chrome(options=options, version_main=147)
            verify_driver.get("https://www.instagram.com/")
            time.sleep(2)
            if os.path.exists(cookies_path):
                with open(cookies_path, 'rb') as f:
                    for cookie in pickle.load(f):
                        try:
                            verify_driver.add_cookie(cookie)
                        except:
                            pass
            verify_driver.refresh()
            time.sleep(4)
            wait_v = WebDriverWait(verify_driver, 10)
            try:
                wait_v.until(EC.presence_of_element_located(
                    (By.XPATH, "//*[@aria-label='Home'] | //svg[@aria-label='Home']")
                ))
                print(f"[*] ✓ Cookie login verified for {email}")
            except:
                print(f"[!] Cookie login verification failed for {email}")
            safe_quit_driver(verify_driver)
            time.sleep(2)
        except Exception as e:
            print(f"[!] Verification error for {email}: {e}")

        print(f"[*] ✓ {email} fully set up. Moving to next email...\n")
        time.sleep(3)

    confirmed = sum(1 for v in load_accounts().values() if v.get('confirmed'))
    print(f"\n[*] All done. {confirmed}/{len(emails)} accounts ready.")
    print("[*] Run: python cando.py  to start posting.")


if __name__ == "__main__":
    start_automation()