from datetime import datetime

from config import (
    INTENTS_FILE, MODEL_FILE, TOKENIZER_FILE, LABEL_ENCODER_FILE,
    DATABASE_FILE, CONFIDENCE_THRESHOLD
)
from core.classifier import IntentClassifier
from core.router import CommandRouter
from core.speech import SpeechInput
from core.tts import TTS
from core.logger import get_logger
from tools.memory import MemoryStore


class Assistant:
    def __init__(self):
        self.logger = get_logger()
        self.tts = TTS()
        self.speech = SpeechInput()
        self.memory = MemoryStore(DATABASE_FILE)

        self.classifier = IntentClassifier(
            MODEL_FILE, TOKENIZER_FILE, LABEL_ENCODER_FILE
        )

        self.router = CommandRouter(
            self.memory,
            self.tts,
            self.logger
        )

        # Default mode
        self.mode = None

    def greet(self):
        hour = datetime.now().hour

        if hour < 12:
            message = "Good morning."
        elif hour < 17:
            message = "Good afternoon."
        else:
            message = "Good evening."

        self.tts.speak(
            f"{message} I am JARVIS. How can I help you?"
        )

    def select_mode(self):
        """
        Ask for the input mode only once when the application starts.
        """
        while True:
            print("\n================================")
            print("       JARVIS INPUT MODE")
            print("================================")
            print("1. Voice Mode")
            print("2. Text Mode")

            choice = input("\nSelect mode (1/2): ").strip().lower()

            if choice in ("1", "voice", "v"):
                self.mode = "voice"
                print("\n[MODE] Voice mode activated.")
                self.tts.speak(
                    "Voice mode activated. You can speak your commands."
                )
                break

            elif choice in ("2", "text", "t"):
                self.mode = "text"
                print("\n[MODE] Text mode activated.")
                self.tts.speak(
                    "Text mode activated. You can type your commands."
                )
                break

            else:
                print("Invalid choice. Please select 1 or 2.")

    def process(self, text):
        if not text:
            return True

        text_lower = text.lower().strip()

        # -------------------------------
        # MODE CHANGE COMMANDS
        # -------------------------------

        if (
            text_lower == "change mode to text"
            or text_lower == "switch to text mode"
            or text_lower == "text mode"
        ):
            self.mode = "text"
            response = "Text mode activated."
            print(f"\n[MODE] {response}")
            self.tts.speak(response)
            return True

        if (
            text_lower == "change mode to voice"
            or text_lower == "switch to voice mode"
            or text_lower == "voice mode"
        ):
            self.mode = "voice"
            response = "Voice mode activated."
            print(f"\n[MODE] {response}")
            self.tts.speak(response)
            return True

        # -------------------------------
        # NORMAL NLP PROCESSING
        # -------------------------------

        intent, confidence = self.classifier.predict(text)

        self.logger.info(
            "prediction=%s confidence=%.3f",
            intent,
            confidence
        )

        if confidence < CONFIDENCE_THRESHOLD:
            self.tts.speak(
                "I'm not confident I understood that. "
                "Please rephrase your command."
            )
            return True

        response = self.router.route(intent, text)

        # -------------------------------
        # EXIT
        # -------------------------------

        if intent == "goodbye" or text_lower == "exit":
            self.tts.speak(response)
            return False

        self.tts.speak(response)
        return True

    def run(self):
        # --------------------------------
        # GREETING
        # --------------------------------

        self.greet()

        # --------------------------------
        # SELECT MODE ONLY ONCE
        # --------------------------------

        self.select_mode()

        # --------------------------------
        # MAIN LOOP
        # --------------------------------

        while True:
            try:

                # -------------------------
                # TEXT MODE
                # -------------------------

                if self.mode == "text":
                    query = input("\nYou: ").strip()

                # -------------------------
                # VOICE MODE
                # -------------------------

                else:
                    print("\nListening...")
                    query = self.speech.listen()

                # -------------------------
                # PROCESS COMMAND
                # -------------------------

                if not self.process(query):
                    break

            except KeyboardInterrupt:
                self.tts.speak("Goodbye.")
                break

            except Exception as exc:
                self.logger.exception("Unexpected error")
                print(f"Unexpected error: {exc}")











# from datetime import datetime

# from config import (
#     INTENTS_FILE, MODEL_FILE, TOKENIZER_FILE, LABEL_ENCODER_FILE,
#     DATABASE_FILE, CONFIDENCE_THRESHOLD
# )
# from core.classifier import IntentClassifier
# from core.router import CommandRouter
# from core.speech import SpeechInput
# from core.tts import TTS
# from core.logger import get_logger
# from tools.memory import MemoryStore

# class Assistant:
#     def __init__(self):
#         self.logger = get_logger()
#         self.tts = TTS()
#         self.speech = SpeechInput()
#         self.memory = MemoryStore(DATABASE_FILE)
#         self.classifier = IntentClassifier(
#             MODEL_FILE, TOKENIZER_FILE, LABEL_ENCODER_FILE
#         )
#         self.router = CommandRouter(self.memory, self.tts, self.logger)

#     def greet(self):
#         hour = datetime.now().hour
#         if hour < 12:
#             message = "Good morning."
#         elif hour < 17:
#             message = "Good afternoon."
#         else:
#             message = "Good evening."
#         self.tts.speak(f"{message} I am JARVIS. How can I help you?")

#     def process(self, text):
#         if not text:
#             return True

#         intent, confidence = self.classifier.predict(text)
#         self.logger.info("prediction=%s confidence=%.3f", intent, confidence)

#         if confidence < CONFIDENCE_THRESHOLD:
#             self.tts.speak(
#                 "I'm not confident I understood that. Please rephrase your command."
#             )
#             return True

#         response = self.router.route(intent, text)

#         if intent == "goodbye" or text.lower().strip() == "exit":
#             self.tts.speak(response)
#             return False

#         self.tts.speak(response)
#         return True

#     def run(self):
#         self.greet()
#         while True:
#             try:
#                 mode = input("\nPress Enter for voice, or type 'text' for text mode: ").strip().lower()
#                 if mode == "text":
#                     query = input("You: ").strip()
#                 else:
#                     query = self.speech.listen()

#                 if not self.process(query):
#                     break
#             except KeyboardInterrupt:
#                 self.tts.speak("Goodbye.")
#                 break
#             except Exception as exc:
#                 self.logger.exception("Unexpected error")
#                 print(f"Unexpected error: {exc}")
