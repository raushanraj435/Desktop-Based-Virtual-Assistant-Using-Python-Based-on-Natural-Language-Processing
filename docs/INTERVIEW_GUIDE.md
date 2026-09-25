# Interview Guide

## One-line project explanation

"Desktop-Based Virtual Assistant is a modular Python application that combines speech recognition, NLP-based intent classification, desktop automation, web automation, SQLite memory, system monitoring, and text-to-speech."

## Why hybrid architecture?

Not every command needs an AI model. Deterministic actions are routed to explicit tools, while natural-language commands are classified by the NLP model.

## NLP pipeline

Text -> Tokenizer -> Sequence -> Padding -> Keras Model -> Softmax probabilities -> Argmax -> Intent Label -> Router -> Tool -> Response.

## Confidence threshold

The classifier returns both an intent and its probability. If confidence is below the configured threshold, the assistant asks the user to rephrase instead of executing an uncertain action.

## Important design improvements over a basic Jarvis script

- Modular packages instead of one large file
- Reusable TTS instance
- Specific speech-recognition exceptions
- SQLite persistence
- Confidence threshold
- Central command router
- Logging
- URL encoding for web search
- Subprocess instead of shell strings for process termination
- Configuration through environment variables

## Known scope

The current desktop application handlers are implemented for Windows. The NLP architecture is platform-independent, while individual tools can be replaced with Linux/macOS implementations.
