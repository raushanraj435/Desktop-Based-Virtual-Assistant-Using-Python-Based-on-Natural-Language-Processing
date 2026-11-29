# JARVIS - Desktop Virtual Assistant (Python, NLP)

A Windows desktop voice and text assistant. You can talk to it in **English, Hindi or Hinglish** (for example *"Chrome kholo"*, *"500 ka 18 percent kitna hai"*), and it can open any app installed on your laptop, answer maths questions, remember things about you, and speak every reply aloud.

> This project started as a fork of
> [raushanraj435/Desktop-Based-Virtual-Assistant-Using-Python-Based-on-Natural-Language-Processing](https://github.com/raushanraj435/Desktop-Based-Virtual-Assistant-Using-Python-Based-on-Natural-Language-Processing)
> and has been extended with Hinglish support, a maths engine, an installed-app launcher, a persistent input mode and a Windows installer.

---

## Features

| Feature | What it does |
|---|---|
| **Text or Voice mode** | Asked once at start-up. Switch any time with a command (see below). |
| **Hinglish understanding** | English, Hindi and mixed sentences such as *"awaaz badhao"*, *"samay batao"*, *"mera naam kya hai"*. |
| **Maths engine** | Arithmetic, brackets, powers, square roots, percentages and one-variable equations, in words or symbols. Safe: user text is never passed to `eval()`. |
| **App launcher** | Finds every app in your Start menu (including Microsoft Store apps) and opens or closes it by name. |
| **Websites** | Opens known sites by name or any web address you say or type. |
| **Memory** | Stores facts such as your name in a local SQLite database. |
| **System info** | Time, date, day, CPU usage and battery (including charging state). |
| **Volume control** | Volume up, down and mute. |
| **Web search** | Searches Google for what you ask. |
| **Spoken replies** | Every reply is printed once and spoken. Maths is spoken in words ("25 multiplied by 4 equals 100"). |
| **Windows installer** | A single `JARVIS_Setup.exe` that runs without Python installed. |

---

## Example commands

**Switching input mode**

```
change mode to voice
switch to text mode
```

**Maths** (English, Hindi, Hinglish or symbols)

```
25 * 4 + 10                          ->  25 x 4 + 10 = 110
500 ka 18 percent kitna hai          ->  18% of 500 = 90
add 5 and 3                          ->  5 + 3 = 8
subtract 3 from 10                   ->  10 - 3 = 7
paanch jodo teen guna do             ->  5 + 3 x 2 = 11
2 power 5 plus 3                     ->  2^5 + 3 = 35
square root of 144                   ->  sqrt(144) = 12
solve x square minus 5x plus 6 equal to zero   ->  x = 2, 3
```

**Apps and websites**

```
open chrome            chrome kholo
whatsapp chalao        vs code kholo
chrome band karo       open settings
open chatgpt.com       open gmail
refresh apps           how many apps do you know
```

**Everyday commands**

```
what is the time       samay batao
aaj ki tarikh batao    battery kitni hai
volume up              awaaz badhao        awaaz kam karo
mera naam Raushan hai  mera naam kya hai
google par python decorators search karo
bye                    (also: exit, quit, goodbye)
```

---

## Install the app (Windows 10/11)

1. Open the **Releases** page of this repository.
2. Download `JARVIS_Setup_v1.0.1.exe` (about 60 MB) from the latest release.
3. Run it. If Windows SmartScreen says *"unknown publisher"*, click **More info -> Run anyway** (the installer is not code-signed).
4. Start **JARVIS** from the Start menu.

Voice mode needs a working microphone and an internet connection (speech recognition uses Google's service).
Your memories and logs are stored in `%LOCALAPPDATA%\JARVIS`.

---

## Run from source

Requires Windows and Python 3.10 or newer.

```powershell
git clone https://github.com/sanviitapralia/Desktop-Based-Virtual-Assistant-Using-Python-Based-on-Natural-Language-Processing.git
cd Desktop-Based-Virtual-Assistant-Using-Python-Based-on-Natural-Language-Processing

python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt

python nlp/train.py        # trains the intent model (skip if models/ already exists)
python main.py
```

Activate the environment (`.venv\Scripts\Activate.ps1`) in every new terminal before running.

Quick test of the maths engine:

```powershell
python test_math.py
```

---

## How it works

```
Text or microphone
        |
 core/speech.py (voice only: Google speech recognition, en-IN)
        |
 core/assistant.py  ---->  exit words?  ->  stop
        |
        |--> mode-change command?        -> switch Text / Voice
        |--> tools/math_engine.py        -> answer (SymPy, safe parser)
        |--> tools/app_launcher.py       -> open / close an installed app or site
        |
 core/classifier.py   (intent + confidence, NumPy neural network)
        |
 core/router.py  ->  tools/*  (system, browser, applications, memory)
        |
 deliver_response() -> prints once + speaks (core/tts.py, pyttsx3)
```

1. **Input.** Typed text or recognised speech.
2. **Fast paths.** Exit words, mode changes, maths and installed apps are handled by rules before the model is used, so they work with any wording and do not need retraining.
3. **Intent classifier.** Remaining sentences are classified by a small neural network (embedding, average pooling, two dense layers). If its confidence is below `CONFIDENCE_THRESHOLD` (default 0.65), the assistant asks you to rephrase instead of guessing.
4. **Router.** The intent is mapped to a tool (time, volume, memory, search and so on).
5. **Output.** One function prints the reply and speaks it.

### Maths engine (`tools/math_engine.py`, `core/language.py`)
`language.py` rewrites mixed-language phrases into symbols ("jodo" -> `+`, "guna" -> `*`, "ka 18 percent" -> a percentage, Devanagari digits, number words such as *paanch* or *five hundred*). `math_engine.py` keeps only whitelisted tokens (numbers, operators, brackets, `x`, `y`, `pi`, `sqrt`, `sin`, `cos`, `tan`), parses them with SymPy and rejects dangerous or huge inputs such as `9 ** 9 ** 9`.

### App launcher (`tools/app_launcher.py`)
At start-up it reads the Start-menu app list from Windows (`Get-StartApps`) and caches it. Names are matched exactly, then by whole words ("chrome" -> "Google Chrome"), then with spelling tolerance ("whats app" -> "WhatsApp"). Closing an app asks it to close politely first, and never touches Python, the terminal or core Windows processes.

---

## Project structure

```
main.py                 entry point
config.py               paths and settings (works from source and when packaged)
intents.json            training phrases (English + Hinglish)
requirements.txt        packages for development
requirements-app.txt    packages for the packaged app
build_app.ps1           builds dist\JARVIS\JARVIS.exe with PyInstaller
installer.iss           Inno Setup script for JARVIS_Setup.exe

core/
  assistant.py          main loop, mode handling, command order, output
  classifier.py         intent classifier (NumPy, TensorFlow fallback)
  language.py           Hinglish / Hindi / number-word normaliser
  router.py             maps intents to tools
  speech.py             microphone input
  tts.py                text-to-speech (pyttsx3 / SAPI5)
  logger.py             logging

tools/
  app_launcher.py       open / close installed apps and websites
  applications.py       built-in Calculator, Notepad, Paint
  browser.py            websites and Google search
  math_engine.py        safe maths with SymPy
  memory.py             SQLite memory store
  system.py             time, date, CPU, battery, volume

nlp/
  train.py              trains the model and prints hold-out accuracy
  export_numpy.py       converts the model to NumPy files for the app

models/                 trained model files
data/  logs/  docs/     memory database, logs, notes
test_math.py            maths examples
test_voice.py           compares English-India and Hindi-India recognition
list_voices.py          lists installed Windows voices
```

---

## Settings

Create a `.env` file next to `main.py` (see `.env.example`):

```
ASSISTANT_NAME=JARVIS
CONFIDENCE_THRESHOLD=0.65
```

Lower the threshold to make the assistant accept more guesses, raise it to make it more careful.

---

## Adding or improving commands

1. Add example sentences to the matching intent in `intents.json` (English and Hinglish).
2. Retrain: `python nlp/train.py`. It prints accuracy on phrases held back from training, which is a more honest number than training accuracy.
3. Regenerate the app model: `python nlp/export_numpy.py`.
4. Add handling in `core/router.py` if the intent is new.

To add websites, edit `WEB_SHORTCUTS` in `tools/app_launcher.py`. To add programs that are not in the Start menu, edit `CUSTOM_APPS` in the same file.

---

## Build the installer yourself

```powershell
python nlp/export_numpy.py                                  # in your normal .venv
powershell -ExecutionPolicy Bypass -File build_app.ps1      # creates dist\JARVIS
.\dist\JARVIS\JARVIS.exe                                    # test it
```

Then open `installer.iss` in [Inno Setup](https://jrsoftware.org/isinfo.php) and press **Compile**. The installer is created at `Output\JARVIS_Setup.exe`. The build uses its own small environment (`.venv-build`), so TensorFlow is not bundled.

---

## Limitations

- **Windows only.** App control, the Start-menu scan and the SAPI5 voice are Windows features.
- **Voice needs internet.** Speech recognition uses Google's service, and it can mishear names.
- **Fixed vocabulary.** The classifier only knows phrases similar to those in `intents.json`. On sentences held out from training it scored about 78%, so unusual wordings may need extra training examples. Maths, apps and mode commands are rule-based and are not affected.
- **Replies are English.** The assistant understands Hinglish but answers in English.
- **Mute is a toggle.** Windows only provides a mute toggle key, so saying it twice un-mutes.
- **Unsigned installer.** SmartScreen shows a warning because the installer is not code-signed.

---

## Troubleshooting

| Problem | Fix |
|---|---|
| `ModuleNotFoundError` when running from source | Activate the environment: `.venv\Scripts\Activate.ps1`, then `pip install -r requirements.txt` |
| "I'm not confident I understood that" | Rephrase, or add that phrase to `intents.json` and retrain |
| An app is not found | Say `refresh apps`, or add it to `CUSTOM_APPS` |
| Microphone errors | Check Windows microphone permissions; after 3 failures the assistant switches to text mode automatically |
| Installed app closes immediately | Start it from PowerShell: `& "$env:LOCALAPPDATA\Programs\JARVIS\JARVIS.exe"` to see the error |

---

## Tech stack

Python, NumPy, TensorFlow/Keras (training only), SymPy, pyttsx3, SpeechRecognition, psutil, PyAutoGUI, SQLite, PyInstaller, Inno Setup.

---

## Credits

Original project: [raushanraj435](https://github.com/raushanraj435).
Extended by [sanviitapralia](https://github.com/sanviitapralia).
