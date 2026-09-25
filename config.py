import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

ASSISTANT_NAME = os.getenv("ASSISTANT_NAME", "JARVIS")
CONFIDENCE_THRESHOLD = float(os.getenv("CONFIDENCE_THRESHOLD", "0.65"))
USE_VOICE = os.getenv("USE_VOICE", "true").lower() == "true"

INTENTS_FILE = BASE_DIR / "intents.json"
MODEL_FILE = BASE_DIR / "models" / "chat_model.h5"
TOKENIZER_FILE = BASE_DIR / "models" / "tokenizer.pkl"
LABEL_ENCODER_FILE = BASE_DIR / "models" / "label_encoder.pkl"
DATABASE_FILE = BASE_DIR / "data" / "assistant.db"
LOG_FILE = BASE_DIR / "logs" / "jarvis.log"
