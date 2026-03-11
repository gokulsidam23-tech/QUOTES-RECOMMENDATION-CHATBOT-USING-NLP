"""
Shared quote utilities used by both actions.py (Rasa) and app.py (Flask).
"""

import json
import random
import re
import os
import hashlib
import datetime
from collections import defaultdict, Counter
from typing import List, Dict, Optional


class QuoteManager:
    """Advanced quote management system with indexing, emotion mapping, and deduplication."""

    def __init__(self, quotes_path=None):
        self.quotes: List[Dict] = []
        self.quotes_by_category = defaultdict(list)
        self.quotes_by_author = defaultdict(list)
        self.quotes_by_tag = defaultdict(list)
        self.author_popularity = Counter()
        self.category_popularity = Counter()
        self.session_history: List[str] = []

        if quotes_path is None:
            quotes_path = self._find_quotes_file()
        self.load_quotes(quotes_path)

    def _find_quotes_file(self):
        candidates = [
            os.path.join(os.path.dirname(__file__), "quotes.json"),
            "actions/quotes.json",
            "quotes.json",
        ]
        for p in candidates:
            if os.path.exists(p):
                return p
        return candidates[0]   # will fail gracefully in load_quotes

    def load_quotes(self, path: str):
        try:
            with open(path, "r", encoding="utf-8") as f:
                quotes_raw = json.load(f)
            print(f"✅ Loaded {len(quotes_raw)} quotes from: {path}")
        except Exception:
            print("⚠️  Using fallback quotes")
            quotes_raw = self.get_fallback_quotes()

        seen = set()
        for q in quotes_raw:
            text = q.get("Quote", "").strip()
            if not text or len(text) < 5 or text.lower() in seen:
                continue
            seen.add(text.lower())
            cleaned = {
                "Quote":    text,
                "Author":   q.get("Author", "Unknown"),
                "Category": q.get("Category", "motivation").lower(),
                "Tags":     [t.lower() for t in q.get("Tags", [])],
                "Length":   len(text.split()),
            }
            self.quotes.append(cleaned)
            self.quotes_by_category[cleaned["Category"]].append(cleaned)
            self.quotes_by_author[cleaned["Author"].lower()].append(cleaned)
            for tag in cleaned["Tags"]:
                self.quotes_by_tag[tag].append(cleaned)

        print(f"📊 Categories: {list(self.quotes_by_category.keys())}")

    def get_fallback_quotes(self) -> List[Dict]:
        return [
            {"Quote": "The only way to do great work is to love what you do.", "Author": "Steve Jobs", "Category": "motivation", "Tags": ["work","passion","success"]},
            {"Quote": "Life is what happens when you're busy making other plans.", "Author": "John Lennon", "Category": "life", "Tags": ["wisdom","present","mindfulness"]},
            {"Quote": "The future belongs to those who believe in the beauty of their dreams.", "Author": "Eleanor Roosevelt", "Category": "motivation", "Tags": ["dreams","future","inspiration"]},
            {"Quote": "You only live once, but if you do it right, once is enough.", "Author": "Mae West", "Category": "humor", "Tags": ["funny","life","wisdom"]},
            {"Quote": "I love you without knowing how, or when, or from where.", "Author": "Pablo Neruda", "Category": "love", "Tags": ["romantic","poetry"]},
            {"Quote": "Success is not final, failure is not fatal: it is the courage to continue that counts.", "Author": "Winston Churchill", "Category": "motivation", "Tags": ["success","failure","courage"]},
            {"Quote": "Be yourself; everyone else is already taken.", "Author": "Oscar Wilde", "Category": "humor", "Tags": ["funny","wisdom","authenticity"]},
            {"Quote": "In three words I can sum up everything I've learned about life: it goes on.", "Author": "Robert Frost", "Category": "life", "Tags": ["wisdom","life","resilience"]},
        ]

    def get_quote(self, category: Optional[str] = None, exclude_quotes: Optional[List[str]] = None) -> Dict:
        pool = self.quotes_by_category.get(category, self.quotes) if category else self.quotes
        if exclude_quotes:
            filtered = [q for q in pool if q["Quote"] not in exclude_quotes[-10:]]
            pool = filtered or pool
        quote = random.choice(pool)
        self.author_popularity[quote["Author"]] += 1
        self.category_popularity[quote["Category"]] += 1
        return quote

    def get_quotes_by_emotion(self, emotion: str, exclude_quotes: Optional[List[str]] = None) -> Dict:
        emotion_map = {
            "happy":    ["humor", "motivation"],
            "sad":      ["motivation", "life", "love"],
            "stressed": ["motivation", "life"],
            "down":     ["motivation", "life", "love"],
            "low":      ["motivation", "life", "love"],
            "angry":    ["life", "motivation"],
            "lonely":   ["love", "life"],
            "tired":    ["motivation", "humor"],
            "excited":  ["motivation", "humor"],
            "anxious":  ["life", "love"],
            "romantic": ["love"],
            "confused": ["life", "motivation"],
            "grateful": ["life", "motivation"],
        }
        cats = []
        for key, mapped in emotion_map.items():
            if key in emotion.lower():
                cats.extend(mapped)
        cats = cats or ["motivation"]
        pool = []
        for c in cats:
            pool.extend(self.quotes_by_category.get(c, []))
        pool = pool or self.quotes
        if exclude_quotes:
            filtered = [q for q in pool if q["Quote"] not in exclude_quotes[-5:]]
            pool = filtered or pool
        return random.choice(pool)

    def search_by_author(self, author_name: str) -> List[Dict]:
        author_name = author_name.lower()
        results = []
        for author, quotes in self.quotes_by_author.items():
            if author_name in author:
                results.extend(quotes)
        return results[:5]

    def search_by_topic(self, topic: str) -> List[Dict]:
        topic = topic.lower()
        results = []
        for tag, quotes in self.quotes_by_tag.items():
            if topic in tag:
                results.extend(quotes)
        if not results:
            results = [q for q in self.quotes if topic in q["Quote"].lower()]
        return results[:5]

    def get_popular_quotes(self, limit: int = 5) -> List[Dict]:
        popular = sorted(self.quotes,
                         key=lambda q: self.author_popularity.get(q["Author"], 0),
                         reverse=True)
        return popular[:limit]

    def get_daily_quote(self) -> Dict:
        seed = int(hashlib.md5(datetime.date.today().isoformat().encode()).hexdigest(), 16)
        return self.quotes[seed % len(self.quotes)]


POSITIVE_WORDS = {
    'happy','great','good','awesome','love','joy','excited',
    'fantastic','amazing','wonderful','perfect','beautiful',
    'glad','delighted','pleased','grateful','thankful'
}
NEGATIVE_WORDS = {
    'sad','bad','upset','angry','depressed','lonely','stressed',
    'terrible','awful','horrible','down','low','unhappy',
    'miserable','heartbroken','devastated','hopeless'
}


def get_sentiment(text: str):
    words = set(re.findall(r'\w+', text.lower()))
    pos = len(words & POSITIVE_WORDS)
    neg = len(words & NEGATIVE_WORDS)
    if pos > neg:
        return "positive", pos - neg
    if neg > pos:
        return "negative", neg - pos
    return "neutral", 0
