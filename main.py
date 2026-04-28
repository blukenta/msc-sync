import os
import time
from supabase import create_client
from playwright.sync_api import sync_playwright
from bs4 import BeautifulSoup

# -----------------------
# SUPABASE
# -----------------------
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

# -----------------------
# CONFIG
# -----------------------
START_URL = "https://www.mscdirect.com/browse/tn/Hand-Tools/Screwdrivers-Hex-Keys?navid=2102396"
BASE_URL = "https://www.mscdirect.com"
MAX_PRODUCTS = 30


# -----------------------
# GET RENDERED HTML (PLAYWRIGHT)
# -----------------------
def get_html(url):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()

        page.goto(url, timeout=60000)

        # 🔥 WAIT FOR REAL CONTENT
        page.wait_for_load_state("networkidle")

        # 🔥 SCROLL (MSC lazy load)
        page.mouse.wheel(0, 5000)
        page.wait_for_timeout(3000)

        html = page.content()

        browser.close()
        return html


# -----------------------
# GET PRODUCT LINKS FROM CATEGORY
# -----------------------
def get_product_links():
    html = get_html(START_URL)
    soup = BeautifulSoup(html, "html.parser")

    links = set()

    for a in soup.find_all("a", href=True):
        href = a.get("href", "")

        if "/product/details/" in href:
            links.add("https://www.mscdirect.com" + href)

    return list(links)


# -----------------------
# SCRAPE PRODUCT PAGE
# -----------------------
def scrape_product(url):
    html = get_html(url)
    soup = BeautifulSoup(html, "html.parser")

    try:
        name = soup.find("h1").get_text(strip=True)
    except:
        name = None

    sku = url.split("/")[-1]

    try:
        image = soup.find("img")["src"]
    except:
        image = None

    return {
        "supplier": "MSC",
        "sku": sku,
        "name": name,
        "image_url": image,
        "product_url": url
    }


# -----------------------
# SAVE TO SUPABASE
# -----------------------
def save(product):
    supabase.table("products").upsert(
        product,
        on_conflict="sku"
    ).execute()


# -----------------------
# RUN TEST
# -----------------------
def run():
    links = get_product_links()

    print(f"Found: {len(links)} products")

    count = 0

    for link in links:
        if count >= MAX_PRODUCTS:
            break

        try:
            product = scrape_product(link)
            save(product)

            count += 1
            print(f"[{count}] Saved: {product['name']}")

            time.sleep(1)

        except Exception as e:
            print("Error:", e)


run()