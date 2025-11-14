import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin
import csv

BASE_URL = "https://nap.nationalacademies.org/"

def fetch_division_links():
    r = requests.get(BASE_URL)
    soup = BeautifulSoup(r.text, "html.parser")

    # Find the parent li with class="d-flex"
    parent_block = soup.find("li", class_="d-flex")
    if not parent_block:
        print("❌ Could not find the division block")
        return

    links = []
    for a in parent_block.find_all("a", href=True):
        href = a["href"].strip()
        full_url = urljoin(BASE_URL, href)
        links.append(full_url)

    # Save CSV
    with open("browse_links.csv", "w") as f:
        writer = csv.writer(f)
        for link in links:
            writer.writerow([link])

    print(f"✅ Saved {len(links)} links to browse_links.csv")

fetch_division_links()
