

import json
import time
from pathlib import Path

import requests
from bs4 import BeautifulSoup

# GOV.UK data protection guidance. These serve clean static HTML.
SOURCE_URLS = [
    "https://www.gov.uk/data-protection",
    "https://www.gov.uk/data-protection/the-data-protection-act",
    "https://www.gov.uk/data-protection/find-out-what-personal-information-an-organisation-has-about-you",
    "https://www.gov.uk/government/organisations/information-commissioner-s-office",
    "https://www.gov.uk/personal-data-my-employer-can-keep-about-me",
]

RAW_DIR = Path("data/raw")
OUT_FILE = Path("data/processed/chunks.jsonl")

CHUNK_SIZE = 1200
CHUNK_OVERLAP = 200


def download(url):
    """Fetch one page and return its HTML."""
    headers = {"User-Agent": "vyoma-portfolio-rag/1.0 (learning project)"}
    response = requests.get(url, headers=headers, timeout=30)
    response.raise_for_status()
    return response.text


def clean_html(html):
    """Strip navigation and boilerplate. Return the page title and body text."""
    soup = BeautifulSoup(html, "html.parser")

    for tag in soup(["script", "style", "nav", "header", "footer", "form", "aside"]):
        tag.decompose()

    title = soup.title.get_text(strip=True) if soup.title else "Untitled"

    junk_markers = [
        "cookie", "skip to", "sign up", "newsletter", "print this page",
        "share this page", "back to top", "is this page useful",
        "help us improve", "email address", "we have updated",
    ]

    parts = []
    for element in soup.find_all(["p", "li"]):
        text = element.get_text(" ", strip=True)
        if not text or len(text) < 50:
            continue
        lowered = text.lower()
        if any(marker in lowered for marker in junk_markers):
            continue
        parts.append(text)

    body = "\n".join(parts)
    return title, body


def split_into_chunks(text):
    """Simple character-based splitter with overlap."""
    chunks = []
    start = 0
    while start < len(text):
        end = start + CHUNK_SIZE
        chunk = text[start:end]
        chunks.append(chunk.strip())
        start = end - CHUNK_OVERLAP
    return [c for c in chunks if c]


def main():
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    OUT_FILE.parent.mkdir(parents=True, exist_ok=True)

    all_chunks = []
    chunk_id = 0

    for url in SOURCE_URLS:
        print(f"Downloading: {url}")
        try:
            html = download(url)
        except Exception as error:
            print(f"  Skipped (error: {error})")
            continue

        raw_name = url.rstrip("/").split("/")[-1] + ".html"
        (RAW_DIR / raw_name).write_text(html, encoding="utf-8")

        title, body = clean_html(html)
        pieces = split_into_chunks(body)

        for position, piece in enumerate(pieces):
            all_chunks.append({
                "id": f"chunk-{chunk_id}",
                "text": piece,
                "source_url": url,
                "source_title": title,
                "position": position,
            })
            chunk_id += 1

        time.sleep(2)

    with OUT_FILE.open("w", encoding="utf-8") as f:
        for chunk in all_chunks:
            f.write(json.dumps(chunk) + "\n")

    print(f"Wrote {len(all_chunks)} chunks to {OUT_FILE}")


if __name__ == "__main__":
    main()
