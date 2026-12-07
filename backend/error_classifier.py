"""
error_classifier.py
-------------------
Maps a failed step's error_message text to a human-readable error category.

Each category has:
  - key   : stored in step_logs.error_type
  - label : shown to students / teachers
  - desc  : one-line explanation
"""

import re
from typing import Optional

# ── Category registry ────────────────────────────────────────────────────────

ERROR_CATEGORIES = [
    {
        "key":   "sign_error",
        "label": "Sign Error",
        "desc":  "A positive/negative sign is wrong somewhere in the step.",
    },
    {
        "key":   "missing_constant",
        "label": "Missing Constant of Integration",
        "desc":  "The indefinite integral is missing the +C term.",
    },
    {
        "key":   "wrong_formula",
        "label": "Wrong Formula Applied",
        "desc":  "The wrong identity, theorem, or formula was used.",
    },
    {
        "key":   "wrong_limit",
        "label": "Wrong Limit Substitution",
        "desc":  "The boundary values were substituted incorrectly.",
    },
    {
        "key":   "ibp_error",
        "label": "Integration by Parts Error",
        "desc":  "The u or dv assignment in IBP is incorrect.",
    },
    {
        "key":   "algebra_error",
        "label": "Algebraic Simplification Error",
        "desc":  "An arithmetic or algebraic manipulation step is wrong.",
    },
    {
        "key":   "wrong_count",
        "label": "Wrong Count / Enumeration",
        "desc":  "The number of favorable outcomes or total outcomes is incorrect.",
    },
    {
        "key":   "parse_error",
        "label": "Expression Could Not Be Parsed",
        "desc":  "The expression was not written in a recognisable format.",
    },
    {
        "key":   "skipped_step",
        "label": "Step Skipped",
        "desc":  "A required intermediate step is missing.",
    },
    {
        "key":   "wrong_eigenvalue",
        "label": "Wrong Eigenvalue",
        "desc":  "The eigenvalue or characteristic polynomial is incorrect.",
    },
    {
        "key":   "wrong_transform",
        "label": "Wrong Transform Result",
        "desc":  "The Laplace, Fourier, or Z-transform result is incorrect.",
    },
    {
        "key":   "other",
        "label": "Other Error",
        "desc":  "The step contains an error that doesn't fit a specific category.",
    },
]

# Build a lookup dict for fast access
CATEGORY_MAP = {c["key"]: c for c in ERROR_CATEGORIES}

# ── Keyword → category rules ─────────────────────────────────────────────────
# Each rule is (regex_pattern, error_type_key).
# Rules are checked in order; the first match wins.

_RULES: list[tuple[re.Pattern, str]] = [
    # Parse / format errors
    (re.compile(r"parse error|could not parse|unable to parse|not a valid|"
                r"unrecognised|unexpected token|syntax", re.I), "parse_error"),

    # Missing +C
    (re.compile(r"constant of integration|missing.*\+\s*c|forgot.*constant", re.I), "missing_constant"),

    # Sign errors
    (re.compile(r"sign error|wrong sign|sign is incorrect|negat.*should be pos|"
                r"pos.*should be neg|sign flip|incorrect sign", re.I), "sign_error"),

    # Wrong limit / boundary
    (re.compile(r"limit substitut|boundary.*incorrect|wrong.*bound|"
                r"upper.*limit|lower.*limit|at x\s*=.*wrong|evaluate.*wrong", re.I), "wrong_limit"),

    # IBP
    (re.compile(r"integration by parts|ibp|wrong.*u\s*=|wrong.*dv\s*=|"
                r"u and dv|dv and u", re.I), "ibp_error"),

    # Eigenvalue / matrix
    (re.compile(r"eigenvalue|characteristic poly|eigen.*wrong|"
                r"wrong.*eigen|charpoly", re.I), "wrong_eigenvalue"),

    # Transform errors
    (re.compile(r"laplace.*wrong|wrong.*laplace|fourier.*wrong|wrong.*fourier|"
                r"z.transform.*wrong|wrong.*transform|incorrect.*transform|"
                r"transform.*incorrect", re.I), "wrong_transform"),

    # Wrong count (probability)
    (re.compile(r"wrong.*count|incorrect.*count|n\(a\).*wrong|"
                r"favou?rable.*wrong|kings.*not|not.*kings|deck.*wrong", re.I), "wrong_count"),

    # Wrong formula
    (re.compile(r"wrong formula|incorrect formula|wrong.*identity|"
                r"wrong.*theorem|wrong.*rule|applied.*wrong|"
                r"incorrect.*method|not the correct approach", re.I), "wrong_formula"),

    # Skipped step
    (re.compile(r"skip|missing step|intermediate step|jump.*step|"
                r"step.*missing|not shown", re.I), "skipped_step"),

    # Algebra / arithmetic
    (re.compile(r"algebra|arithmetic|simplif.*wrong|wrong.*simplif|"
                r"incorrect.*calculation|calculation.*wrong|"
                r"does not equal|not equal to|mismatch", re.I), "algebra_error"),
]


def classify_error(error_message: Optional[str]) -> str:
    """
    Given a failed step's error_message, return the most likely error_type key.
    Returns 'other' if no rule matches or message is empty.
    """
    if not error_message or not error_message.strip():
        return "other"

    text = error_message.strip()
    for pattern, category in _RULES:
        if pattern.search(text):
            return category

    return "other"


def classify_steps(steps: list[dict]) -> list[dict]:
    """
    Given a list of step result dicts (from the validator),
    add an 'error_type' key to each invalid step.
    Valid steps get error_type = None.
    Returns the modified list.
    """
    for step in steps:
        if step.get("valid"):
            step["error_type"] = None
        else:
            step["error_type"] = classify_error(step.get("error"))
    return steps


def get_category_label(key: str) -> str:
    """Return the human-readable label for an error_type key."""
    return CATEGORY_MAP.get(key, CATEGORY_MAP["other"])["label"]


def get_category_desc(key: str) -> str:
    """Return the description for an error_type key."""
    return CATEGORY_MAP.get(key, CATEGORY_MAP["other"])["desc"]
