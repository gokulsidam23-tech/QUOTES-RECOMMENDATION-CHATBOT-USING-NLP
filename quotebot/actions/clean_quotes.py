"""
Utility script: clean and deduplicate quotes.json
Usage: python actions/clean_quotes.py
"""

import json
import sys
import os

INPUT_FILE  = os.path.join(os.path.dirname(__file__), "quotes.json")
OUTPUT_FILE = os.path.join(os.path.dirname(__file__), "quotes_clean.json")


def clean_quotes(input_path=INPUT_FILE, output_path=OUTPUT_FILE):
    with open(input_path, "r", encoding="utf-8") as f:
        quotes = json.load(f)

    print(f"Original count: {len(quotes)}")

    seen = set()
    cleaned = []
    for q in quotes:
        text = q.get("Quote", "").strip()
        if not text or len(text) < 10 or text.lower() in seen:
            continue
        seen.add(text.lower())

        cleaned.append({
            "Quote":    text,
            "Author":   q.get("Author", "Unknown").strip(),
            "Category": q.get("Category", "motivation").lower().strip(),
            "Tags":     [t.strip().lower() for t in q.get("Tags", []) if t.strip()],
        })

    print(f"Cleaned count: {len(cleaned)}")

    # Sort by category then author
    cleaned.sort(key=lambda q: (q["Category"], q["Author"]))

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(cleaned, f, indent=2, ensure_ascii=False)

    print(f"Saved to: {output_path}")
    return cleaned


if __name__ == "__main__":
    clean_quotes()
