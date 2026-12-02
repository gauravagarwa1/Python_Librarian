from pathlib import Path
from playwright.sync_api import sync_playwright

OUTPUT = Path("docs/screenshots")
OUTPUT.mkdir(parents=True, exist_ok=True)
BASE = "http://127.0.0.1:5000"

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={"width": 1440, "height": 1000}, device_scale_factor=1)

    page.goto(f"{BASE}/login", wait_until="networkidle")
    page.screenshot(path=str(OUTPUT / "01-library-login.png"), full_page=True)

    page.locator("#username").fill("student1")
    page.locator("#password").fill("student123")
    page.locator('button[type="submit"]').click()
    page.wait_for_url("**/student", timeout=30000)

    page.goto(f"{BASE}/books", wait_until="networkidle")
    page.screenshot(path=str(OUTPUT / "02-book-catalogue.png"), full_page=True)

    issue_button = page.locator("form button.btn-issue:not([disabled])").first
    if issue_button.count():
        issue_button.click()
        page.wait_for_load_state("networkidle")

    page.goto(f"{BASE}/student", wait_until="networkidle")
    page.screenshot(path=str(OUTPUT / "03-student-dashboard.png"), full_page=True)

    page.goto(f"{BASE}/logout", wait_until="networkidle")
    page.goto(f"{BASE}/login", wait_until="networkidle")
    page.locator("#username").fill("librarian")
    page.locator("#password").fill("admin123")
    page.locator('button[type="submit"]').click()
    page.wait_for_url("**/librarian", timeout=30000)
    page.screenshot(path=str(OUTPUT / "04-librarian-dashboard.png"), full_page=True)

    browser.close()
print("Captured four Campus Library Desk application screens.")
