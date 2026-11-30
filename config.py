import os
import sys
from pathlib import Path
from dotenv import load_dotenv

# Works both when run as `python main.py` and when packaged as JARVIS.exe
FROZEN = getattr(sys, "frozen", False)
RESOURCE_DIR = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))   # bundled, read-only
APP_DATA = (Path(os.getenv("LOCALAPPDATA", str(Path.home()))) / "JARVIS"          # per-user, writable
            if FROZEN else RESOURCE_DIR)
APP_DATA.mkdir(parents=True, exist_ok=True)

load_dotenv(APP_DATA / ".env")

ASSISTANT_NAME = os.getenv("ASSISTANT_NAME", "JARVIS")
CONFIDENCE_THRESHOLD = float(os.getenv("CONFIDENCE_THRESHOLD", "0.65"))
USE_VOICE = os.getenv("USE_VOICE", "true").lower() == "true"

INTENTS_FILE = RESOURCE_DIR / "intents.json"
MODEL_FILE = RESOURCE_DIR / "models" / "chat_model.h5"
TOKENIZER_FILE = RESOURCE_DIR / "models" / "tokenizer.pkl"
LABEL_ENCODER_FILE = RESOURCE_DIR / "models" / "label_encoder.pkl"
DATABASE_FILE = APP_DATA / "data" / "assistant.db"
LOG_FILE = APP_DATA / "logs" / "jarvis.log"

# make sure the writable folders exist (the logger needs logs/ before it starts)
DATABASE_FILE.parent.mkdir(parents=True, exist_ok=True)
LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
