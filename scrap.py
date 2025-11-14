import requests
import pytesseract
from PIL import Image
from io import BytesIO

# -----------------------------
# CONFIG
# -----------------------------
BASE = "https://nap.nationalacademies.org/books/29235/gif/"
TOPIC_NAME = "topicname"     # <-- change this
OUTPUT_TEXT_FILE = f"{TOPIC_NAME}_text.txt"
# -----------------------------

page = 1
combined_text = ""

while True:
    url = f"{BASE}{page}.gif"
    print("Fetching:", url)

    r = requests.get(url)

    if r.status_code == 404:
        print("Done. No more pages.")
        break

    img = Image.open(BytesIO(r.content))

    # OCR extract text
    text = pytesseract.image_to_string(img)

    # Add to combined text
    combined_text += f"\n\n---- PAGE {page} ----\n\n"
    combined_text += text

    print(f"Page {page} processed.")
    page += 1

# Save the final combined text only
with open(OUTPUT_TEXT_FILE, "w", encoding="utf-8") as f:
    f.write(combined_text)

print(f"\nAll extracted text saved to: {OUTPUT_TEXT_FILE}")
