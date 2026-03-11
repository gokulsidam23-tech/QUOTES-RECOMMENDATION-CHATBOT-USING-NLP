"""
Rasa-compatible action classes.
These are used when running with a full Rasa stack.
For the standalone Flask server (app.py), the NLP logic lives in app.py directly.
"""

import json
import random
import re
from typing import Any, Text, Dict, List

# ── Only import Rasa SDK if available ──
try:
    from rasa_sdk import Action, Tracker
    from rasa_sdk.executor import CollectingDispatcher
    from rasa_sdk.events import SlotSet
    RASA_AVAILABLE = True
except ImportError:
    RASA_AVAILABLE = False
    # Stub classes so the module can be imported for inspection
    class Action:
        pass
    class Tracker:
        pass
    class CollectingDispatcher:
        pass
    def SlotSet(k, v):
        return {}

from actions.quotes_utils import QuoteManager, get_sentiment

quote_manager = QuoteManager()


class ActionSendQuote(Action):
    """Detect intent → pick category → send quote."""

    def name(self) -> Text:
        return "action_send_quote"

    def run(self, dispatcher: CollectingDispatcher,
            tracker: Tracker,
            domain: Dict[Text, Any]) -> List[Dict[Text, Any]]:

        user_message = tracker.latest_message.get("text", "")
        intent = tracker.latest_message.get("intent", {}).get("name", "")
        sentiment, _ = get_sentiment(user_message)
        history = tracker.get_slot("quote_history") or []
        if not isinstance(history, list):
            history = []

        category_map = {
            "ask_motivation": "motivation",
            "ask_success":    "motivation",
            "ask_love":       "love",
            "ask_humor":      "humor",
            "ask_inspiration":"life",
            "ask_life_advice":"life",
            "ask_wisdom":     "life",
        }
        category = category_map.get(intent)
        quote = quote_manager.get_quote(category=category, exclude_quotes=history)

        prefix_map = {
            "negative": ["I hear you. Here's something uplifting:", "Sending positive vibes your way 💙:"],
            "positive": ["Awesome! Here's a quote to match your energy:", "Love that positivity! Here you go:"],
            "neutral":  ["Here's a quote for you:", "This might inspire you:"],
        }
        prefix = random.choice(prefix_map.get(sentiment, prefix_map["neutral"]))
        msg = f'{prefix}\n\n"{quote["Quote"]}"\n— {quote["Author"]}'
        dispatcher.utter_message(text=msg)

        history.append(quote["Quote"])
        history = history[-10:]
        return [SlotSet("last_quote", quote["Quote"]),
                SlotSet("last_category", quote["Category"]),
                SlotSet("quote_history", history)]


class ActionAnotherQuote(Action):
    """Return another quote in the same category."""

    def name(self) -> Text:
        return "action_another_quote"

    def run(self, dispatcher: CollectingDispatcher,
            tracker: Tracker,
            domain: Dict[Text, Any]) -> List[Dict[Text, Any]]:

        last_category = tracker.get_slot("last_category")
        history = tracker.get_slot("quote_history") or []
        if not isinstance(history, list):
            history = []

        quote = quote_manager.get_quote(category=last_category, exclude_quotes=history)
        msg = f'Here\'s another one:\n\n"{quote["Quote"]}"\n— {quote["Author"]}'
        dispatcher.utter_message(text=msg)

        history.append(quote["Quote"])
        history = history[-10:]
        return [SlotSet("last_quote", quote["Quote"]),
                SlotSet("last_category", quote["Category"]),
                SlotSet("quote_history", history)]


