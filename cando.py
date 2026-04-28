import time
import os
import random
import pickle
import json
import pyperclip
import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.keys import Keys
from driver_cleanup import safe_quit_driver
from utils import load_csv_posts, get_random_post_caption

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

CAPTIONS_FILE  = os.path.join(BASE_DIR, 'data', 'captions.txt')
LINKS_FILE     = os.path.join(BASE_DIR, 'data', 'links.txt')
INDEXED_FILE   = os.path.join(BASE_DIR, 'data', 'indexed_links.txt')
ROCKET_COOKIES = os.path.join(BASE_DIR, 'cookies_rocketindexer.pkl')
UPLOAD_DIR     = os.path.join(BASE_DIR, 'uploads')
ACCOUNTS_FILE  = os.path.join(BASE_DIR, 'accounts.json')

POSTS_PER_ACCOUNT = 1    # 1 post per account then rotate
TOTAL_PER_ACCOUNT = 100  # total posts per account
MAX_RETRIES       = 3

# ── Helpers ───────────────────────────────────────────────────────────────────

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


def save_account_state(accounts):
    with open(ACCOUNTS_FILE, 'w') as f:
        json.dump(accounts, f, indent=2)


def get_all_images():
    valid_exts = ('.png', '.jpg', '.jpeg', '.webp')
    if not os.path.exists(UPLOAD_DIR):
        return []
    return [
        os.path.join(UPLOAD_DIR, f)
        for f in os.listdir(UPLOAD_DIR)
        if f.lower().endswith(valid_exts)
    ]


def get_random_image(images):
    return random.choice(images) if images else None


def save_link(link):
    os.makedirs(os.path.dirname(LINKS_FILE), exist_ok=True)
    with open(LINKS_FILE, 'a', encoding='utf-8') as f:
        f.write(link.strip() + '\n')
    print(f"[*] Link saved: {link}")


def load_pending_links():
    all_links, indexed = [], set()
    if os.path.exists(LINKS_FILE):
        with open(LINKS_FILE, 'r', encoding='utf-8') as f:
            all_links = [l.strip() for l in f if l.strip()]
    if os.path.exists(INDEXED_FILE):
        with open(INDEXED_FILE, 'r', encoding='utf-8') as f:
            indexed = {l.strip() for l in f if l.strip()}
    return [l for l in all_links if l not in indexed]


def mark_links_indexed(links):
    """Append links to indexed_links.txt AND remove them from links.txt."""
    # 1. Append to indexed_links.txt
    os.makedirs(os.path.dirname(INDEXED_FILE), exist_ok=True)
    with open(INDEXED_FILE, 'a', encoding='utf-8') as f:
        for link in links:
            f.write(link.strip() + '\n')
    print(f"[*] Marked {len(links)} links as indexed.")

    # 2. Remove those links from links.txt
    indexed_set = {l.strip() for l in links}
    if os.path.exists(LINKS_FILE):
        with open(LINKS_FILE, 'r', encoding='utf-8') as f:
            remaining = [l for l in f if l.strip() not in indexed_set]
        with open(LINKS_FILE, 'w', encoding='utf-8') as f:
            f.writelines(remaining)
        print(f"[*] Removed {len(links)} indexed links from links.txt")


def human_type(element, text):
    for char in text:
        element.send_keys(char)
        time.sleep(random.uniform(0.05, 0.15))


def human_click(driver, element):
    try:
        ActionChains(driver).move_to_element(element).perform()
        time.sleep(random.uniform(0.1, 0.3))
        ActionChains(driver).click().perform()
    except Exception as e:
        print(f"[-] ActionChains click failed, falling back: {e}")
        element.click()


def handle_popups(driver):
    wait = WebDriverWait(driver, 5)
    for xpath in [
        "//button[contains(text(),'Not now') or contains(text(),'Not Now')]"
        " | //div[@role='button' and contains(.,'Not now')]",
        "//button[contains(text(),'Not Now') or contains(text(),'Not now')]",
    ]:
        try:
            btn = wait.until(EC.element_to_be_clickable((By.XPATH, xpath)))
            human_click(driver, btn)
            time.sleep(random.uniform(1, 2))
        except:
            pass


def save_cookies(driver, path):
    with open(path, 'wb') as f:
        pickle.dump(driver.get_cookies(), f)
    print("[*] Cookies saved.")


def load_cookies(driver, path):
    if os.path.exists(path):
        with open(path, 'rb') as f:
            for cookie in pickle.load(f):
                try:
                    driver.add_cookie(cookie)
                except:
                    pass
        print("[*] Cookies loaded.")
        return True
    return False


