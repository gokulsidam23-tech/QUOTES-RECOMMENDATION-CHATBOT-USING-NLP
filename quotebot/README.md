# QuoteBot — NLP-Powered Quote Recommendation Chatbot

A conversational chatbot that recommends quotes based on a user's mood or request.
The system uses Natural Language Processing (NLP) to detect user intent and deliver
relevant quotes across categories like Motivation, Love, Humor, Wisdom and more.

---

## 🚀 Quick Start (Recommended — Flask Backend)

### Prerequisites
- Python 3.9+
- A modern browser

### Steps

**Windows:**
```
Double-click start.bat
```

**Linux / macOS:**
```bash
chmod +x start.sh
./start.sh
```

**Manual:**
```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Start server
python app.py

# 3. Open frontend
open frontend/index.html   # macOS
xdg-open frontend/index.html  # Linux
# Or just double-click frontend/index.html
```

The server runs on **http://localhost:5005** and the frontend connects to it automatically.

---

## 📁 Project Structure

```
QuoteBot/
├── app.py                  ← Flask NLP server (main entry point)
├── requirements.txt        ← Python dependencies
├── start.bat               ← One-click start (Windows)
├── start.sh                ← One-click start (Linux/Mac)
├── start_actions.sh        ← Rasa action server (optional)
│
├── actions/
│   ├── __init__.py
│   ├── actions.py          ← Rasa-compatible action classes
│   ├── quotes_utils.py     ← Shared QuoteManager + sentiment utils
│   ├── quotes.json         ← 100+ curated quotes database
│   └── clean_quotes.py     ← Utility to deduplicate quotes.json
│
├── data/
│   ├── nlu.yml             ← Rasa NLU training data (intents + examples)
│   ├── rules.yml           ← Rasa dialogue rules
│   └── stories.yml         ← Rasa conversation stories
│
├── frontend/
│   ├── index.html          ← Chat UI
│   ├── style.css           ← Styles
│   └── script.js           ← Frontend logic
│
├── tests/
│   └── test_stories.yml    ← Rasa end-to-end test stories
│
├── config.yml              ← Rasa NLU pipeline config
├── domain.yml              ← Rasa domain (intents, slots, responses)
├── endpoints.yml           ← Rasa endpoints config
├── credentials.yml         ← Rasa channel credentials
├── Dockerfile              ← Docker container definition
└── render.yml              ← Render.com deployment config
```

---

## 🧠 How It Works

The `app.py` Flask server implements a lightweight NLP pipeline:

1. **Intent Detection** — regex patterns match phrases to intents
   (e.g. "motivate me" → `ask_motivation`, "I feel sad" → `mood_unhappy`)
2. **Sentiment Analysis** — keyword-based positive/negative/neutral scoring
3. **Entity Extraction** — extracts author names and topics from queries
4. **Quote Selection** — picks from `quotes.json` by category or emotion map,
   avoiding recently shown quotes
5. **Response Generation** — context-aware prefixes based on detected sentiment

### Supported Intents

| Intent | Example phrases |
|---|---|
| `ask_motivation` | "motivate me", "i need a push", "keep me going" |
| `ask_success` | "success quote", "achieving goals" |
| `ask_love` | "love quote", "something romantic" |
| `ask_humor` | "tell me a joke", "make me laugh" |
| `ask_inspiration` | "inspire me", "words of wisdom" |
| `ask_life_advice` | "quote about life", "life lesson" |
| `mood_unhappy` | "i feel sad", "i'm depressed", "feeling down" |
| `mood_stressed` | "i'm stressed", "overwhelmed", "anxious" |
| `mood_tired` | "i'm exhausted", "burnt out" |
| `another_quote` | "another one", "more", "next quote" |
| `ask_author` | "quotes by Einstein", "Oscar Wilde quote" |
| `search_topic` | "quotes about courage", "friendship quote" |
| `ask_daily` | "daily quote", "quote of the day" |

---

## 🎨 Features

- ✅ NLP intent detection (no ML training required)
- ✅ Sentiment-aware responses (comforting vs energetic)
- ✅ 100+ curated quotes across 6 categories
- ✅ Author & topic search
- ✅ Quote of the day (deterministic)
- ✅ Session history (avoids repeating quotes)
- ✅ Voice input (Web Speech API)
- ✅ Chat history saved to localStorage
- ✅ Responsive UI (desktop + mobile)
- ✅ Rasa-compatible (can upgrade to full Rasa stack)

---

## 🔧 Full Rasa Stack (Optional)

If you want to use the full Rasa NLU pipeline with ML-based intent detection:

```bash
pip install rasa rasa-sdk

# Train model
rasa train

# Terminal 1 — Action server
rasa run actions --port 5055

# Terminal 2 — Rasa server
rasa run --enable-api --cors "*" --port 5005
```

Then update `frontend/script.js`:
```javascript
const SERVER_URL = 'http://localhost:5005/webhooks/rest/webhook';
```

---

## 📊 API Reference

| Endpoint | Method | Description |
|---|---|---|
| `/webhooks/rest/webhook` | POST | Send message, get quote response |
| `/health` | GET | Server health + quote count |
| `/stats` | GET | Quotes per category |

**Request body:**
```json
{ "sender": "user_123", "message": "motivate me" }
```

**Response:**
```json
[
  { "text": "Here's a quote for you:" },
  { "text": "\"The only way to do great work is to love what you do.\"\n— Steve Jobs" }
]
```

---

## 🔮 Future Enhancements

1. **Emotion Detection** — transformer-based sentiment analysis (BERT)
2. **Personalized Recommendations** — track user history across sessions
3. **Multilingual Support** — Hindi and regional languages
4. **Voice Interaction** — full TTS responses
5. **Social Media Integration** — WhatsApp, Telegram bots
6. **Dynamic Quote Fetching** — live quote APIs
7. **User Feedback System** — thumbs up/down rating
8. **Cloud Deployment** — Docker + Render/Railway/Fly.io
9. **Analytics Dashboard** — usage and engagement metrics

---

## 🛠 Technologies

| Layer | Technology |
|---|---|
| Backend | Python, Flask, Flask-CORS |
| NLP | Custom regex pipeline + keyword sentiment |
| ML (optional) | Rasa NLU, DIETClassifier, TEDPolicy |
| Frontend | HTML5, CSS3, JavaScript (ES6+) |
| Fonts | Playfair Display, Inter (Google Fonts) |
| Icons | Font Awesome 6 |

---

*Built with ❤️ — QuoteBot, your daily inspiration companion.*
