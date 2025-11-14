#!/usr/bin/env python3
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin
import csv
import re
import time
from io import BytesIO
from PIL import Image
import pytesseract
from datetime import datetime
import os

BASE_URL = "https://nap.nationalacademies.org/"
HEADERS = {"User-Agent": "Mozilla/5.0"}


# ---------------------------------------------------------
# 1️⃣ FETCH TOPIC LINKS
# ---------------------------------------------------------
def fetch_topic_links():
    print("🔎 Fetching Topic Links...")
    r = requests.get(BASE_URL, headers=HEADERS)
    soup = BeautifulSoup(r.text, "html.parser")

    parent = soup.find("li", class_="d-flex")
    if not parent:
        print("❌ Could not find the topic container")
        return []

    topics = []
    for a in parent.find_all("a", href=True):
        full_url = urljoin(BASE_URL, a["href"])
        topics.append(full_url)

    print(f"✅ Found {len(topics)} topics")
    return topics


# ---------------------------------------------------------
# UTIL: Fetch HTML with retry
# ---------------------------------------------------------
def fetch_html(url):
    for i in range(3):
        try:
            r = requests.get(url, headers=HEADERS, timeout=10)
            if r.status_code == 200:
                return r.text
        except:
            pass
        time.sleep(1)
    return None


# ---------------------------------------------------------
# 2️⃣ EXTRACT TOTAL PAGE COUNT FROM TOPIC PAGE
# ---------------------------------------------------------
def extract_total_results(html):
    soup = BeautifulSoup(html, "html.parser")
    hdr = soup.select_one("h3.topics-results-hdr")
    if not hdr:
        return None

    text = hdr.get_text(" ", strip=True)
    m = re.search(r"of\s+([\d,]+)", text)
    if not m:
        return None

    return int(m.group(1).replace(",", ""))


# ---------------------------------------------------------
# EXTRACT READ ONLINE LINKS FROM ONE PAGE
# ---------------------------------------------------------
def extract_read_online_links(html):
    soup = BeautifulSoup(html, "html.parser")
    links = []

    for a in soup.select("a.readit"):
        href = a.get("href", "")
        links.append(urljoin(BASE_URL, href))

    return links


# ---------------------------------------------------------
# SCRAPE ALL PAPER LINKS INSIDE ONE TOPIC
# ---------------------------------------------------------
def scrape_topic(topic_url):
    print(f"\n===============================")
    print(f"📘 Scraping Topic: {topic_url}")
    print(f"===============================")

    html = fetch_html(topic_url)
    if not html:
        print("❌ Could not load topic")
        return []

    total = extract_total_results(html)
    if not total:
        print("❌ Could not detect total number of books")
        return []

    per_page = 10
    total_pages = (total + per_page - 1) // per_page

    print(f"📄 Total pages: {total_pages}")
    print(f"📚 Total books: {total}")

    read_links = []

    for page in range(total_pages):
        start = page * per_page
        url = f"{topic_url}?n=10&start={start}"

        print(f"➡ Page {page+1}/{total_pages}: {url}")

        html = fetch_html(url)
        if not html:
            continue

        links = extract_read_online_links(html)
        print(f"   ✔ Found {len(links)} book links")
        read_links.extend(links)
        time.sleep(0.5)

    print(f"🎉 Total books collected: {len(read_links)}")
    return read_links