def check_if_logged_in(driver):
    try:
        WebDriverWait(driver, 8).until(
            EC.presence_of_element_located(
                (By.XPATH, "//*[@aria-label='Home'] | //svg[@aria-label='Home']")
            )
        )
        return True
    except:
        return False


def is_driver_alive(driver):
    """Check if the browser session is still responsive."""
    try:
        _ = driver.current_url
        return True
    except:
        return False


def make_driver():
    options = uc.ChromeOptions()
    options.add_argument('--window-size=1280,800')
    options.add_argument('--disable-notifications')
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    # Keep Chrome fully active even when window is not focused / minimized
    options.add_argument('--disable-background-timer-throttling')
    options.add_argument('--disable-renderer-backgrounding')
    options.add_argument('--disable-backgrounding-occluded-windows')
    options.add_argument('--disable-ipc-flooding-protection')
    return uc.Chrome(options=options, version_main=147)


# ── RocketIndexer credentials ─────────────────────────────────────────────────
ROCKET_EMAIL    = "Somesselleos@gmail.com"
ROCKET_PASSWORD = "Oscorm@112"

# ── RocketIndexer ─────────────────────────────────────────────────────────────

def _rocket_login(driver, wait):
    """Navigate to rocketindexer auth page and log in automatically."""
    print("[*] Logging into RocketIndexer...")
    driver.get("https://rocketindexer.com/auth")
    time.sleep(3)

    # Fill email
    email_field = wait.until(EC.element_to_be_clickable((By.XPATH,
        "//input[@type='email'] | //input[contains(@placeholder,'email') or contains(@placeholder,'Email')]"
    )))
    email_field.click()
    time.sleep(0.3)
    email_field.send_keys(Keys.CONTROL + 'a')
    email_field.send_keys(ROCKET_EMAIL)
    time.sleep(0.5)

    # Fill password
    pass_field = driver.find_element(By.XPATH,
        "//input[@type='password'] | //input[contains(@placeholder,'assword')]"
    )
    pass_field.click()
    time.sleep(0.3)
    pass_field.send_keys(ROCKET_PASSWORD)
    time.sleep(0.5)

    # Click Sign In button
    sign_in_btn = wait.until(EC.element_to_be_clickable((By.XPATH,
        "//button[normalize-space(.)='Sign In']"
        " | //button[contains(normalize-space(.),'Sign In')]"
        " | //button[contains(normalize-space(.),'Sign in')]"
        " | //button[@type='submit']"
    )))
    driver.execute_script("arguments[0].click();", sign_in_btn)
    print("[*] Sign In clicked.")
    time.sleep(4)

    # Confirm we landed on the panel
    current = driver.current_url
    print(f"[*] After login URL: {current}")
    if 'auth' in current:
        raise Exception("RocketIndexer login failed — still on auth page")
    print("[*] RocketIndexer login successful!")


