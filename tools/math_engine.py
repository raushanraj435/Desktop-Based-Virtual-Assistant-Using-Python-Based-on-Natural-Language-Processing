"""
tools/math_engine.py

Safe maths for the assistant (English / Hindi / Hinglish, symbols, equations).

Public API
----------
solve_math(text) -> MathResult | None
    Returns None when the sentence is not a maths request, so the caller can
    fall through to the normal NLP intent classifier.

Safety
------
User text is NEVER passed to eval(). The text is first normalised
(core.language), then only whitelisted tokens (numbers, + - * / **, brackets,
x, y, pi, sqrt/sin/cos/tan) are kept and handed to SymPy's parser with a
tiny global namespace. Chained powers (9**9**9) are rejected to avoid
freezing the assistant.
"""

import re
from dataclasses import dataclass
from typing import List, Optional

from sympy import Float, Function, Integer, Rational, Symbol, cos, pi, sin, solve, sqrt, tan
from sympy.parsing.sympy_parser import (
    implicit_multiplication_application,
    parse_expr,
    standard_transformations,
)

from core.language import normalize_math_text

_TRANSFORMS = standard_transformations + (implicit_multiplication_application,)
_GLOBALS = {
    "Integer": Integer, "Float": Float, "Rational": Rational,
    "Symbol": Symbol, "Function": Function,
    "sqrt": sqrt, "sin": sin, "cos": cos, "tan": tan, "pi": pi,
}
_VARS = {"x": Symbol("x"), "y": Symbol("y")}

_NUM = r"\d+(?:\.\d+)?"
_ALLOWED_SYMBOLS = {"+", "-", "*", "/", "**", "(", ")", "="}
_FUNCS = {"sqrt", "sin", "cos", "tan"}
_ARITH_OPS = {"+", "-", "*", "/", "**"}


@dataclass
class MathResult:
    ok: bool
    display: str   # what is printed on screen
    spoken: str    # what the TTS should say


# --------------------------------------------------------------------------
# helpers
# --------------------------------------------------------------------------
def _fmt(value):
    """Nice number formatting: 110, 2.5, 1.414214"""
    try:
        if getattr(value, "is_Integer", False):
            return str(int(value))
        if getattr(value, "is_real", False):
            s = f"{round(float(value), 6):.6f}".rstrip("0").rstrip(".")
            return s
    except (TypeError, ValueError):
        pass
    return str(value)


def _fmt_num_str(s):
    return s[:-2] if s.endswith(".0") else s


def _pretty(expr):
    out = expr.replace("**", "^").replace("*", "×").replace("/", "÷")
    out = re.sub(r"sqrt \( ([^()]*) \)", r"√(\1)", out)
    out = out.replace("( ", "(").replace(" )", ")")
    return out


def _speakable(expr):
    out = expr
    out = out.replace("**", " to the power of ")
    out = out.replace("*", " multiplied by ")
    out = out.replace("/", " divided by ")
    out = out.replace("+", " plus ")
    out = re.sub(r"(?<=\s)-(?=\s)", " minus ", out)
    out = out.replace("sqrt", "square root of ")
    out = out.replace("(", " ").replace(")", " ")
    return re.sub(r"\s+", " ", out).strip()


def _is_atom(tok):
    return re.fullmatch(_NUM, tok) is not None or tok in _VARS or tok == "pi"


def _allowed(tok):
    return _is_atom(tok) or tok in _ALLOWED_SYMBOLS or tok in _FUNCS


def _runs(tokens) -> List[List[str]]:
    """Contiguous runs of math-only tokens, longest first."""
    runs, cur = [], []
    for t in tokens:
        if _allowed(t):
            cur.append(t)
        else:
            if cur:
                runs.append(cur)
            cur = []
    if cur:
        runs.append(cur)
    return sorted(runs, key=len, reverse=True)


def _meaningful(tokens):
    atoms = sum(1 for t in tokens if _is_atom(t))
    has_func = any(t in _FUNCS for t in tokens)
    has_op = any(t in _ARITH_OPS for t in tokens)
    return (atoms >= 2 and has_op) or (has_func and atoms >= 1)


def _prepare(tokens):
    """['sqrt','16'] -> 'sqrt ( 16 )' so the parser sees a function call."""
    s = " ".join(tokens)
    s = re.sub(rf"\b(sqrt|sin|cos|tan)\s+({_NUM}|pi)\b", r"\1 ( \2 )", s)
    return s


def _parse(expr_str):
    if len(expr_str) > 200:
        raise ValueError("too long")
    if re.search(r"\*\*[^+\-/()]*\*\*", expr_str):
        raise ValueError("chained powers")
    for m in re.finditer(r"\*\*\s*\(?\s*(\d+)", expr_str):
        if int(m.group(1)) > 1000:
            raise ValueError("exponent too large")
    return parse_expr(expr_str, local_dict=dict(_VARS), global_dict=dict(_GLOBALS),
                      transformations=_TRANSFORMS)


