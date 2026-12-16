import os
import re
import json
import html
import requests
import unicodedata
from pathlib import Path

SCHOLAR_ID = "8cymWSQAAAAJ"
API_KEY = os.environ["SERPAPI_API_KEY"]
PUB_DIR = Path("_publications")
PUB_DIR.mkdir(exist_ok=True)


def normalize(title):
    title = unicodedata.normalize("NFKC", title)
    return re.sub(r"[\W_]+", "", title.casefold())


def quote(value):
    return json.dumps(str(value), ensure_ascii=False)


# Read existing publications to prevent duplicates.
existing = set()

for file in PUB_DIR.glob("*.md"):
    content = file.read_text(encoding="utf-8")
    match = re.search(r"^title:\s*(.+)$", content, re.M)
    if match:
        title = match.group(1).strip().strip("'\"")
        existing.add(normalize(title))


# Retrieve Google Scholar publications.
start = 0
added = 0

while True:
    response = requests.get(
        "https://serpapi.com/search.json",
        params={
            "engine": "google_scholar_author",
            "author_id": SCHOLAR_ID,
            "api_key": API_KEY,
            "start": start,
            "num": 100,
            "hl": "en"
        },
        timeout=60
    )

    response.raise_for_status()
    data = response.json()

    if data.get("error"):
        raise RuntimeError("SerpApi returned an error.")

    articles = data.get("articles", [])

    if not articles:
        break

    for article in articles:
        title = html.unescape(article.get("title", ""))
        year = str(article.get("year", ""))

        if not title or not re.fullmatch(r"\d{4}", year):
            continue

        key = normalize(title)

        if key in existing:
            continue

        authors = article.get("authors", "")
        venue = article.get("publication", "")
        link = article.get("link", "")

        slug = re.sub(
            r"[^a-z0-9]+", "-", title.lower()
        ).strip("-")[:100]

        if not slug:
            continue

        filename = PUB_DIR / f"{year}-{slug}.md"

        if filename.exists():
            continue

        citation = f"{authors}. ({year}). {title}. {venue}"

        lines = [
            "---",
            f"title: {quote(title)}",
            "collection: publications",
            f"permalink: /publication/{year}-{slug}",
            f"date: {year}-01-01",
            f"venue: {quote(venue)}",
            f"citation: {quote(citation)}"
        ]

        if link.startswith("https://"):
            lines.append(f"paperurl: {quote(link)}")

        lines.extend(["---", ""])

        filename.write_text(
            "\n".join(lines), encoding="utf-8"
        )

        existing.add(key)
        added += 1
        print(f"Added: {title}")

    if not data.get("serpapi_pagination", {}).get("next"):
        break

    start += len(articles)

print(f"Successfully added {added} new publications.")
