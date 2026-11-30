import logging
import os
import sys

from core.assistant import Assistant

if __name__ == "__main__":
    assistant = Assistant()
    try:
        assistant.run()
    finally:
        try:
            assistant.tts.engine.stop()
        except Exception:
            pass
        logging.shutdown()
        sys.stdout.flush()
        sys.stderr.flush()
        os._exit(0)
