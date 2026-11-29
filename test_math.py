from tools.math_engine import solve_math
from core.language import detect_language
cases = [
 "Bhai, 25 * 4 + 10 calculate karo",
 "500 ka 18 percent kitna hai?",
 "five hundred ka eighteen percent",
 "2 power 5 plus 3",
 "Solve x square minus 5x plus 6 equal to zero",
 "25 × 4 ÷ 5",
 "5 mein 3 jodo",
 "10 mein se 3 ghatao",
 "paanch jodo teen guna do",
 "square root of 144",
 "81 ka square root",
 "(2+3)*4",
 "२५ guna ४",
 "10 / 0",
 "9 ** 9 ** 9",
 "2 ^ 10",
 "what is 18% of 500",
 "do you know 5 plus 3",
 "open youtube",
 "what time is it",
 "I have 2 apples",
 "hello bhai kaise ho",
 "__import__('os').system('ls')",
 "one hundred and five plus twenty",
 "10 divided by 4",
]
for c in cases:
    r = solve_math(c)
    print(f"{c!r:50} -> {None if r is None else (r.ok, r.display, '|', r.spoken)}")
print()
for t in ["hello bhai kaise ho","what do you do","open youtube","नमस्ते कैसे हो"]:
    print(t, detect_language(t))