def submit_to_rocketindexer(links_batch):
    if not links_batch:
        return
    print(f"\n[*] Submitting {len(links_batch)} links to RocketIndexer...")
    driver = make_driver()
    wait = WebDriverWait(driver, 25)
    try:
        # ── Try cookies first ─────────────────────────────────────────────────
        driver.get("https://rocketindexer.com/panel/indexing")
        time.sleep(3)
        if os.path.exists(ROCKET_COOKIES):
            load_cookies(driver, ROCKET_COOKIES)
            driver.refresh()
            time.sleep(3)

        current_url = driver.current_url
        print(f"[*] Current URL: {current_url}")

        # If not on panel, auto-login
        if 'panel/indexing' not in current_url:
            _rocket_login(driver, wait)
            save_cookies(driver, ROCKET_COOKIES)
            driver.get("https://rocketindexer.com/panel/indexing")
            time.sleep(3)

        # ── Find the URL textarea ─────────────────────────────────────────────
        print("[*] Looking for URL input area...")
        url_input = wait.until(EC.presence_of_element_located((By.XPATH,
            "//textarea"
            " | //div[@contenteditable='true']"
            " | //input[@type='url']"
        )))
        print(f"[*] Found input: tag={url_input.tag_name}")

        # Clear it via JS (most reliable)
        driver.execute_script("arguments[0].value = '';", url_input)
        url_input.click()
        time.sleep(0.5)
        url_input.send_keys(Keys.CONTROL + 'a')
        time.sleep(0.2)
        url_input.send_keys(Keys.DELETE)
        time.sleep(0.5)

        # Paste links via clipboard
        links_text = '\n'.join(links_batch)
        pyperclip.copy(links_text)
        url_input.send_keys(Keys.CONTROL, 'v')
        time.sleep(1.5)

        # Verify content — try value attr, then JS textContent
        field_value = (
            url_input.get_attribute('value')
            or driver.execute_script("return arguments[0].textContent;", url_input)
            or ""
        )
        line_count = len([l for l in field_value.strip().splitlines() if l.strip()])
        print(f"[*] Links in field: {line_count} lines")

        if line_count == 0:
            # Last resort: set value directly via JS
            print("[*] Clipboard paste empty — trying JS value injection...")
            driver.execute_script(
                "arguments[0].value = arguments[1];"
                "arguments[0].dispatchEvent(new Event('input', {bubbles:true}));"
                "arguments[0].dispatchEvent(new Event('change', {bubbles:true}));",
                url_input, links_text
            )
            time.sleep(1)
            field_value = url_input.get_attribute('value') or ""
            line_count = len([l for l in field_value.strip().splitlines() if l.strip()])
            print(f"[*] After JS inject: {line_count} lines")

        # ── Click the submit / index button ───────────────────────────────────
        # RocketIndexer panel uses various button labels — try all known ones
        submit_btn = wait.until(EC.element_to_be_clickable((By.XPATH,
            "//button[contains(translate(normalize-space(.),'ABCDEFGHIJKLMNOPQRSTUVWXYZ','abcdefghijklmnopqrstuvwxyz'),'index')]"
            " | //button[contains(translate(normalize-space(.),'ABCDEFGHIJKLMNOPQRSTUVWXYZ','abcdefghijklmnopqrstuvwxyz'),'submit')]"
            " | //button[contains(translate(normalize-space(.),'ABCDEFGHIJKLMNOPQRSTUVWXYZ','abcdefghijklmnopqrstuvwxyz'),'start')]"
            " | //button[@type='submit']"
        )))
        print(f"[*] Submit button text: '{submit_btn.text.strip()}'")
        time.sleep(random.uniform(1, 2))
        driver.execute_script("arguments[0].click();", submit_btn)
        print("[*] Submit clicked!")
        time.sleep(4)

        # Save cookies for next time
        save_cookies(driver, ROCKET_COOKIES)

        # ── Mark as indexed + remove from links.txt ───────────────────────────
        mark_links_indexed(links_batch)
        print(f"[*] ✓ {len(links_batch)} links submitted, indexed, and removed from links.txt")

    except Exception as e:
        import traceback
        print(f"[!] RocketIndexer error: {e}")
        traceback.print_exc()
        os.makedirs('logs', exist_ok=True)
        try:
            driver.save_screenshot("logs/rocketindexer_error.png")
        except:
            pass
    finally:
        time.sleep(2)
        safe_quit_driver(driver)
        time.sleep(2)


# ── Single post attempt ───────────────────────────────────────────────────────

