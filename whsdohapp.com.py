import random
import sys
import time
from selenium import webdriver
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.service import Service

def generate_8_digit_number():
    """Generate a valid HK phone number suffix (8 digits, starting with 2, 4, 5, 6, 8, or 9)."""
    first_digit = random.choice(['2', '4', '5', '6', '8', '9'])
    rest = ''.join(random.choices('0123456789', k=7))
    return first_digit + rest

def fetch_via_browser(driver, url):
    """Execute a fetch() call inside the browser and return parsed JSON."""
    script = f"""
    return fetch('{url}', {{
        method: 'GET',
        headers: {{
            'Accept': '*/*',
            'Accept-Language': 'en-US,en;q=0.9',
            'Sec-Fetch-Dest': 'empty',
            'Sec-Fetch-Mode': 'cors',
            'Sec-Fetch-Site': 'same-origin'
        }}
    }})
    .then(r => r.text().then(text => {{
        try {{ return JSON.parse(text); }}
        catch(e) {{ return {{error: 'Invalid JSON: ' + text.substring(0, 200)}}; }}
    }}))
    .catch(e => ({{error: e.message}}))
    """
    return driver.execute_script(script)

def main():
    options = webdriver.ChromeOptions()
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")

    print("Initializing ChromeDriver...")
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=options)

    try:
        print("Loading website to bypass Cloudflare...")
        driver.set_page_load_timeout(120)
        driver.get("https://whsdohapp.com/pages/index/index")

        print("Waiting for Cloudflare (30 seconds)...")
        # Wait until cf_clearance cookie appears (up to 30s)
        for _ in range(30):
            cookies = {c['name']: c['value'] for c in driver.get_cookies()}
            if 'cf_clearance' in cookies:
                print("✓ Cloudflare cleared")
                break
            time.sleep(1)
        else:
            time.sleep(5)  # extra buffer

        # Loop until user inputs "A" to stop
        while True:
            phone_suffix = generate_8_digit_number()
            phone = f"+852{phone_suffix}"
            print(f"\nGenerated phone: {phone}")

            # Step 1: getCode
            url_get_code = f"https://whsdohapp.com/wsapi/whatsapp/getCode?phone=%2B852{phone_suffix}&agentId="
            print(f"Requesting code: {url_get_code}")
            data1 = fetch_via_browser(driver, url_get_code)
            print(f"Response: {data1}")

            if data1.get("error"):
                print(f"Error: {data1['error']}")
            elif data1.get("code") != 1:
                msg = data1.get('msg', '')
                print(msg)
                if '当前无可用会话' not in msg:
                    print(f"Failed: {msg}")
                else:
                    time.sleep(10)
                    
            else:
                uuid = data1.get("data")
                print(f"UUID: {uuid}")

                # Step 2: checkCode
                for i in range(12):  # check every 5s for up to 1 minute
                    url_check_code = f"https://whsdohapp.com/wsapi/whatsapp/checkCode?uuid={uuid}"
                    print(f"Checking code: {url_check_code}")
                    data2 = fetch_via_browser(driver, url_check_code)
                    print(f"Response: {data2}")

                    if data2.get("error"):
                        print(f"Error: {data2['error']}")
                    elif data2.get("code") != 1:
                        print(f"Failed: {data2.get('msg', 'Unknown error')}")
                    else:
                        print(f"\n✓ WhatsApp Code: {data2.get('data')} | Phone: {phone}")

    except KeyboardInterrupt:
        print("\nStopped.")
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
    finally:
        driver.quit()

if __name__ == "__main__":
    main()
