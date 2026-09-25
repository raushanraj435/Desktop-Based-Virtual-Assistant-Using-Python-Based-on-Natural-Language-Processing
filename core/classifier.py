import pickle
import numpy as np
from tensorflow.keras.models import load_model
from tensorflow.keras.preprocessing.sequence import pad_sequences

class IntentClassifier:
    def __init__(self, model_path, tokenizer_path, encoder_path, max_len=20):
        self.model = load_model(model_path)
        with open(tokenizer_path, "rb") as f:
            self.tokenizer = pickle.load(f)
        with open(encoder_path, "rb") as f:
            self.label_encoder = pickle.load(f)
        self.max_len = max_len

    def predict(self, text: str):
        sequence = self.tokenizer.texts_to_sequences([text.lower()])
        padded = pad_sequences(sequence, maxlen=self.max_len, padding="post", truncating="post")
        probabilities = self.model.predict(padded, verbose=0)[0]
        index = int(np.argmax(probabilities))
        return self.label_encoder.inverse_transform([index])[0], float(probabilities[index])
