from playwright.sync_api import sync_playwright

def run():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.goto('https://www.instagram.com/accounts/emailsignup/')
        page.wait_for_timeout(5000)
        
        selects = page.evaluate('''() => {
            return Array.from(document.querySelectorAll('select')).map(s => s.title || s.name || s.id);
        }''')
        print(f"Select elements found: {len(selects)}")
        print(selects)
            
        browser.close()

if __name__ == "__main__":
    run()