def do_single_post(driver, wait, email, caption_text, image_path, post_num):
    """
    Attempt one full post cycle. Returns post_link (str) or None.
    Raises on unrecoverable errors so the caller can decide to retry/skip.
    """
    os.makedirs('logs', exist_ok=True)

    # Navigate home to reset any leftover dialog state
    driver.get("https://www.instagram.com/")
    time.sleep(random.uniform(3, 5))
    handle_popups(driver)

    # ── Step 1: Click Create ──────────────────────────────────────────────────
    print("[*] Looking for Create button...")
    create_btn = WebDriverWait(driver, 20).until(EC.element_to_be_clickable((By.XPATH,
        "//*[@aria-label='New post']"
        " | //svg[@aria-label='New post']/ancestor::div[@role='button']"
        " | //span[normalize-space(text())='Create']/ancestor::div[@role='button']"
        " | //span[normalize-space(text())='Create']"
    )))
    human_click(driver, create_btn)
    print("[*] Clicked Create.")
    time.sleep(random.uniform(2, 3))

    # ── Step 2: Upload image ──────────────────────────────────────────────────
    print("[*] Waiting for upload dialog...")
    # Wait for the dialog text to appear first
    WebDriverWait(driver, 20).until(
        lambda d: len(d.find_elements(By.XPATH,
            "//*[contains(text(),'Drag') or contains(text(),'Select') or contains(text(),'select') or contains(text(),'photo')]"
        )) > 0
    )
    # Now explicitly wait for the file input to be present in DOM
    WebDriverWait(driver, 15).until(
        lambda d: len(d.find_elements(By.CSS_SELECTOR, "input[type='file']")) > 0
    )
    time.sleep(0.5)

    # Make file input visible and send the file path
    file_inputs = driver.find_elements(By.CSS_SELECTOR, "input[type='file']")
    if not file_inputs:
        time.sleep(2)
        file_inputs = driver.find_elements(By.CSS_SELECTOR, "input[type='file']")
    if not file_inputs:
        raise Exception("No file input found in upload dialog")
    file_input = file_inputs[0]
    driver.execute_script(
        "arguments[0].style.display='block';"
        "arguments[0].style.visibility='visible';"
        "arguments[0].style.opacity='1';",
        file_input
    )
    time.sleep(0.5)
    file_input.send_keys(os.path.abspath(image_path))
    print(f"[*] Image sent: {os.path.basename(image_path)}")

    # Wait for crop/next screen
    WebDriverWait(driver, 30).until(EC.presence_of_element_located((By.XPATH,
        "//*[contains(text(),'Crop')]"
        " | //button[normalize-space(.)='Next']"
        " | //div[@role='button' and normalize-space(.)='Next']"
    )))
    time.sleep(2)

    # ── Step 3 & 4: Next (Crop) → Next (Filters) ─────────────────────────────
    next_xpath = (
        "//div[@role='dialog']//button[normalize-space(.)='Next']"
        " | //div[@role='dialog']//div[@role='button' and normalize-space(.)='Next']"
        " | //button[normalize-space(.)='Next']"
        " | //div[@role='button' and normalize-space(.)='Next']"
    )
    for label in ["Crop", "Filters"]:
        next_btn = WebDriverWait(driver, 20).until(
            EC.element_to_be_clickable((By.XPATH, next_xpath))
        )
        driver.execute_script("arguments[0].scrollIntoView({block:'center'});", next_btn)
        time.sleep(0.5)
        driver.execute_script("arguments[0].click();", next_btn)
        print(f"[*] Clicked Next ({label}).")
        time.sleep(random.uniform(3, 4))

    # ── Step 5: Caption ───────────────────────────────────────────────────────
    print("[*] Adding caption...")
    # Give Instagram extra time to render the caption screen after Filters step
    time.sleep(random.uniform(2, 3))
    caption_area = WebDriverWait(driver, 40).until(EC.element_to_be_clickable((By.XPATH,
        "//*[@aria-label='Write a caption...']"
        " | //*[@aria-label='Write a caption']"
        " | //div[@role='textbox']"
    )))
    driver.execute_script(
        "arguments[0].scrollIntoView({behavior:'smooth',block:'center'});"
        "window.scrollTo(0,0);",
        caption_area
    )
    time.sleep(1.5)
    ActionChains(driver).move_to_element(caption_area).click().perform()
    time.sleep(1.5)

    # Ensure focus
    if not driver.execute_script("return document.activeElement === arguments[0];", caption_area):
        driver.execute_script("arguments[0].focus();", caption_area)
        time.sleep(1)

    # Clear existing content
    caption_area.send_keys(Keys.CONTROL + 'a')
    time.sleep(0.3)
    caption_area.send_keys(Keys.DELETE)
    time.sleep(0.5)

    # ── Paste caption via clipboard (handles emojis + special chars reliably) ─
    print(f"[*] Pasting caption ({len(caption_text)} chars) via clipboard...")
    pyperclip.copy(caption_text)
    time.sleep(0.3)
    caption_area.send_keys(Keys.CONTROL, 'v')
    time.sleep(2)

    # Nudge React to register the pasted content
    driver.execute_script("""
        var el = arguments[0];
        ['input','change'].forEach(function(t){
            el.dispatchEvent(new Event(t, {bubbles:true}));
        });
    """, caption_area)
    time.sleep(1)

    # Verify — if clipboard paste gave us nothing, fall back to JS inject
    cap_len = len(driver.execute_script(
        "return arguments[0].textContent || arguments[0].innerText || '';", caption_area
    ).strip())
    print(f"[*] Caption in field after paste: {cap_len} chars")

    if cap_len < 30:
        print("[!] Clipboard paste failed — trying JS innerHTML inject...")
        # Escape the text for JS string (handle quotes/backslashes)
        escaped = caption_text.replace('\\', '\\\\').replace('`', '\\`')
        driver.execute_script("""
            var el = arguments[0];
            el.focus();
            document.execCommand('selectAll', false, null);
            document.execCommand('insertText', false, arguments[1]);
        """, caption_area, caption_text)
        time.sleep(2)
        cap_len = len(driver.execute_script(
            "return arguments[0].textContent || arguments[0].innerText || '';", caption_area
        ).strip())
        print(f"[*] Caption after JS inject: {cap_len} chars")

    print("[*] Caption entered.")

    # Blur + click away to force save
    driver.execute_script("arguments[0].blur();", caption_area)
    time.sleep(2)
    try:
        neutral = driver.find_element(By.XPATH,
            "//div[@role='dialog']//img | //div[@role='dialog']//canvas"
        )
        ActionChains(driver).move_to_element(neutral).click().perform()
        time.sleep(1)
    except:
        caption_area.send_keys(Keys.TAB)
        time.sleep(1)

    print("[*] Waiting for Instagram to sync caption...")
    time.sleep(5)

    # Final caption check
    try:
        cap_check = driver.find_element(By.XPATH,
            "//*[@aria-label='Write a caption...']"
            " | //*[@aria-label='Write a caption']"
            " | //div[@role='textbox']"
        )
        final_len = len(driver.execute_script(
            "return arguments[0].textContent || arguments[0].innerText;", cap_check
        ).strip())
        if final_len < 30:
            print(f"[!] Caption still short ({final_len} chars) — forcing clipboard one more time...")
            cap_check.click()
            time.sleep(0.5)
            cap_check.send_keys(Keys.CONTROL + 'a')
            time.sleep(0.2)
            pyperclip.copy(caption_text)
            cap_check.send_keys(Keys.CONTROL, 'v')
            time.sleep(2)
        else:
            print(f"[*] ✓ Caption verified: {final_len} chars")
    except Exception as e:
        print(f"[!] Caption check error (non-fatal): {e}")

    time.sleep(2)

    # ── Step 6: Click the PUBLISH Share button ────────────────────────────────
    print("[*] Looking for Share (publish) button...")
    driver.save_screenshot(f"logs/before_share_post_{post_num}.png")

    publish_btn = None
    all_share_btns = driver.find_elements(By.XPATH,
        "//div[@role='button' and normalize-space(.)='Share']"
        " | //button[normalize-space(.)='Share']"
    )
    print(f"[*] Found {len(all_share_btns)} Share button(s)")

    for idx, btn in enumerate(all_share_btns):
        try:
            loc = btn.location
            print(f"    Button {idx+1}: x={loc['x']}, y={loc['y']}, displayed={btn.is_displayed()}")
            # Skip social-share dialogs
            try:
                parent_text = btn.find_element(
                    By.XPATH, "./ancestor::div[@role='dialog']"
                ).text
                if any(k in parent_text for k in ['Copy Link','Facebook','Messenger','WhatsApp','Email']):
                    print(f"    → Skipping (social share dialog)")
                    continue
            except:
                pass
            if btn.is_displayed() and loc['y'] < 150 and loc['x'] > 600:
                publish_btn = btn
                print(f"    → Selected as PUBLISH button")
                break
        except:
            continue

    if not publish_btn and all_share_btns:
        # Fallback: pick the first visible one
        for btn in all_share_btns:
            try:
                if btn.is_displayed():
                    publish_btn = btn
                    print("[*] Fallback: using first visible Share button")
                    break
            except:
                continue

    if not publish_btn:
        driver.save_screenshot(f"logs/share_not_found_post_{post_num}.png")
        raise Exception("Publish Share button not found")

    driver.execute_script("arguments[0].scrollIntoView({block:'center'});", publish_btn)
    time.sleep(0.5)
    driver.execute_script("arguments[0].click();", publish_btn)
    print("[*] Clicked PUBLISH Share!")

    # ── Wait for confirmation ─────────────────────────────────────────────────
    print("[*] Waiting for post confirmation...")
    try:
        WebDriverWait(driver, 45).until(EC.presence_of_element_located((By.XPATH,
            "//*[contains(text(),'Your post has been shared')]"
            " | //img[@alt='Animated checkmark']"
            " | //*[contains(text(),'Post shared')]"
        )))
        print(f"[*] ✓ Post {post_num} shared successfully!")
    except:
        print(f"[!] Confirmation not detected for post {post_num} — continuing anyway...")

    time.sleep(3)

    # ── Collect post link ─────────────────────────────────────────────────────
    print("[*] Collecting post link...")
    post_link = None
    try:
        # Click Profile in sidebar — lands on the real profile URL
        profile_btn = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.XPATH,
                "//span[normalize-space(text())='Profile']/ancestor::a[@href]"
            ))
        )
        driver.execute_script("arguments[0].click();", profile_btn)
        time.sleep(random.uniform(3, 5))

        # Read the real username from the current URL
        current_url = driver.current_url  # e.g. https://www.instagram.com/billymcdonald19802026/
        real_username = current_url.rstrip('/').split('/')[-1]
        print(f"[*] Profile URL: {current_url} → username: {real_username}")

        first_post = WebDriverWait(driver, 15).until(
            EC.presence_of_element_located((By.XPATH,
                "//article//a[contains(@href,'/p/')]"
                " | //div[@class]//a[contains(@href,'/p/')]"
            ))
        )
        post_link = first_post.get_attribute('href')
        if post_link and not post_link.startswith('http'):
            post_link = 'https://www.instagram.com' + post_link
        print(f"[*] ✓ Post link: {post_link}")
    except Exception as e:
        print(f"[!] Could not collect post link from profile: {e}")
        current = driver.current_url
        if '/p/' in current:
            post_link = current
            print(f"[*] Fallback link from URL: {post_link}")

    if post_link:
        save_link(post_link)

    return post_link


