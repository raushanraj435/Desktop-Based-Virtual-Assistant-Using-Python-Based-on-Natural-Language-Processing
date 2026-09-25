import speech_recognition as sr

class SpeechInput:
    def __init__(self):
        self.recognizer = sr.Recognizer()
        self.recognizer.pause_threshold = 0.8
        self.recognizer.phrase_threshold = 0.3
        self.recognizer.dynamic_energy_threshold = True
        self.recognizer.non_speaking_duration = 0.5
        self.recognizer.phrase_time_limit = 10

    def listen(self):
        try:
            with sr.Microphone() as source:
                print("Listening...")
                self.recognizer.adjust_for_ambient_noise(source, duration=0.5)
                audio = self.recognizer.listen(source)
            print("Recognizing...")
            text = self.recognizer.recognize_google(audio, language="en-IN")
            print(f"You: {text}")
            return text.strip()
        except sr.UnknownValueError:
            return ""
        except sr.RequestError as exc:
            print(f"Speech service error: {exc}")
            return ""
        except Exception as exc:
            print(f"Microphone error: {exc}")
            return ""
