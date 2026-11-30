"""
Run ONCE after training (needs TensorFlow, i.e. your normal .venv):

    python nlp/export_numpy.py

Converts the trained Keras model into two small files that the packaged app
uses instead of TensorFlow:
    models/classifier_np.npz   (weights)
    models/vocab.json          (vocabulary + class names)
Then it checks that both give the same answers.
"""
import json
import pickle
import sys
from pathlib import Path

import numpy as np
from tensorflow.keras.models import load_model

BASE_DIR = Path(__file__).resolve().parents[1]
MODELS = BASE_DIR / "models"
sys.path.insert(0, str(BASE_DIR))

model = load_model(MODELS / "chat_model.h5")
with open(MODELS / "tokenizer.pkl", "rb") as f:
    tokenizer = pickle.load(f)
with open(MODELS / "label_encoder.pkl", "rb") as f:
    encoder = pickle.load(f)

embedding = [l for l in model.layers if l.__class__.__name__ == "Embedding"][0]
dense = [l for l in model.layers if l.__class__.__name__ == "Dense"]
assert len(dense) == 2, "expected the model: Embedding -> Pooling -> Dense -> Dropout -> Dense"

emb = embedding.get_weights()[0]
w1, b1 = dense[0].get_weights()
w2, b2 = dense[1].get_weights()
np.savez_compressed(MODELS / "classifier_np.npz", emb=emb, w1=w1, b1=b1, w2=w2, b2=b2)

max_len = int(model.input_shape[1] or 20)
vocab = {
    "word_index": tokenizer.word_index,
    "num_words": tokenizer.num_words,
    "oov_index": tokenizer.word_index.get(tokenizer.oov_token),
    "filters": tokenizer.filters,
    "classes": [str(c) for c in encoder.classes_],
    "max_len": max_len,
}
with open(MODELS / "vocab.json", "w", encoding="utf-8") as f:
    json.dump(vocab, f, ensure_ascii=False)
print("Saved models/classifier_np.npz and models/vocab.json")

# ---- self-check: NumPy result must equal the Keras result ----
from core.classifier import IntentClassifier           # noqa: E402

fast = IntentClassifier(MODELS / "chat_model.h5", MODELS / "tokenizer.pkl", MODELS / "label_encoder.pkl")
assert fast.backend == "numpy"
with open(BASE_DIR / "intents.json", encoding="utf-8") as f:
    phrases = [p for it in json.load(f)["intents"] for p in it["patterns"]]
phrases += ["open the door", "kuch bhi", "what is my name", "blah blah blah", "youtube par jao"]

padded_seqs = tokenizer.texts_to_sequences([p.lower() for p in phrases])
from tensorflow.keras.preprocessing.sequence import pad_sequences   # noqa: E402
probs = model.predict(pad_sequences(padded_seqs, maxlen=max_len, padding="post", truncating="post"), verbose=0)

mismatch, worst = 0, 0.0
for phrase, p in zip(phrases, probs):
    label, conf = fast.predict(phrase)
    keras_label = encoder.classes_[int(np.argmax(p))]
    worst = max(worst, abs(conf - float(p.max())))
    if label != keras_label:
        mismatch += 1
print(f"Checked {len(phrases)} sentences: {mismatch} different answers, "
      f"largest confidence difference {worst:.6f}")
print("OK - NumPy classifier matches the TensorFlow model." if mismatch == 0 else "WARNING: mismatch!")
