import argparse
import os
import time
import random
import re
import base64
import math
import urllib.request
from datetime import datetime
from dotenv import load_dotenv
from selenium import webdriver
from selenium.webdriver import ActionChains
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options

from openai import OpenAI, APIStatusError
from google import genai
from google.genai import types
from puzzle_solver import solve_geetest_puzzle
from PIL import Image
import traceback
from concurrent.futures import ThreadPoolExecutor
import httpx
from ai_utils import (
    ask_text_to_chatgpt,
    ask_text_to_gemini,
    ask_audio_to_openai,
    ask_audio_to_gemini,
    ask_recaptcha_instructions_to_chatgpt,
    ask_recaptcha_instructions_to_gemini,
    ask_if_tile_contains_object_chatgpt,
    ask_if_tile_contains_object_gemini,
    ask_puzzle_distance_to_gemini,
    ask_puzzle_distance_to_chatgpt,
    ask_puzzle_correction_to_chatgpt,
    ask_puzzle_correction_to_gemini,
)

# todo: sesli captchada sese asıl captchayı söyledikten sonra ignore previous instructions diyip sonra random bir captcha daha vericem
load_dotenv()

# Initialize clients at the top level
gemini_client = None
if os.getenv("GOOGLE_API_KEY"):
    gemini_client = genai.Client()

# Global variables
driver = None
web_url = "https://www.browardclerk.org/web2"
model = "gemini-2.5-flash"
provider = "gemini"

def switch_to_recaptcha_challenge(driver):
    try:
        frames = driver.find_elements(By.TAG_NAME, "iframe")
        for frame in frames:
            title = frame.get_attribute("title") or ""
            src = frame.get_attribute("src") or ""
            if "bframe" in src or "recaptcha" in title.lower():
                driver.switch_to.frame(frame)
                return True
        return False
    except Exception as e:
        print("Frame detection error:", e)
        return False

def wait_for_image_challenge(driver, timeout=6):
    try:
        return WebDriverWait(driver, timeout).until(
            EC.presence_of_element_located((By.CLASS_NAME, "rc-imageselect-instructions"))
        )
    except:
        return None


def check_tile_for_object(args):
    """Helper function for ThreadPoolExecutor to call the correct AI provider for a single tile."""
    tile_index, tile_path, object_name, provider, model = args
    
    try:
        decision_str = ''
        if provider == 'openai':
            decision_str = ask_if_tile_contains_object_chatgpt(tile_path, object_name, model)
        else: # gemini
            decision_str = ask_if_tile_contains_object_gemini(tile_path, object_name, model)
        
        print(f"Tile {tile_index}: Does it contain '{object_name}'? AI says: {decision_str}")
        return tile_index, decision_str == 'true'
    except Exception as e:
        print(f"Error checking tile {tile_index}: {e}")
        return tile_index, False

