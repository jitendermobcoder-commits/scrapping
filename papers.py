import requests
from bs4 import BeautifulSoup
import re
import time
from urllib.parse import urljoin

HEADERS = {"User-Agent": "Mozilla/5.0"}

def fetch_html(url):
    """Fetch HTML with retry."""
    for i in range(3):
        try:
            r = requests.get(url, headers=HEADERS, timeout=10)
            if r.status_code == 200:
                return r.text
            print(f"[WARN] Status {r.status_code}, retry {i+1}/3")
        except Exception as e:
            print(f"[ERROR] {e}, retry {i+1}/3")
        time.sleep(1)
    return None


# ---------------------------------------------------------
# Extract total number of results ("Viewing 1 - 10 of 1,180")
# ---------------------------------------------------------
def extract_total_results(html):
    soup = BeautifulSoup(html, "html.parser")

    hdr = soup.select_one("h3.topics-results-hdr")
    if not hdr:
        print("[DEBUG] ❌ topics-results-hdr not found")
        return None

    text = hdr.get_text(" ", strip=True)
    print(f"[DEBUG] Header text: {text}")

    # Regex: match "of 1,180" or "of 1180"
    m = re.search(r"of\s+([\d,]+)", text)
    if not m:
        print("[DEBUG] ❌ Regex failed to extract total number")
        return None

    total_str = m.group(1)
    total = int(total_str.replace(",", ""))
    print(f"[DEBUG] ✔ Total results detected: {total}")
    return total


# ---------------------------------------------------------
# Extract all Read Online links from one page
# ---------------------------------------------------------
def extract_read_online_links(html):
    soup = BeautifulSoup(html, "html.parser")

    links = []
    for a in soup.select("a.readit"):
        href = a.get("href", "")
        if href.startswith("http"):
            links.append(href)
        else:
            links.append(urljoin("https://nap.nationalacademies.org/", href))

    return links


# ---------------------------------------------------------
# Main scraping function
# ---------------------------------------------------------
def scrape_all(url):
    print("🔎 Fetching first page...")
    first_html = fetch_html(url)
    if not first_html:
        print("❌ Could not load first page")
        return []

    total = extract_total_results(first_html)
    if not total:
        print("❌ Could not detect total number of books. Exiting.")
        return []

    per_page = 10  # NAP always uses 10 per page
    total_pages = (total + per_page - 1) // per_page
    print(f"📄 Total pages: {total_pages}")

    all_links = []

    for page in range(total_pages):
        start = page * per_page
        page_url = f"{url}?n=10&start={start}"
        print(f"➡️ Scraping page {page+1}/{total_pages} → {page_url}")

        html = fetch_html(page_url)
        if not html:
            print("⚠️ Skipping page (failed to load)")
            continue

        links = extract_read_online_links(html)
        print(f"   ✔ Found {len(links)} Read Online links")
        all_links.extend(links)

        time.sleep(0.5)

    print(f"\n🎉 DONE! Total Read Online links collected: {len(all_links)}")
    return all_links


# ---------------------------------------------------------
# RUN SCRIPT
# ---------------------------------------------------------
if __name__ == "__main__":
    TARGET_URL = "https://nap.nationalacademies.org/author/DBASSE/division-of-behavioral-and-social-sciences-and-education"
    links = scrape_all(TARGET_URL)

    # Save results
    with open("read_online_links.txt", "w") as f:
        for link in links:
            f.write(link + "\n")

    print("\n📁 Saved to read_online_links.txt")
