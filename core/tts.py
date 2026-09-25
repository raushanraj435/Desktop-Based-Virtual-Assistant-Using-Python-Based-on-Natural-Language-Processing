import pyttsx3
from config import ASSISTANT_NAME

class TTS:
    def __init__(self):
        self.engine = pyttsx3.init("sapi5")
        voices = self.engine.getProperty("voices")
        if len(voices) > 1:
            self.engine.setProperty("voice", voices[1].id)
        rate = self.engine.getProperty("rate")
        self.engine.setProperty("rate", max(100, rate - 40))
        self.engine.setProperty("volume", 1.0)

    def speak(self, text: str):
        print(f"{ASSISTANT_NAME}: {text}")
        self.engine.say(text)
        self.engine.runAndWait()
