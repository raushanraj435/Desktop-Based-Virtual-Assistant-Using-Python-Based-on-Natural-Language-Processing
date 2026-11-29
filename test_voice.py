"""Shows what Google hears for English-India vs Hindi-India. Needs internet + mic."""
import speech_recognition as sr

PHRASES = ["youtube kholo", "awaaz badhao", "mera naam kya hai", "25 guna 4 jodo 10"]
r = sr.Recognizer()
with sr.Microphone() as src:
    r.adjust_for_ambient_noise(src, duration=1)
    for p in PHRASES:
        input(f"\nPress Enter, then say:  {p}   ")
        audio = r.listen(src, timeout=8, phrase_time_limit=8)
        for lang in ("en-IN", "hi-IN"):
            try:
                print(f"  {lang}: {r.recognize_google(audio, language=lang)}")
            except Exception as exc:
                print(f"  {lang}: (no result) {exc}")
