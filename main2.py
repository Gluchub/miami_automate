from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
import time
from supabase import create_client
import os
from dotenv import load_dotenv
import sys
from bs4 import BeautifulSoup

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
    env_dataset = os.getenv("DATASET", "MIAMI").upper()
    print(f"[DATASET] Using ENV → {env_dataset}", flush=True)

    return env_dataset

SUPABASE = create_client(
    os.getenv("SUPABASE_URL"),
    os.getenv("SUPABASE_SERVICE_ROLE_KEY")
)

DATASET = get_dataset()


UMS_EMAIL = os.getenv("MIAMI_EMAIL")
UMS_PASSWORD = os.getenv(f"MIAMI_PASSWORD")

LOGIN_URL = "https://www2.miamidadeclerk.gov/Usermanagementservices/?hs=ocsb"
OCS_URL = "https://www2.miamidadeclerk.gov/ocs/"

# ⭐ GLOBAL DRIVER (IMPORTANT)
driver = None
wait = None


# ---------------- LOGIN ----------------
def login_ums():
    global driver, wait

    options = Options()
    #options.add_argument("--headless=new")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--window-size=1920,1080")
    options.add_argument("--disable-blink-features=AutomationControlled")

    driver = webdriver.Chrome(options=options)
    wait = WebDriverWait(driver, 30)

    print("Opening UMS Login...")
    driver.get(LOGIN_URL)

    email_input = wait.until(EC.visibility_of_element_located((By.ID, "userName")))
    password_input = wait.until(EC.visibility_of_element_located((By.ID, "password")))
    login_button = wait.until(EC.element_to_be_clickable((By.NAME, "btnCall")))

    email_input.clear()
    email_input.send_keys(UMS_EMAIL)

    password_input.clear()
    password_input.send_keys(UMS_PASSWORD)

    login_button.click()

    print("Waiting login redirect...")
    time.sleep(8)

    print("Opening OCS page after login...")
    driver.get(OCS_URL)

    wait.until(EC.presence_of_element_located((By.ID, "root")))

    print(" Login + OCS load successful")


# ---------------- UTIL ----------------
def scroll_to_element_and_bottom(driver, element):
    driver.execute_script("arguments[0].scrollIntoView({block:'center'});", element)
    time.sleep(0.5)
    driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
    time.sleep(1)


