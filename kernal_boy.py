import os
import time
import json
import requests
from datetime import datetime
from dotenv import load_dotenv
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from supabase import create_client
import sys

load_dotenv()

def get_dataset():
    # CLI ARG PRIORITY
    if len(sys.argv) > 1:
        arg_dataset = sys.argv[1].strip().upper()

        if arg_dataset in ["MIAMI", "BROWARD"]:
            print(f"[DATASET] Using CLI argument {arg_dataset}", flush=True)
            return arg_dataset
        else:
            print(f"[WARNING] Invalid dataset arg {arg_dataset}", flush=True)

    # FALLBACK TO ENV
    env_dataset = os.getenv("DATASET", "BROWARD").upper()
    print(f"[DATASET] Using ENV → {env_dataset}", flush=True)

    return env_dataset

# ---------------- CONFIG ----------------
LOGIN_URL = "https://www.reifax.com/auth/login"
USER_EMAIL = os.getenv("REFAX_EMAIL")
USER_PASSWORD = os.getenv("REFAX_PASSWORD")
DATASET = get_dataset()  # BROWARD or MIAMI

SUPABASE = create_client(
    os.getenv("SUPABASE_URL"),
    os.getenv("SUPABASE_SERVICE_ROLE_KEY")
)
# ----------------------------------------


def mark_automation_completed():
    try:
        SUPABASE.table("automationv2").insert({
            "rpistatus": True,
            "dashboardstatus": False
        }).execute()

        print("Automation row inserted successfully", flush=True)

    except Exception as e:
        print(f"Failed to insert automation row: {e}", flush=True)


# ---------------- REIFAX LOGIN ----------------
def login_to_refax(url, email, password, headless=False):
    options = Options()
    if headless:
        options.add_argument("--headless=new")
        options.add_argument("--disable-gpu")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        
    options.add_argument("--window-size=1280,800")

    driver = webdriver.Chrome(options=options)
    wait = WebDriverWait(driver, 20)

    try:
        driver.get(url)

        email_field = wait.until(
            EC.visibility_of_element_located((By.ID, "InputEmail"))
        )
        password_field = wait.until(
            EC.visibility_of_element_located((By.ID, "InputPassword"))
        )
        sign_in_button = wait.until(
            EC.element_to_be_clickable(
                (By.XPATH, "//button[normalize-space()='Sign in']")
            )
        )

        email_field.clear()
        email_field.send_keys(email)

        password_field.clear()
        password_field.send_keys(password)

        sign_in_button.click()

        # 4. Wait for dashboard grid after login
        print("Waiting for dashboard grid to load...")
        time.sleep(19)
        # 2️⃣ Grid must exist (ExtJS injects it hidden first)
        wait.until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, "div.reifaxGrid")
            )
        )

        # 3️⃣ At least one product card must exist
        wait.until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, "div.card-products")
            )
        )

        print(" Login successful – Dashboard loaded")

        print("Clicking first product card...")

        first_card = wait.until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, "div.reifaxGrid div.card-products[data-recordindex='0']")
            )
        )

        driver.execute_script(
            "arguments[0].scrollIntoView({block:'center'});", first_card
        )
        time.sleep(1)

        driver.execute_script("arguments[0].click();", first_card)

        print(" First product clicked")

        print("Waiting 5 seconds before clicking Manage Search...")
        
        time.sleep(5)

        driver.execute_script("""
        if (!window.__tokenHooked) {
            window.__tokenHooked = true;
            const originalRequest = Ext.Ajax.request;

            Ext.Ajax.request = function (options) {
                if (options && options.headers && options.headers.Authorization) {
                    window.__REFAX_TOKEN__ = options.headers.Authorization;
                }
                return originalRequest.apply(this, arguments);
            };
        }
        """)

        print("Clicking Manage Search button...")

        manage_search_btn = wait.until(
            EC.presence_of_element_located(
                (By.XPATH, "//a[@role='button' and @data-qtip='Manage Search']")
            )
        )

        # Scroll into view (important for ExtJS)
        driver.execute_script(
            "arguments[0].scrollIntoView({block:'center'});",
            manage_search_btn
        )
        time.sleep(1)

        # JS click avoids ExtJS event interception
        driver.execute_script("arguments[0].click();", manage_search_btn)

        print(" Manage Search clicked")

        if DATASET=="BROWARD":
            print("Waiting for search list to load...")

            broward_row = wait.until(
                EC.presence_of_element_located(
                    (
                        By.XPATH,
                        "//div[@role='option' and .//div[contains(normalize-space(),'Broward foreclosure single family')]]"
                    )
                )
            )

            # Scroll into view (critical for ExtJS virtual lists)
            driver.execute_script(
                "arguments[0].scrollIntoView({block:'center'});",
                broward_row
            )
            time.sleep(1)

            # Use JS click to avoid ExtJS click swallowing
            driver.execute_script("arguments[0].click();", broward_row)

            print(" Clicked: Broward foreclosure single family")
        else:
            print("Waiting for search list to load...")

            miami_row = wait.until(
                EC.presence_of_element_located(
                    (
                        By.XPATH,
                        "//div[@role='option' and .//div[contains(normalize-space(),'Miami-Dade Pre Foreclosure')]]"
                    )
                )
            )

            # Scroll into view (critical for ExtJS virtual lists)
            driver.execute_script(
                "arguments[0].scrollIntoView({block:'center'});",
                miami_row
            )
            time.sleep(1)

            # Use JS click to avoid ExtJS click swallowing
            driver.execute_script("arguments[0].click();", miami_row)

            print(" Clicked: Miami-Dade Pre Foreclosure")

        print("Waiting for Load button...")

        load_button = wait.until(
            EC.element_to_be_clickable(
                (
                    By.XPATH,
                    "//a[@role='button' and .//span[normalize-space()='Load']]"
                )
            )
        )

        # Scroll into view just in case
        driver.execute_script(
            "arguments[0].scrollIntoView({block:'center'});",
            load_button
        )
        time.sleep(0.5)

        # Use JS click for ExtJS reliability
        driver.execute_script("arguments[0].click();", load_button)

        print("Clicked Load button")
                        
        token = driver.execute_script("return window.__REFAX_TOKEN__ || null;")
        print("TOKEN:", token)

        return {"driver":driver,"token":token}  # 🔥 important for reuse

    except Exception as e:
        driver.save_screenshot("login_error.png")
        print(f"Login failed: {e}")
        driver.quit()
        raise



