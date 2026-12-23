import re as _re
from sympy.parsing.latex import parse_latex

# ── LaTeX → SymPy pre-processing table ─────────────────────────────────────
# parse_latex chokes on several common MathLive outputs; we normalise them
# before handing off to the parser.


_LATEX_REPLACEMENTS = [
    # Absolute value: \left|x\right| → |x|
    (_re.compile(r'\\left\s*\|'), '|'),
    (_re.compile(r'\\right\s*\|'), '|'),
    # Preserve limits on evaluated brackets for the definite integral check.
    (_re.compile(r'\\left\['), '['),
    (_re.compile(r'\\right\]'), ']'),
    # A bare TeX limit is a single token. Keep it separate from a coefficient.
    (_re.compile(r'(\\int\s*_\s*(?:\{[^{}]+\}|\d)\s*\^\s*)(\d)(?=\s|\d)'), r'\1{\2}'),
    # Arrows (used as "therefore" / implication steps) – strip them cleanly
    (_re.compile(r'\\(to|rightarrow|Rightarrow|longrightarrow|Longrightarrow)\b'), ''),
    # \, \; \! thin spaces – remove
    (_re.compile(r'\\[,;!]'), ' '),
    # \text{...} – keep the inner text
    (_re.compile(r'\\text\{([^}]*)\}'), r'\1'),
    # \cdot → *
    (_re.compile(r'\\cdot'), '*'),
]


def _preprocess_latex(latex: str) -> str:
    s = latex.strip()
    for pattern, repl in _LATEX_REPLACEMENTS:
        s = pattern.sub(repl, s)
    return s.strip()


def _convert_part(part: str) -> str:
    if part.startswith("[") and "]" in part:
        body, limits = part[1:].rsplit("]", 1)
        if limits.strip():
            token = r"(\{[^{}]+\}|[0-9a-zA-Z])"
            match = _re.fullmatch(r"\s*_\s*" + token + r"\s*\^\s*" + token, limits)
            if not match:
                return part
            lo, hi = (_convert_part(v.strip("{}")) for v in match.groups())
            return f"EvalAt({_convert_part(body.strip())}, {lo}, {hi})"
        if "[" not in body:
            part = f"({body})"
    # Preserve plain notation such as dy/dx, P(A) and multi-letter names.
    if "\\" not in part and "{" not in part:
        return part
    try:
        return str(parse_latex(part, strict=True))
    except Exception:
        # Other validators also accept text and domain-specific notation.
        return part


def latex_to_sympy_str(latex: str) -> str:
    cleaned = _preprocess_latex(latex)
    if not cleaned:
        return latex
    # Validators need literal equality signs, including chained equalities.
    parts = _re.split(r"(?<![<>!=])=(?!=)", cleaned)
    return "=".join(_convert_part(part.strip()) for part in parts)
