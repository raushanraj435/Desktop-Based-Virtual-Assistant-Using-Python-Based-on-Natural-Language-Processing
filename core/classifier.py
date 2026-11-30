import importlib
import json
import pickle
from pathlib import Path

import numpy as np


class IntentClassifier:
    """
    Predicts (intent, confidence) for a sentence.

    Packaged app / normal use : pure NumPy, reads models/classifier_np.npz
                                and models/vocab.json (no TensorFlow needed).
    Fallback (development)    : if those files are missing, the original
                                TensorFlow model is loaded instead.
    Create the NumPy files with:  python nlp/export_numpy.py
    """

    def __init__(self, model_path, tokenizer_path, encoder_path, max_len=20):
        model_path = Path(model_path)
        npz = model_path.with_name("classifier_np.npz")
        vocab = model_path.with_name("vocab.json")
        self.max_len = max_len
        if npz.exists() and vocab.exists():
            self._init_numpy(npz, vocab)
        else:
            self._init_tensorflow(model_path, tokenizer_path, encoder_path)

    # ------------------------------------------------------------- NumPy
    def _init_numpy(self, npz_path, vocab_path):
        weights = np.load(npz_path)
        self.emb, self.w1, self.b1 = weights["emb"], weights["w1"], weights["b1"]
        self.w2, self.b2 = weights["w2"], weights["b2"]
        with open(vocab_path, encoding="utf-8") as f:
            vocab = json.load(f)
        self.word_index = vocab["word_index"]
        self.num_words = vocab["num_words"]
        self.oov_index = vocab["oov_index"]
        self.filters = vocab["filters"]
        self.classes = vocab["classes"]
        self.max_len = vocab["max_len"]
        self._table = str.maketrans({c: " " for c in self.filters})
        self.backend = "numpy"

    def _encode(self, text):
        # mirrors keras Tokenizer.texts_to_sequences
        words = [w for w in text.lower().translate(self._table).split(" ") if w]
        ids = []
        for w in words:
            i = self.word_index.get(w)
            if i is not None:
                if self.num_words and i >= self.num_words:
                    if self.oov_index is not None:
                        ids.append(self.oov_index)
                else:
                    ids.append(i)
            elif self.oov_index is not None:
                ids.append(self.oov_index)
        ids = ids[: self.max_len]
        return ids + [0] * (self.max_len - len(ids))

    def _predict_numpy(self, text):
        x = self.emb[self._encode(text)].mean(axis=0)
        h = np.maximum(x @ self.w1 + self.b1, 0.0)
        logits = h @ self.w2 + self.b2
        e = np.exp(logits - logits.max())
        probs = e / e.sum()
        index = int(np.argmax(probs))
        return self.classes[index], float(probs[index])

    # --------------------------------------------------------- TensorFlow
    def _init_tensorflow(self, model_path, tokenizer_path, encoder_path):
        # imported by name so that PyInstaller does not bundle TensorFlow
        load_model = importlib.import_module("tensorflow.keras.models").load_model
        self._pad = importlib.import_module(
            "tensorflow.keras.preprocessing.sequence").pad_sequences
        self.model = load_model(model_path)
        with open(tokenizer_path, "rb") as f:
            self.tokenizer = pickle.load(f)
        with open(encoder_path, "rb") as f:
            self.label_encoder = pickle.load(f)
        self.backend = "tensorflow"

    def _predict_tensorflow(self, text):
        sequence = self.tokenizer.texts_to_sequences([text.lower()])
        padded = self._pad(sequence, maxlen=self.max_len, padding="post", truncating="post")
        probabilities = self.model.predict(padded, verbose=0)[0]
        index = int(np.argmax(probabilities))
        return self.label_encoder.inverse_transform([index])[0], float(probabilities[index])

    # ------------------------------------------------------------- public
    def predict(self, text: str):
        if self.backend == "numpy":
            return self._predict_numpy(text)
        return self._predict_tensorflow(text)
