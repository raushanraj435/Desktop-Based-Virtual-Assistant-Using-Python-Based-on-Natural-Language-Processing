import re
from tools import applications, browser, system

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
            query = re.sub(r"^(search|search the web|search google|look up|find)\s*", "", text, flags=re.I).strip()
            if not query or query.lower() in {"the web", "something"}:
                return "Tell me what you want me to search for."
            return browser.search_google(query)

        if intent == "volume_up":
            return system.volume_up()

        if intent == "volume_down":
            return system.volume_down()

        if intent == "volume_mute":
            return system.volume_mute()

        if intent == "memory_store":
            match = re.search(r"my name is\s+(.+)", text, flags=re.I)
            if match:
                self.memory.set("name", match.group(1).strip())
                return f"I'll remember that your name is {match.group(1).strip()}."
            match = re.search(r"remember that\s+(.+?)\s+is\s+(.+)", text, flags=re.I)
            if match:
                self.memory.set(match.group(1), match.group(2))
                return f"Saved {match.group(1)} in memory."
            return "Tell me exactly what you want me to remember."

        if intent == "memory_recall":
            name = self.memory.get("name")
            if "name" in text.lower():
                return f"Your name is {name}." if name else "I don't know your name yet."
            memories = self.memory.all()
            if not memories:
                return "I don't have any saved memories yet."
            return "I remember: " + "; ".join(f"{k} = {v}" for k, v in memories[:5])

        if intent == "help":
            return ("Try: open calculator, open Google, search Python decorators, "
                    "increase volume, system condition, remember my name is Raushan, "
                    "what is my name, or exit.")

        return "I'm not confident I understood that. Please try another command."