# ---------------------------------------------------------
# 3️⃣ FETCH METADATA FOR ONE BOOK
# ---------------------------------------------------------
def fetch_metadata(book_url, book_id):
    print(f"\n🔎 Fetching metadata: {book_url}")
    r = requests.get(book_url, headers=HEADERS)
    soup = BeautifulSoup(r.text, "html.parser")

    def txt(sel):
        tag = soup.select_one(sel)
        return tag.get_text(strip=True) if tag else None

    title = txt("h1")
    abstract = txt("#book_description")
    publication_date = txt("span[itemprop='datePublished']")
    authors = [a.get_text(strip=True) for a in soup.select(".authors-list a")]
    fields_of_study = [t.get_text(strip=True) for t in soup.select(".browse-by-topic a")]

    return {
        "paper_id": book_id,
        "title": title,
        "abstract": abstract,
        "venue": None,
        "journal": None,
        "year": publication_date.split()[-1] if publication_date else None,
        "url": book_url,
        "publication_date": publication_date,
        "reference_count": None,
        "citation_count": None,
        "external_ids": "{}",
        "fields_of_study": fields_of_study,
        "is_open_access": True,
        "open_access_pdf_url": f"https://nap.nationalacademies.org/read/{book_id}",
        "authors": authors,
        "source": "NAP",
        "fetched_at": datetime.utcnow().isoformat(),
        "has_embedding": False,
        "chunk_count": 0,
        "embedding_indexed_at": None,
        "last_processed_at": None,
        "processing_error": None,
    }


# ---------------------------------------------------------
# 3️⃣ OCR FULL TEXT EXTRACTOR
# ---------------------------------------------------------
def extract_full_text(book_id):
    print("📝 Extracting full text via OCR...")

    base = f"https://nap.nationalacademies.org/books/{book_id}/gif/"
    page = 1
    full_text = ""

    while True:
        url = f"{base}{page}.gif"

        # --- Retry wrapper ---
        for attempt in range(5):
            try:
                r = requests.get(
                    url,
                    headers={"User-Agent": "Mozilla/5.0"},
                    timeout=20,
                )

                if r.status_code == 404:
                    print("✔ No more pages (404). OCR complete.")
                    return full_text

                if r.status_code != 200:
                    print(f"⚠ Status {r.status_code}, retrying...")
                    time.sleep(2 * (attempt + 1))
                    continue

                break  # success
            except Exception as e:
                print(f"⚠ Connection error on page {page}: {e}")
                time.sleep(2 * (attempt + 1))
        else:
            print(f"❌ Failed after retries, skipping page {page}")
            return full_text

        # --- OCR extraction ---
        try:
            img = Image.open(BytesIO(r.content))
            text = pytesseract.image_to_string(img)
        except Exception as e:
            print(f"⚠ OCR error on page {page}: {e}")
            text = ""

        full_text += f"\n\n---- PAGE {page} ----\n\n{text}"
        print(f"✔ Processed page {page}")

        # IMPORTANT: delay to avoid rate-limit ban
        time.sleep(0.8)

        page += 1



# ---------------------------------------------------------
# PIPELINE: FOR EACH TOPIC → FOR EACH PAPER → SAVE CSV
# ---------------------------------------------------------
def run_pipeline():
    topics = fetch_topic_links()
    if not topics:
        return

    for topic_url in topics:
        topic_name = topic_url.rstrip("/").split("/")[-1]
        output_csv = f"{topic_name}_papers.csv"

        print(f"\n\n====================================")
        print(f"🚀 Starting Topic: {topic_name}")
        print(f"====================================")

        paper_links = scrape_topic(topic_url)

        if not paper_links:
            print("⚠ No papers found for this topic")
            continue

        # Prepare CSV
        fieldnames = [
            "paper_id", "title", "abstract", "venue", "journal", "year", "url",
            "publication_date", "reference_count", "citation_count", "external_ids",
            "fields_of_study", "is_open_access", "open_access_pdf_url",
            "authors", "source", "fetched_at", "has_embedding", "chunk_count",
            "embedding_indexed_at", "last_processed_at", "processing_error",
            "full_text"
        ]

        with open(output_csv, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()

            for link in paper_links:
                book_id = link.rstrip("/").split("/")[-1]

                metadata = fetch_metadata(link, book_id)
                full_text = extract_full_text(book_id)

                metadata["full_text"] = full_text
                writer.writerow(metadata)

                print(f"✔ Completed paper {book_id}")

        print(f"\n📁 CSV Saved: {output_csv}")
        print(f"🎯 Topic {topic_name} completed.\n\n")


# ---------------------------------------------------------
# RUN
# ---------------------------------------------------------
if __name__ == "__main__":
    run_pipeline()
