"""
Attendance Bot - Auto-marks attendance on your college portal for MULTIPLE accounts.
Monitors 3 class slots and catches attendance popups within the 15-min window.
"""

import json
import time
import logging
import sys
import random
from datetime import datetime, time as dtime
from pathlib import Path

# Force UTF-8 stdout/stderr encoding on Windows to prevent UnicodeEncodeError with emojis
if sys.platform.startswith("win"):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    NoSuchElementException, TimeoutException, WebDriverException,
    StaleElementReferenceException
)
from webdriver_manager.chrome import ChromeDriverManager

try:
    from plyer import notification as desktop_notify
    NOTIFY_AVAILABLE = True
except ImportError:
    NOTIFY_AVAILABLE = False

# ─── Logging ──────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler("attendance_bot.log", encoding="utf-8"),
        logging.StreamHandler()
    ]
)
log = logging.getLogger(__name__)

CONFIG_FILE = Path("config.json")

DEFAULT_CONFIG = {
    "portal_url": "https://your-college-portal.com/login",
    "accounts": [
        {"username": "user1@gmail.com", "password": "pw1"}
    ],
    "username_selector": "#email-input",
    "password_selector": "#password-input",
    "login_button_selector": "#login-submit-button",
    "attendance_button_keywords": ["Mark Attendance", "Attendance", "Present", "Mark Present", "Mark Your Attendance"],
    "attendance_button_selector": "",
    "popup_selector": "",
    "classes": [
        {"name": "Class 1", "start": "14:00", "end": "16:00"},
        {"name": "Class 2", "start": "16:30", "end": "19:00"},
        {"name": "Class 3", "start": "19:15", "end": "20:30"}
    ],
    "attendance_window_minutes": 15,
    "check_interval_seconds": 600,
    "headless": False
}


def load_config():
    if not CONFIG_FILE.exists():
        with open(CONFIG_FILE, "w") as f:
            json.dump(DEFAULT_CONFIG, f, indent=4)
        log.warning("config.json not found — created default. Fill it in and re-run.")
        raise SystemExit(1)
    with open(CONFIG_FILE) as f:
        cfg = json.load(f)
        # Migrate old config to new format if necessary
        if "username" in cfg and "password" in cfg and "accounts" not in cfg:
            cfg["accounts"] = [{"username": cfg["username"], "password": cfg["password"]}]
            del cfg["username"]
            del cfg["password"]
            with open(CONFIG_FILE, "w") as fw:
                json.dump(cfg, fw, indent=4)
        return cfg


def notify(title, message):
    log.info(f"NOTIFY ▶ {title}: {message}")
    if NOTIFY_AVAILABLE:
        try:
            desktop_notify.notify(
                title=title, message=message,
                app_name="Attendance Bot", timeout=10
            )
        except Exception:
            pass


def now_time():
    return datetime.now().time()


def parse_time(t_str):
    return dtime(*map(int, t_str.split(":")))


def current_class(cfg):
    now = now_time()
    for cls in cfg["classes"]:
        start = parse_time(cls["start"])
        end   = parse_time(cls["end"])
        if start <= now <= end:
            return cls
    return None


def next_class_start(cfg):
    now = now_time()
    future = []
    for cls in cfg["classes"]:
        start = parse_time(cls["start"])
        if start > now:
            future.append((start, cls))
    if not future:
        return None
    future.sort(key=lambda x: x[0])
    return future[0]


def create_driver(cfg):
    try:
        import undetected_chromedriver as uc
        opts = uc.ChromeOptions()
        if cfg.get("headless", False):
            opts.add_argument("--headless")
        opts.add_argument("--no-sandbox")
        opts.add_argument("--disable-dev-shm-usage")
        opts.add_argument("--disable-notifications")
        opts.add_argument("--start-maximized")
        return uc.Chrome(options=opts)
    except Exception as uc_err:
        opts = Options()
        if cfg.get("headless", False):
            opts.add_argument("--headless=new")
        opts.add_argument("--no-sandbox")
        opts.add_argument("--disable-dev-shm-usage")
        opts.add_argument("--disable-notifications")
        opts.add_argument("--start-maximized")
        service = Service(ChromeDriverManager().install())
        return webdriver.Chrome(service=service, options=opts)


