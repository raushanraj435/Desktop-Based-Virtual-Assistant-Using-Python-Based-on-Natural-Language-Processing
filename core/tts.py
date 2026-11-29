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

    def speak(self, text: str, display: str = None):
        """
        Speak `text`. If `display` is given, that is what is printed on
        screen instead (used for maths: print '25 × 4 = 100', say
        '25 multiplied by 4 equals 100').
        """
        print(f"{ASSISTANT_NAME}: {display if display else text}")
        self.engine.say(text)
        self.engine.runAndWait()
