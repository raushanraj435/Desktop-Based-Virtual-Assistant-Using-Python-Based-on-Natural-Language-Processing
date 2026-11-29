"""
core/language.py

Language helpers for the assistant:
  * normalize_math_text()  - turns English / Hindi / Hinglish maths phrases
                             into a clean, token-separated string
                             ("bhai paanch jodo 3 guna 2" -> "5 + 3 * 2")
  * detect_language()      - rough guess: "english", "hindi" or "hinglish"

Nothing here evaluates maths. It only rewrites text, so it is safe.
"""

import re

# --------------------------------------------------------------------------
# Number words
# --------------------------------------------------------------------------
_EN_UNITS = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11,
    "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15,
    "sixteen": 16, "seventeen": 17, "eighteen": 18, "nineteen": 19,
    "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60,
    "seventy": 70, "eighty": 80, "ninety": 90,
}

# Hindi (romanised) numbers 0-20 plus the tens
_HI_UNITS = {
    "shunya": 0, "ek": 1, "do": 2, "teen": 3, "char": 4, "chaar": 4,
    "paanch": 5, "panch": 5, "chhe": 6, "chhah": 6, "saat": 7, "aath": 8,
    "nau": 9, "das": 10, "gyarah": 11, "barah": 12, "terah": 13,
    "chaudah": 14, "pandrah": 15, "solah": 16, "satrah": 17,
    "atharah": 18, "unnis": 19, "bees": 20, "tees": 30, "chalis": 40,
    "pachas": 50, "saath": 60, "sattar": 70, "assi": 80, "nabbe": 90,
}

# "hundred" style multipliers
_HUNDRED = {"hundred", "sau"}
_SCALES = {
    "thousand": 1_000, "hazaar": 1_000, "hazar": 1_000,
    "lakh": 100_000, "lac": 100_000, "crore": 10_000_000,
    "million": 1_000_000, "billion": 1_000_000_000,
}

_UNITS = {**_EN_UNITS, **_HI_UNITS}
_NUMBER_WORDS = set(_UNITS) | _HUNDRED | set(_SCALES)

# --------------------------------------------------------------------------
# Operator words (English, Hinglish, Devanagari)
# --------------------------------------------------------------------------
_OPERATOR_WORDS = {
    # addition
    "plus": "+", "add": "+", "jodo": "+", "jod": "+", "jodna": "+",
    "जोड़ो": "+", "जोड़": "+", "जोडो": "+",
    # subtraction
    "minus": "-", "subtract": "-", "ghatao": "-", "ghata": "-",
    "घटाओ": "-", "घटा": "-",
    # multiplication
    "times": "*", "into": "*", "multiply": "*", "guna": "*", "gunaa": "*",
    "गुणा": "*", "गुना": "*",
    # division
    "divide": "/", "bhag": "/", "bhaag": "/", "भाग": "/",
    # power
    "power": "**",
    # percent
    "percent": "%", "percentage": "%", "pratishat": "%", "प्रतिशत": "%",
    # equals
    "equals": "=", "equal": "=", "barabar": "=", "बराबर": "=",
}

# Words that mean "of" / "in" / "from" in Hinglish - kept as tokens
_LINK_WORDS = {"का": "ka", "की": "ki", "के": "ke", "में": "mein", "से": "se"}

_OPS = {"+", "-", "*", "/", "**", "%", "=", "sqrt"}

# Multi-word phrases, rewritten BEFORE tokenising (longest first)
_PHRASES = [
    (r"square\s+root\s+of", " sqrt "),
    (r"square\s+root", " sqrt "),
    (r"root\s+of", " sqrt "),
    (r"(?:multiplied|multiply)\s+by", " * "),
    (r"divided\s+by|divide\s+by", " / "),
    (r"to\s+the\s+power(?:\s+of)?", " ** "),
    (r"raised\s+to(?:\s+the\s+power)?(?:\s+of)?", " ** "),
    (r"(?:ki|ka|ke)\s+power", " ** "),
    (r"power\s+of", " ** "),
    (r"is\s+equal\s+to|equals?\s+to|equal\s+to|is\s+equal", " = "),
    (r"ke\s+barabar", " = "),
]

_DEVANAGARI_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")
_SYMBOL_MAP = str.maketrans({
    "×": " * ", "✕": " * ", "÷": " / ", "−": " - ", "–": " - ",
    "＋": " + ", "＝": " = ", "√": " sqrt ", "π": " pi ",
})