class ActionSendQuoteByEmotion(Action):
    """Detect emotion in message and return matching quote."""

    def name(self) -> Text:
        return "action_send_quote_by_emotion"

    def run(self, dispatcher: CollectingDispatcher,
            tracker: Tracker,
            domain: Dict[Text, Any]) -> List[Dict[Text, Any]]:

        user_message = tracker.latest_message.get("text", "")
        history = tracker.get_slot("quote_history") or []
        if not isinstance(history, list):
            history = []

        quote = quote_manager.get_quotes_by_emotion(user_message, exclude_quotes=history)
        msg = f'Here\'s a quote for your mood:\n\n"{quote["Quote"]}"\n— {quote["Author"]}'
        dispatcher.utter_message(text=msg)

        history.append(quote["Quote"])
        history = history[-10:]
        return [SlotSet("last_quote", quote["Quote"]),
                SlotSet("last_category", quote["Category"]),
                SlotSet("quote_history", history)]


class ActionSearchByAuthor(Action):
    """Search quotes by a named author."""

    def name(self) -> Text:
        return "action_search_by_author"

    def run(self, dispatcher: CollectingDispatcher,
            tracker: Tracker,
            domain: Dict[Text, Any]) -> List[Dict[Text, Any]]:

        author = tracker.get_slot("author") or ""
        results = quote_manager.search_by_author(author)

        if results:
            quote = random.choice(results)
            msg = f'Here\'s a quote by {quote["Author"]}:\n\n"{quote["Quote"]}"\n— {quote["Author"]}'
        else:
            msg = f"I don't have quotes by '{author}' yet. Try asking for a category like motivation, love, or humor!"

        dispatcher.utter_message(text=msg)
        return []


class ActionSearchByTopic(Action):
    """Search quotes by topic/tag."""

    def name(self) -> Text:
        return "action_search_by_topic"

    def run(self, dispatcher: CollectingDispatcher,
            tracker: Tracker,
            domain: Dict[Text, Any]) -> List[Dict[Text, Any]]:

        topic = tracker.get_slot("topic") or ""
        results = quote_manager.search_by_topic(topic)

        if results:
            quote = random.choice(results)
            msg = f'Here\'s a quote about {topic}:\n\n"{quote["Quote"]}"\n— {quote["Author"]}'
        else:
            msg = f"No quotes found about '{topic}'. Try: courage, dreams, success, life, happiness."

        dispatcher.utter_message(text=msg)
        return []


class ActionGetDailyQuote(Action):
    """Return the deterministic quote of the day."""

    def name(self) -> Text:
        return "action_get_daily_quote"

    def run(self, dispatcher: CollectingDispatcher,
            tracker: Tracker,
            domain: Dict[Text, Any]) -> List[Dict[Text, Any]]:

        quote = quote_manager.get_daily_quote()
        msg = f'Here\'s your quote of the day ☀️:\n\n"{quote["Quote"]}"\n— {quote["Author"]}'
        dispatcher.utter_message(text=msg)
        return []


class ActionGetPopularQuotes(Action):
    """Return popular/trending quotes."""

    def name(self) -> Text:
        return "action_get_popular_quotes"

    def run(self, dispatcher: CollectingDispatcher,
            tracker: Tracker,
            domain: Dict[Text, Any]) -> List[Dict[Text, Any]]:

        quotes = quote_manager.get_popular_quotes(limit=3)
        msgs = [f'"{q["Quote"]}"\n— {q["Author"]}' for q in quotes]
        dispatcher.utter_message(text="Here are some popular quotes:\n\n" + "\n\n".join(msgs))
        return []


class ActionTrackFeedback(Action):
    """Log user feedback (positive/negative) for future improvement."""

    def name(self) -> Text:
        return "action_track_feedback"

    def run(self, dispatcher: CollectingDispatcher,
            tracker: Tracker,
            domain: Dict[Text, Any]) -> List[Dict[Text, Any]]:

        intent = tracker.latest_message.get("intent", {}).get("name", "")
        last_quote = tracker.get_slot("last_quote") or ""

        if intent == "feedback_positive":
            dispatcher.utter_message(text="So glad it resonated with you! 🌟 Say 'another one' for more!")
        elif intent == "feedback_negative":
            dispatcher.utter_message(text="No worries! Let me try a different quote for you.")

        return []
