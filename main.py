import os
import time
import requests
from bs4 import BeautifulSoup
from supabase import create_client

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

START_URL = "https://www.mscdirect.com/browse/tn/Hand-Tools/Screwdrivers-Hex-Keys?navid=2102396"
BASE_URL = "https://www.mscdirect.com"

MAX_PRODUCTS = 30

HEADERS = {"User-Agent": "Mozilla/5.0"}


def get_soup(url):
    r = requests.get(url, headers=HEADERS)
    return BeautifulSoup(r.text, "html.parser")


def get_product_links():
    soup = get_soup(START_URL)

    links = set()

    for a in soup.find_all("a", href=True):
        if "/product/details/" in a["href"]:
            links.add(BASE_URL + a["href"])

    return list(links)


def scrape_product(url):
    soup = get_soup(url)

    try:
        name = soup.find("h1").text.strip()
    except:
        name = None

    try:
        image = soup.find("img")["src"]
    except:
        image = None

    sku = url.split("/")[-1]

    return {
        "supplier": "MSC",
        "sku": sku,
        "name": name,
        "image_url": image,
        "product_url": url
    }


def save(product):
    supabase.table("products").upsert(
        product,
        on_conflict="sku"
    ).execute()


def run():
    links = get_product_links()

    print(f"Found: {len(links)} products")

    count = 0

    for link in links:
        if count >= MAX_PRODUCTS:
            break

        product = scrape_product(link)
        save(product)

        count += 1
        print(f"[{count}] {product['name']}")

        time.sleep(1)


run()