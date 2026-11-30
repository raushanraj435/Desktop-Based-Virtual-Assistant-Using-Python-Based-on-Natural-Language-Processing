import pyttsx3

engine = pyttsx3.init("sapi5")
for i, v in enumerate(engine.getProperty("voices")):
    print(i, "|", v.name, "|", v.languages, "|", v.id)
