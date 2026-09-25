# Desktop-Based Virtual Assistant Using Python Based on Natural Language Processing

A modular desktop voice assistant built with Python. It combines speech recognition, NLP intent classification, desktop automation, web tools, system monitoring, SQLite-backed memory, logging, and text-to-speech.

## Features

- Voice input using SpeechRecognition
- Text-to-speech using pyttsx3
- Intent classification with TensorFlow/Keras
- Confidence threshold and fallback handling
- Browser actions: Google, YouTube, GitHub
- Desktop applications: Calculator, Notepad, Paint
- Volume controls
- CPU and battery monitoring
- Date/time/day queries
- SQLite memory for user name and preferences
- Modular command/tool router
- Confirmation for sensitive actions
- Structured logging
- Training script for the NLP model
- Optional LLM hook for future integration

## Architecture

```text
User Voice/Text
      |
      v
Input Layer
      |
      v
Speech-to-Text (optional)
      |
      v
NLP Intent Classifier
  Tokenizer -> Padding -> Keras Model -> Intent + Confidence
      |
      v
Command Router
  |       |        |
  v       v        v
System   Web     Memory
Tools    Tools   / DB
  \       |        /
   \      |       /
      Response
         |
         v
Text-to-Speech
```

## Setup

### 1. Create environment

Windows:
```bash
python -m venv .venv
.venv\Scripts\activate
```

Linux/macOS:
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

For microphone support, PyAudio can require OS-specific setup.

### 3. Train the intent model

```bash
python nlp/train.py
```

This creates:
- `models/chat_model.h5`
- `models/tokenizer.pkl`
- `models/label_encoder.pkl`

### 4. Run the assistant

```bash
python main.py
```

Text mode is also available from the menu, which is useful for testing without a microphone.

## Example commands

- "hello"
- "what time is it"
- "what is today's date"
- "open calculator"
- "open notepad"
- "open google"
- "search Python decorators"
- "open YouTube"
- "increase volume"
- "decrease volume"
- "mute volume"
- "system condition"
- "remember that my favorite language is C++"
- "what is my name"
- "exit"

## Project structure

```text
project/
├── main.py
├── config.py
├── requirements.txt
├── .env.example
├── .gitignore
├── intents.json
├── README.md
├── nlp/
│   ├── __init__.py
│   └── train.py
├── core/
│   ├── __init__.py
│   ├── assistant.py
│   ├── classifier.py
│   ├── router.py
│   ├── speech.py
│   ├── tts.py
│   └── logger.py
├── tools/
│   ├── __init__.py
│   ├── browser.py
│   ├── system.py
│   ├── applications.py
│   └── memory.py
├── data/
│   └── .gitkeep
├── models/
│   └── .gitkeep
└── logs/
    └── .gitkeep
```

## Notes

This implementation is intentionally modular. The NLP model is used for natural-language intent classification, while deterministic tool handlers perform local actions. It is not an LLM by itself. An LLM provider can be added later behind the same router interface.