# ---------------- SCRAPER ----------------
def scrape_case(case_year_value, case_seq_value, case_code_value, case_location_value):
    global driver, wait

    try:
        driver.get(OCS_URL)

        wait.until(EC.presence_of_element_located((By.ID, "root")))

        local_case_btn = wait.until(
            EC.element_to_be_clickable(
                (By.XPATH, "//span[contains(@class,'cursorPointer') and contains(text(),'Local Case')]")
            )
        )
        local_case_btn.click()
        time.sleep(2)

        wait.until(EC.presence_of_element_located((By.XPATH, "//h2[text()='Local Case Search']")))

        select_year = Select(wait.until(EC.element_to_be_clickable((By.ID, "caseYear"))))
        select_year.select_by_value(case_year_value)

        case_sequence = wait.until(EC.presence_of_element_located((By.ID, "caseSeq")))
        case_sequence.clear()
        case_sequence.send_keys(case_seq_value)

        select_case_code = Select(wait.until(EC.presence_of_element_located((By.ID, "caseCode"))))
        select_case_code.select_by_value(case_code_value)

        select_case_location = Select(wait.until(EC.presence_of_element_located((By.ID, "caseLocation"))))
        select_case_location.select_by_value(case_location_value)

        time.sleep(3)

        search_btn = wait.until(
            EC.element_to_be_clickable((By.XPATH, "//button[normalize-space()='Search']"))
        )
        search_btn.click()

        time.sleep(6)

        wait.until(EC.presence_of_element_located((By.XPATH, "//table")))

        # STATUS
        try:
            status_parent = wait.until(
                EC.presence_of_element_located(
                    (By.XPATH, "//span[normalize-space()='Case Status :']/parent::*")
                )
            )
            status_text = status_parent.text.replace("Case Status :", "").strip()
        except:
            status_text = None

        # DOCKET TAB
        dockets_header = wait.until(
            EC.element_to_be_clickable(
                (By.XPATH, "//p[normalize-space()='Dockets']/parent::div/parent::div")
            )
        )

        scroll_to_element_and_bottom(driver, dockets_header)
        dockets_header.click()

        # workinggg 1
        # def get_field(card, name):
        #     try:
        #         return card.find_element(
        #             By.CSS_SELECTOR,
        #             f'p[data-id="{name}"]'
        #         ).text.strip()
        #     except:
        #         return None


        # cards = WebDriverWait(driver, 20).until(
        #     EC.presence_of_all_elements_located(
        #         (By.CSS_SELECTOR, "div.NonClickableTitleSearchTab")
        #     )
        # )

        # first_docket_card = None

        # for card in cards:
        #     try:
        #         # Real docket must have BOTH
        #         date_el = card.find_element(By.CSS_SELECTOR, 'p[data-id="Date"]')
        #         entry_el = card.find_element(By.CSS_SELECTOR, 'p[data-id="Docket Entry"]')

        #         date_text = date_el.text.strip()
        #         entry_text = entry_el.text.strip()

        #         if date_text and entry_text:
        #             first_docket_card = card
        #             break

        #     except:
        #         continue

        # if not first_docket_card:
        #     raise Exception("No docket cards found")

        # docket_data = {
        #     "DIN": get_field(first_docket_card, "DIN"),
        #     "Date": get_field(first_docket_card, "Date"),
        #     "Book/Page": get_field(first_docket_card, "Book/Page"),
        #     "Event Type": get_field(first_docket_card, "Event Type"),
        #     "Docket Entry": get_field(first_docket_card, "Docket Entry"),
        #     "Comments": get_field(first_docket_card, "Comments")
        # }
        #working 1 ended

        
        #working 2nd
        complete_block= WebDriverWait(driver, 20).until(
            EC.presence_of_all_elements_located(
                (By.CSS_SELECTOR, "div.TabSearchOuterContainer")
            )
        )
        

        for i, complete_bloc in enumerate(complete_block):

            if i==3:
                final_html_extracted= str(complete_bloc.get_attribute("outerHTML"))
                soup = BeautifulSoup(final_html_extracted, "html.parser")

                cards = soup.select("div.NonClickableTitleSearchTab, div.TitleSearchTab")

                first_docket = None

                for card in cards:
                    if card.select_one('p[data-id="Docket Entry"]'):
                        first_docket = card
                        break

                def get_field(card, name):
                    el = card.select_one(f'p[data-id="{name}"]')
                    return el.get_text(strip=True) if el else ""

                if first_docket:
                    docket_data = {
                        "DIN": get_field(first_docket, "DIN"),
                        "Date": get_field(first_docket, "Date"),
                        "Book/Page": get_field(first_docket, "Book/Page"),
                        "Event Type": get_field(first_docket, "Event Type"),
                        "Docket Entry": get_field(first_docket, "Docket Entry"),
                        "Comments": get_field(first_docket, "Comments"),
                    }
        #woring 2nd ended            
        
        #print("docket_data", docket_data)
        time.sleep(2)

        docket_date = docket_data.get("Date")

        docket_description = f"""Book/Page : {docket_data.get("Book/Page")}, Event Type : {docket_data.get('Event Type')}, Docket Entry: {docket_data.get('Docket Entry')}, DIN: {docket_data.get('DIN')}"""

        additional_text = docket_data.get("Comments")

        return {
            "status": status_text,
            "docket_date": docket_date,
            "docket_description": docket_description,
            "additional_text": additional_text,
        }

    except Exception as e:
        return {"error": str(e)}


# ---------------- SAFE SCRAPE ----------------
def safe_scrape(case_year_value, case_seq_value, case_code_value, case_code_location, retries=5):
    for attempt in range(retries):
        result = scrape_case(case_year_value, case_seq_value, case_code_value, case_code_location)
        if result.get("error"):
            print(f" Scrape failed attempt {attempt+1}")
            time.sleep(2)
            continue
        return result
    return {"error": "Failed after retries"}

def safe_date(value):
    if not value:
        return None
    value = str(value).strip()
    if value == "":
        return None
    return value


# ---------------- MAIN ----------------
if __name__ == '__main__':

    login_ums()  # ⭐ LOGIN ONCE

    table = "broward_data" if DATASET == "BROWARD" else "miami_data"

    rows = SUPABASE.table(table) \
        .select("caseNo, docketDate, docketDescriptionLatest") \
        .execute().data

    for r in rows:

        # if r["docketDate"] and r["docketDescriptionLatest"]:
        #     continue

        case_number = r["caseNo"]

        try:
            year, seq, code, location = case_number.split("-")
        except:
            continue

        print("Scraping:", case_number)

        docket = safe_scrape(year, seq, code, location)
        
        if "error" in docket:
            print(" Failed to scrape:", docket["error"])
            continue
        
        if not docket:
            continue

        SUPABASE.table(table).update({
            "status": docket["status"],
            "docketDate": safe_date(docket["docket_date"]),
            "docketDescriptionLatest": docket["docket_description"],
            "additionalText": docket["additional_text"]
        }).eq("caseNo", case_number).execute()
        
        print({
            "status": docket["status"],
            "docketDate": safe_date(docket["docket_date"]),
            "docketDescriptionLatest": docket["docket_description"],
            "additionalText": docket["additional_text"]
        })
        print(" Updated:", case_number)

    print("Finished all rows. Chrome still open.")