# ── Main Instagram posting function ──────────────────────────────────────────

def _fresh_login(driver, wait, email, password, cookies_path):
    """Login or restore session. Returns True on success."""
    driver.get("https://www.instagram.com/")
    time.sleep(3)
    if load_cookies(driver, cookies_path):
        driver.refresh()
        time.sleep(5)
    if check_if_logged_in(driver):
        print(f"[*] {email} — logged in via cookies.")
        save_cookies(driver, cookies_path)
        return True
    print(f"[*] {email} — logging in fresh...")
    driver.get("https://www.instagram.com/accounts/login/")
    time.sleep(random.uniform(3, 5))
    try:
        username_input = wait.until(EC.element_to_be_clickable(
            (By.XPATH, "//input[@name='username'] | //input[@type='text']")
        ))
        password_input = driver.find_element(
            By.XPATH, "//input[@name='password'] | //input[@type='password']"
        )
        human_type(username_input, email)
        time.sleep(random.uniform(0.5, 1.5))
        human_type(password_input, password)
        time.sleep(random.uniform(0.5, 1.5))
        password_input.send_keys(Keys.ENTER)
        wait.until(EC.presence_of_element_located(
            (By.XPATH, "//*[@aria-label='Home'] | //svg[@aria-label='Home']")
        ))
        print(f"[*] {email} — login successful!")
        save_cookies(driver, cookies_path)
        time.sleep(random.uniform(2, 4))
        return True
    except Exception as e:
        print(f"[!] Login failed for {email}: {e}")
        return False


