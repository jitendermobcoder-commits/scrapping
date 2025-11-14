import requests
import pytesseract
from PIL import Image
from io import BytesIO
from bs4 import BeautifulSoup
import csv
from datetime import datetime

# -----------------------------
# CONFIG
# -----------------------------
BOOK_ID = "29235"
BASE = f"https://nap.nationalacademies.org/books/{BOOK_ID}/gif/"
BOOK_URL = f"https://nap.nationalacademies.org/catalog/{BOOK_ID}"
TOPIC_NAME = "topicname"   # <-- change as needed
OUTPUT_CSV = f"{TOPIC_NAME}_nap_data.csv"
# -----------------------------

def fetch_metadata(url):
    """Extracts metadata fields from NAP publication page."""
    print(f"\n🔎 Fetching metadata: {url}")
    r = requests.get(url, headers={"User-Agent": "Mozilla/5.0"})
    soup = BeautifulSoup(r.text, "html.parser")

    def get_text(selector):
        tag = soup.select_one(selector)
        return tag.get_text(strip=True) if tag else None

    # Try to extract metadata
    title = get_text("h1")
    abstract = get_text("div#book_description")
    publication_date = get_text("span[itemprop='datePublished']")
    authors = [a.get_text(strip=True) for a in soup.select(".authors-list a")]
    fields_of_study = [t.get_text(strip=True) for t in soup.select(".browse-by-topic a")]

    # Dummy values for fields not provided by NAP website
    venue = journal = None
    reference_count = citation_count = None
    external_ids = "{}"
    is_open_access = True
    open_access_pdf_url = f"https://nap.nationalacademies.org/read/{BOOK_ID}"
    source = "NAP"
    fetched_at = datetime.utcnow().isoformat()
    has_embedding = False
    chunk_count = 0
    embedding_indexed_at = None
    last_processed_at = None
    processing_error = None

    return {
        "paper_id": BOOK_ID,
        "title": title,
        "abstract": abstract,
        "venue": venue,
        "journal": journal,
        "year": publication_date.split()[-1] if publication_date else None,
        "url": url,
        "publication_date": publication_date,
        "reference_count": reference_count,
        "citation_count": citation_count,
        "external_ids": external_ids,
        "fields_of_study": fields_of_study,
        "is_open_access": is_open_access,
        "open_access_pdf_url": open_access_pdf_url,
        "authors": authors,
        "source": source,
        "fetched_at": fetched_at,
        "has_embedding": has_embedding,
        "chunk_count": chunk_count,
        "embedding_indexed_at": embedding_indexed_at,
        "last_processed_at": last_processed_at,
        "processing_error": processing_error
    }


def extract_full_text():
    """Extracts text from GIF pages using OCR until 404 encountered."""
    print("\n📝 Extracting full text from GIF pages...")
    page = 1
    combined_text = ""

    while True:
        url = f"{BASE}{page}.gif"
        print("Fetching:", url)

        r = requests.get(url)

        if r.status_code == 404:
            print("✔️ No more pages. OCR complete.")
            break

        img = Image.open(BytesIO(r.content))

        # OCR extract text
        text = pytesseract.image_to_string(img)

        combined_text += f"\n\n---- PAGE {page} ----\n\n"
        combined_text += text

        print(f"✔️ Page {page} processed.")
        page += 1

    return combined_text


# -----------------------------
# MAIN
# -----------------------------
metadata = fetch_metadata(BOOK_URL)
full_text = extract_full_text()

metadata["full_text"] = full_text  # add full text column

# Write CSV
print("\n💾 Saving CSV:", OUTPUT_CSV)

fieldnames = [
    "paper_id", "title", "abstract", "venue", "journal", "year", "url",
    "publication_date", "reference_count", "citation_count", "external_ids",
    "fields_of_study", "is_open_access", "open_access_pdf_url",
    "authors", "source", "fetched_at", "has_embedding", "chunk_count",
    "embedding_indexed_at", "last_processed_at", "processing_error",
    "full_text"
]

with open(OUTPUT_CSV, "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerow(metadata)

print("\n🎉 DONE! CSV generated successfully.")
print("File:", OUTPUT_CSV)
