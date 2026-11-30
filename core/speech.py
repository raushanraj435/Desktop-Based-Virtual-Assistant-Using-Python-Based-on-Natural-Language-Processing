import speech_recognition as sr

try:                                   # optional setting in config.py
    from config import SPEECH_LANGUAGE
except ImportError:
    SPEECH_LANGUAGE = "en-IN"


class SpeechInput:
    def __init__(self):
        self.recognizer = sr.Recognizer()
        self.recognizer.pause_threshold = 0.8
        self.recognizer.phrase_threshold = 0.3
        self.recognizer.dynamic_energy_threshold = True
        self.recognizer.non_speaking_duration = 0.5
        self.listen_timeout = 10          # seconds to wait for speech to START
        self.phrase_time_limit = 10       # max length of one command
        self.language = SPEECH_LANGUAGE

    def listen(self):
        """
        Returns the recognised text, or "" if nothing usable was heard.
        Raises RuntimeError if the microphone itself cannot be used, so the
        assistant can count failures and fall back to text mode.
        """
        try:
            with sr.Microphone() as source:
                print("Listening...")
                self.recognizer.adjust_for_ambient_noise(source, duration=0.5)
                audio = self.recognizer.listen(
                    source,
                    timeout=self.listen_timeout,
                    phrase_time_limit=self.phrase_time_limit,
                )
        except sr.WaitTimeoutError:
            return ""                      # nobody spoke - just listen again
        except Exception as exc:
            raise RuntimeError(f"Microphone error: {exc}") from exc

        print("Recognizing...")
        try:
            text = self.recognizer.recognize_google(audio, language=self.language)
        except sr.UnknownValueError:
            print("Sorry, I didn't catch that.")
            return ""
        except sr.RequestError as exc:
            print(f"Speech service error (internet needed): {exc}")
            return ""

        print(f"You: {text}")
        return text.strip()