def _post_n_for_account(email, password, posts, images, n, post_counter, accounts):
    """
    Open a session for `email`, post `n` times, close session.
    Updates accounts[email]['posts_done'] after each success.
    Returns number of successful posts.
    """
    cookies_path = os.path.join(BASE_DIR, f"cookies_{email.split('@')[0]}.pkl")
    driver = make_driver()
    wait   = WebDriverWait(driver, 15)
    done   = 0

    try:
        if not _fresh_login(driver, wait, email, password, cookies_path):
            print(f"[!] Could not log in for {email} — skipping round.")
            return 0
        handle_popups(driver)

        for i in range(n):
            post_counter[0] += 1
            post_num   = post_counter[0]
            posts_done = accounts[email].get('posts_done', 0)

            print(f"\n{'='*55}")
            print(f"[*] Account: {email}  |  Post {posts_done+1}/{TOTAL_PER_ACCOUNT}  |  Global #{post_num}")
            print(f"{'='*55}")

            caption_text = get_random_post_caption(posts)
            image_path   = random.choice(images)
            print(f"[*] Image  : {os.path.basename(image_path)}")
            print(f"[*] Caption: {caption_text[:80].strip()}...")

            success = False
            for attempt in range(1, MAX_RETRIES + 1):
                if not is_driver_alive(driver):
                    print(f"[!] Browser died — restarting...")
                    try:
                        safe_quit_driver(driver)
                    except:
                        pass
                    time.sleep(3)
                    driver = make_driver()
                    wait   = WebDriverWait(driver, 15)
                    if not _fresh_login(driver, wait, email, password, cookies_path):
                        print(f"[!] Re-login failed — skipping post.")
                        return done
                    handle_popups(driver)

                try:
                    print(f"[*] Attempt {attempt}/{MAX_RETRIES}...")
                    do_single_post(driver, wait, email, caption_text, image_path, post_num)
                    success = True
                    break
                except Exception as e:
                    import traceback
                    print(f"[!] Post {post_num} attempt {attempt} failed: {e}")
                    traceback.print_exc()
                    os.makedirs('logs', exist_ok=True)
                    try:
                        driver.save_screenshot(f"logs/err_post{post_num}_a{attempt}.png")
                    except:
                        pass
                    if attempt < MAX_RETRIES:
                        time.sleep(attempt * 10)
                        try:
                            driver.find_element(By.XPATH,
                                "//div[@role='dialog']//button[contains(.,'Discard')]"
                                " | //button[contains(.,'Discard')]"
                            ).click()
                            time.sleep(1)
                        except:
                            pass
                    else:
                        print(f"[!] Post {post_num} skipped after {MAX_RETRIES} attempts.")

            if success:
                done += 1
                accounts[email]['posts_done'] = accounts[email].get('posts_done', 0) + 1
                save_account_state(accounts)
                print(f"[*] ✓ Post done. Total for {email}: {accounts[email]['posts_done']}")
            else:
                print(f"[!] Post {post_num} could not be completed — moving on.")

            # RocketIndexer batch check
            batch_size = 5
            try:
                pending = load_pending_links()
                if len(pending) >= batch_size:
                    batch = pending[:batch_size]
                    print(f"\n[*] {len(pending)} pending links — submitting batch of {batch_size}...")
                    submit_to_rocketindexer(batch)
                    time.sleep(3)
                    if not is_driver_alive(driver):
                        driver = make_driver()
                        wait   = WebDriverWait(driver, 15)
                        _fresh_login(driver, wait, email, password, cookies_path)
                        handle_popups(driver)
            except Exception as e:
                print(f"[!] RocketIndexer error (non-fatal): {e}")

            # Delay between posts within same account
            if i < n - 1:
                pd = accounts[email].get('posts_done', 0)
                if pd <= 5:
                    delay = random.uniform(180, 300)   # 3–5 min
                elif pd <= 20:
                    delay = random.uniform(120, 180)   # 2–3 min
                else:
                    delay = random.uniform(60, 120)    # 1–2 min
                print(f"[*] Waiting {delay/60:.1f} min before next post...")
                time.sleep(delay)

    finally:
        print(f"\n[*] Closing session for {email}...")
        time.sleep(2)
        safe_quit_driver(driver)
        time.sleep(2)

    return done


