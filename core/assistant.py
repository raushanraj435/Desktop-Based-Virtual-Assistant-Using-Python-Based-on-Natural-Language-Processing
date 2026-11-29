from datetime import datetime
from pathlib import Path

from config import (
    MODEL_FILE, TOKENIZER_FILE, LABEL_ENCODER_FILE,
    DATABASE_FILE, CONFIDENCE_THRESHOLD
)
from core.classifier import IntentClassifier
from core.router import CommandRouter
from core.speech import SpeechInput
from core.tts import TTS
from core.logger import get_logger
from core.language import detect_language
from tools.memory import MemoryStore
from tools.math_engine import solve_math
from tools.app_launcher import AppLauncher

EXIT_WORDS = {"exit", "quit", "bye", "goodbye", "good bye", "stop assistant"}
MAX_VOICE_ERRORS = 3


class Assistant:
    def __init__(self):
        self.logger = get_logger()
        self.tts = TTS()
        self.speech = SpeechInput()
        self.memory = MemoryStore(DATABASE_FILE)

        self.classifier = IntentClassifier(
            MODEL_FILE, TOKENIZER_FILE, LABEL_ENCODER_FILE
        )
        self.router = CommandRouter(self.memory, self.tts, self.logger)
        # knows every app installed on this laptop (scans in the background)
        self.apps = AppLauncher(Path(DATABASE_FILE).parent / "installed_apps.json")

        self.mode = None            # "text" or "voice", chosen once at startup
        self.voice_errors = 0       # consecutive microphone failures

    # ------------------------------------------------------------------
    # Output: EVERY reply goes through here (printed AND spoken)
    # ------------------------------------------------------------------
    def deliver_response(self, display, spoken=None):
        # tts.speak() prints the text itself, so there is no extra print here.
        # `display` is shown on screen, `spoken` is what the voice says.
        self.tts.speak(spoken if spoken else display, display=display)

    # ------------------------------------------------------------------
    # Startup
    # ------------------------------------------------------------------
    def greet(self):
        hour = datetime.now().hour
        if hour < 12:
            message = "Good morning."
        elif hour < 17:
            message = "Good afternoon."
        else:
            message = "Good evening."
        self.deliver_response(f"{message} I am JARVIS. How can I help you?")

    def select_mode(self):
        """Ask for the input mode ONCE, when the application starts."""
        while True:
            print("\n================================")
            print("       JARVIS INPUT MODE")
            print("================================")
            print("1. Voice Mode")
            print("2. Text Mode")
            choice = input("\nSelect mode (1/2): ").strip().lower()

            if choice in ("1", "voice", "v"):
                self.mode = "voice"
                self.deliver_response("Voice mode activated. You can speak your commands.")
                return
            if choice in ("2", "text", "t"):
                self.mode = "text"
                self.deliver_response("Text mode activated. You can type your commands.")
                return
            print("Invalid choice. Please select 1 or 2.")

    # ------------------------------------------------------------------
    # Command handling
    # ------------------------------------------------------------------
    def _check_mode_change(self, text_lower):
        """
        Matches 'change mode to text', 'switch to voice mode', 'text mode karo',
        'change mode to text.' etc. Returns True if a mode command was handled.
        """
        words = text_lower.replace(".", " ").replace(",", " ").split()
        wants_switch = any(w in words for w in ("mode", "switch", "change", "badlo"))
        if not wants_switch:
            return False
        if "text" in words:
            self.mode = "text"
            self.voice_errors = 0
            self.deliver_response("Text mode activated.")
            return True
        if "voice" in words:
            self.mode = "voice"
            self.voice_errors = 0
            self.deliver_response("Voice mode activated.")
            return True
        return False

    def process(self, text):
        if not text:
            return True

        text_lower = text.lower().strip().rstrip(".!?")

        # 1. Exit (checked first, so a low-confidence prediction can't block it)
        if text_lower in EXIT_WORDS:
            self.deliver_response("Goodbye.")
            return False

        # 2. Mode change commands (before the NLP model)
        if self._check_mode_change(text_lower):
            return True

        # 3. Maths (before the NLP model; returns None if it is not maths)
        math_result = solve_math(text)
        if math_result is not None:
            self.logger.info("math: %s", math_result.display)
            self.deliver_response(math_result.display, math_result.spoken)
            return True

        # 4. Installed apps: "open chrome", "whatsapp kholo", "chrome band karo"
        app_reply = self.apps.handle(text)
        if app_reply is not None:
            self.deliver_response(app_reply)
            return True

        # 5. Normal NLP intent processing
        intent, confidence = self.classifier.predict(text)
        self.logger.info(
            "prediction=%s confidence=%.3f language=%s",
            intent, confidence, detect_language(text)
        )

        if confidence < CONFIDENCE_THRESHOLD:
            self.deliver_response(
                "I'm not confident I understood that. Please rephrase your command."
            )
            return True

        response = self.router.route(intent, text)
        self.deliver_response(response)

        if intent == "goodbye":
            return False
        return True

    # ------------------------------------------------------------------
    # Input
    # ------------------------------------------------------------------
    def get_input(self):
        if self.mode == "text":
            return input("\nYou: ").strip()

        try:
            query = self.speech.listen()      # prints Listening... / You: ...
            self.voice_errors = 0
            return query
        except Exception as exc:
            self.voice_errors += 1
            self.logger.exception("Voice input failed")
            print(f"Microphone problem: {exc}")
            if self.voice_errors >= MAX_VOICE_ERRORS:
                self.mode = "text"
                self.voice_errors = 0
                self.deliver_response(
                    "I could not use the microphone, so I switched to text mode."
                )
            return ""

    # ------------------------------------------------------------------
    # Main loop
    # ------------------------------------------------------------------
    def run(self):
        self.select_mode()
        self.greet()

        while True:
            try:
                query = self.get_input()
                if not self.process(query):
                    break
            except (KeyboardInterrupt, EOFError):
                self.deliver_response("Goodbye.")
                break
            except Exception as exc:
                self.logger.exception("Unexpected error")
                print(f"Unexpected error: {exc}")