# ---------------- API EXTRACTION ----------------
# def extract_data(session, token, county):
#     payload = {
#         "_dc": int(time.time() * 1000),
#         "page": 1,
#         "start": 0,
#         "limit": 250,
#         "filter": json.dumps([
#             {"property": "geo.state", "value": "Florida"},
#             {"property": "geo.county", "value": county},
#             {"property": "searchType", "value": "PR"},
#             {"property": "geo.type.code", "value": "01"},
#             {"property": "marketvalue.pendes", "value": "P"},
#             {"property": "marketvalue.probate", "value": "N"},
#             {"property": "marketvalue.lifeestate", "value": "N"},
#             {"property": "psummary.forSale", "value": "N"},
#             {"operator": "<=", "property": "marketvalue.marketvalue", "value": 450000},
#             {"operator": "<=", "property": "marketvalue.debttv", "value": 30},
#             {"operator": ">=", "property": "pendes.filedate", "value": "2022-01-01"},
#             {"operator": ">=", "property": "mortgage.mtg_amount", "value": 1000}
#         ])
#     }

#     headers = {
#         "Authorization": token,
#         "X-Requested-With": "XMLHttpRequest",
#         "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
#         "Accept": "application/json"
#     }

#     res = session.post("https://api.reifax.com/properties/search", headers=headers, data=payload)
#     print(f"API STATUS {county}: {res.status_code}")
#     return res.json()

