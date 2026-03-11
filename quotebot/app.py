"""
QuoteBot - NLP-based Quote Recommendation Chatbot
Flask server that handles intent detection and quote serving.
Replaces Rasa with a lightweight NLP pipeline using keyword matching + sentiment analysis.
"""

import json
import random
import re
import os
from collections import defaultdict, Counter
from flask import Flask, request, jsonify
try:
    from flask_cors import CORS
except ImportError:
    CORS = None

app = Flask(__name__)
if CORS: CORS(app)
else:
    @app.after_request
    def _cors(r):
        r.headers["Access-Control-Allow-Origin"]="*"
        r.headers["Access-Control-Allow-Headers"]="Content-Type"
        return r

# ──────────────────────────────────────────────
# Quote Manager
# ──────────────────────────────────────────────
class QuoteManager:
    """Loads, indexes, and serves quotes from quotes.json"""

    def __init__(self):
        self.quotes = []
        self.quotes_by_category = defaultdict(list)
        self.quotes_by_author = defaultdict(list)
        self.quotes_by_tag = defaultdict(list)
        self.session_history = []
        self.load_quotes()

    def load_quotes(self):
        paths = [
            os.path.join(os.path.dirname(__file__), "actions", "quotes.json"),
            "actions/quotes.json",
            "quotes.json",
        ]
        quotes_raw = []
        for path in paths:
            try:
                with open(path, "r", encoding="utf-8") as f:
                    quotes_raw = json.load(f)
                    print(f"✅ Loaded {len(quotes_raw)} quotes from: {path}")
                    break
            except FileNotFoundError:
                continue

        if not quotes_raw:
            print("⚠️  quotes.json not found — using built-in fallback quotes")
            quotes_raw = self._fallback_quotes()

        seen = set()
        for q in quotes_raw:
            text = q.get("Quote", "").strip()
            if not text or len(text) < 5 or text.lower() in seen:
                continue
            seen.add(text.lower())
            cleaned = {
                "Quote": text,
                "Author": q.get("Author", "Unknown"),
                "Category": q.get("Category", "motivation").lower(),
                "Tags": [t.lower() for t in q.get("Tags", [])],
            }
            self.quotes.append(cleaned)
            self.quotes_by_category[cleaned["Category"]].append(cleaned)
            self.quotes_by_author[cleaned["Author"].lower()].append(cleaned)
            for tag in cleaned["Tags"]:
                self.quotes_by_tag[tag].append(cleaned)

        print(f"📊 Categories: {list(self.quotes_by_category.keys())}")

    def get_quote(self, category=None, exclude=None):
        pool = self.quotes_by_category.get(category, self.quotes) if category else self.quotes
        if exclude:
            pool = [q for q in pool if q["Quote"] not in exclude[-8:]] or pool
        return random.choice(pool)

    def get_by_emotion(self, emotion, exclude=None):
        emotion_map = {
            "happy":    ["humor", "motivation"],
            "sad":      ["motivation", "life", "love"],
            "stressed": ["motivation", "life"],
            "tired":    ["motivation", "humor"],
            "anxious":  ["life", "motivation"],
            "lonely":   ["love", "life"],
            "excited":  ["motivation", "humor"],
            "romantic": ["love"],
            "angry":    ["life", "motivation"],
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
        if exclude:
            pool = [q for q in pool if q["Quote"] not in exclude[-8:]] or pool
        return random.choice(pool)

    def get_by_author(self, author):
        author = author.lower()
        results = []
        for a, qs in self.quotes_by_author.items():
            if author in a:
                results.extend(qs)
        return results[:5] if results else []

    def get_by_topic(self, topic):
        topic = topic.lower()
        results = []
        for tag, qs in self.quotes_by_tag.items():
            if topic in tag:
                results.extend(qs)
        if not results:
            results = [q for q in self.quotes if topic in q["Quote"].lower()]
        return results[:5] if results else []

    def daily_quote(self):
        import hashlib, datetime
        seed = int(hashlib.md5(datetime.date.today().isoformat().encode()).hexdigest(), 16)
        return self.quotes[seed % len(self.quotes)]

    def _fallback_quotes(self):
        return [
            {"Quote": "The only way to do great work is to love what you do.", "Author": "Steve Jobs", "Category": "motivation", "Tags": ["work","passion"]},
            {"Quote": "Life is what happens when you're busy making other plans.", "Author": "John Lennon", "Category": "life", "Tags": ["wisdom"]},
            {"Quote": "You only live once, but if you do it right, once is enough.", "Author": "Mae West", "Category": "humor", "Tags": ["funny"]},
            {"Quote": "I love you without knowing how, or when, or from where.", "Author": "Pablo Neruda", "Category": "love", "Tags": ["romantic"]},
            {"Quote": "Success is not final, failure is not fatal: it is the courage to continue that counts.", "Author": "Winston Churchill", "Category": "motivation", "Tags": ["success","courage"]},
            {"Quote": "Be yourself; everyone else is already taken.", "Author": "Oscar Wilde", "Category": "humor", "Tags": ["funny","wisdom"]},
            {"Quote": "In three words I can sum up everything I've learned about life: it goes on.", "Author": "Robert Frost", "Category": "life", "Tags": ["wisdom","life"]},
            {"Quote": "The best and most beautiful things in this world cannot be seen or even heard, but must be felt with the heart.", "Author": "Helen Keller", "Category": "love", "Tags": ["heart","beauty"]},
        ]

quote_manager = QuoteManager()

# ──────────────────────────────────────────────
# NLP Engine
# ──────────────────────────────────────────────
INTENT_PATTERNS = {
    "greet":           r"\b(hi|hello|hey|howdy|greetings|good\s*(morning|evening|afternoon)|what'?s\s*up|sup)\b",
    "goodbye":         r"\b(bye|goodbye|see\s*ya|farewell|take\s*care|cya|peace|gotta\s*go)\b",
    "ask_motivation":  r"\b(motiv|inspire\s*me\s*to\s*work|pep\s*talk|push\s*me|encouragement|unmotivated|lazy|keep\s*going)\b",
    "ask_success":     r"\b(success|winning|achievement|goals?|accomplish)\b",
    "ask_love":        r"\b(love|romantic|romance|heart|partner|relationship|crush|sweetheart)\b",
    "ask_humor":       r"\b(funny|joke|humor|humour|laugh|witty|hilarious|crack\s*me\s*up|cheer\s*me\s*up)\b",
    "ask_inspiration": r"\b(inspir|wisdom|deep|thought.provoking|philosophical|profound|meaningful)\b",
    "ask_life_advice": r"\b(life\s*(advice|lesson|quote|meaning)|words\s*to\s*live|philosophy|living)\b",
    "ask_wisdom":      r"\b(wis(e|dom)|sage|ancient|philosopher|stoic)\b",
    "another_quote":   r"\b(another|more|next|again|one\s*more|different|encore|hit\s*me)\b",
    "mood_great":      r"\b(feel(ing)?\s*(great|amazing|fantastic|wonderful|on\s*top)|happy|good\s*mood|life\s*is\s*good)\b",
    "mood_unhappy":    r"\b(sad|unhappy|depress|heartbroken|blue|down|low|miserable|terrible|cry)\b",
    "mood_stressed":   r"\b(stress|overwhelm|pressure|burnout|anxious|anxiety|panic|too\s*much)\b",
    "mood_tired":      r"\b(tired|exhaust|drained|sleepy|no\s*energy|burnt?\s*out|weary)\b",
    "mood_lonely":     r"\b(lonely|alone|isolated|no\s*one)\b",
    "affirm":          r"\b(yes|yeah|sure|absolutely|definitely|yup|correct|sounds\s*good|please)\b",
    "deny":            r"\b(no|nope|not\s*really|still\s*sad|not\s*helping|never\s*mind)\b",
    "thank":           r"\b(thank(s|you)|appreciate|grateful|much\s*appreciated|you'?re\s*(the\s*)?best)\b",
    "bot_challenge":   r"\b(are\s*you\s*(a\s*)?bot|who\s*are\s*you|what\s*are\s*you|who\s*made\s*you|your\s*name)\b",
    "ask_daily":       r"\b(daily\s*quote|quote\s*of\s*(the\s*)?day|today'?s\s*quote)\b",
    "ask_random":      r"\b(random|surprise|any\s*quote)\b",
    "ask_author":      r"\bquotes?\s*(by|from)\s+(.+)|(.+)\s+quotes?\b",
    "search_topic":    r"\bquotes?\s*(about|on)\s+(.+)|(.+)\s+quotes?\b",
    "feedback_pos":    r"\b(loved?|amazing|perfect|beautiful|great\s*quote|awesome|exactly\s*what\s*i\s*needed)\b",
    "feedback_neg":    r"\b(not\s*helpful|don'?t\s*like|bad\s*quote|disappointing|not\s*what\s*i\s*wanted|meh)\b",
}

POSITIVE_WORDS = {'happy','great','good','awesome','love','joy','excited','fantastic','amazing','wonderful','perfect','beautiful','glad','delighted','pleased','grateful','thankful','blessed','thrilled'}
NEGATIVE_WORDS = {'sad','bad','upset','angry','depressed','lonely','stressed','terrible','awful','horrible','down','low','unhappy','miserable','heartbroken','devastated','hopeless','tired','exhausted','anxious','worried'}

def detect_intent(text):
    t = text.lower()
    for intent, pattern in INTENT_PATTERNS.items():
        if re.search(pattern, t, re.IGNORECASE):
            return intent
    return "unknown"

def get_sentiment(text):
    words = set(re.findall(r'\w+', text.lower()))
    pos = len(words & POSITIVE_WORDS)
    neg = len(words & NEGATIVE_WORDS)
    if pos > neg: return "positive"
    if neg > pos: return "negative"
    return "neutral"

def extract_entity(text, kind):
    """Extract author or topic from message."""
    patterns = {
        "author": [r"quotes?\s*by\s+(.+)", r"from\s+(.+)", r"by\s+(.+)"],
        "topic":  [r"quotes?\s*about\s+(.+)", r"quotes?\s*on\s+(.+)", r"about\s+(.+)"],
    }
    for p in patterns.get(kind, []):
        m = re.search(p, text, re.IGNORECASE)
        if m:
            return m.group(1).strip().rstrip("?.")
    return None

def format_quote(q):
    return f'"{q["Quote"]}"\n— {q["Author"]}'

def sentiment_prefix(sentiment):
    if sentiment == "negative":
        return random.choice([
            "I hear you. Here's something to lift your spirits:",
            "That sounds tough. This might help:",
            "Sending positive vibes your way 💙",
            "Hang in there. Let this one sink in:",
        ])
    if sentiment == "positive":
        return random.choice([
            "Love that energy! Here's one to match:",
            "Awesome! Here you go:",
            "Perfect mood for this one:",
        ])
    return random.choice([
        "Here's a quote for you:",
        "This might inspire you:",
        "Check this out:",
        "Here's one worth reading:",
    ])

# ──────────────────────────────────────────────
# Session store (in-memory)
# ──────────────────────────────────────────────
sessions = {}   # sender_id -> {"history": [], "last_category": None}

def get_session(sender):
    if sender not in sessions:
        sessions[sender] = {"history": [], "last_category": None}
    return sessions[sender]

# ──────────────────────────────────────────────
# Core response logic
# ──────────────────────────────────────────────
def build_response(sender, message):
    intent = detect_intent(message)
    sentiment = get_sentiment(message)
    sess = get_session(sender)
    history = sess["history"]
    responses = []

    # ── Greet
    if intent == "greet":
        responses.append(random.choice([
            "Hi! I'm QuoteBot 🌟 Tell me how you're feeling or what kind of quote you need!",
            "Hello! I'm here with 100+ quotes ready for you 📚 What's on your mind?",
            "Hey there! Motivation? Love? Humor? Wisdom? Just ask!",
        ]))

    # ── Goodbye
    elif intent == "goodbye":
        responses.append(random.choice([
            "Bye! Stay inspired and come back anytime! ✨",
            "Take care! Remember — every day is a fresh start 🌟",
            "Goodbye! Keep smiling 😊",
        ]))

    # ── Bot identity
    elif intent == "bot_challenge":
        responses.append("I'm QuoteBot — an NLP-powered chatbot with 100+ curated quotes. I understand your mood and recommend quotes that match! 🤖✨")

    # ── Thank
    elif intent == "thank":
        responses.append(random.choice([
            "You're welcome! 😊 Come back anytime for more inspiration!",
            "Happy to help! Let me know if you need another quote!",
            "My pleasure! That's what I'm here for ✨",
        ]))

    # ── Positive feedback
    elif intent == "feedback_pos":
        responses.append(random.choice([
            "So glad it resonated with you! 🌟 Want another one?",
            "That makes my day! 😊 Say 'another one' for more!",
        ]))

    # ── Negative feedback
    elif intent == "feedback_neg":
        responses.append("No worries! Let me try a different one for you:")
        cat = sess.get("last_category")
        q = quote_manager.get_quote(category=cat, exclude=history)
        responses.append(format_quote(q))
        history.append(q["Quote"])
        sess["last_category"] = q["Category"]

    # ── Daily quote
    elif intent == "ask_daily":
        responses.append("Here's your quote of the day ☀️:")
        q = quote_manager.daily_quote()
        responses.append(format_quote(q))
        sess["last_category"] = q["Category"]

    # ── Random quote
    elif intent == "ask_random":
        responses.append("Here's a random one just for you:")
        q = quote_manager.get_quote(exclude=history)
        responses.append(format_quote(q))
        history.append(q["Quote"])
        sess["last_category"] = q["Category"]

    # ── Another quote
    elif intent == "another_quote":
        cat = sess.get("last_category")
        q = quote_manager.get_quote(category=cat, exclude=history)
        responses.append("Here's another one:")
        responses.append(format_quote(q))
        history.append(q["Quote"])
        sess["last_category"] = q["Category"]

    # ── Category-specific
    elif intent in ("ask_motivation", "ask_success"):
        q = quote_manager.get_quote(category="motivation", exclude=history)
        responses.append(sentiment_prefix(sentiment))
        responses.append(format_quote(q))
        history.append(q["Quote"])
        sess["last_category"] = "motivation"

    elif intent == "ask_love":
        q = quote_manager.get_quote(category="love", exclude=history)
        responses.append("Here's something heartfelt ❤️:")
        responses.append(format_quote(q))
        history.append(q["Quote"])
        sess["last_category"] = "love"

    elif intent == "ask_humor":
        q = quote_manager.get_quote(category="humor", exclude=history)
        responses.append("Here's one to make you smile 😄:")
        responses.append(format_quote(q))
        history.append(q["Quote"])
        sess["last_category"] = "humor"

    elif intent in ("ask_inspiration", "ask_life_advice", "ask_wisdom"):
        q = quote_manager.get_quote(category="life", exclude=history)
        responses.append("Words of wisdom just for you 🧠:")
        responses.append(format_quote(q))
        history.append(q["Quote"])
        sess["last_category"] = "life"

    # ── Mood-based
    elif intent in ("mood_unhappy", "mood_stressed", "mood_tired", "mood_lonely"):
        q = quote_manager.get_by_emotion(message, exclude=history)
        responses.append(random.choice([
            "I'm sorry you're feeling that way. Let this help 💙:",
            "Every storm runs out of rain. Here's something comforting:",
            "Tough times don't last, but tough people do 💪:",
        ]))
        responses.append(format_quote(q))
        history.append(q["Quote"])
        sess["last_category"] = q["Category"]

    elif intent == "mood_great":
        q = quote_manager.get_quote(category="motivation", exclude=history)
        responses.append("That's wonderful! Keep that energy going! 🎉")
        responses.append(format_quote(q))
        history.append(q["Quote"])
        sess["last_category"] = "motivation"

    # ── Author search
    elif intent == "ask_author":
        author = extract_entity(message, "author")
        if author:
            results = quote_manager.get_by_author(author)
            if results:
                q = random.choice(results)
                responses.append(f"Here's a quote by {q['Author']}:")
                responses.append(format_quote(q))
                history.append(q["Quote"])
                sess["last_category"] = q["Category"]
            else:
                responses.append(f"I don't have quotes by '{author}' yet. Try asking for a category like motivation, love, or humor!")
        else:
            responses.append("Who would you like quotes from? Try: 'quotes by Einstein' or 'quotes by Maya Angelou'.")

    # ── Topic search
    elif intent == "search_topic":
        topic = extract_entity(message, "topic")
        if topic:
            results = quote_manager.get_by_topic(topic)
            if results:
                q = random.choice(results)
                responses.append(f"Here's a quote about {topic}:")
                responses.append(format_quote(q))
                history.append(q["Quote"])
                sess["last_category"] = q["Category"]
            else:
                q = quote_manager.get_quote(exclude=history)
                responses.append(f"No exact match for '{topic}', but here's something great:")
                responses.append(format_quote(q))
                history.append(q["Quote"])
        else:
            responses.append("What topic are you looking for? Try: 'quotes about courage' or 'quotes about friendship'.")

    # ── Affirm
    elif intent == "affirm":
        cat = sess.get("last_category")
        q = quote_manager.get_quote(category=cat, exclude=history)
        responses.append("Great! Here's another one for you:")
        responses.append(format_quote(q))
        history.append(q["Quote"])
        sess["last_category"] = q["Category"]

    # ── Unknown / fallback
    else:
        q = quote_manager.get_quote(exclude=history)
        responses.append(random.choice([
            "I'm not sure I understood, but here's something inspiring:",
            "Hmm, let me share a quote you might enjoy:",
            "Not sure what you meant, but try this:",
        ]))
        responses.append(format_quote(q))
        history.append(q["Quote"])
        sess["last_category"] = q["Category"]

    # Trim history
    sess["history"] = history[-15:]

    return [{"text": r} for r in responses]

# ──────────────────────────────────────────────
# API Routes
# ──────────────────────────────────────────────
@app.route("/webhooks/rest/webhook", methods=["POST"])
def webhook():
    """Main Rasa-compatible endpoint."""
    data = request.get_json(silent=True) or {}
    sender = data.get("sender", "anonymous")
    message = data.get("message", "").strip()
    if not message:
        return jsonify([])
    return jsonify(build_response(sender, message))

@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "quotes_loaded": len(quote_manager.quotes)})

@app.route("/stats", methods=["GET"])
def stats():
    cats = {k: len(v) for k, v in quote_manager.quotes_by_category.items()}
    return jsonify({"total": len(quote_manager.quotes), "by_category": cats})

@app.route("/", methods=["GET"])
def root():
    return jsonify({"message": "QuoteBot NLP Server is running. POST to /webhooks/rest/webhook"})

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5005))
    print(f"🚀 QuoteBot NLP Server starting on port {port}")
    app.run(host="0.0.0.0", port=port, debug=False)
