import re
from tools import applications, browser, system


# ---------------------------------------------------------------------------
# Helpers for English + Hinglish commands
# ---------------------------------------------------------------------------
# spelling variants of "karo" (people type and speak it in many ways)
_K = r"(?:karo|kro|kar\s+do|kr\s+do|kardo|krdo|kar|kr)"

_PLACE_PREFIX = re.compile(r"^(?:google|internet|web)\s+(?:par|pe|mein|me)\s+", re.I)
_SEARCH_PREFIX = re.compile(
    r"^(?:search\s+the\s+web|search\s+google|search|look\s+up|find|dhundo|dhoondo|khojo)"
    r"(?:\s+(?:" + _K + r"|for))?\s*",
    re.I,
)
_SEARCH_SUFFIX = re.compile(
    r"\s+(?:ko\s+)?(?:search\s+" + _K + r"|search|dhundo|dhundo|dhoondo|dhundho|"
    r"khojo|khoj\s+do|dhundh\s+do|dhoondh\s+do)$",
    re.I,
)


def extract_search_query(text):
    """
    'search python decorators'            -> 'python decorators'
    'google par python search karo'       -> 'python'
    'python tutorials dhundo'             -> 'python tutorials'
    'internet par weather dhundo'         -> 'weather'
    """
    query = text.strip()
    query = _PLACE_PREFIX.sub("", query)
    query = _SEARCH_PREFIX.sub("", query)
    query = _SEARCH_SUFFIX.sub("", query)
    return query.strip(" .?!")


_NAME_HINGLISH_1 = re.compile(r"mera\s+naam\s+(.+?)\s+(?:hai|he|h)\b", re.I)   # mera naam Raushan hai
_NAME_HINGLISH_2 = re.compile(r"mera\s+naam\s+(?:hai\s+)?(.+)", re.I)          # yaad rakho mera naam Raushan


def _tidy_name(name):
    name = name.strip()
    return name.title() if name.islower() else name      # "sanvi" -> "Sanvi"


def extract_name(text):
    """Returns the name from English or Hinglish sentences, or None."""
    m = re.search(r"my name is\s+(.+)", text, flags=re.I)
    if m:
        return _tidy_name(m.group(1))
    m = _NAME_HINGLISH_1.search(text) or _NAME_HINGLISH_2.search(text)
    if m:
        name = re.sub(r"\s+(?:yaad\s+rakh(?:na|o)|save\s+karo)$", "", m.group(1).strip(), flags=re.I)
        name = name.strip(" .!?")
        if not name or name.lower() in {"kya", "kaun", "batao", "bata"}:
            return None          # "mera naam kya hai" is a question, not a name
        return _tidy_name(name)
    return None


class CommandRouter:
    def __init__(self, memory, tts, logger):
        self.memory = memory
        self.tts = tts
        self.logger = logger

    def route(self, intent, text):
        self.logger.info("intent=%s text=%s", intent, text)

        if intent == "greeting":
            return "Hello! How can I help you?"

        if intent == "thanks":
            return "You're welcome."

        if intent == "goodbye":
            return "Goodbye! Have a great day."

        if intent == "time":
            return f"The current time is {system.current_time()}."

        if intent == "date":
            return f"Today's date is {system.current_date()}."

        if intent == "day":
            return f"Today is {system.current_day()}."

        if intent == "system_condition":
            return system.system_condition()

        app_map = {
            "open_calculator": "calculator",
            "open_notepad": "notepad",
            "open_paint": "paint"
        }
        if intent in app_map:
            return applications.open_app(app_map[intent])

        close_map = {
            "close_calculator": "calculator",
            "close_notepad": "notepad",
            "close_paint": "paint"
        }
        if intent in close_map:
            return applications.close_app(close_map[intent])

        site_map = {
            "open_google": "google",
            "open_youtube": "youtube",
            "open_github": "github"
        }
        if intent in site_map:
            return browser.open_site(site_map[intent])

        if intent == "search_web":
            query = extract_search_query(text)
            if not query or query.lower() in {"the web", "something", "kuch", "kuch bhi", "ye", "yeh"}:
                return "Tell me what you want me to search for."
            return browser.search_google(query)

        if intent == "volume_up":
            return system.volume_up()

        if intent == "volume_down":
            return system.volume_down()

        if intent == "volume_mute":
            return system.volume_mute()

        if intent == "memory_store":
            name = extract_name(text)
            if name:
                self.memory.set("name", name)
                return f"I'll remember that your name is {name}."
            match = re.search(r"remember that\s+(.+?)\s+is\s+(.+)", text, flags=re.I)
            if match:
                self.memory.set(match.group(1), match.group(2))
                return f"Saved {match.group(1)} in memory."
            return "Tell me exactly what you want me to remember."

        if intent == "memory_recall":
            name = self.memory.get("name")
            if "name" in text.lower() or "naam" in text.lower():
                return f"Your name is {name}." if name else "I don't know your name yet."
            memories = self.memory.all()
            if not memories:
                return "I don't have any saved memories yet."
            return "I remember: " + "; ".join(f"{k} = {v}" for k, v in memories[:5])

        if intent == "help":
            return ("Try: open calculator, open Google, search Python decorators, "
                    "increase volume, system condition, remember my name is Raushan, "
                    "what is my name, or exit. Hinglish works too, for example: "
                    "youtube kholo, awaaz badhao, samay batao, mera naam kya hai, "
                    "or a calculation like 25 guna 4 jodo 10.")

        return "I'm not confident I understood that. Please try another command."