def login(driver, cfg, account):
    log.info(f"[{account['username']}] Opening portal: {cfg['portal_url']}")
    driver.get(cfg["portal_url"])
    wait = WebDriverWait(driver, 20)
    try:
        u = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, cfg.get("username_selector", "#email-input"))))
        u.clear(); u.send_keys(account["username"])
        p = driver.find_element(By.CSS_SELECTOR, cfg.get("password_selector", "#password-input"))
        p.clear(); p.send_keys(account["password"])
        driver.find_element(By.CSS_SELECTOR, cfg.get("login_button_selector", "#login-submit-button")).click()
        time.sleep(3)
        log.info(f"✅ [{account['username']}] Logged in successfully.")
        return True
    except (NoSuchElementException, TimeoutException) as e:
        log.error(f"[{account['username']}] Login failed: {e}")
        return False


def find_button_by_keywords(driver, keywords):
    for kw in keywords:
        kw_lower = kw.lower()
        xpath = (
            f"//button[contains(translate(normalize-space(.), "
            f"'ABCDEFGHIJKLMNOPQRSTUVWXYZ','abcdefghijklmnopqrstuvwxyz'), '{kw_lower}')]"
            f" | //a[contains(translate(normalize-space(.), "
            f"'ABCDEFGHIJKLMNOPQRSTUVWXYZ','abcdefghijklmnopqrstuvwxyz'), '{kw_lower}')]"
            f" | //input[contains(translate(@value, "
            f"'ABCDEFGHIJKLMNOPQRSTUVWXYZ','abcdefghijklmnopqrstuvwxyz'), '{kw_lower}')]"
            f" | //div[contains(translate(normalize-space(.), "
            f"'ABCDEFGHIJKLMNOPQRSTUVWXYZ','abcdefghijklmnopqrstuvwxyz'), '{kw_lower}') and @role='button']"
        )
        try:
            elements = driver.find_elements(By.XPATH, xpath)
            for el in elements:
                try:
                    if el.is_displayed() and el.is_enabled():
                        return el
                except StaleElementReferenceException:
                    continue
        except Exception:
            continue
    return None

def find_attendance_element(driver, cfg):
    # 1. Selectors
    for sel_key in ["popup_selector", "attendance_button_selector"]:
        if cfg.get(sel_key):
            try:
                el = driver.find_element(By.CSS_SELECTOR, cfg[sel_key])
                if el.is_displayed() and el.is_enabled(): return el
            except NoSuchElementException: pass

    # 2. Keywords
    keywords = cfg.get("attendance_button_keywords", [])
    el = find_button_by_keywords(driver, keywords)
    if el: return el

    # 3. Modals
    try:
        modals = driver.find_elements(By.XPATH, "//*[contains(@class,'modal') or contains(@class,'popup') or contains(@class,'dialog')]")
        for modal in modals:
            try:
                if modal.is_displayed() and any(kw.lower() in modal.text.lower() for kw in keywords):
                    btns = modal.find_elements(By.TAG_NAME, "button")
                    for btn in btns:
                        if btn.is_displayed() and btn.is_enabled(): return btn
            except StaleElementReferenceException:
                continue
    except Exception:
        pass
    return None


def try_mark_attendance(driver, cfg, account, class_name):
    try:
        driver.refresh()
        time.sleep(random.uniform(2.0, 5.0))
    except WebDriverException:
        return False

    el = find_attendance_element(driver, cfg)
    if el:
        try:
            driver.execute_script("arguments[0].scrollIntoView({block:'center'});", el)
            delay = random.uniform(2.0, 4.0)
            time.sleep(delay)
            el.click()
            ts = datetime.now().strftime("%I:%M:%S %p")
            log.info(f"✅ [{account['username']}] [{class_name}] Clicked Mark Attendance at {ts}")
            
            # Wait briefly for "Back to course page" modal/button
            time.sleep(1.0)
            back_btn = find_button_by_keywords(driver, ["Back to course", "Back to course page", "Back to Course"])
            if back_btn:
                log.info(f"[{account['username']}] Found 'Back to course page' button. Clicking it...")
                back_btn.click()
                log.info(f"[{account['username']}] Clicked 'Back to course page' successfully.")
            else:
                log.warning(f"[{account['username']}] Could not find 'Back to course page' button. It might not be visible.")
            
            notify(f"✅ Attendance Marked — {account['username']}", f"Clicked at {ts} for {class_name}.")
            return True
        except Exception as e:
            log.warning(f"[{account['username']}] Found element but click failed: {e}")
    return False