# --------------------------------------------------------------------------
# main entry point
# --------------------------------------------------------------------------
def solve_math(text: str) -> Optional[MathResult]:
    if not text or re.search(r"\d{4}-\d{1,2}-\d{1,2}", text):   # looks like a date
        return None

    norm = normalize_math_text(text)

    # ---- 1. percentages ---------------------------------------------------
    m = re.search(rf"({_NUM}) (?:ka|ke|ki|of) ({_NUM}) %", norm)       # 500 ka 18 %
    if m:
        base, pct = float(m.group(1)), float(m.group(2))
        return _percent(base, pct)
    m = re.search(rf"({_NUM}) % (?:of|ka|ke|ki) ({_NUM})", norm)       # 18 % of 500
    if m:
        pct, base = float(m.group(1)), float(m.group(2))
        return _percent(base, pct)

    # ---- 2a. word-order phrases: "add 5 and 3", "multiply 5 with 3",
    #          "subtract 3 from 10", "divide 10 by 2", "5 aur 3 jodo" ---------
    word_order = [
        (rf"(?:^|\s)\+ ({_NUM}) (?:and|to|aur) ({_NUM})", "{0} + {1}"),
        (rf"(?:sum|total) of ({_NUM}) (?:and|aur) ({_NUM})", "{0} + {1}"),
        (rf"(?:^|\s)\* ({_NUM}) (?:with|by|and|aur|into) ({_NUM})", "{0} * {1}"),
        (rf"product of ({_NUM}) (?:and|aur) ({_NUM})", "{0} * {1}"),
        (rf"(?:^|\s)- ({_NUM}) from ({_NUM})", "{1} - {0}"),
        (rf"(?:^|\s)/ ({_NUM}) (?:by|with|and|aur) ({_NUM})", "{0} / {1}"),
        (rf"({_NUM}) (?:and|aur) ({_NUM}) (?:ko )?\+", "{0} + {1}"),
        (rf"({_NUM}) (?:and|aur) ({_NUM}) (?:ko )?\*", "{0} * {1}"),
        (rf"({_NUM}) ko ({_NUM}) se \*", "{0} * {1}"),
        (rf"({_NUM}) ko ({_NUM}) se /", "{0} / {1}"),
    ]
    for pattern, template in word_order:
        m = re.search(pattern, norm)
        if m:
            norm = template.format(*m.groups())
            break

    # ---- 2b. Hinglish word order: "5 mein 3 jodo", "10 mein se 3 ghatao" ---
    m = re.search(rf"({_NUM}) (?:mein|me) ({_NUM}) \+", norm)
    if m:
        norm = f"{m.group(1)} + {m.group(2)}"
    m = re.search(rf"({_NUM}) (?:mein|me) se ({_NUM}) -", norm)
    if m:
        norm = f"{m.group(1)} - {m.group(2)}"

    # "36 ka sqrt" -> "sqrt 36"
    norm = re.sub(rf"({_NUM}) (?:ka|ki|ke) sqrt", r"sqrt \1", norm)

    tokens = norm.split()

    # ---- 3. equations -----------------------------------------------------
    for run in _runs(tokens):
        if "=" in run:
            res = _try_equation(run)
            if res:
                return res

    # ---- 4. plain expressions --------------------------------------------
    for run in _runs(tokens):
        res = _try_expression(run)
        if res:
            return res
    return None


def _percent(base, pct):
    value = base * pct / 100
    b, p, v = (_fmt_num_str(str(x)) for x in (base, pct, value))
    return MathResult(True, f"{p}% of {b} = {v}", f"{p} percent of {b} is {v}")


def _try_expression(run):
    # try the whole run, then progressively shorter pieces
    # (drops stray tokens like a number-word that was really a normal word)
    for start in range(len(run)):
        for end in range(len(run), start, -1):
            piece = run[start:end]
            if "=" in piece or not _meaningful(piece):
                continue
            expr_str = _prepare(piece)
            try:
                value = _parse(expr_str)
                if value.free_symbols:               # e.g. "x + 2": simplify, don't "solve"
                    shown = _pretty(expr_str)
                    return MathResult(True, f"{shown} = {value}",
                                      f"{_speakable(expr_str)} equals {value}")
                result = _fmt(value.evalf() if not value.is_Integer else value)
            except ZeroDivisionError:
                return MathResult(False, "Cannot divide by zero.",
                                  "Sorry, I cannot divide by zero.")
            except ValueError as exc:
                if str(exc) in ("chained powers", "exponent too large", "too long"):
                    return MathResult(False, "That calculation is too large for me.",
                                      "Sorry, that calculation is too large for me.")
                continue
            except Exception:
                continue
            if result in ("zoo", "nan", "oo"):
                return MathResult(False, "Cannot divide by zero.",
                                  "Sorry, I cannot divide by zero.")
            return MathResult(True, f"{_pretty(expr_str)} = {result}",
                              f"{_speakable(expr_str)} equals {result}")
    return None


def _try_equation(run):
    i = run.index("=")
    lhs_t, rhs_t = run[:i], run[i + 1:]
    if not lhs_t:
        return None
    try:
        lhs = _parse(_prepare(lhs_t))
        rhs = _parse(_prepare(rhs_t)) if rhs_t else None
    except Exception:
        return None

    if rhs is None or (not lhs.free_symbols and not rhs.free_symbols):
        # "2 + 2 =" -> just evaluate the left side
        return _try_expression(lhs_t)

    symbols = sorted((lhs - rhs).free_symbols, key=str)
    if len(symbols) != 1:
        return MathResult(False, "I can only solve equations with one variable.",
                          "I can only solve equations with one variable.")
    var = symbols[0]
    try:
        roots = solve(lhs - rhs, var)
    except Exception:
        return None
    eq_text = _pretty(_prepare(run))
    if not roots:
        return MathResult(True, f"{eq_text}: no solution", "That equation has no solution.")
    vals = ", ".join(_fmt(r.evalf() if not r.is_Integer else r) for r in roots)
    spoken = " or ".join(_fmt(r.evalf() if not r.is_Integer else r) for r in roots)
    return MathResult(True, f"{var} = {vals}", f"{var} equals {spoken}")