def run_all_accounts():
    """
    New flow:
    1. Open all account browsers in parallel using saved cookies
    2. Round-robin posting: 5 posts per account → rotate → repeat
    3. Close all browsers when done
    """
    accounts = load_accounts()
    if not accounts:
        print("[!] No accounts in accounts.json. Run main.py first.")
        return

    active = {k: v for k, v in accounts.items() if v.get('confirmed', False)}
    if not active:
        print("[!] No confirmed accounts found.")
        return

    posts  = load_csv_posts()
    images = get_all_images()

    if not images:
        print("[!] No images in uploads/. Aborting.")
        return
    if not posts:
        print("[!] No posts loaded from keywords.csv. Aborting.")
        return

    print(f"\n[*] {len(active)} confirmed account(s).")
    print(f"[*] {len(posts)} CSV posts, {len(images)} images.")
    print(f"[*] Strategy: {POSTS_PER_ACCOUNT} posts/account → rotate → {TOTAL_PER_ACCOUNT} total each.\n")

    account_list = list(active.keys())

    # ── Phase 1: Open all browsers in parallel using saved cookies ────────────
    print("[*] Opening all account browsers using saved cookies...")
    sessions = {}  # email → {'driver': ..., 'wait': ...}

    for email in account_list:
        acc          = active[email]
        cookies_path = os.path.join(BASE_DIR, f"cookies_{email.split('@')[0]}.pkl")
        print(f"[*] Opening browser for: {email}")
        driver = make_driver()
        wait   = WebDriverWait(driver, 15)
        try:
            driver.get("https://www.instagram.com/")
            time.sleep(2)
            if os.path.exists(cookies_path):
                load_cookies(driver, cookies_path)
                driver.refresh()
                time.sleep(4)
            if check_if_logged_in(driver):
                print(f"[*] {email} — logged in via cookies ✓")
                handle_popups(driver)
                sessions[email] = {'driver': driver, 'wait': wait}
            else:
                print(f"[!] {email} — cookie login failed, trying fresh login...")
                if _fresh_login(driver, wait, email, acc['password'], cookies_path):
                    handle_popups(driver)
                    sessions[email] = {'driver': driver, 'wait': wait}
                else:
                    print(f"[!] {email} — could not login, skipping.")
                    safe_quit_driver(driver)
        except Exception as e:
            print(f"[!] Failed to open session for {email}: {e}")
            safe_quit_driver(driver)

    if not sessions:
        print("[!] No sessions opened. Aborting.")
        return

    print(f"\n[*] {len(sessions)} browser(s) open and logged in. Starting posting...\n")

    # ── Phase 2: Round-robin posting across open sessions ─────────────────────
    post_counter = [0]

    try:
        while True:
            all_done = all(
                accounts[k].get('posts_done', 0) >= TOTAL_PER_ACCOUNT
                for k in account_list if k in sessions
            )
            if all_done:
                break

            for email in account_list:
                if email not in sessions:
                    continue

                acc        = accounts[email]
                posts_done = acc.get('posts_done', 0)

                if posts_done >= TOTAL_PER_ACCOUNT:
                    print(f"[*] {email} — done ({posts_done} posts). Skipping.")
                    continue

                this_round = min(POSTS_PER_ACCOUNT, TOTAL_PER_ACCOUNT - posts_done)
                driver     = sessions[email]['driver']
                wait       = sessions[email]['wait']

                print(f"\n{'#'*55}")
                print(f"[*] Account : {email}")
                print(f"[*] Progress: {posts_done}/{TOTAL_PER_ACCOUNT}  |  This round: {this_round}")
                print(f"{'#'*55}")

                cookies_path = os.path.join(BASE_DIR, f"cookies_{email.split('@')[0]}.pkl")

                for i in range(this_round):
                    post_counter[0] += 1
                    post_num   = post_counter[0]
                    posts_done = accounts[email].get('posts_done', 0)

                    print(f"\n{'='*55}")
                    print(f"[*] Account: {email}  |  Post {posts_done+1}/{TOTAL_PER_ACCOUNT}  |  Global #{post_num}")
                    print(f"{'='*55}")

                    caption_text = get_random_post_caption(posts)
                    image_path   = random.choice(images)
                    print(f"[*] Image  : {os.path.basename(image_path)}")
                    print(f"[*] Caption: {caption_text[:80].strip()}...")

                    success = False
                    for attempt in range(1, MAX_RETRIES + 1):
                        if not is_driver_alive(driver):
                            print(f"[!] Browser died — restarting for {email}...")
                            try:
                                safe_quit_driver(driver)
                            except:
                                pass
                            time.sleep(3)
                            driver = make_driver()
                            wait   = WebDriverWait(driver, 15)
                            sessions[email] = {'driver': driver, 'wait': wait}
                            if not _fresh_login(driver, wait, email, acc['password'], cookies_path):
                                print(f"[!] Re-login failed for {email}.")
                                break
                            handle_popups(driver)

                        try:
                            print(f"[*] Attempt {attempt}/{MAX_RETRIES}...")
                            do_single_post(driver, wait, email, caption_text, image_path, post_num)
                            success = True
                            break
                        except Exception as e:
                            import traceback
                            print(f"[!] Post {post_num} attempt {attempt} failed: {e}")
                            traceback.print_exc()
                            os.makedirs('logs', exist_ok=True)
                            try:
                                driver.save_screenshot(f"logs/err_post{post_num}_a{attempt}.png")
                            except:
                                pass
                            if attempt < MAX_RETRIES:
                                time.sleep(attempt * 10)
                                try:
                                    driver.find_element(By.XPATH,
                                        "//div[@role='dialog']//button[contains(.,'Discard')]"
                                        " | //button[contains(.,'Discard')]"
                                    ).click()
                                    time.sleep(1)
                                except:
                                    pass

                    if success:
                        accounts[email]['posts_done'] = accounts[email].get('posts_done', 0) + 1
                        save_account_state(accounts)
                        print(f"[*] ✓ Post done. Total for {email}: {accounts[email]['posts_done']}")
                    else:
                        print(f"[!] Post {post_num} could not be completed — moving on.")

                    # RocketIndexer batch check
                    batch_size = 5
                    try:
                        pending = load_pending_links()
                        if len(pending) >= batch_size:
                            batch = pending[:batch_size]
                            print(f"\n[*] Submitting {len(batch)} links to RocketIndexer...")
                            submit_to_rocketindexer(batch)
                            time.sleep(3)
                    except Exception as e:
                        print(f"[!] RocketIndexer error (non-fatal): {e}")

                    # Delay between posts within same account
                    if i < this_round - 1:
                        pd = accounts[email].get('posts_done', 0)
                        if pd <= 5:
                            delay = random.uniform(180, 300)
                        elif pd <= 20:
                            delay = random.uniform(120, 180)
                        else:
                            delay = random.uniform(60, 120)
                        print(f"[*] Waiting {delay/60:.1f} min before next post...")
                        time.sleep(delay)

                print(f"\n[*] Round done for {email}. Pausing 10s before next account...")
                time.sleep(10)

    finally:
        # ── Phase 3: Close all browsers ───────────────────────────────────────
        print("\n[*] Closing all browsers...")
        for email, sess in sessions.items():
            try:
                safe_quit_driver(sess['driver'])
                time.sleep(1)
            except:
                pass

    # Submit any remaining links
    try:
        remaining = load_pending_links()
        if remaining:
            print(f"\n[*] Submitting remaining {len(remaining)} links...")
            for i in range(0, len(remaining), 5):
                submit_to_rocketindexer(remaining[i:i+5])
                time.sleep(3)
    except Exception as e:
        print(f"[!] Final RocketIndexer error: {e}")

    print(f"\n[*] ✓ All accounts completed {TOTAL_PER_ACCOUNT} posts each!")


# Keep login_and_upload for backward compatibility (single account)
def login_and_upload(email=None, password=None):
    accounts = load_accounts()
    if email and password:
        if email not in accounts:
            accounts[email] = {"email": email, "password": password, "confirmed": True, "posts_done": 0}
            save_account_state(accounts)
    run_all_accounts()


if __name__ == "__main__":
    run_all_accounts()