def wait_until(target_time_str, label):
    target = parse_time(target_time_str)
    now = now_time()
    if now >= target: return
    diff_seconds = ((target.hour * 3600 + target.minute * 60) - (now.hour * 3600 + now.minute * 60 + now.second))
    if diff_seconds > 0:
        log.info(f"⏳ Waiting {diff_seconds//60}m {diff_seconds%60}s until {label}...")
        time.sleep(diff_seconds)


def run_bot():
    cfg = load_config()
    classes = cfg["classes"]
    interval = cfg.get("check_interval_seconds", 600)
    accounts = cfg.get("accounts", [])
    
    if not accounts:
        log.error("No accounts found in config.json! Please add them.")
        return

    log.info("=" * 60)
    log.info(f"    Attendance Bot — {len(accounts)} Accounts | 3 Classes Today")
    log.info("=" * 60)
    for c in classes: log.info(f"  📚 {c['name']}: {c['start']} – {c['end']}")
    log.info("=" * 60)

    if now_time() > parse_time(classes[-1]["end"]):
        log.info("All classes are already over for today. Exiting.")
        return

    if now_time() < parse_time(classes[0]["start"]):
        wait_until(classes[0]["start"], classes[0]["name"])

    # Initialize a browser for each account
    sessions = []
    marked = {acc["username"]: {c["name"]: False for c in classes} for acc in accounts}
    
    for acc in accounts:
        log.info(f"Initializing browser for {acc['username']}...")
        driver = create_driver(cfg)
        if login(driver, cfg, acc):
            sessions.append({"account": acc, "driver": driver})
        else:
            driver.quit()
            
    if not sessions:
        log.error("Failed to log in to any accounts. Exiting.")
        return
        
    notify("Attendance Bot 🟢", f"Monitoring classes for {len(sessions)} accounts.")

    try:
        while True:
            now = now_time()
            if now > parse_time(classes[-1]["end"]):
                log.info("All classes finished for today.")
                break

            active = current_class(cfg)
            if active:
                cls_name = active["name"]
                log.info(f"[{datetime.now().strftime('%H:%M:%S')}] In {cls_name} — scanning attendance for all accounts...")
                
                for session in sessions:
                    acc = session["account"]
                    driver = session["driver"]
                    
                    if not marked[acc["username"]][cls_name]:
                        success = try_mark_attendance(driver, cfg, acc, cls_name)
                        if success:
                            marked[acc["username"]][cls_name] = True
            else:
                nxt = next_class_start(cfg)
                if nxt:
                    nxt_time_str, nxt_cls = nxt
                    log.info(f"Break time. Next: {nxt_cls['name']} at {nxt_cls['start']}")
                    wait_until(nxt_cls["start"], nxt_cls["name"])
                    continue
                else:
                    break

            actual_sleep = interval + random.randint(-max(1, interval // 10), max(1, interval // 10))
            actual_sleep = max(5, actual_sleep)
            log.info(f"Sleeping for {actual_sleep} seconds until next check...")
            time.sleep(actual_sleep)

    except KeyboardInterrupt:
        log.info("Bot stopped manually.")
    except Exception as e:
        log.error(f"Unexpected error: {e}", exc_info=True)
    finally:
        for session in sessions:
            try: session["driver"].quit()
            except: pass

        log.info("=" * 60)
        log.info("ATTENDANCE SUMMARY:")
        for acc in accounts:
            usr = acc["username"]
            log.info(f"User: {usr}")
            for cls in classes:
                status = "✅ Marked" if marked[usr].get(cls["name"]) else "❌ NOT marked"
                log.info(f"  {cls['name']}: {status}")
        log.info("=" * 60)


if __name__ == "__main__":
    run_bot()