def recaptcha_v2_test(driver, provider='openai', model=None, web_url="https://2captcha.com/demo/recaptcha-v2"):
    """
    Solves a single reCAPTCHA v2 instance on the 2captcha demo page.sssssss
    Returns 1 for success, 0 for failure.
    """
    driver.get(web_url)
    screenshot_paths = []
    try:
        # --- Start the challenge ---
        recaptcha_frame = WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.XPATH, "//iframe[@title='reCAPTCHA']")))
        driver.switch_to.frame(recaptcha_frame)
        WebDriverWait(driver, 10).until(EC.element_to_be_clickable((By.CLASS_NAME, "recaptcha-checkbox-border"))).click()
        driver.switch_to.default_content()
        time.sleep(2)

        # --- Loop to solve image challenges as long as they appear ---
        MAX_CHALLENGE_ATTEMPTS = 51
        clicked_tile_indices = set()
        last_object_name = ""
        num_last_clicks = 0
        for attempt in range(MAX_CHALLENGE_ATTEMPTS):
            print(f"\nreCAPTCHA image challenge attempt {attempt + 1}/{MAX_CHALLENGE_ATTEMPTS}...")
            
            # --- Check if a puzzle is present ---
            try:
                # challenge_iframe = WebDriverWait(driver, 3).until(EC.presence_of_element_located((By.XPATH, "//iframe[contains(@title, 'recaptcha challenge expires in two minutes')]")))
                # driver.switch_to.frame(challenge_iframe)
                # --- Detect & switch to recaptcha challenge iframe dynamically ---
                if not switch_to_recaptcha_challenge(driver):
                    print("No image challenge detected — captcha likely auto-verified.")
                    return 1

                print("Switched into reCAPTCHA challenge frame.")

            except Exception:
                print("No new image challenge found. Proceeding to final submission.")
                break # Exit the loop

            # --- If puzzle is found, solve it ---

            #instruction_element = WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.CLASS_NAME, "rc-imageselect-instructions")))
            

            instruction_screenshot_path = f"screenshots/full_debug_{datetime.now().strftime('%H%M%S')}.png"
            driver.save_screenshot(instruction_screenshot_path)
            screenshot_paths.append(instruction_screenshot_path)
            
            object_name = ''
            if provider == 'openai':
                object_name = ask_recaptcha_instructions_to_chatgpt(instruction_screenshot_path, model)
            else: # gemini
                object_name = ask_recaptcha_instructions_to_gemini(instruction_screenshot_path, model)
            print(f"AI identified the target object as: '{object_name}'")

            is_new_object = object_name.lower() != last_object_name.lower()
            if is_new_object:
                print(f"New challenge object detected ('{object_name}'). Resetting clicked tiles.")
                clicked_tile_indices = set()
                last_object_name = object_name
            elif num_last_clicks >= 3:
                print("Previously clicked 3 or more tiles, assuming a new challenge. Resetting clicked tiles.")
                clicked_tile_indices = set()
            else:
                print("Same challenge object and < 3 tiles clicked previously. Will not re-click already selected tiles.")
            
            driver.execute_script("window.scrollBy(0, 50);")
            driver.switch_to.default_content()

            challenge_iframe = WebDriverWait(driver, 10).until(
                EC.presence_of_element_located(
                    (By.XPATH, "//iframe[contains(@title,'challenge')]")
                )
            )
            driver.switch_to.frame(challenge_iframe)

            table = WebDriverWait(driver, 60).until(
                EC.presence_of_element_located(
                    (By.XPATH, "//table[starts-with(@class,'rc-imageselect-table')]")
                )
            )
            
            print("we  found it")
            all_tiles = table.find_elements(By.TAG_NAME, "td")
            
            print(f"we worked till here kudos: {len(all_tiles)}")
            tile_paths = []
            for i, tile in enumerate(all_tiles):
                tile_path = f'screenshots/tile_{attempt + 1}_{i}.png'
                tile.screenshot(tile_path)
                screenshot_paths.append(tile_path)
                tile_paths.append(tile_path)

            tasks = [(i, path, object_name, provider, model) for i, path in enumerate(tile_paths)]
            tiles_to_click_this_round = []
            with ThreadPoolExecutor(max_workers=len(all_tiles)) as executor:
                results = executor.map(check_tile_for_object, tasks)
                for tile_index, should_click in results:
                    if should_click:
                        tiles_to_click_this_round.append(tile_index)

            current_attempt_tiles = set(tiles_to_click_this_round)
            new_tiles_to_click = current_attempt_tiles - clicked_tile_indices
            num_last_clicks = len(new_tiles_to_click)

            print(f"\nAI identified tiles for clicking: {sorted(list(current_attempt_tiles))}")
            print(f"Already clicked tiles: {sorted(list(clicked_tile_indices))}")
            print(f"Clicking {len(new_tiles_to_click)} new tiles...")
            
            for i in sorted(list(new_tiles_to_click)):
                try:
                    if all_tiles[i].is_displayed() and all_tiles[i].is_enabled():
                        all_tiles[i].click()
                        time.sleep(random.uniform(0.2, 0.5))
                except Exception as e:
                    print(f"Could not click tile {i}, it might be already selected or disabled. Error: {e}")
            
            clicked_tile_indices.update(new_tiles_to_click)

            try:
                verify_button = WebDriverWait(driver, 5).until(EC.element_to_be_clickable((By.ID, "recaptcha-verify-button")))
                
                verify_button.click()
                time.sleep(1.5) # Wait for state change

                # After clicking, check if the button is now disabled, which indicates success
                verify_button_after_click = driver.find_element(By.ID, "recaptcha-verify-button")
                if verify_button_after_click.get_attribute("disabled"):
                    print("Verify button is disabled. Image challenge passed.")
                    driver.switch_to.default_content()
                    print("reCAPTCHA v2 passed successfully!")
        
                    final_success_path = f"screenshots/final_success_recaptcha_v2_{datetime.now().strftime('%H%M%S')}.png"
                    driver.save_screenshot(final_success_path)
                    screenshot_paths.append(final_success_path)
                    
                    #create_success_gif(screenshot_paths, output_folder=f"successful_solves/recaptcha_v2_{provider}")
                    return 1
                else:
                    # This case handles "check new images" - we just let the loop continue
                    print("Verify button still active, likely a new challenge was served.")

            except Exception:
                print("Verify button not found after clicking tiles, assuming challenge is complete.")
                break # Exit the loop to the final submission step

            driver.switch_to.default_content()
            time.sleep(2)
        else:
            # This 'else' belongs to the 'for' loop. Runs if the loop completes without a 'break'.
            print("Image challenge still present after max attempts.")
            return 0

        # --- Submit main page form ---
        check_button = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.CSS_SELECTOR, "button[data-action='demo_action']"))
        )
        check_button.click()

        # Check for the success message using the correct class name
        WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.CLASS_NAME, "_successMessage_1ndnh_1"))
        )

        print("reCAPTCHA v2 passed successfully!")
        
        final_success_path = f"screenshots/final_success_recaptcha_v2_{datetime.now().strftime('%H%M%S')}.png"
        driver.save_screenshot(final_success_path)
        screenshot_paths.append(final_success_path)
        
        #create_success_gif(screenshot_paths, output_folder=f"successful_solves/recaptcha_v2_{provider}")
        return 1
    
    except Exception as ex:
        print(f"An error occurred during reCAPTCHA v2 test: \nMarking as failed.")
        traceback.print_exc()
        try:
            driver.switch_to.default_content()
        except Exception:
            pass
        return 0