def extract_data(session, token, county):
    payload = {
        "_dc": int(time.time() * 1000),
        "page": 1,
        "start": 0,
        "limit": 250,
        "filter": json.dumps([
            {"property": "geo.state", "value": "Florida"},
            {"property": "geo.county", "value": county},
            {"property": "searchType", "value": "PR"},
            {"property": "geo.type.code", "value": "01"},
            {"property": "marketvalue.pendes", "value": "P"},
            {"property": "marketvalue.probate", "value": "N"},
            {"property": "marketvalue.lifeestate", "value": "N"},
            {"property": "psummary.forSale", "value": "N"},
            {"operator": "<=", "property": "marketvalue.marketvalue", "value": 450000},
            {"operator": "<=", "property": "marketvalue.debttv", "value": 30},
            {"operator": ">=", "property": "pendes.filedate", "value": "2022-01-01"},
            {"operator": ">=", "property": "mortgage.mtg_amount", "value": 1000}
        ])
    }

    headers = {
        "Authorization": token,
        "X-Requested-With": "XMLHttpRequest",
        "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
        "Accept": "application/json"
    }

    res = session.post("https://dev2api.reifax.com/properties/search", headers=headers, data=payload)
    print(f"API STATUS {county}: {res.status_code}")
    return res.json()


# ---------------- CONTACT EXTRACTION ----------------
def extract_contacts(src):
    phones, emails = set(), set()
    owner = src.get("psummary", {}).get("owner", {})

    if owner.get("phone"):
        phones.add(owner["phone"])
    if owner.get("email"):
        emails.add(owner["email"])

    for p in owner.get("phones", []):
        if p.get("phone"):
            phones.add(p["phone"])

    for c in src.get("contacts", []):
        val = c.get("value", "")
        if "@" in val:
            emails.add(val)
        elif val.isdigit():
            phones.add(val)

    phones = list(phones)
    emails = list(emails)

    return (
        phones[0] if phones else None,
        phones[1:] if len(phones) > 1 else [],
        emails
    )

def upsert_records(data, table):
    created = 0
    updated = 0
    skipped = 0

    for item in data.get("data", []):
        src = item["_source"]
        geo = src.get("geo", {})
        owner = src.get("psummary", {}).get("owner", {})
        pendes = src.get("pendes", {})
        market = src.get("marketvalue", {})

        case_no = pendes.get("case_numbe")
        if not case_no:
            skipped += 1
            continue

        phone, extra_phones, emails = extract_contacts(src)

        row = {
            "caseNo": case_no,
            "status": "NEW",
            "evaluation": False,
            "address": geo.get("address"),
            "city": geo.get("city"),
            "zip": geo.get("zip"),
            "owner": owner.get("name"),
            "ownerAddress": owner.get("address"),
            "ownerCity": owner.get("city"),
            "ownerZip": owner.get("zip"),
            "ownerState": owner.get("state"),
            "phoneNumber1": phone,
            "fileDate": pendes.get("filedate"),
            "plaintiff": pendes.get("plaintiff1"),
            "mktValue": market.get("marketvalue"),
            "email": emails[0] if emails else None,
            "extraPhones": extra_phones,
            "extraEmails": emails,
            "updatedAt": datetime.utcnow().isoformat()
        }

        # 🔍 existence check (cheap & reliable)
        exists = SUPABASE.table(table) \
            .select("caseNo") \
            .eq("caseNo", case_no) \
            .limit(1) \
            .execute()

        if exists.data:
            updated += 1
        else:
            created += 1
            # 🔄 upsert (safe either way)
            SUPABASE.table(table).upsert(row).execute()
        

    print(f"""
    Upsert completed → {table}
    Created: {created}
    Skipped already existing: {updated}
    Skipped (no caseNo): {skipped}
    """)

# ---------------- MAIN ----------------
if __name__ == "__main__":
    details = login_to_refax(
        url=LOGIN_URL,
        email=USER_EMAIL,
        password=USER_PASSWORD,
        headless=True
    )

    driver = details["driver"]
    token = details["token"]

    # 🔐 Create requests session with Selenium cookies
    session = requests.Session()
    for c in driver.get_cookies():
        session.cookies.set(
            c["name"],
            c["value"],
            domain=c.get("domain"),
            path=c.get("path", "/")
        )

    # Selenium no longer needed
    driver.quit()

    # 🚀 Fetch & upsert data
    if DATASET == "BROWARD":
        data = extract_data(session, token, "Broward")

        upsert_records(data, "broward_data")
        SUPABASE.table("automationv2").insert({
            "browardnew": True
        }).execute()
    else:
        data = extract_data(session, token, "Miami-Dade")
        upsert_records(data, "miami_data")
        SUPABASE.table("automationv2").insert({
            "miaminew": True
        }).execute()

    # we have removed this because currently we are updating the status in the automationv2 table itself
    #mark_automation_completed()