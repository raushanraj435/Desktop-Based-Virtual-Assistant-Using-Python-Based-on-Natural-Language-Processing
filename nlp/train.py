import json
import pickle
import random
from pathlib import Path

import numpy as np
import tensorflow as tf
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import Embedding, GlobalAveragePooling1D, Dense, Dropout
from tensorflow.keras.preprocessing.text import Tokenizer
from tensorflow.keras.preprocessing.sequence import pad_sequences

BASE_DIR = Path(__file__).resolve().parents[1]
INTENTS_FILE = BASE_DIR / "intents.json"
MODEL_DIR = BASE_DIR / "models"
MODEL_DIR.mkdir(exist_ok=True)

MAX_WORDS = 3000
MAX_LEN = 20          # keep identical to max_len in core/classifier.py
EMBEDDING_DIM = 64
EPOCHS = 120
BATCH_SIZE = 8
SEED = 42             # same data -> same model on every run

random.seed(SEED)
np.random.seed(SEED)
tf.random.set_seed(SEED)

with open(INTENTS_FILE, encoding="utf-8") as f:
    data = json.load(f)

texts, labels = [], []
for intent in data["intents"]:
    for pattern in intent["patterns"]:
        texts.append(pattern.lower())
        labels.append(intent["tag"])

tokenizer = Tokenizer(num_words=MAX_WORDS, oov_token="<OOV>")
tokenizer.fit_on_texts(texts)
sequences = tokenizer.texts_to_sequences(texts)
X = pad_sequences(sequences, maxlen=MAX_LEN, padding="post", truncating="post")

label_encoder = LabelEncoder()
y = label_encoder.fit_transform(labels)


def build_model():
    model = Sequential([
        Embedding(input_dim=MAX_WORDS, output_dim=EMBEDDING_DIM),
        GlobalAveragePooling1D(),
        Dense(64, activation="relu"),
        Dropout(0.2),
        Dense(len(label_encoder.classes_), activation="softmax")
    ])
    model.compile(
        optimizer="adam",
        loss="sparse_categorical_crossentropy",
        metrics=["accuracy"]
    )
    return model


# --- 1. Honest accuracy check: train on 85 %, test on 15 % it has never seen ---
X_train, X_val, y_train, y_val = train_test_split(
    X, y, test_size=0.15, random_state=SEED, stratify=y
)
check_model = build_model()
check_model.fit(X_train, y_train, epochs=EPOCHS, batch_size=BATCH_SIZE, verbose=0)
_, val_acc = check_model.evaluate(X_val, y_val, verbose=0)
print(f"Hold-out accuracy on unseen patterns: {val_acc:.1%}")

# --- 2. Final model: train on ALL patterns and save ---
model = build_model()
history = model.fit(X, y, epochs=EPOCHS, batch_size=BATCH_SIZE, verbose=0)
print(f"Final training accuracy: {history.history['accuracy'][-1]:.1%}")

model.save(MODEL_DIR / "chat_model.h5")
with open(MODEL_DIR / "tokenizer.pkl", "wb") as f:
    pickle.dump(tokenizer, f)
with open(MODEL_DIR / "label_encoder.pkl", "wb") as f:
    pickle.dump(label_encoder, f)

print("Training complete.")
print("Saved model, tokenizer and label encoder to models/")