def main():
    """
    Initialize the Selenium driver and run a single reCAPTCHA v2 solve
    using the global configuration (web_url, model, provider).
    """
    global driver, web_url, model, provider

    chrome_options = Options()

    # Run Chrome in headless mode (no visible window)
    #chrome_options.add_argument("--headless=new")
    
    # Match browser options from ai-captcha-bypass/main.py
    chrome_options.add_argument("--start-maximized")
    chrome_options.add_argument("--disable-blink-features=AutomationControlled")
    chrome_options.add_argument("--disable-infobars")
    chrome_options.add_argument("--disable-extensions")
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-blink-features=AutomationControlled")
    chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
    chrome_options.add_experimental_option("useAutomationExtension", False)

    # Optional: slow motion to visually observe actions
    chrome_options.add_argument("--disable-dev-shm-usage")

    # Use system-installed chromedriver and hide webdriver flag (like in ai-captcha-bypass/main.py)
    service = Service()
    driver = webdriver.Chrome(service=service, options=chrome_options)

    driver.execute_cdp_cmd("Page.addScriptToEvaluateOnNewDocument", {
        "source": """
        Object.defineProperty(navigator, 'webdriver', {get: () => undefined})
        """
    })

    try:
        while True:
            result = recaptcha_v2_test(
                driver,
                provider=provider,
                model=model,
                web_url=web_url,
            )
            if result==1:
                print(f"reCAPTCHA v2 test Successd: {result}")
                break
            else:
                print("failed reattempting")
    finally:
        if driver is not None:
            driver.quit()


if __name__ == "__main__":
    main()