_TOKEN_RE = re.compile(
    r"\d+(?:\.\d+)?"          # numbers
    r"|\*\*|\^"               # power
    r"|[a-z]+"                # english / romanised words
    r"|[\u0900-\u097F]+"      # devanagari words
    r"|[-+*/()=%]"            # symbols
)


def _is_number(tok):
    return re.fullmatch(r"\d+(?:\.\d+)?", tok) is not None


def _words_to_number(words):
    """['one','hundred','five'] -> 105 ; ['paanch','sau'] -> 500"""
    total, current = 0, 0
    for w in words:
        if w in _UNITS:
            current += _UNITS[w]
        elif w in _HUNDRED:
            current = (current or 1) * 100
        elif w in _SCALES:
            total += (current or 1) * _SCALES[w]
            current = 0
    return total + current


def _convert_number_words(tokens):
    out, i = [], 0
    while i < len(tokens):
        if tokens[i] in _NUMBER_WORDS:
            group = [tokens[i]]
            j = i + 1
            while j < len(tokens):
                if tokens[j] in _NUMBER_WORDS:
                    group.append(tokens[j])
                    j += 1
                # "one hundred AND five"
                elif (tokens[j] == "and" and j + 1 < len(tokens)
                      and tokens[j + 1] in _NUMBER_WORDS
                      and (tokens[j - 1] in _HUNDRED or tokens[j - 1] in _SCALES)):
                    j += 1
                else:
                    break
            out.append(str(_words_to_number(group)))
            i = j
        else:
            out.append(tokens[i])
            i += 1
    return out


def normalize_math_text(text):
    """
    Rewrite a mixed-language sentence so that maths parts become symbols.

    Examples
    --------
    "Bhai 25 guna 4 jodo 10"            -> "25 * 4 + 10"
    "five hundred ka eighteen percent"  -> "500 ka 18 %"
    "2 power 5 plus 3"                  -> "2 ** 5 + 3"
    "x square minus 5x plus 6 equal to zero" -> "x ** 2 - 5 x + 6 = 0"
    """
    text = text.lower().translate(_DEVANAGARI_DIGITS).translate(_SYMBOL_MAP)
    for pattern, repl in _PHRASES:
        text = re.sub(pattern, repl, text)

    tokens = _TOKEN_RE.findall(text)

    # A) operator words -> symbols, link words -> romanised
    mapped = []
    for t in tokens:
        if t == "^":
            t = "**"
        t = _OPERATOR_WORDS.get(t, _LINK_WORDS.get(t, t))
        mapped.append(t)

    # B) number words -> digits, only when the sentence looks like maths.
    #    (stops "do you know..." from turning into "2 you know...")
    math_context = any(t in _OPS or t in ("square", "cube") for t in mapped)
    if math_context:
        mapped = _convert_number_words(mapped)

    # C) "x square" -> "x ** 2" ; "5 cube" -> "5 ** 3"
    final = []
    for t in mapped:
        prev = final[-1] if final else ""
        after_value = _is_number(prev) or prev in ("x", "y", ")")
        if t == "square" and after_value:
            final.extend(["**", "2"])
        elif t == "cube" and after_value:
            final.extend(["**", "3"])
        else:
            final.append(t)

    return " ".join(final)


# --------------------------------------------------------------------------
# Language detection (used to pick the reply language / voice later)
# --------------------------------------------------------------------------
_HINGLISH_MARKERS = {
    "bhai", "kya", "kaise", "kaisa", "hai", "hain", "ho", "hoga", "karo",
    "batao", "bata", "kholo", "chalao", "ka", "ki", "ke",
    "mein", "se", "mera", "meri", "naam", "kitna", "kitne", "aur",
    "nahi", "haan", "abhi", "samay", "waqt", "jodo", "guna", "bhag",
    "ghatao", "pratishat", "namaste", "dhanyavaad", "shukriya",
}


def detect_language(text):
    """Return 'hindi' (Devanagari), 'hinglish' (romanised Hindi mix) or 'english'."""
    letters = re.findall(r"[A-Za-z\u0900-\u097F]", text)
    if not letters:
        return "english"
    deva = sum(1 for c in letters if "\u0900" <= c <= "\u097F")
    if deva / len(letters) > 0.5:
        return "hindi"
    words = re.findall(r"[a-z]+", text.lower())
    hits = sum(1 for w in words if w in _HINGLISH_MARKERS)
    if deva or hits >= 1 and hits / max(len(words), 1) >= 0.2:
        return "hinglish"
    return "english"
