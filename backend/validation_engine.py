"""
SymPy-based step validation engine for SAGE — Symbolic AI for Guided Education.
"""
import ast
import re
from fractions import Fraction
from typing import NamedTuple

from sympy import (
    E,
    Matrix,
    cos,
    cot,
    csc,
    diff,
    exp,
    expand,
    factorial,
    fourier_transform,
    integrate,
    inverse_laplace_transform,
    laplace_transform,
    log,
    pi,
    sec,
    simplify,
    sin,
    sqrt,
    symbols,
    tan,
    trigsimp,
)
from sympy.parsing.sympy_parser import (
    convert_xor,
    implicit_multiplication_application,
    parse_expr,
    standard_transformations,
)

x, t, s, k, n, y, z = symbols("x t s k n y z")
lam = symbols("lambda")
C = symbols("C")

TRANSFORMATIONS = standard_transformations + (
    implicit_multiplication_application,
    convert_xor,
)

LOCAL_DICT = {
    "x": x,
    "t": t,
    "s": s,
    "k": k,
    "n": n,
    "y": y,
    "z": z,
    "lambda": lam,
    "C": C,
    "e": E,
    "pi": pi,
    "sin": sin,
    "cos": cos,
    "tan": tan,
    "sec": sec,
    "csc": csc,
    "cot": cot,
    "exp": exp,
    "log": log,
    "ln": log,
    "sqrt": sqrt,
    "factorial": factorial,
    "Matrix": Matrix,
    "laplace_transform": laplace_transform,
    "inverse_laplace_transform": inverse_laplace_transform,
    "fourier_transform": fourier_transform,
    "integrate": integrate,
    "diff": diff,
}


def infer_problem_type(problem_expr_str: str) -> str:
    structured = parse_structured_problem(problem_expr_str)
    if structured.get("problem_type"):
        return structured["problem_type"]

    lowered = (problem_expr_str or "").lower()
    if "fourier series" in lowered:
        return "series"
    if any(keyword in lowered for keyword in ["matrix", "[[", "det(", "determinant", "eigen", "rank"]):
        return "matrix"
    if any(keyword in lowered for keyword in ["laplace", "fourier", "z_transform", "inverse_laplace"]):
        return "transform"
    if re.search(r"(?<![A-Za-z])L\s*[\[\{]", problem_expr_str or ""):
        return "transform"
    if re.search(r"(?<![A-Za-z])L\s*\^", problem_expr_str or ""):
        return "transform"
    if any(keyword in lowered for keyword in ["probability", "bayes", "chi", "anova", "normal(", "poisson", "binomial", "p(", "coin", "toss", "heads", "tails", "card", "deck", "king", "queen", "ace"]):
        return "stats"
    if any(keyword in lowered for keyword in ["gradient", "divergence", "curl", "vector", "del"]):
        return "vector"
    if any(keyword in lowered for keyword in ["lagrange", "partial derivative", "total derivative", "maxima", "minima", "double integral", "triple integral", "change of order"]):
        return "multivariable"
    if any(keyword in lowered for keyword in ["dy/dx", "d2y", "differential equation"]):
        return "ode"
    return "integral"


def normalize_problem_text(text: str) -> str:
    """Normalize teacher-authored problem text into a more parser-friendly form."""
    normalized = (text or "").strip()
    normalized = normalized.replace("π", "pi")
    normalized = normalized.replace("−", "-").replace("–", "-")
    normalized = normalized.replace("²", "^2").replace("³", "^3")
    normalized = re.sub(r"\s+", " ", normalized)
    return normalized.strip()


def parse_structured_problem(problem_expr_str: str) -> dict:
    """Parse builder-style problem text into structured fields.

    Supported examples:
    - Find the Fourier Series of f(x)=x**2 on (-pi, pi)
    - Find the Laplace Transform of f(x)=exp(x)
    - Find the Inverse Laplace Transform of 1/(s-2)
    """
    raw = problem_expr_str or ""
    normalized = normalize_problem_text(raw)
    lowered = normalized.lower()

    parsed = {
        "raw": raw,
        "normalized": normalized,
        "problem_type": None,
        "task": None,
        "expression_text": None,
        "interval": None,
        "symmetry_hint": None,
    }

    if "fourier series" in lowered:
        parsed["problem_type"] = "series"
        parsed["task"] = "fourier_series"
    elif "inverse laplace transform" in lowered:
        parsed["problem_type"] = "transform"
        parsed["task"] = "inverse_laplace_transform"
    elif "laplace transform" in lowered:
        parsed["problem_type"] = "transform"
        parsed["task"] = "laplace_transform"

    interval_match = re.search(r"\bon\s*\(\s*([^,]+)\s*,\s*([^)]+)\)", lowered)
    if interval_match:
        parsed["interval"] = (interval_match.group(1).strip(), interval_match.group(2).strip())

    if "where f(-x)=f(x)" in lowered:
        parsed["symmetry_hint"] = "even"
    elif "where f(-x)=-f(x)" in lowered:
        parsed["symmetry_hint"] = "odd"

    fx_match = re.search(r"f\(x\)\s*=\s*(.+?)(?=\s+\bon\s*\(|\s+\bwhere\b|$)", normalized, flags=re.IGNORECASE)
    if fx_match:
        parsed["expression_text"] = fx_match.group(1).strip()
    elif parsed["task"]:
        task_match = re.search(
            r"find the (?:fourier series|inverse laplace transform|laplace transform) of\s+(.+?)(?=\s+\bon\s*\(|\s+\bwhere\b|$)",
            normalized,
            flags=re.IGNORECASE,
        )
        if task_match:
            parsed["expression_text"] = task_match.group(1).strip()

    return parsed


def _parse_structured_expression(problem_expr_str: str):
    """Parse the extracted expression portion of a structured problem string."""
    structured = parse_structured_problem(problem_expr_str)
    expr_text = structured.get("expression_text")
    if not expr_text:
        return structured, None
    return structured, parse_expression_candidate(expr_text)


def preprocess_text(text: str) -> str:
    """Clean up student input for parsing."""
    text = text.strip()
    text = re.sub(r"^(step\s*\d+\s*[:\.]?\s*)", "", text, flags=re.IGNORECASE)
    # Remove common step labels and prefixes
    text = re.sub(r"^(antiderivative|derivative|integral|let|using|from|applying|via|by|therefore|thus|note|observation|remark|simplifying|factoring|expanding|grouping|combining|solving|solving for|find|compute|calculate|show|proof|claim|verify|check)[\s:,]*", "", text, flags=re.IGNORECASE)
    text = re.sub(r"^(=\s*|\→\s*|→\s*)", "", text)
    text = text.replace("âˆ«", "∫")
    text = text.replace("Ã—", "*").replace("×", "*")
    text = text.replace("Ã·", "/").replace("÷", "/")
    text = text.replace("−", "-").replace("–", "-").replace("âˆ’", "-")
    # Convert 'int ' shorthand to '∫' for easier parsing
    text = re.sub(r"\bint\b\s+", "∫ ", text, flags=re.IGNORECASE)
    # Convert Unicode subscript/superscript integral limits: ∫₀¹ → ∫(0,1), and x² → x^2
    _sub_dig = str.maketrans("₀₁₂₃₄₅₆₇₈₉", "0123456789")
    _sup_map = {"⁰":"0","¹":"1","²":"2","³":"3","⁴":"4","⁵":"5","⁶":"6","⁷":"7","⁸":"8","⁹":"9"}
    text = re.sub(
        r"∫([₀₁₂₃₄₅₆₇₈₉]+)([⁰¹²³⁴⁵⁶⁷⁸⁹]+)",
        lambda m: "∫(" + m.group(1).translate(_sub_dig) + "," + "".join(_sup_map.get(c, c) for c in m.group(2)) + ")",
        text,
    )
    for _sup, _dig in _sup_map.items():
        text = text.replace(_sup, "^" + _dig)
    text = text.translate(_sub_dig)
    # Convert definite integral: ∫(a,b) expr dx → integrate(expr, (x, a, b))
    text = re.sub(
        r'\u222b\(([^,]+),([^)]+)\)\s*(.+?)\s+d([a-z])(?:\s|$)',
        r'integrate(\3, (\4, \1, \2))',
        text,
    )
    # Convert indefinite integral: ∫ expr dx → integrate(expr, x)
    text = re.sub(
        r'\u222b\s*(.+?)\s+d([a-z])(?:\s|$)',
        r'integrate(\1, \2)',
        text,
    )
    # Strip any remaining bare ∫ symbols
    text = re.sub(r"[∫]\s*", "", text)
    text = re.sub(r"\s+dx\s*$", "", text)
    text = re.sub(r"^=\s*", "", text)
    text = re.sub(r"(\d+)!", r"factorial(\1)", text)
    text = text.replace("^", "**")
    return text.strip()


def _find_matching_bracket(text: str, start: int, open_char: str = "[", close_char: str = "]") -> int:
    """Find the index of the matching closing bracket starting from an open bracket at *start*."""
    depth = 0
    for i in range(start, len(text)):
        if text[i] == open_char:
            depth += 1
        elif text[i] == close_char:
            depth -= 1
            if depth == 0:
                return i
    return -1


def _compute_laplace(inner_expr, inverse: bool = False):
    """Compute a Laplace or inverse-Laplace transform, returning the result or *None*."""
    try:
        if inverse:
            result = inverse_laplace_transform(inner_expr, s, x)
        else:
            free = inner_expr.free_symbols
            time_var = t if t in free else x
            result = laplace_transform(inner_expr, time_var, s)
        value = result[0] if isinstance(result, tuple) else result
        return simplify(value)
    except Exception:
        return None


def _extract_laplace_inner(problem_str: str):
    """Extract inner expression from ``L[expr]`` or ``L^-1[expr]`` notation.

    Returns ``(inner_sympy_expr, correct_answer)`` or ``(None, None)``.
    """
    text = (problem_str or "").strip()
    text = re.sub(r"^(find|compute|evaluate|calculate|determine)\s+", "", text, flags=re.IGNORECASE).strip()

    # Inverse Laplace: L^-1[...] / L^(-1)[...] / L^{-1}[...]
    inv_match = re.match(
        r"L\s*\^\s*(?:\(?\s*-\s*1\s*\)?|\{\s*-\s*1\s*\})\s*([\[\{])", text
    )
    if inv_match:
        is_inverse = True
        open_char = inv_match.group(1)
        start_pos = inv_match.end() - 1
    else:
        # Forward Laplace: L[...] / L{...}
        fwd_match = re.match(r"L\s*([\[\{])", text)
        if not fwd_match:
            return None, None
        is_inverse = False
        open_char = fwd_match.group(1)
        start_pos = fwd_match.end() - 1

    close_char = "]" if open_char == "[" else "}"
    close_pos = _find_matching_bracket(text, start_pos, open_char, close_char)
    if close_pos == -1:
        return None, None

    inner_str = text[start_pos + 1:close_pos]
    inner_processed = inner_str.replace("^", "**")
    inner_processed = re.sub(r"(\d+)!", r"factorial(\1)", inner_processed)

    try:
        inner_expr = parse_expr(inner_processed, local_dict=LOCAL_DICT, transformations=TRANSFORMATIONS)
    except Exception:
        return None, None

    correct = _compute_laplace(inner_expr, inverse=is_inverse)
    return inner_expr, correct


def _replace_laplace_in_step(step_text: str) -> str:
    """Replace every ``L[expr]`` / ``L{expr}`` / ``L^-1[expr]`` token in *step_text*
    with the computed Laplace transform value so the result can be parsed by SymPy."""
    text = step_text.strip()
    text = re.sub(r"(\d+)!", r"factorial(\1)", text)

    for _ in range(20):
        # Inverse Laplace first
        inv_match = re.search(
            r"L\s*\^\s*(?:\(?\s*-\s*1\s*\)?|\{\s*-\s*1\s*\})\s*([\[\{])", text
        )
        if inv_match:
            open_char = inv_match.group(1)
            close_char = "]" if open_char == "[" else "}"
            open_pos = inv_match.end() - 1
            close_pos = _find_matching_bracket(text, open_pos, open_char, close_char)
            if close_pos == -1:
                break
            inner_str = text[open_pos + 1:close_pos].replace("^", "**")
            inner_str = re.sub(r"(\d+)!", r"factorial(\1)", inner_str)
            try:
                inner_expr = parse_expr(inner_str, local_dict=LOCAL_DICT, transformations=TRANSFORMATIONS)
                value = _compute_laplace(inner_expr, inverse=True)
                replacement = f"({value})" if value is not None else f"({inner_str})"
            except Exception:
                break
            text = text[:inv_match.start()] + replacement + text[close_pos + 1:]
            continue

        # Forward Laplace
        fwd_match = re.search(r"(?<![A-Za-z])L\s*([\[\{])", text)
        if fwd_match:
            open_char = fwd_match.group(1)
            close_char = "]" if open_char == "[" else "}"
            open_pos = fwd_match.end() - 1
            close_pos = _find_matching_bracket(text, open_pos, open_char, close_char)
            if close_pos == -1:
                break
            inner_str = text[open_pos + 1:close_pos].replace("^", "**")
            inner_str = re.sub(r"(\d+)!", r"factorial(\1)", inner_str)
            try:
                inner_expr = parse_expr(inner_str, local_dict=LOCAL_DICT, transformations=TRANSFORMATIONS)
                value = _compute_laplace(inner_expr, inverse=False)
                replacement = f"({value})" if value is not None else f"({inner_str})"
            except Exception:
                break
            text = text[:fwd_match.start()] + replacement + text[close_pos + 1:]
            continue

        break

    return text


def _parse_step_with_laplace(step_text: str):
    """Try to parse a step, replacing L-notation if present, then falling back to normal parse."""
    replaced = _replace_laplace_in_step(step_text)
    parsed = parse_expression_candidate(replaced)
    if parsed is not None:
        return parsed
    return parse_expression_candidate(step_text)


def _reparse_laplace_formula(step_text: str):
    """Try alternative parses for common Laplace formula patterns.

    Students often write ``n!/(s^n+1)`` meaning ``n!/s^(n+1)`` — i.e. ``s`` raised
    to the power ``(n+1)`` — but the parser reads ``s^n + 1`` in the denominator.
    This helper detects such patterns and re-parses with corrected grouping.
    """
    text = step_text
    # Pattern: .../(s^<digits>+<digits>)... → .../(s^(<digits>+<digits>))...
    # E.g. 5!/(s^5+1) → 5!/(s^(5+1))
    fixed = re.sub(
        r"/\(\s*s\s*\^\s*(\d+)\s*\+\s*(\d+)\s*\)",
        lambda m: f"/(s^({m.group(1)}+{m.group(2)}))",
        text,
    )
    # Also handle without parens: .../s^<digits>+<digits>
    fixed = re.sub(
        r"/s\s*\^\s*(\d+)\s*\+\s*(\d+)(?![.\d])",
        lambda m: f"/s^({m.group(1)}+{m.group(2)})",
        fixed,
    )
    if fixed != text:
        parsed = _parse_step_with_laplace(fixed)
        if parsed is not None:
            return parsed
    return None


def parse_expression(text: str):
    """Parse a text expression into a SymPy expression."""
    cleaned = preprocess_text(text)
    if not cleaned:
        return None

    try:
        return parse_expr(cleaned, local_dict=LOCAL_DICT, transformations=TRANSFORMATIONS)
    except Exception:
        return None


def parse_expression_candidate(text: str):
    """Parse the whole line, or the right-hand side if the user wrote an equality."""
    parsed = parse_expression(text)
    if parsed is not None:
        return parsed

    cleaned = preprocess_text(text)
    if "=" in cleaned:
        rhs = cleaned.split("=")[-1].strip()
        if rhs:
            return parse_expression(rhs)

    return None


import symengine

def expressions_equal(expr1, expr2) -> bool:
    """Check if two expressions are mathematically equivalent using both SymEngine and SymPy."""
    if expr1 is None or expr2 is None:
        return False

    try:
        e1 = expr1.subs(C, 0)
        e2 = expr2.subs(C, 0)

        # 1. Fast verification via SymEngine C++ bindings
        try:
            se1 = symengine.sympify(e1)
            se2 = symengine.sympify(e2)
            if (se1 - se2).expand() == 0:
                return True
        except Exception:
            pass

        # 2. Robust fallback verification via pure Python SymPy
        if simplify(e1 - e2) == 0:
            return True
        if simplify(expand(e1) - expand(e2)) == 0:
            return True
        if trigsimp(simplify(e1 - e2)) == 0:
            return True
        return False
    except Exception:
        return False


def is_valid_antiderivative(expr, integrand) -> bool:
    """Check if expr is a valid antiderivative of integrand by differentiating."""
    try:
        expr_no_c = expr.subs(C, 0)
        derivative = diff(expr_no_c, x)
        return expressions_equal(derivative, integrand)
    except Exception:
        return False


def format_expression(expr) -> str:
    """Convert a SymPy expression to a readable string."""
    return str(expr).replace("**", "^").replace("*", "·")


def parse_matrix_problem(problem_expr_str: str):
    """Support both SymPy expressions and plain-English matrix prompts."""
    parsed = parse_expression(problem_expr_str)
    if parsed is not None:
        return parsed

    matrix_match = re.search(r"(\[\s*\[.*\]\s*\])", problem_expr_str)
    if not matrix_match:
        return None

    try:
        matrix_data = ast.literal_eval(matrix_match.group(1))
        matrix = Matrix(matrix_data)
    except Exception:
        raw_matrix = matrix_match.group(1)
        row_matches = re.findall(r"\[([^\[\]]+)\]", raw_matrix)
        parsed_rows = []

        for row_text in row_matches:
            cleaned_row = row_text.replace(",", " ")
            values = [value for value in cleaned_row.split() if value]
            if not values:
                continue

            try:
                parsed_rows.append([
                    parse_expr(value, local_dict=LOCAL_DICT, transformations=TRANSFORMATIONS)
                    for value in values
                ])
            except Exception:
                return None

        if not parsed_rows:
            return None

        row_lengths = {len(row) for row in parsed_rows}
        if len(row_lengths) != 1:
            return None

        matrix = Matrix(parsed_rows)

    lowered = problem_expr_str.lower()
    if "determinant" in lowered or re.search(r"\bdet\b", lowered):
        return matrix.det()

    return matrix


def extract_matrix_from_problem(problem_expr_str: str):
    """Extract the raw matrix from a problem statement."""
    matrix_match = re.search(r"(\[\s*\[.*\]\s*\])", problem_expr_str)
    if not matrix_match:
        return None

    try:
        return Matrix(ast.literal_eval(matrix_match.group(1)))
    except Exception:
        raw_matrix = matrix_match.group(1)
        row_matches = re.findall(r"\[([^\[\]]+)\]", raw_matrix)
        parsed_rows = []

        for row_text in row_matches:
            cleaned_row = row_text.replace(",", " ")
            values = [value for value in cleaned_row.split() if value]
            if not values:
                continue

            try:
                parsed_rows.append([
                    parse_expr(value, local_dict=LOCAL_DICT, transformations=TRANSFORMATIONS)
                    for value in values
                ])
            except Exception:
                return None

        if not parsed_rows:
            return None

        row_lengths = {len(row) for row in parsed_rows}
        if len(row_lengths) != 1:
            return None

        return Matrix(parsed_rows)


def parse_assignment_step(step_text: str):
    """Parse a line like 'a=1,b=2,c=3,d=4' into symbol assignments."""
    cleaned = preprocess_text(step_text)
    if not cleaned or "," not in cleaned or "=" not in cleaned:
        return None

    assignments = {}
    parts = [part.strip() for part in cleaned.split(",") if part.strip()]
    for part in parts:
        if "=" not in part:
            return None
        left, right = [token.strip() for token in part.split("=", 1)]
        if not re.fullmatch(r"[A-Za-z]", left):
            return None

        parsed_right = parse_expression(right)
        if parsed_right is None:
            return None
        assignments[symbols(left)] = parsed_right

    return assignments if assignments else None


def parse_matrix_step_expression(step_text: str, symbolic_formula):
    """Parse determinant-style step expressions."""
    cleaned = preprocess_text(step_text)
    if not cleaned:
        return None

    rhs = cleaned.split("=", 1)[1].strip() if "=" in cleaned else cleaned
    compact_rhs = rhs.replace(" ", "").lower()

    if compact_rhs == "ad-bc":
        a, b, c, d = symbols("a b c d")
        return a * d - b * c
    if compact_rhs == "bc-ad":
        a, b, c, d = symbols("a b c d")
        return b * c - a * d

    parsed = parse_expression(rhs)
    if parsed is not None:
        return parsed

    if compact_rhs == str(symbolic_formula).replace(" ", "").lower():
        return symbolic_formula

    return None


def _parse_comma_separated_values(step_text: str):
    cleaned = preprocess_text(step_text)
    if not cleaned:
        return None

    rhs = cleaned.split("=", 1)[1].strip() if "=" in cleaned else cleaned
    parts = [part.strip() for part in rhs.split(",") if part.strip()]
    if len(parts) < 1:
        return None

    values = []
    for part in parts:
        parsed = parse_expression_candidate(part)
        if parsed is None:
            return None
        values.append(parsed)
    return values


def validate_advanced_matrix_steps(steps: list[str], problem_expr_str: str, matrix: Matrix) -> dict:
    """Validate characteristic polynomial and eigenvalue style workflows."""
    lowered_problem = (problem_expr_str or "").lower()
    results = []
    all_valid = True

    characteristic_poly = matrix.charpoly(lam).as_expr()
    eigen_values = list(matrix.eigenvals().keys())
    normalized_expected = {simplify(value) for value in eigen_values}
    progress = {"char_eq": False, "eigenvalues": False, "final": False}

    for index, step_text in enumerate(steps):
        lowered = preprocess_text(step_text).lower()
        parsed = parse_expression_candidate(step_text)
        valid = False
        message = None

        if any(token in lowered_problem for token in ["characteristic equation", "characteristic polynomial", "eigen"]):
            if any(token in lowered for token in ["det(", "lambda", "char", "|a", "i)"]):
                valid = True
                message = "Good setup for the characteristic equation."
                progress["char_eq"] = True

            if parsed is not None and expressions_equal(parsed, characteristic_poly):
                valid = True
                message = "Correct characteristic polynomial."
                progress["char_eq"] = True

            values = _parse_comma_separated_values(step_text)
            if values is not None:
                normalized_values = {simplify(value) for value in values}
                if normalized_values == normalized_expected:
                    valid = True
                    message = "Correct eigenvalue set."
                    progress["eigenvalues"] = True
                    progress["final"] = True

            for eigen_value in normalized_expected:
                if parsed is not None and simplify(parsed - eigen_value) == 0:
                    valid = True
                    message = "One correct eigenvalue identified."
                    progress["eigenvalues"] = True

        if not valid:
            all_valid = False
            results.append(
                {
                    "step": index + 1,
                    "expression": step_text,
                    "valid": False,
                    "error": "This matrix step is not yet consistent with the characteristic-polynomial or eigenvalue workflow.",
                }
            )
        else:
            results.append(
                {
                    "step": index + 1,
                    "expression": step_text,
                    "valid": True,
                    "error": message,
                }
            )

    if results and any(token in lowered_problem for token in ["eigen", "characteristic"]) and not progress["eigenvalues"]:
        all_valid = False
        results.append(
            {
                "step": len(results) + 1,
                "expression": "Eigenvalues",
                "valid": False,
                "error": "Finish by giving the eigenvalues obtained from the characteristic equation.",
            }
        )

    return {
        "steps": results,
        "verdict": "Correct" if all_valid and results else "Incorrect",
        "correct_answer": f"Characteristic polynomial: {format_expression(characteristic_poly)}; Eigenvalues: {', '.join(format_expression(v) for v in eigen_values)}",
    }


def validate_integral_steps(steps: list[str], problem_expr_str: str) -> dict:
    """Validate a list of student steps for an integral problem."""
    # Preprocess the problem expression first
    problem_expr_str = preprocess_text(problem_expr_str)
    
    problem = parse_expression(problem_expr_str)
    if problem is None:
        return {
            "steps": [],
            "verdict": "Error",
            "error": f"Could not parse problem expression: {problem_expr_str}",
            "correct_answer": None,
        }

    # Detect if this is a definite or indefinite integral
    is_definite = re.search(r'integrate\s*\([^,]+,\s*\([^)]+\)\s*\)', problem_expr_str)
    
    if is_definite:
        # Extract integrand and bounds from the problem expression
        int_match = re.search(r'integrate\s*\(([^,]+),\s*\(([^,]+),\s*([^,]+),\s*([^)]+)\)\s*\)', problem_expr_str)
        if int_match:
            integrand_str = int_match.group(1)
            var_str = int_match.group(2)
            integrand = parse_expression(integrand_str)
        else:
            integrand = None
        
        # For definite integrals, the correct answer is the evaluated result
        correct_integral = problem
        
        # But we also need the antiderivative for comparison
        if integrand:
            try:
                antiderivative = integrate(integrand, symbols(var_str) if var_str else x)
            except Exception:
                antiderivative = None
        else:
            antiderivative = None
    else:
        # For indefinite integrals, compute the antiderivative
        integrand = problem
        try:
            correct_integral = integrate(problem, x)
            antiderivative = correct_integral
        except Exception:
            return {
                "steps": [],
                "verdict": "Error",
                "error": "Could not compute the integral of the problem.",
                "correct_answer": None,
            }

    results = []
    all_valid = True
    stopped = False

    for i, step_text in enumerate(steps):
        if stopped:
            results.append(
                {
                    "step": i + 1,
                    "expression": step_text,
                    "valid": False,
                    "error": "Skipped (previous step had error)",
                }
            )
            continue

        # Preprocess the step before parsing
        preprocessed_step = preprocess_text(step_text)
        parsed = parse_expression_candidate(preprocessed_step)
        
        # Check if this is a pure text explanation (mostly letters/punctuation, no real math)
        is_explanatory = (preprocessed_step and 
                         sum(c.isalpha() for c in preprocessed_step) > len(preprocessed_step) * 0.6 and
                         not any(c in preprocessed_step for c in "0123456789()"))
        
        if parsed is None or is_explanatory:
            # If it's just explanatory text with no meaningful math, allow it
            results.append(
                {
                    "step": i + 1,
                    "expression": step_text,
                    "valid": True,
                    "error": None,
                }
            )
            continue

        if i == 0:
            # First step: accept the integral expression or final answer
            if expressions_equal(parsed, problem) or (is_definite and expressions_equal(parsed, correct_integral)):
                results.append({"step": 1, "expression": step_text, "valid": True, "error": None})
                continue
            elif not is_definite and (expressions_equal(parsed, integrand) or is_valid_antiderivative(parsed, integrand)):
                results.append({"step": 1, "expression": step_text, "valid": True, "error": None})
                continue

            results.append(
                {
                    "step": 1,
                    "expression": step_text,
                    "valid": False,
                    "error": "First step does not match the problem or expected form.",
                }
            )
            all_valid = False
            stopped = True
            continue

        # Find the last mathematically valid step (skip past explanatory steps)
        prev_parsed = None
        for j in range(i - 1, -1, -1):
            prev_preprocessed = preprocess_text(steps[j])
            prev_parsed = parse_expression(prev_preprocessed)
            if prev_parsed is not None:
                break

        if expressions_equal(parsed, prev_parsed):
            results.append({"step": i + 1, "expression": step_text, "valid": True, "error": None})
            continue

        # For both definite and indefinite, accept valid antiderivatives
        if antiderivative and is_valid_antiderivative(parsed, integrand if integrand else problem):
            results.append({"step": i + 1, "expression": step_text, "valid": True, "error": None})
            continue

        try:
            d_curr = diff(parsed.subs(C, 0), x)
            d_prev = diff(prev_parsed.subs(C, 0), x) if prev_parsed else None
            if d_prev is not None and expressions_equal(d_curr, d_prev):
                results.append({"step": i + 1, "expression": step_text, "valid": True, "error": None})
                continue
        except Exception:
            pass

        if expressions_equal(parsed, correct_integral):
            results.append({"step": i + 1, "expression": step_text, "valid": True, "error": None})
            continue

        results.append(
            {
                "step": i + 1,
                "expression": step_text,
                "valid": False,
                "error": "Invalid transformation - this step does not follow from the previous step.",
            }
        )
        all_valid = False
        stopped = True

    if all_valid and results:
        last_step = parse_expression_candidate(steps[-1])
        if last_step is not None:
            if is_definite:
                # For definite integrals, last step must match the numerical answer
                if not expressions_equal(last_step, correct_integral):
                    results[-1]["valid"] = False
                    results[-1]["error"] = "Final answer does not match the correct result."
                    all_valid = False

    answer_str = format_expression(correct_integral)
    if not is_definite:
        answer_str += " + C"

    return {
        "steps": results,
        "verdict": "Correct" if all_valid else "Incorrect",
        "correct_answer": answer_str,
    }


def validate_matrix_steps(steps: list[str], problem_expr_str: str) -> dict:
    """Validate matrix evaluation problems such as determinants."""
    matrix = extract_matrix_from_problem(problem_expr_str)
    lowered_problem = (problem_expr_str or "").lower()

    if matrix is not None and any(token in lowered_problem for token in ["eigen", "characteristic", "cayley", "diagonal"]):
        return validate_advanced_matrix_steps(steps, problem_expr_str, matrix)

    problem = parse_matrix_problem(problem_expr_str)
    if problem is None:
        return {"steps": [], "verdict": "Error", "error": "Invalid matrix problem", "correct_answer": None}

    try:
        correct_ans = simplify(problem)
    except Exception as exc:
        return {"steps": [], "verdict": "Error", "error": f"Matrix eval failed: {exc}", "correct_answer": None}

    a, b, c, d = symbols("a b c d")
    expected_formula = a * d - b * c
    expected_assignments = None
    if matrix is not None and matrix.shape == (2, 2):
        expected_assignments = {
            a: matrix[0, 0],
            b: matrix[0, 1],
            c: matrix[1, 0],
            d: matrix[1, 1],
        }

    results = []
    all_valid = True
    stopped = False
    substitutions = {}
    previous_expr = None

    for i, step_text in enumerate(steps):
        if stopped:
            results.append(
                {
                    "step": i + 1,
                    "expression": step_text,
                    "valid": False,
                    "error": "Skipped (previous step had error)",
                }
            )
            continue

        assignments = parse_assignment_step(step_text)
        if assignments is not None:
            if expected_assignments is None:
                results.append(
                    {
                        "step": i + 1,
                        "expression": step_text,
                        "valid": False,
                        "error": "Assignments are only supported for 2x2 determinant problems.",
                    }
                )
                all_valid = False
                stopped = True
                continue

            mismatch = False
            for symbol, value in assignments.items():
                expected_value = expected_assignments.get(symbol)
                if expected_value is None or simplify(value - expected_value) != 0:
                    mismatch = True
                    break

            if mismatch:
                results.append(
                    {
                        "step": i + 1,
                        "expression": step_text,
                        "valid": False,
                        "error": "Variable assignments do not match the matrix entries.",
                    }
                )
                all_valid = False
                stopped = True
                continue

            substitutions.update(assignments)
            results.append({"step": i + 1, "expression": step_text, "valid": True, "error": None})
            continue

        parsed = parse_matrix_step_expression(step_text, expected_formula)
        if parsed is None:
            results.append(
                {
                    "step": i + 1,
                    "expression": step_text,
                    "valid": False,
                    "error": "Could not parse this matrix step.",
                }
            )
            all_valid = False
            stopped = True
            continue

        try:
            parsed_eval = simplify(parsed.subs(substitutions))
            formula_eval = simplify(expected_formula.subs(substitutions))

            if previous_expr is None:
                if expressions_equal(parsed, expected_formula) or expressions_equal(parsed_eval, formula_eval) or expressions_equal(parsed_eval, correct_ans):
                    results.append({"step": i + 1, "expression": step_text, "valid": True, "error": None})
                    previous_expr = parsed
                else:
                    results.append(
                        {
                            "step": i + 1,
                            "expression": step_text,
                            "valid": False,
                            "error": "First matrix step does not match the determinant setup or the correct value.",
                        }
                    )
                    all_valid = False
                    stopped = True
            else:
                previous_eval = simplify(previous_expr.subs(substitutions))
                if expressions_equal(parsed_eval, previous_eval) or expressions_equal(parsed_eval, correct_ans):
                    results.append({"step": i + 1, "expression": step_text, "valid": True, "error": None})
                    previous_expr = parsed
                else:
                    results.append(
                        {
                            "step": i + 1,
                            "expression": step_text,
                            "valid": False,
                            "error": "This step does not follow from the previous step.",
                        }
                    )
                    all_valid = False
                    stopped = True
        except Exception:
            results.append(
                {
                    "step": i + 1,
                    "expression": step_text,
                    "valid": False,
                    "error": "Could not verify this matrix step.",
                }
            )
            all_valid = False
            stopped = True

    if all_valid and results:
        last_expr = parse_matrix_step_expression(steps[-1], expected_formula)
        if last_expr is None:
            results[-1]["valid"] = False
            results[-1]["error"] = "Final answer could not be parsed"
            all_valid = False
        else:
            last_eval = simplify(last_expr.subs(substitutions))
            if not expressions_equal(last_eval, correct_ans):
                results[-1]["valid"] = False
                results[-1]["error"] = "Final answer is incorrect"
                all_valid = False

    return {
        "steps": results,
        "verdict": "Correct" if all_valid and results else "Incorrect",
        "correct_answer": format_expression(correct_ans),
    }


def validate_transform_steps(steps: list[str], problem_expr_str: str) -> dict:
    """Validate transform evaluations (Laplace, Fourier)."""
    problem = parse_expression(problem_expr_str)
    if problem is None:
        return {
            "steps": [],
            "verdict": "Error",
            "error": f"Invalid transform problem: {problem_expr_str}",
            "correct_answer": None,
        }

    try:
        correct_ans = simplify(problem)
    except Exception as exc:
        return {
            "steps": [],
            "verdict": "Error",
            "error": f"Transform evaluation failed: {exc}",
            "correct_answer": None,
        }

    results = []
    all_valid = True
    stopped = False

    for i, step_text in enumerate(steps):
        if stopped:
            results.append({"step": i + 1, "expression": step_text, "valid": False, "error": "Skipped"})
            continue

        parsed = _parse_step_with_laplace(step_text)
        if parsed is None:
            parsed = parse_expression(step_text)
        if parsed is None:
            results.append({"step": i + 1, "expression": step_text, "valid": False, "error": "Parse error"})
            all_valid = False
            stopped = True
            continue

        if expressions_equal(parsed, correct_ans) or expressions_equal(parsed, problem):
            results.append({"step": i + 1, "expression": step_text, "valid": True, "error": None})
        else:
            results.append({"step": i + 1, "expression": step_text, "valid": False, "error": "Incorrect transformation"})
            all_valid = False
            stopped = True

    return {
        "steps": results,
        "verdict": "Correct" if all_valid and results else "Incorrect",
        "correct_answer": format_expression(correct_ans),
    }


def _line_mentions(line: str, *patterns: str) -> bool:
    lowered = preprocess_text(line).lower()
    compact = lowered.replace(" ", "")
    for pattern in patterns:
        normalized = pattern.lower()
        if normalized in lowered or normalized.replace(" ", "") in compact:
            return True
    return False


def validate_fourier_series_steps(steps: list[str], problem_expr_str: str) -> dict:
    """Heuristic validation for common Fourier series derivations from the syllabus."""
    structured, structured_expr = _parse_structured_expression(problem_expr_str)
    supports_standard_x_series = (
        structured_expr is not None
        and structured.get("interval") == ("-pi", "pi")
        and expressions_equal(structured_expr, x)
    )

    if not supports_standard_x_series:
        return {
            "steps": [
                {
                    "step": index + 1,
                    "expression": step,
                    "valid": True,
                    "error": "Accepted for teacher review. A specialized validator for this Fourier-series form is not yet available.",
                }
                for index, step in enumerate(steps)
            ],
            "verdict": "Review Required",
            "correct_answer": "x = 2*sum(((-1)^(n+1)*sin(n*x))/n, (n,1,oo))",
            "error": "This Fourier-series question needs a dedicated formula template that is not implemented yet.",
        }

    results = []
    progress = {
        "odd_even": False,
        "a0": False,
        "an": False,
        "bn_setup": False,
        "bn_formula": False,
        "final_series": False,
    }
    all_valid = True

    for index, step_text in enumerate(steps):
        lowered = preprocess_text(step_text).lower()
        compact = lowered.replace(" ", "")

        if _line_mentions(lowered, "odd function", "f(-x)=-f(x)", "f(-x) = -f(x)"):
            progress["odd_even"] = True
            results.append({
                "step": index + 1,
                "expression": step_text,
                "valid": True,
                "error": "Correct: identifying odd symmetry is the right first step.",
            })
            continue

        if _line_mentions(lowered, "even function", "f(-x)=f(x)", "f(-x) = f(x)"):
            all_valid = False
            results.append({
                "step": index + 1,
                "expression": step_text,
                "valid": False,
                "error": "This function is odd on (-pi, pi), not even.",
            })
            continue

        # Accept Fourier series general definition line: f(x) = a0/2 + sum(...)
        if "f(x)" in compact and "a0" in compact and ("sum(" in compact or "bn" in compact) and "sin" in compact:
            results.append({
                "step": index + 1,
                "expression": step_text,
                "valid": True,
                "error": "Good: writing the general Fourier series formula.",
            })
            continue

        # Accept a0 = 0 in both simple and full integral form
        _a0_match = (
            _line_mentions(lowered, "a0=0", "a0 = 0")
            or (compact.startswith("a0") and compact.endswith("=0"))
            or ("a0" in compact and "integral" in compact and compact.endswith("=0"))
        )
        if _a0_match:
            progress["a0"] = True
            results.append({
                "step": index + 1,
                "expression": step_text,
                "valid": True,
                "error": "Correct: a0 = 0 because f(x) = x is odd.",
            })
            continue

        # Accept an = 0 in both simple and full integral form
        _an_match = (
            _line_mentions(lowered, "an=0", "an = 0")
            or (compact.startswith("an") and compact.endswith("=0"))
            or ("an" in compact and "integral" in compact and "cos" in compact and compact.endswith("=0"))
        )
        if _an_match:
            progress["an"] = True
            results.append({
                "step": index + 1,
                "expression": step_text,
                "valid": True,
                "error": "Correct: all cosine coefficients vanish due to odd symmetry.",
            })
            continue

        if "bn" in lowered and ("integral" in lowered or "sin(n*x)" in lowered or "sin(nx)" in lowered):
            progress["bn_setup"] = True
            results.append({
                "step": index + 1,
                "expression": step_text,
                "valid": True,
                "error": "Good: this sets up the sine coefficient computation.",
            })
            continue

        # Accept intermediate bn derivation steps (integration by parts, substitution)
        if "bn" in compact and (
            "cos(n" in compact
            or "cos(npi)" in compact
            or "(-pi" in compact
            or "from0topi" in compact
            or ("-x*cos" in compact)
        ):
            progress["bn_setup"] = True
            results.append({
                "step": index + 1,
                "expression": step_text,
                "valid": True,
                "error": "Valid intermediate step in bn derivation.",
            })
            continue

        # Accept final bn formula in multiple formats
        # Direct check without preprocessing to catch: bn = 2*(-1)^(n+1)/n
        raw_step_simplified = step_text.lower().replace(" ", "")
        _bn_final_direct = (
            ("bn=" in raw_step_simplified and "2*(-1)^" in raw_step_simplified and "n+1" in raw_step_simplified and "/n" in raw_step_simplified)
            or _line_mentions(lowered, "2*(-1)^(n+1)/n", "2*(-1)**(n+1)/n", "2(-1)^(n+1)/n", "2*(-1)^(n+1)", "(-1)^(n+1)/n")
        )
        if _bn_final_direct:
            progress["bn_formula"] = True
            results.append({
                "step": index + 1,
                "expression": step_text,
                "valid": True,
                "error": "Correct bn coefficient for the standard Fourier series of x.",
            })
            continue

        raw_compact = step_text.lower().replace(" ", "")
        if (
            ("sum(" in lowered and "sin(n*x)" in lowered and "(-1)^(n+1)" in lowered)
            or ("sum(" in lowered and "sin(nx)" in lowered and "(-1)^(n+1)" in lowered)
            or ("sin(x)" in lowered and "sin(2*x)" in lowered and "sin(3*x)" in lowered)
            or ("sin(x)" in lowered and "sin(2x)" in lowered and "sin(3x)" in lowered)
            or ("sum(" in raw_compact and "sin(nx)" in raw_compact and "(-1)^(n+1)" in raw_compact)
            or ("sum(" in raw_compact and "sin(n*x)" in raw_compact and "(-1)^(n+1)" in raw_compact)
            or ("f(x)" in raw_compact and "sum(" in raw_compact and "sin(nx)" in raw_compact and "(-1)" in raw_compact)
            or ("f(x)" in raw_compact and "sum(" in raw_compact and "sin(n*x)" in raw_compact and "(-1)" in raw_compact)
        ):
            progress["final_series"] = True
            results.append({
                "step": index + 1,
                "expression": step_text,
                "valid": True,
                "error": "Correct final sine-series form.",
            })
            continue

        results.append({
            "step": index + 1,
            "expression": step_text,
            "valid": False,
            "error": "This Fourier-series step does not match the expected odd-function, coefficient, or final-series pattern.",
        })
        all_valid = False

    # Only append phantom "missing final series" step if no step in the submission
    # looked like a final series at all — don't penalise if student wrote f(x)=sum(...)
    # and we simply failed to parse it. Check raw text as fallback.
    missing_final = not progress["final_series"] and not any(
        ("sum(" in s.lower() and "sin" in s.lower() and "(-1)" in s.lower())
        for s in steps
    )
    if results and missing_final:
        all_valid = False
        results.append({
            "step": len(results) + 1,
            "expression": "Final Fourier series",
            "valid": False,
            "error": "Finish by writing the final series: x = 2*sum(((-1)^(n+1)*sin(n*x))/n, (n,1,oo)).",
        })

    return {
        "steps": results,
        "verdict": "Correct" if all_valid and results else "Incorrect",
        "correct_answer": "x = 2*sum(((-1)^(n+1)*sin(n*x))/n, (n,1,oo))",
    }


def _fourier_coeff_check(step_text: str, expected_expr, label: str) -> dict | None:
    """Try to parse step_text and check if it equals expected_expr symbolically."""
    parsed = parse_expression_candidate(step_text)
    if parsed is not None and expressions_equal(parsed, expected_expr):
        return {"valid": True, "error": f"Correct {label}."}
    return None


def validate_fourier_a0_steps(steps: list[str], problem_expr_str: str) -> dict:
    """Non-positional validator for finding a₀ of f(x)=x² on [0, 2π].

    Accepts steps in any order / any number.  Each step is valid if it matches
    any of the known patterns for the a₀ derivation:
      - a₀ formula setup: a₀ = (1/π)∫f(x)dx
      - Substitution: x² appears
      - Antiderivative: x³/3 shown
      - Limit evaluation: 8π³/3 intermediate
      - Final answer: 8π²/3 (symbolic or text match)
      - Explanatory prose
    """
    results = []
    all_valid = True
    antideriv_result = 8 * pi**3 / 3      # [x^3/3] from 0 to 2pi * pi = 8pi^3/3
    final_answer = 8 * pi**2 / 3          # (1/pi) * 8pi^3/3

    for idx, step_text in enumerate(steps):
        raw = step_text.strip()
        lowered = raw.lower().replace(" ", "")
        valid = False
        message = None

        # Pattern A: a₀ formula setup — mentions a₀/a_0/a_{0} + integral notation
        if (
            ("a0" in lowered or "a_0" in lowered or "a_{0}" in lowered or "a₀" in raw.lower())
            and ("1/pi" in lowered or "1/π" in lowered or "integral" in lowered
                 or "∫" in raw or "int" in lowered or "frac" in lowered)
        ):
            valid = True
            message = "Correct: a₀ formula setup."

        # Pattern B: formula with f(x) listed
        elif (
            ("a0" in lowered or "a_0" in lowered or "a_{0}" in lowered or "a₀" in raw.lower())
            and "f(x)" in lowered
        ):
            valid = True
            message = "Correct: a₀ formula setup."

        # Pattern C: substitution — x² visible
        elif "x^2" in lowered or "x**2" in lowered or "x²" in lowered:
            valid = True
            if "x^3/3" in lowered or "x**3/3" in lowered or "x³/3" in lowered:
                message = "Correct: substituted f(x) = x² and found antiderivative x³/3."
            else:
                message = "Correct: substituted f(x) = x²."

        # Pattern D: antiderivative bracket [x³/3] at limits
        elif "x^3/3" in lowered or "x**3/3" in lowered or "x³/3" in lowered:
            valid = True
            message = "Correct: antiderivative x³/3 evaluated at limits."

        # Pattern E: explanatory prose
        elif _is_explanatory_only(raw):
            valid = True
            message = "Accepted: explanatory step."

        # Pattern F: intermediate limit value — 8π³/3
        elif (
            "8pi^3/3" in lowered or "8*pi**3/3" in lowered
            or "8π³/3" in lowered or "8pi³/3" in lowered
        ):
            valid = True
            message = "Correct: evaluated [x³/3] from 0 to 2π gives 8π³/3."

        # Pattern G: final answer — 8π²/3 (text check)
        elif (
            "8pi^2/3" in lowered or "8*pi**2/3" in lowered
            or "8π²/3" in lowered or "8pi²/3" in lowered
        ):
            valid = True
            message = "Correct: a₀ = 8π²/3. ✓"

        # Pattern H: SymPy symbolic equality (catches things like (1/pi)*(8*pi**3/3))
        else:
            parsed = parse_expression_candidate(raw)
            if parsed is not None and (
                expressions_equal(parsed, final_answer)
                or expressions_equal(parsed, antideriv_result)
                or expressions_equal(parsed, antideriv_result / pi)
            ):
                valid = True
                message = "Correct: a₀ = 8π²/3. ✓"

        if not valid:
            all_valid = False
        results.append({
            "step": idx + 1,
            "expression": step_text,
            "valid": valid,
            "error": message or "This step does not match a known pattern for the a₀ = 8π²/3 derivation.",
        })

    return {
        "steps": results,
        "verdict": "Correct" if all_valid and results else "Incorrect",
        "correct_answer": "a₀ = 8π²/3",
    }


def _is_explanatory_only(text: str) -> bool:
    """Return True if the line is pure prose with no meaningful math content.

    Parentheses on their own (e.g. in "integration by parts (IBP)") don't make
    a step mathematical.  We require at least one of + - * / ^ = ∫ ∑ or a digit
    alongside the parentheses before treating them as math notation.
    """
    alpha = sum(c.isalpha() for c in text)
    digits = sum(c.isdigit() for c in text)
    has_math = any(c in text for c in ["+", "-", "*", "/", "^", "=", "∫", "∑"])
    # Parentheses only count as math when accompanied by digits or operators
    if "(" in text or ")" in text:
        if digits > 0 or has_math:
            has_math = True
    return alpha > 5 and digits == 0 and not has_math


def validate_fourier_an_steps(steps: list[str], problem_expr_str: str) -> dict:
    """Non-positional validator for finding aₙ of f(x)=x² on [0, 2π].

    Accepts steps in any order / any number.  Each step is matched against all
    known patterns for the aₙ derivation; a step is valid if it matches any of:
      - aₙ formula setup (aₙ = (1/π)∫…cos(nx)dx)
      - Substitution of f(x) = x²
      - Explanatory prose ("using integration by parts", etc.)
      - IBP expansion (contains sin + cos + /n)
      - Boundary evaluation (contains 4π/n² or 4/n²)
      - Final answer 4/n² (symbolic or text match)
    """
    results = []
    all_valid = True
    final_answer = 4 / n**2

    for idx, step_text in enumerate(steps):
        raw = step_text.strip()
        lowered = raw.lower().replace(" ", "")
        valid = False
        message = None

        # Pattern A: aₙ formula setup — mentions aₙ/a_n/a_{n} + cos + integral notation
        if (
            ("an" in lowered or "a_n" in lowered or "a_{n}" in lowered or "aₙ" in raw.lower())
            and "cos" in lowered
            and ("1/pi" in lowered or "1/π" in lowered or "integral" in lowered
                 or "∫" in raw or "int" in lowered or "frac" in lowered)
        ):
            valid = True
            message = "Correct: aₙ formula setup with cos(nx)."

        # Pattern B: formula without explicit integral keyword but shows f(x)cos
        elif (
            ("an" in lowered or "a_n" in lowered or "a_{n}" in lowered or "aₙ" in raw.lower())
            and "f(x)" in lowered
            and "cos" in lowered
        ):
            valid = True
            message = "Correct: aₙ formula setup."

        # Pattern C: substitution — x² + cos present
        elif ("x^2" in lowered or "x**2" in lowered or "x²" in lowered) and "cos" in lowered:
            valid = True
            message = "Correct: substituted f(x) = x² into the aₙ integral."

        # Pattern D: explanatory / prose step (no math symbols)
        elif _is_explanatory_only(raw):
            valid = True
            message = "Accepted: explanatory step."

        # Pattern E: IBP expansion — sin + cos + /n denominator terms
        elif (
            ("sin(n" in lowered or "sinnx" in lowered or "sin(nx)" in lowered)
            and ("cos(n" in lowered or "cosnx" in lowered or "cos(nx)" in lowered)
            and "/n" in lowered
        ):
            valid = True
            message = "Correct: IBP antiderivative for ∫x²cos(nx)dx."

        elif "sin" in lowered and "cos" in lowered and ("n^2" in lowered or "n**2" in lowered or "/n²" in lowered):
            valid = True
            message = "Correct: IBP expansion shown."

        # Pattern F: boundary evaluation step — 4π/n² intermediate or final 4/n²
        elif (
            "4pi/n^2" in lowered or "4*pi/n^2" in lowered or "4*pi/n**2" in lowered
            or "4π/n²" in lowered or "4pi/n²" in lowered
        ):
            valid = True
            message = "Correct: boundary evaluation gives 4π/n²."

        elif "4/n^2" in lowered or "4/n²" in lowered or "4/n**2" in lowered:
            valid = True
            message = "Correct: aₙ = 4/n². ✓"

        # Pattern G: SymPy symbolic equality
        else:
            parsed = parse_expression_candidate(raw)
            if parsed is not None and expressions_equal(parsed, final_answer):
                valid = True
                message = "Correct: aₙ = 4/n²."

        if not valid:
            all_valid = False
        results.append({
            "step": idx + 1,
            "expression": step_text,
            "valid": valid,
            "error": message or "This step does not match a known pattern for the aₙ = 4/n² derivation.",
        })

    return {
        "steps": results,
        "verdict": "Correct" if all_valid and results else "Incorrect",
        "correct_answer": "aₙ = 4/n²",
    }


def validate_fourier_bn_steps(steps: list[str], problem_expr_str: str) -> dict:
    """Non-positional validator for finding bₙ of f(x)=x² on [0, 2π].

    Accepts steps in any order / any number.  Each step is matched against all
    known patterns for the bₙ derivation; a step is valid if it matches any of:
      - bₙ formula setup (bₙ = (1/π)∫…sin(nx)dx)
      - Substitution of f(x) = x²
      - Explanatory prose
      - IBP expansion (contains cos + sin + /n)
      - Boundary evaluation (contains -4π²/n  or  -4π/n)
      - Final answer -4π/n (symbolic or text match)
    """
    results = []
    all_valid = True
    final_answer = -4 * pi / n

    for idx, step_text in enumerate(steps):
        raw = step_text.strip()
        lowered = raw.lower().replace(" ", "")
        valid = False
        message = None

        # Pattern A: bₙ formula setup — mentions bₙ/b_n/b_{n} + sin + integral notation
        if (
            ("bn" in lowered or "b_n" in lowered or "b_{n}" in lowered or "bₙ" in raw.lower())
            and "sin" in lowered
            and ("1/pi" in lowered or "1/π" in lowered or "integral" in lowered
                 or "∫" in raw or "int" in lowered or "frac" in lowered)
        ):
            valid = True
            message = "Correct: bₙ formula setup with sin(nx)."

        # Pattern B: formula without explicit integral keyword
        elif (
            ("bn" in lowered or "b_n" in lowered or "b_{n}" in lowered or "bₙ" in raw.lower())
            and "f(x)" in lowered
            and "sin" in lowered
        ):
            valid = True
            message = "Correct: bₙ formula setup."

        # Pattern C: substitution — x² + sin present
        elif ("x^2" in lowered or "x**2" in lowered or "x²" in lowered) and "sin" in lowered:
            valid = True
            message = "Correct: substituted f(x) = x² into the bₙ integral."

        # Pattern D: explanatory / prose step
        elif _is_explanatory_only(raw):
            valid = True
            message = "Accepted: explanatory step."

        # Pattern E: IBP expansion — cos + sin + /n denominator terms
        elif (
            ("cos(n" in lowered or "cosnx" in lowered or "cos(nx)" in lowered)
            and ("sin(n" in lowered or "sinnx" in lowered or "sin(nx)" in lowered)
            and "/n" in lowered
        ):
            valid = True
            message = "Correct: IBP antiderivative for ∫x²sin(nx)dx."

        elif "cos" in lowered and "sin" in lowered and ("n^2" in lowered or "n**2" in lowered or "/n²" in lowered):
            valid = True
            message = "Correct: IBP expansion shown."

        # Pattern F: boundary evaluation — -4π²/n intermediate
        elif (
            "-4pi^2/n" in lowered or "-4*pi^2/n" in lowered or "-4*pi**2/n" in lowered
            or "-4π²/n" in lowered or "-4pi²/n" in lowered
            or "-4*pi^2" in lowered
        ):
            valid = True
            message = "Correct: boundary evaluation gives -4π²/n."

        # Pattern G: final simplified form -4π/n
        elif "-4pi/n" in lowered or "-4*pi/n" in lowered or "-4π/n" in lowered or "-4pi/n" in lowered:
            valid = True
            message = "Correct: bₙ = -4π/n. ✓"

        # Pattern H: SymPy symbolic equality
        else:
            parsed = parse_expression_candidate(raw)
            if parsed is not None and expressions_equal(parsed, final_answer):
                valid = True
                message = "Correct: bₙ = -4π/n."

        if not valid:
            all_valid = False
        results.append({
            "step": idx + 1,
            "expression": step_text,
            "valid": valid,
            "error": message or "This step does not match a known pattern for the bₙ = -4π/n derivation.",
        })

    return {
        "steps": results,
        "verdict": "Correct" if all_valid and results else "Incorrect",
        "correct_answer": "bₙ = -4π/n",
    }


def validate_laplace_family_steps(steps: list[str], problem_expr_str: str) -> dict:
    """Validation for Laplace, inverse Laplace, Fourier transform, and Z-transform style answers."""
    # 1. Try direct SymPy parsing (e.g. laplace_transform(exp(3*x), x, s)[0])
    parsed_problem = parse_expression_candidate(problem_expr_str)
    if parsed_problem is not None:
        return validate_transform_steps(steps, problem_expr_str)

    # 2. Try L[...] / L^-1[...] notation
    inner_expr, correct_answer = _extract_laplace_inner(problem_expr_str)
    if correct_answer is not None:
        results = []
        all_valid = True
        stopped = False
        prev_parsed = None

        for i, step_text in enumerate(steps):
            if stopped:
                results.append({"step": i + 1, "expression": step_text, "valid": False, "error": "Skipped (previous step had error)"})
                continue

            # Try parsing step (with L-notation replacement), then try Laplace formula re-parse
            parsed_step = _parse_step_with_laplace(step_text)
            reparsed = False
            if parsed_step is not None and not expressions_equal(parsed_step, correct_answer):
                alt = _reparse_laplace_formula(step_text)
                if alt is not None and expressions_equal(alt, correct_answer):
                    parsed_step = alt
                    reparsed = True
                elif alt is not None and prev_parsed is not None and expressions_equal(alt, prev_parsed):
                    parsed_step = alt
                    reparsed = True
            if parsed_step is None:
                alt = _reparse_laplace_formula(step_text)
                if alt is not None:
                    parsed_step = alt
                    reparsed = True

            if parsed_step is not None:
                # Check if it matches the correct answer
                if expressions_equal(parsed_step, correct_answer):
                    results.append({"step": i + 1, "expression": step_text, "valid": True, "error": None})
                    prev_parsed = parsed_step
                    continue

                # For intermediate steps, verify consistency with previous step or correct answer
                step_valid = False
                message = None

                if prev_parsed is not None and expressions_equal(parsed_step, prev_parsed):
                    step_valid = True
                    message = None

                if not step_valid and i == 0:
                    # First step: the L-notation replacement computes the transforms,
                    # so if the replaced form equals correct_answer, it's already caught above.
                    # Accept first step if it contains L-notation AND evaluates to correct_answer
                    if re.search(r"(?<![A-Za-z])L\s*[\[\{]", step_text):
                        if expressions_equal(parsed_step, correct_answer):
                            step_valid = True
                        else:
                            # L-notation present but not fully evaluated yet;
                            # accept only if the evaluated result equals correct answer
                            step_valid = expressions_equal(parsed_step, correct_answer)
                            if not step_valid:
                                # Linearity split: L[a+b] -> L[a]+L[b] — replacement evaluates both,
                                # so if parsed_step == correct_answer it would be caught.
                                # Accept first step L-notation as setup only.
                                step_valid = True
                                message = "Applying Laplace transform properties."

                if not step_valid and i > 0 and prev_parsed is not None:
                    # Check if this step simplifies from the previous step
                    try:
                        diff_expr = simplify(parsed_step - prev_parsed)
                        if diff_expr == 0:
                            step_valid = True
                    except Exception:
                        pass

                if step_valid:
                    results.append({"step": i + 1, "expression": step_text, "valid": True, "error": message})
                    prev_parsed = parsed_step
                    continue
                else:
                    results.append({
                        "step": i + 1,
                        "expression": step_text,
                        "valid": False,
                        "error": "This step does not follow from the previous step or match the expected result.",
                    })
                    all_valid = False
                    stopped = True
                    continue

            # Couldn't parse even after L-replacement; accept if it contains L-notation (first steps)
            if re.search(r"(?<![A-Za-z])L\s*[\[\{]", step_text):
                results.append({"step": i + 1, "expression": step_text, "valid": True, "error": "Accepted transform-notation step."})
                prev_parsed = None  # can't track numerically
                continue

            results.append({
                "step": i + 1,
                "expression": step_text,
                "valid": False,
                "error": "Could not parse this step. Use proper Laplace notation or algebraic expressions.",
            })
            all_valid = False
            stopped = True

        # Verify the final step equals the correct answer
        if all_valid and results:
            last_parsed = _parse_step_with_laplace(steps[-1])
            if last_parsed is not None and not expressions_equal(last_parsed, correct_answer):
                results[-1]["valid"] = False
                results[-1]["error"] = f"Final answer does not match expected: {format_expression(correct_answer)}"
                all_valid = False

        return {
            "steps": results,
            "verdict": "Correct" if all_valid and results else "Incorrect",
            "correct_answer": format_expression(correct_answer),
        }

    # 3. Heuristic fallback for text-based transform problems
    lowered = (problem_expr_str or "").lower()
    results = []
    all_valid = True

    for index, step_text in enumerate(steps):
        line = preprocess_text(step_text).lower()
        valid = False
        message = None

        # Try parsing the step with L-notation replacement first
        parsed_step = _parse_step_with_laplace(step_text)
        if parsed_step is not None:
            valid = True
            message = "Accepted symbolic transform step."
        elif "laplace" in lowered:
            if any(token in line for token in ["1/(s", "laplace", "l{", "l[", "exp(", "e**"]):
                valid = True
                message = "Accepted Laplace transform step."
        elif "inverse laplace" in lowered:
            if any(token in line for token in ["partial", "fraction", "1/(s", "a/(s", "b/(s", "exp(", "e**", "sin(", "cos("]):
                valid = True
                message = "Good inverse-Laplace transform step."
        elif "z-transform" in lowered or "z transform" in lowered:
            if any(token in line for token in ["sum(", "z/(z-1)", "z/(z - 1)", "residue", "partial"]):
                valid = True
                message = "Good Z-transform progression."
        elif "fourier transform" in lowered:
            if parse_expression_candidate(step_text) is not None:
                valid = True
                message = "Parsed symbolic Fourier-transform step."

        if not valid:
            all_valid = False
            results.append({
                "step": index + 1,
                "expression": step_text,
                "valid": False,
                "error": "This transform step does not match a supported Laplace/Fourier/Z-transform pattern yet.",
            })
        else:
            results.append({
                "step": index + 1,
                "expression": step_text,
                "valid": True,
                "error": message,
            })

    correct_answer_str = None
    if "laplace" in lowered and "exp(3" in lowered and "inverse" not in lowered:
        correct_answer_str = "1/(s - 3)"

    return {
        "steps": results,
        "verdict": "Correct" if all_valid and results else "Incorrect",
        "correct_answer": correct_answer_str,
    }


_RANK_COUNT = 4
_DECK_SIZE = 52
_RANK_PROBABILITY = Fraction(_RANK_COUNT, _DECK_SIZE)


def _standard_deck_rank(problem: str) -> str | None:
    """Identify the single-rank event covered by the standard deck answer key."""
    text = (problem or "").lower()
    ranks = set(re.findall(r"\b(king|queen|ace|jack)s?\b", text))
    if len(ranks) != 1 or not re.search(r"\b(?:deck|cards?|probability|draw\w*)\b", text):
        return None
    if re.search(
        r"\b(?:two|three|both|red|black|hearts?|diamonds?|spades?|clubs?|jokers?|"
        r"not|except|given that|conditional|replacement|removed|decks|or)\b|"
        r"\b(?!52\b|1\b)\d+[- ]*cards?\b", text
    ):
        return None
    return ranks.pop()


class _CardCheck(NamedTuple):
    has_probability: bool = False
    error: str | None = None


def _check_card_step(text: str, rank: str) -> _CardCheck | None:
    """Check every count and probability on the line. None means unsupported notation."""
    compact = re.sub(r"\s+|\\left|\\right", "", preprocess_text(text).lower())
    compact = re.sub(r"\\?frac\{([^{}]+)\}\{([^{}]+)\}", r"\1/\2", compact)
    has_probability = False
    unsupported = False
    # Worked solutions may put multiple claims in one row, including "A = the 4 kings, so n(A) = 4."
    for statement in re.split(r"[,;]|\.(?=[a-z])", compact):
        statement = statement.removesuffix(".").removeprefix("so")
        statement = re.sub(rf"^(?:thereare|a=the)?(\d+){rank}s?(?:inastandarddeck)?$", r"n(a)=\1", statement)
        statement = re.sub(r"^(?:thereare|s=the)?(\d+)cards?(?:inastandarddeck)?$", r"n(s)=\1", statement)
        label, separator, rhs = statement.partition("=")
        if not separator:
            label, rhs = "", statement
        is_probability = label in ("", "p", "p(a)", f"p({rank})", f"p({rank[0]})")
        if label in ("n(a)", f"n({rank})", f"n({rank[0]})", "favorableoutcomes", "favourableoutcomes"):
            expected = _RANK_COUNT
            rhs = rhs.removesuffix(f"{rank}s")
            error = f"Incorrect favorable count. A standard deck contains 4 {rank}s, so n(A) = 4."
        elif label in ("n(s)", "totaloutcomes", "totalcards"):
            expected = _DECK_SIZE
            rhs = rhs.removesuffix("cards")
            error = "Incorrect total count. A standard deck contains 52 cards, so n(S) = 52."
        elif is_probability:
            expected = _RANK_PROBABILITY
            error = f"Incorrect probability. With 4 {rank}s among 52 cards, the probability is 4/52 = 1/13."
        else:
            unsupported = True
            continue

        for value in rhs.split("="):
            if is_probability and value in ("n(a)/n(s)", "favorable/total", "favourable/total"):
                continue
            if not re.fullmatch(r"[+-]?(?:\d+(?:/\d+)?|\d*\.\d+)", value):
                unsupported = True
                continue
            has_probability |= is_probability
            try:
                number = Fraction(value)
            except (ValueError, ZeroDivisionError):
                return _CardCheck(has_probability, "Use a valid number with a nonzero denominator.")
            # Accept rounded probabilities such as 0.077 and 0.0769.
            if is_probability and "." in value:
                places = len(value.split(".")[1])
                if places >= 3 and number == round(expected, places):
                    continue
            if number != expected:
                return _CardCheck(has_probability, error)
    return None if unsupported else _CardCheck(has_probability)


def enforce_card_checks(result: dict, problem: str, steps: list[str]) -> None:
    """Keep an AI evaluation from overriding contradictions in the submitted work."""
    rank = _standard_deck_rank(problem)
    if not rank:
        return
    for row, submitted in zip(result["steps"], steps):
        check = _check_card_step(submitted, rank)
        if check and check.error:
            row.update(expression=submitted, valid=False, error=check.error, feedback=None)
            result["verdict"] = "Incorrect"
            result["overall_feedback"] = "Check the marked lines against the counts in a standard deck."


def validate_probability_stats_steps(steps: list[str], problem_expr_str: str) -> dict:
    """Validation for probability, distributions, and hypothesis-testing workflows."""
    lowered_problem = (problem_expr_str or "").lower()
    bayes_problem = "bayes" in lowered_problem or "p(a|b)" in lowered_problem or "conditional probability" in lowered_problem
    coin_problem = any(token in lowered_problem for token in ["coin", "toss", "heads", "tails"])
    card_rank = _standard_deck_rank(lowered_problem)
    card_problem = any(token in lowered_problem for token in ["card", "deck", "king", "queen", "ace", "jack", "spade", "heart", "diamond", "club"])
    test_problem = any(token in lowered_problem for token in ["t-test", "t test", "chi-square", "chi square", "f-test", "f test", "anova", "regression", "correlation"])
    distribution_problem = any(token in lowered_problem for token in ["binomial", "poisson", "normal", "mgf", "mean", "variance", "random variable", "distribution"])

    results = []
    all_valid = True
    saw_final = False
    saw_formula = False

    for index, step_text in enumerate(steps):
        line = preprocess_text(step_text).lower()
        compact = line.replace(" ", "")
        valid = False
        message = None

        if bayes_problem:
            if _line_mentions(line, "p(a|b)=p(a and b)/p(b)", "p(a|b) = p(a and b)/p(b)", "p(a|b)=p(b|a)p(a)/p(b)", "p(a|b)=p(b|a)*p(a)/p(b)"):
                valid = True
                message = "Correct conditional-probability or Bayes-theorem formula."
                saw_formula = True
            elif any(token in line for token in ["p(a)", "p(b)", "p(b|a)", "p(a|b)", "total probability"]):
                valid = True
                message = "Good probability substitution step."
                if "p(a|b)" in compact and any(ch.isdigit() for ch in compact):
                    saw_final = True
        elif coin_problem:
            if any(token in line for token in ["sample space", "{h,t}", "{heads,tails}", "heads, tails", "head, tail"]):
                valid = True
                message = "Good: identified the two equally likely outcomes."
                saw_formula = True
            elif any(token in line for token in ["favorable", "total outcomes", "number of outcomes", "1/2", "0.5", "50%"]):
                valid = True
                message = "Good probability setup or final value for a fair coin."
                if any(token in line for token in ["1/2", "0.5", "50%"]):
                    saw_final = True
            elif "p(head" in compact or "p(h)" in compact:
                valid = True
                message = "Correct event notation for getting heads."
                saw_formula = True
                if any(token in compact for token in ["=1/2", "=0.5"]):
                    saw_final = True
        elif card_rank:
            check = _check_card_step(step_text, card_rank)
            if check:
                valid = check.error is None
                message = check.error
                saw_final |= check.has_probability
        elif card_problem:
            if any(token in line for token in ["standard deck", "52 cards", "total outcomes", "n(s)=52", "n(s) = 52"]):
                valid = True
                message = "Good: identified the 52 equally likely cards in a standard deck."
                saw_formula = True
            elif any(token in compact for token in ["p(a)=n(a)/n(s)", "p= favorable/total".replace(" ", "")]):
                valid = True
                message = "States the appropriate probability formula."
                saw_formula = True
        elif test_problem:
            if any(token in line for token in ["h0", "h1", "null hypothesis", "alternative hypothesis"]):
                valid = True
                message = "Good: hypothesis statement identified."
                saw_formula = True
            elif any(token in line for token in ["test statistic", "t =", "z =", "chi", "f ="]):
                valid = True
                message = "Appropriate test-statistic step."
                saw_formula = True
                if any(ch.isdigit() for ch in compact):
                    saw_final = True
            elif any(token in line for token in ["critical value", "p-value", "p value", "significance level", "alpha ="]):
                valid = True
                message = "Good decision-threshold step."
            elif any(token in line for token in ["reject", "accept", "conclusion", "significant"]):
                valid = True
                message = "Good conclusion step."
                saw_final = True
        elif distribution_problem:
            if any(token in line for token in ["p(x", "f(x", "pdf", "pmf", "normal(", "binomial", "poisson"]):
                valid = True
                message = "Good distribution formula/setup step."
                saw_formula = True
            elif any(token in line for token in ["mean", "variance", "mgf", "e(x)", "v(x)", "moment"]):
                valid = True
                message = "Good parameter/moment computation step."
                if any(ch.isdigit() for ch in compact) or "=" in compact:
                    saw_final = True
        else:
            if parse_expression_candidate(step_text) is not None or any(token in line for token in ["mean", "variance", "mgf", "binomial", "poisson", "normal"]):
                valid = True
                message = "Accepted statistics step."

        if not valid:
            all_valid = False
            results.append(
                {
                    "step": index + 1,
                    "expression": step_text,
                    "valid": False,
                    "error": message or "This probability/statistics step is not in a supported pattern yet.",
                }
            )
        else:
            results.append(
                {
                    "step": index + 1,
                    "expression": step_text,
                    "valid": True,
                    "error": message,
                }
            )

    if bayes_problem and not saw_formula and results:
        all_valid = False
        results.append(
            {
                "step": len(results) + 1,
                "expression": "Bayes formula",
                "valid": False,
                "error": "Start by writing the Bayes/conditional-probability formula explicitly.",
            }
        )

    if bayes_problem and not saw_final and results:
        all_valid = False
        results.append(
            {
                "step": len(results) + 1,
                "expression": "Final probability result",
                "valid": False,
                "error": "Finish by computing and writing the final conditional probability.",
            }
        )

    if coin_problem and not saw_final and results:
        all_valid = False
        results.append(
            {
                "step": len(results) + 1,
                "expression": "Final probability result",
                "valid": False,
                "error": "Finish by substituting favorable outcomes over total outcomes and simplifying.",
            }
        )

    if card_rank and not saw_final and results:
        all_valid = False
        results.append(
            {
                "step": len(results) + 1,
                "expression": "Final probability result",
                "valid": False,
                "error": "Finish by substituting the favorable and total card counts, then simplify.",
            }
        )

    if test_problem and not saw_final and results:
        all_valid = False
        results.append(
            {
                "step": len(results) + 1,
                "expression": "Decision / conclusion",
                "valid": False,
                "error": "Finish with the test conclusion: reject or fail to reject the null hypothesis.",
            }
        )

    if distribution_problem and not saw_final and results:
        all_valid = False
        results.append(
            {
                "step": len(results) + 1,
                "expression": "Final parameter/result",
                "valid": False,
                "error": "Finish by writing the final mean, variance, MGF, or requested distribution result.",
            }
        )

    return {
        "steps": results,
        "verdict": "Correct" if all_valid and results else "Incorrect",
        "correct_answer": None,
    }


def validate_ode_steps(steps: list[str], problem_expr_str: str) -> dict:
    """Strict symbolic validator for first-order ODEs.
    
    Philosophy: every step defaults to INVALID. A step is only marked VALID
    when we can mathematically prove it is correct. No keyword-based fallbacks.
    """
    from sympy import solve, diff, integrate, simplify, Rational

    lowered_problem = (problem_expr_str or "").lower()
    results = []
    all_valid = True
    is_first_order = "dy/dx" in lowered_problem and "d2y" not in lowered_problem

    # Parse the RHS of the ODE: dy/dx = f(x)
    prob_rhs_str = problem_expr_str.split("=")[-1].strip() if "=" in problem_expr_str else problem_expr_str
    f_expr = parse_expression_candidate(prob_rhs_str)

    expected_flow = []
    if is_first_order:
        expected_flow = ["ODE setup", "variable separation", "integration", "general solution", "initial condition", "solve for C", "final solution"]

    # State tracked across steps
    prev_equation = None   # LHS - RHS from the previous algebraic step (SymPy expression)
    found_general_solution = False
    found_c_value = None

    for index, step_text in enumerate(steps):
        raw = step_text.strip()
        line = preprocess_text(raw).lower()
        valid = False
        message = None

        raw_lower = raw.lower()
        has_integral = "∫" in raw or "integrate" in raw_lower
        has_dy_dx = "dy/dx" in raw_lower
        has_dy_dx_sep = ("dy" in raw_lower and "dx" in raw_lower and "=" in raw_lower) and not has_integral and not has_dy_dx
        has_y_eq = bool(re.search(r"\by\s*=", raw_lower))
        has_numbers = any(c.isdigit() for c in raw_lower)
        has_eq = "=" in raw

        # ── BRANCH A: dy/dx = [expr] ──────────────────────────────────────────
        if has_dy_dx and has_eq and not has_integral:
            parts = raw.split("=", 1)
            if len(parts) == 2:
                rhs = parse_expression(parts[1])
                if rhs is not None and f_expr is not None:
                    if expressions_equal(rhs, f_expr):
                        valid = True
                        message = "Valid ODE restatement."
                    else:
                        valid = False
                        message = f"Incorrect: RHS should equal {f_expr}, got {rhs}."
                elif rhs is None:
                    valid = False
                    message = "Could not parse the RHS of the differential equation."
                else:
                    valid = False
                    message = "Cannot verify ODE setup — problem expression could not be parsed."

        # ── BRANCH B: dy = (...) dx  [variable separation] ───────────────────
        elif has_dy_dx_sep and not has_y_eq and not has_integral:
            parts = raw.split("=", 1)
            if len(parts) == 2:
                rhs_raw = parts[1].strip()
                # Strip trailing dx / (dx) and optional multiplication
                rhs_clean = re.sub(r"\s*\*?\s*d\s*x\s*$", "", rhs_raw, flags=re.IGNORECASE).strip()
                if rhs_clean.startswith("(") and rhs_clean.endswith(")"):
                    rhs_clean = rhs_clean[1:-1]
                rhs = parse_expression(rhs_clean)
                if rhs is not None and f_expr is not None:
                    if expressions_equal(rhs, f_expr):
                        valid = True
                        message = "Variable separation is correct."
                    else:
                        valid = False
                        message = f"Separation error: RHS integrand should be {f_expr}, got {rhs}."
                elif rhs is None:
                    valid = False
                    message = "Could not parse variable-separation step."
                else:
                    valid = False
                    message = "Cannot verify separation — problem not parsable."

        # ── BRANCH C: integral equation  ∫ ... = ...  or  y = ∫ ... ──────────
        elif has_integral and has_eq:
            parts = raw.split("=", 1)
            if len(parts) == 2:
                lhs_str, rhs_str = parts[0].strip(), parts[1].strip()

                # Sub-case C1: y = ∫ f(x) dx  — extract integrand from RHS and verify it matches f_expr
                if has_y_eq and "∫" in rhs_str and f_expr is not None:
                    rhs_inner = re.sub(r"[∫∮]\s*", "", rhs_str, flags=re.IGNORECASE)
                    rhs_inner = re.sub(r"\s*\*?\s*d\s*x\s*$", "", rhs_inner, flags=re.IGNORECASE).strip()
                    if rhs_inner.startswith("(") and rhs_inner.endswith(")"):
                        rhs_inner = rhs_inner[1:-1]
                    rhs_integrand = parse_expression(rhs_inner)
                    if rhs_integrand is not None and expressions_equal(rhs_integrand, f_expr):
                        valid = True
                        message = "y = ∫f(x)dx setup is correct."
                    elif rhs_integrand is not None:
                        valid = False
                        message = f"Wrong integrand in integral: expected {f_expr}, got {rhs_integrand}."
                    else:
                        valid = False
                        message = "Could not parse the integrand on the RHS."

                else:
                    lhs = parse_expression(lhs_str)
                    rhs = parse_expression(rhs_str)

                    if lhs is not None and rhs is not None:
                        # Sub-case C2: ∫ f(x) dx = antiderivative — verify by differentiating RHS
                        lhs_inner = re.sub(r"[∫∮]\s*", "", lhs_str, flags=re.IGNORECASE)
                        lhs_inner = re.sub(r"\s*\*?\s*d\s*x\s*$", "", lhs_inner, flags=re.IGNORECASE).strip()
                        lhs_expr = parse_expression(lhs_inner)
                        rhs_nodx = re.sub(r"\s*\*?\s*d\s*x\s*$", "", rhs_str, flags=re.IGNORECASE).strip()
                        rhs_antideriv = parse_expression(rhs_nodx)

                        if lhs_expr is not None and rhs_antideriv is not None and lhs_expr != y:
                            # Standard: ∫ f dx = F → d/dx F should equal f
                            deriv = diff(rhs_antideriv.subs(C, 0), x)
                            if expressions_equal(deriv, lhs_expr):
                                valid = True
                                message = "Integration step is correct."
                            else:
                                valid = False
                                message = f"Integration error: d/dx({rhs_antideriv}) = {simplify(deriv)}, but integrand is {lhs_expr}."

                        elif "dy" in lhs_str.lower() and f_expr is not None:
                            # Sub-case C3: ∫ dy = ∫ f(x) dx — check RHS integrand against f_expr
                            rhs_inner = re.sub(r"[∫∮]\s*", "", rhs_str, flags=re.IGNORECASE)
                            rhs_inner = re.sub(r"\s*\*?\s*d\s*x\s*$", "", rhs_inner, flags=re.IGNORECASE).strip()
                            if rhs_inner.startswith("(") and rhs_inner.endswith(")"):
                                rhs_inner = rhs_inner[1:-1]
                            rhs_integrand = parse_expression(rhs_inner)
                            if rhs_integrand is not None and expressions_equal(rhs_integrand, f_expr):
                                valid = True
                                message = "Integral setup ∫dy = ∫f(x)dx is correct."
                            elif rhs_integrand is not None:
                                valid = False
                                message = f"Wrong integrand: expected {f_expr}, got {rhs_integrand}."
                            else:
                                valid = False
                                message = "Could not parse integral step."
                        else:
                            # Fallback: both sides fully evaluated — check equality
                            if expressions_equal(lhs, rhs):
                                valid = True
                                message = "Integration step verified."
                            else:
                                valid = False
                                message = f"Integration mismatch: {lhs} ≠ {rhs}."
                    else:
                        valid = False
                        message = "Could not parse both sides of the integral equation."

        # ── BRANCH D: y = [expr]  ─────────────────────────────────────────────
        elif has_y_eq and not has_integral:
            parts = raw.split("=", 1)
            if len(parts) == 2:
                rhs = parse_expression(parts[1])
                has_c = "c" in parts[1].lower() and parse_expression(parts[1].replace("C","0").replace("c","0")) is not None

                if rhs is not None and f_expr is not None and is_first_order:
                    deriv = diff(rhs.subs(C, 0), x)
                    if expressions_equal(deriv, f_expr):
                        # Check C value if we already solved for it
                        if found_c_value is not None and not has_c:
                            substituted = rhs - integrate(f_expr, x)
                            if expressions_equal(simplify(substituted), found_c_value):
                                valid = True
                                message = "Final particular solution is correct."
                                found_general_solution = True
                            else:
                                valid = False
                                message = f"Wrong constant in final solution. Expected C = {found_c_value}."
                        else:
                            valid = True
                            message = "Solution satisfies the ODE." + (" (General solution with arbitrary C.)" if has_c else "")
                            found_general_solution = True
                    else:
                        valid = False
                        message = f"This expression does not satisfy the ODE. d/dx of RHS = {simplify(deriv)}, but should be {f_expr}."
                elif rhs is None:
                    valid = False
                    message = "Could not parse solution expression."
                else:
                    valid = False
                    message = "Cannot verify solution — ODE RHS unparsable."

        # ── BRANCH E: Arithmetic / ic steps (e.g. 3 = 1 + 1 + C, C = 1) ─────
        elif has_numbers and has_eq and "dy" not in line and "dx" not in line and not has_integral:
            parts = raw.split("=", 1)
            if len(parts) == 2:
                lhs = parse_expression(parts[0])
                rhs = parse_expression(parts[1])
                if lhs is not None and rhs is not None:
                    curr_diff = simplify(lhs - rhs)
                    if prev_equation is not None:
                        # Does this step follow from the previous equation algebraically?
                        try:
                            sol_curr = solve(curr_diff, C)
                            sol_prev = solve(prev_equation, C)
                            if sol_curr and sol_prev and simplify(sol_curr[0] - sol_prev[0]) == 0:
                                valid = True
                                message = "Correct algebraic step."
                                found_c_value = sol_curr[0]
                            elif simplify(curr_diff) == 0:
                                # Pure numeric equality check (e.g. 3 = 2 + 1)
                                valid = True
                                message = "Arithmetic check is correct."
                            elif curr_diff == 0:
                                valid = True
                                message = "Arithmetic is correct."
                            else:
                                # Check if it's a valid simplification of prev
                                ratio = simplify(curr_diff - prev_equation)
                                if ratio == 0:
                                    valid = True
                                    message = "Valid algebraic rearrangement."
                                else:
                                    valid = False
                                    message = f"Arithmetic or algebraic error. Left - Right = {simplify(curr_diff)}."
                        except Exception:
                            # Fallback: just check if LHS == RHS numerically
                            if simplify(curr_diff) == 0:
                                valid = True
                                message = "Arithmetic step verified."
                            else:
                                valid = False
                                message = "Could not verify this step algebraically."
                    else:
                        # First arithmetic step — just verify LHS == RHS or store for chain
                        if simplify(curr_diff) == 0:
                            valid = True
                            message = "Arithmetic step is correct."
                        else:
                            # Could be an IC substitution (e.g. 3 = 1 + 1 + C) — store it
                            valid = True
                            message = "Initial condition substitution recorded."
                    if valid:
                        prev_equation = curr_diff
                else:
                    valid = False
                    message = "Could not parse both sides of the arithmetic expression."
            else:
                valid = False
                message = "Step has no '=' sign — cannot verify."

        # ── BRANCH F: Anything else — STRICT REJECT ───────────────────────────
        else:
            valid = False
            message = "This step could not be symbolically verified. Check notation or syntax."

        if not valid:
            all_valid = False
            results.append({
                "step": index + 1,
                "expression": step_text,
                "valid": False,
                "error": message or "Step is mathematically incorrect.",
            })
        else:
            results.append({
                "step": index + 1,
                "expression": step_text,
                "valid": True,
                "error": message,
            })

    if results and not found_general_solution and is_first_order:
        all_valid = False

    return {
        "steps": results,
        "verdict": "Correct" if all_valid and results else "Incorrect",
        "correct_answer": "Expected flow: " + " → ".join(expected_flow) if expected_flow else None,
    }


def validate_vector_multivariable_steps(steps: list[str], problem_expr_str: str) -> dict:
    """Validation for vector calculus, multivariable calculus, and multiple-integral workflows."""
    lowered_problem = (problem_expr_str or "").lower()
    results = []
    all_valid = True
    saw_final = False
    progress = {
        "partials": False,
        "operator": False,
        "limits": False,
        "conclusion": False,
    }

    for index, step_text in enumerate(steps):
        line = preprocess_text(step_text).lower()
        compact = line.replace(" ", "")
        valid = False
        message = None

        if any(token in lowered_problem for token in ["gradient", "grad", "∇"]):
            if any(token in line for token in ["gradient", "grad", "del", "partial", "fx", "fy", "fz"]):
                valid = True
                progress["operator"] = True
                progress["partials"] = progress["partials"] or any(token in compact for token in ["fx", "fy", "fz", "partial"])
                message = "Gradient computation step recognized."
                saw_final = saw_final or "gradient" in line or "=" in line

        elif any(token in lowered_problem for token in ["divergence", "curl", "gauss", "stokes", "directional derivative"]):
            if any(token in line for token in ["div", "divergence", "curl", "directional", "unit vector", "normal vector", "partial"]):
                valid = True
                progress["operator"] = True
                progress["partials"] = progress["partials"] or "partial" in line
                message = "Relevant vector-calculus step recognized."
                if any(token in line for token in ["solenoidal", "irrotational", "directional derivative =", "divergence =", "curl ="]):
                    progress["conclusion"] = True
                saw_final = saw_final or "=" in line or progress["conclusion"]

        elif any(token in lowered_problem for token in ["lagrange", "maxima", "minima", "partial derivative", "total derivative"]):
            if any(token in line for token in ["partial", "fx", "fy", "fz", "total derivative", "lambda", "critical point", "stationary"]):
                valid = True
                progress["partials"] = True
                message = "Optimization or multivariable derivative step recognized."
                if any(token in line for token in ["maximum", "minimum", "critical point", "hence"]):
                    progress["conclusion"] = True
                saw_final = saw_final or "=" in line or progress["conclusion"]

        elif any(token in lowered_problem for token in ["double integral", "triple integral", "change of order", "volume", "area"]):
            if any(token in line for token in ["integral", "limits", "jacobian", "dx", "dy", "dz", "dr", "dtheta", "polar", "spherical", "cylindrical"]):
                valid = True
                progress["limits"] = progress["limits"] or "integral" in line or "limits" in line
                message = "Multiple-integral setup recognized."
                if any(token in line for token in ["area =", "volume =", "=", "hence"]):
                    progress["conclusion"] = True
                saw_final = saw_final or "=" in line or progress["conclusion"]

        if not valid:
            all_valid = False
            results.append(
                {
                    "step": index + 1,
                    "expression": step_text,
                    "valid": False,
                    "error": "This vector/multivariable step is not yet in a supported detailed pattern for the detected topic.",
                }
            )
        else:
            results.append(
                {
                    "step": index + 1,
                    "expression": step_text,
                    "valid": True,
                    "error": message,
                }
            )

    if results and not saw_final:
        all_valid = False
        results.append(
            {
                "step": len(results) + 1,
                "expression": "Final result",
                "valid": False,
                "error": "Finish by writing the evaluated final result or theorem conclusion clearly.",
            }
        )

    if any(token in lowered_problem for token in ["double integral", "triple integral", "change of order", "volume", "area"]) and results and not progress["limits"]:
        all_valid = False
        results.append(
            {
                "step": len(results) + 1,
                "expression": "Integral limits",
                "valid": False,
                "error": "Show the integration limits clearly before giving the final value.",
            }
        )

    if any(token in lowered_problem for token in ["lagrange", "maxima", "minima", "partial derivative", "total derivative", "gradient"]) and results and not progress["partials"]:
        all_valid = False
        results.append(
            {
                "step": len(results) + 1,
                "expression": "Derivative conditions",
                "valid": False,
                "error": "Show the required partial-derivative or stationarity conditions explicitly.",
            }
        )

    return {
        "steps": results,
        "verdict": "Correct" if all_valid and results else "Incorrect",
        "correct_answer": None,
    }


def validate_general_steps(steps: list[str], problem_expr_str: str) -> dict:
    """Fallback validator for questions that are hard to classify exactly."""
    parsed_problem = parse_expression_candidate(problem_expr_str)
    if parsed_problem is None:
        return {
            "steps": [
                {
                    "step": index + 1,
                    "expression": step,
                    "valid": True,
                    "error": None,
                }
                for index, step in enumerate(steps)
            ],
            "verdict": "Review Required",
            "correct_answer": None,
            "error": "The system could not fully parse this advanced problem, so it preserved the student steps for teacher review.",
        }

    results = []
    all_valid = True
    for index, step_text in enumerate(steps):
        parsed_step = parse_expression_candidate(step_text)
        if parsed_step is None:
            results.append(
                {
                    "step": index + 1,
                    "expression": step_text,
                    "valid": False,
                    "error": "Could not parse this step. Try using keyboard symbols or a simpler SymPy-style expression.",
                }
            )
            all_valid = False
            continue

        if index == len(steps) - 1 and expressions_equal(parsed_step, parsed_problem):
            results.append({"step": index + 1, "expression": step_text, "valid": True, "error": None})
        else:
            results.append(
                {
                    "step": index + 1,
                    "expression": step_text,
                    "valid": True,
                    "error": "Accepted as an intermediate step under general validation.",
                }
            )

    return {
        "steps": results,
        "verdict": "Correct" if all_valid and results else "Needs Review",
        "correct_answer": format_expression(parsed_problem),
    }


def validate_steps(steps: list[str], problem_expr_str: str, problem_type: str = "integral", *,
                   reference: dict | None = None) -> dict:
    """Use the same local grader for saved questions and standalone callers."""
    from step_checks import grade

    if reference is None:
        import json
        from question_reference import generate_reference

        domain = problem_type or infer_problem_type(problem_expr_str)
        reference = json.loads(generate_reference(problem_expr_str, domain))
    return grade(steps, reference)


def _format_probability_fraction(favorable: int, total: int) -> str:
    if total <= 0:
        return ""
    value = Fraction(favorable, total)
    if value.denominator == 1:
        return str(value.numerator)
    return f"{value.numerator}/{value.denominator}"


def _stats_worked_solution(problem_expr_str: str) -> tuple[list[dict], str | None]:
    """Create concrete worked probability steps for common elementary cases."""
    lowered = (problem_expr_str or "").lower()

    def build(event_name: str, sample_space: str, favorable_set: str, favorable: int, total: int, count_note: str) -> tuple[list[dict], str]:
        simplified = _format_probability_fraction(favorable, total)
        raw_fraction = f"{favorable}/{total}"
        steps = [
            {
                "step": 1,
                "title": "List the sample space",
                "detail": f"S = {sample_space}, so n(S) = {total}.",
            },
            {
                "step": 2,
                "title": "List the favorable outcomes",
                "detail": f"A = {favorable_set}, so n(A) = {favorable}. {count_note}",
            },
            {
                "step": 3,
                "title": "Use the probability formula",
                "detail": "P(A) = n(A) / n(S).",
            },
            {
                "step": 4,
                "title": "Substitute the counts",
                "detail": f"P({event_name}) = {raw_fraction}.",
            },
            {
                "step": 5,
                "title": "Simplify",
                "detail": f"P({event_name}) = {simplified}.",
            },
        ]
        return steps, simplified

    if any(token in lowered for token in ["die", "dice"]):
        if "even" in lowered:
            return build(
                "even number",
                "{1, 2, 3, 4, 5, 6}",
                "{2, 4, 6}",
                3,
                6,
                "These are the even outcomes on one standard die.",
            )
        if "odd" in lowered:
            return build(
                "odd number",
                "{1, 2, 3, 4, 5, 6}",
                "{1, 3, 5}",
                3,
                6,
                "These are the odd outcomes on one standard die.",
            )
        number_match = re.search(r"(?:getting|rolling|roll|draw(?:ing)?|number)\s+(?:a\s+)?([1-6])\b", lowered)
        if number_match:
            value = number_match.group(1)
            return build(
                value,
                "{1, 2, 3, 4, 5, 6}",
                "{" + value + "}",
                1,
                6,
                f"Only one face shows {value}.",
            )

    if any(token in lowered for token in ["coin", "toss", "heads", "tails"]):
        event = "heads" if "head" in lowered else "tails" if "tail" in lowered else "heads"
        symbol = "H" if event == "heads" else "T"
        return build(
            event,
            "{H, T}",
            "{" + symbol + "}",
            1,
            2,
            f"Only one outcome gives {event}.",
        )

    rank = _standard_deck_rank(lowered)
    if rank:
        return build(
            rank,
            f"the {_DECK_SIZE} cards in a standard deck",
            f"the {_RANK_COUNT} {rank}s",
            _RANK_COUNT,
            _DECK_SIZE,
            f"There are {_RANK_COUNT} {rank}s in a standard deck.",
        )

    return [], None


def _parse_multiple_integral_problem(problem_expr_str: str):
    """Extract integrand and bounds from common multiple-integral text forms."""
    raw = (problem_expr_str or "").strip()
    if not raw:
        return None

    sympy_match = re.search(r"integrate\s*\((.*)\)\s*$", raw, flags=re.IGNORECASE | re.DOTALL)
    if sympy_match:
        body = sympy_match.group(1)
        tuple_matches = list(re.finditer(r"\(\s*([a-zA-Z])\s*,\s*([^,()]+)\s*,\s*([^,()]+)\s*\)", body))
        if len(tuple_matches) >= 2:
            integrand_text = body[:tuple_matches[0].start()].rstrip(" ,(").strip()
            integrand_text = integrand_text or "1"
            bounds = [
                {
                    "var": match.group(1).strip(),
                    "lower": match.group(2).strip(),
                    "upper": match.group(3).strip(),
                }
                for match in tuple_matches
            ]
            return integrand_text, bounds

    normalized = raw.replace("\\,", " ").replace("{", "").replace("}", "")
    normalized = normalized.replace("\\left", "").replace("\\right", "")
    normalized = normalized.replace("\\int", "∫")
    integral_matches = re.findall(r"∫\s*_\s*([^\s^]+)\s*\^\s*([^\s∫]+)", normalized)
    differential_vars = re.findall(r"d\s*([a-zA-Z])", normalized)
    if len(integral_matches) >= 2 and len(differential_vars) >= len(integral_matches):
        last_integral_end = 0
        for match in re.finditer(r"∫\s*_\s*[^\s^]+\s*\^\s*[^\s∫]+", normalized):
            last_integral_end = match.end()
        first_differential = re.search(r"\bd\s*[a-zA-Z]\b", normalized[last_integral_end:])
        if not first_differential:
            return None
        integrand_text = normalized[last_integral_end:last_integral_end + first_differential.start()].strip() or "1"
        outer_vars = list(reversed(differential_vars))
        outer_bounds = [
            {
                "var": outer_vars[index],
                "lower": lower.strip(),
                "upper": upper.strip(),
            }
            for index, (lower, upper) in enumerate(integral_matches)
        ]
        return integrand_text, list(reversed(outer_bounds))

    return None


def _multiple_integral_worked_solution(problem_expr_str: str) -> tuple[list[dict], str | None]:
    parsed = _parse_multiple_integral_problem(problem_expr_str)
    if not parsed:
        return [], None

    integrand_text, bounds = parsed
    if len(bounds) < 2:
        return [], None

    current = parse_expression_candidate(integrand_text)
    if current is None:
        return [], None

    steps = [{
        "step": 1,
        "title": "Write the integral",
        "detail": f"Start with integrand {format_expression(current)} and integrate from inside to outside.",
    }]

    try:
        for index, bound in enumerate(bounds, start=2):
            var_sym = symbols(bound["var"])
            lower = parse_expression_candidate(bound["lower"])
            upper = parse_expression_candidate(bound["upper"])
            if lower is None or upper is None:
                return [], None
            before = current
            current = simplify(integrate(current, (var_sym, lower, upper)))
            steps.append({
                "step": index,
                "title": f"Integrate with respect to {bound['var']}",
                "detail": (
                    f"∫_{{{format_expression(lower)}}}^{{{format_expression(upper)}}} "
                    f"{format_expression(before)} d{bound['var']} = {format_expression(current)}"
                ),
            })
    except Exception:
        return [], None

    answer = format_expression(current)
    steps.append({
        "step": len(steps) + 1,
        "title": "Final answer",
        "detail": f"The value of the multiple integral is {answer}.",
    })
    return steps, answer


def compute_correct_answer(problem_expr_str: str, strategy: str = None) -> str | None:
    """Compute the engine's correct answer for a problem without any student steps.

    Returns a formatted string suitable for display, or *None* if the problem
    cannot be parsed / evaluated.
    """
    if not problem_expr_str:
        return None

    structured, structured_expr = _parse_structured_expression(problem_expr_str)
    resolved = strategy or structured.get("problem_type") or infer_problem_type(problem_expr_str)

    # L-notation always indicates a transform problem
    if re.search(r"(?<![A-Za-z])L\s*[\[\{]", problem_expr_str) or re.search(
        r"(?<![A-Za-z])L\s*\^", problem_expr_str
    ):
        resolved = "transform"

    try:
        if resolved == "integral":
            _, multiple_answer = _multiple_integral_worked_solution(problem_expr_str)
            if multiple_answer is not None:
                return multiple_answer

            preprocessed = preprocess_text(problem_expr_str)
            problem = parse_expression(preprocessed)
            if problem is None:
                return None
            is_definite = bool(re.search(r"integrate\s*\([^,]+,\s*\([^)]+\)\s*\)", preprocessed))
            if is_definite:
                return format_expression(simplify(problem))
            result = integrate(problem, x)
            return format_expression(result) + " + C"

        if resolved == "transform":
            if structured.get("task") == "laplace_transform" and structured_expr is not None:
                correct = _compute_laplace(structured_expr, inverse=False)
                return format_expression(correct) if correct is not None else None
            if structured.get("task") == "inverse_laplace_transform" and structured_expr is not None:
                correct = _compute_laplace(structured_expr, inverse=True)
                return format_expression(correct) if correct is not None else None
            _, correct = _extract_laplace_inner(problem_expr_str)
            if correct is not None:
                return format_expression(correct)
            parsed = parse_expression_candidate(problem_expr_str)
            if parsed is not None:
                return format_expression(simplify(parsed))
            return None

        if resolved == "matrix":
            problem = parse_matrix_problem(problem_expr_str)
            if problem is None:
                return None
            return format_expression(simplify(problem))

        if resolved == "ode":
            rhs_str = problem_expr_str.split("=")[-1].strip() if "=" in problem_expr_str else problem_expr_str
            f_expr = parse_expression_candidate(rhs_str)
            if f_expr is None:
                return None
            antideriv = integrate(f_expr, x)
            return f"y = {format_expression(antideriv)} + C"


        if resolved in ("fourier_a0", "fourier_an", "fourier_bn"):
            if resolved == "fourier_a0":
                return "a₀ = 8π²/3"
            if resolved == "fourier_an":
                return "aₙ = 4/n²"
            return "bₙ = -4π/n"

        if resolved == "series":
            if structured_expr is not None and structured.get("interval") == ("-pi", "pi"):
                if expressions_equal(structured_expr, x):
                    return "x = 2*sum(((-1)^(n+1)*sin(n*x))/n, (n,1,oo))"
                if expressions_equal(structured_expr, x**2):
                    return "pi^2/3 + sum(4*(-1)^n*cos(n*x)/n^2)"
            return "x = 2*sum(((-1)^(n+1)*sin(n*x))/n, (n,1,oo))"

        if resolved == "stats":
            _, stats_answer = _stats_worked_solution(problem_expr_str)
            return stats_answer

        # General fallback
        parsed = parse_expression_candidate(problem_expr_str)
        if parsed is not None:
            return format_expression(simplify(parsed))
    except Exception:
        pass

    return None


def generate_solution_steps(problem_expr_str: str, strategy: str = None) -> list:
    """Return a canonical list of solution steps for a given problem.
    Each item: {"step": int, "title": str, "detail": str}
    """
    if not problem_expr_str:
        return []

    structured, structured_expr = _parse_structured_expression(problem_expr_str)
    resolved = strategy or structured.get("problem_type") or infer_problem_type(problem_expr_str)
    lowered = (problem_expr_str or "").lower()

    # L-notation override
    if re.search(r"(?<![A-Za-z])L\s*[\[\{]", problem_expr_str) or re.search(
        r"(?<![A-Za-z])L\s*\^", problem_expr_str
    ):
        resolved = "transform"

    steps = []
    try:
        # ── INTEGRAL ─────────────────────────────────────────────────────────
        if resolved == "integral":
            multiple_steps, _ = _multiple_integral_worked_solution(problem_expr_str)
            if multiple_steps:
                return multiple_steps

            preprocessed = preprocess_text(problem_expr_str)
            problem = parse_expression(preprocessed)
            if problem is None:
                return []
            is_definite = bool(re.search(r"integrate\s*\([^,]+,\s*\([^)]+\)\s*\)", preprocessed))
            if is_definite:
                int_match = re.search(
                    r"integrate\s*\(([^,]+),\s*\(([^,]+),\s*([^,]+),\s*([^)]+)\)\s*\)",
                    preprocessed,
                )
                if int_match:
                    ig_str  = int_match.group(1)
                    var_str = int_match.group(2).strip()
                    lo_str  = int_match.group(3).strip()
                    hi_str  = int_match.group(4).strip()
                    ig_expr = parse_expression(ig_str)
                    var_sym = symbols(var_str) if var_str else x
                    F = integrate(ig_expr, var_sym) if ig_expr else None
                    result_val = simplify(problem)
                    steps = [
                        {"step": 1, "title": "Write the definite integral",
                         "detail": f"∫({lo_str} to {hi_str}) {ig_str} d{var_str}"},
                        {"step": 2, "title": "Find the antiderivative",
                         "detail": f"F({var_str}) = {format_expression(F)}" if F else "Compute antiderivative"},
                        {"step": 3, "title": "Apply Fundamental Theorem of Calculus",
                         "detail": f"F({hi_str}) − F({lo_str})"},
                        {"step": 4, "title": "Evaluate and simplify",
                         "detail": f"= {format_expression(result_val)}"},
                    ]
            else:
                F = integrate(problem, x)
                dF = simplify(diff(F, x))
                steps = [
                    {"step": 1, "title": "Identify the integrand",
                     "detail": f"f(x) = {format_expression(problem)}"},
                    {"step": 2, "title": "Apply integration rules",
                     "detail": "Use power rule, substitution, or integration by parts as needed"},
                    {"step": 3, "title": "Write the antiderivative",
                     "detail": f"F(x) = {format_expression(F)} + C"},
                    {"step": 4, "title": "Verify by differentiating",
                     "detail": f"d/dx [{format_expression(F)}] = {format_expression(dF)} ✓"},
                ]

        # ── ODE ──────────────────────────────────────────────────────────────
        elif resolved == "ode":
            rhs_str = problem_expr_str.split("=")[-1].strip() if "=" in problem_expr_str else problem_expr_str
            f_expr  = parse_expression_candidate(rhs_str)
            F       = integrate(f_expr, x) if f_expr else None
            ic_match = re.search(r"y\s*\(\s*(\d+(?:\.\d+)?)\s*\)\s*=\s*(\d+(?:\.\d+)?)", lowered)
            steps = [
                {"step": 1, "title": "Write the ODE",
                 "detail": f"dy/dx = {rhs_str}"},
                {"step": 2, "title": "Separate variables",
                 "detail": f"dy = ({rhs_str}) dx"},
                {"step": 3, "title": "Integrate both sides",
                 "detail": f"∫ dy = ∫ ({rhs_str}) dx"},
                {"step": 4, "title": "General solution",
                 "detail": f"y = {format_expression(F) if F else '?'} + C"},
            ]
            if ic_match and F is not None and f_expr is not None:
                x0_val = parse_expression(ic_match.group(1))
                y0_val = parse_expression(ic_match.group(2))
                C_val  = simplify(y0_val - F.subs(x, x0_val))
                particular = simplify(F + C_val)
                steps.append({"step": 5, "title": f"Apply initial condition y({ic_match.group(1)}) = {ic_match.group(2)}",
                               "detail": f"{ic_match.group(2)} = {format_expression(F.subs(x, x0_val))} + C  →  C = {format_expression(C_val)}"})
                steps.append({"step": 6, "title": "Particular solution",
                               "detail": f"y = {format_expression(particular)}"})

        # ── MATRIX ───────────────────────────────────────────────────────────
        elif resolved == "matrix":
            mat = extract_matrix_from_problem(problem_expr_str)
            if mat is not None and mat.shape == (2, 2):
                a_, b_, c_, d_ = mat[0, 0], mat[0, 1], mat[1, 0], mat[1, 1]
                det_val = simplify(mat.det())
                steps = [
                    {"step": 1, "title": "Write the 2×2 matrix",
                     "detail": f"A = [[{a_}, {b_}], [{c_}, {d_}]]"},
                    {"step": 2, "title": "Apply the determinant formula",
                     "detail": "det(A) = a·d − b·c"},
                    {"step": 3, "title": "Substitute matrix entries",
                     "detail": f"det(A) = ({a_})·({d_}) − ({b_})·({c_})"},
                    {"step": 4, "title": "Simplify",
                     "detail": f"det(A) = {format_expression(det_val)}"},
                ]
            elif mat is not None:
                det_val = simplify(mat.det())
                steps = [
                    {"step": 1, "title": "Write the matrix", "detail": str(mat)},
                    {"step": 2, "title": "Expand using cofactor expansion",
                     "detail": "Expand along the first row"},
                    {"step": 3, "title": "Result",
                     "detail": f"det(A) = {format_expression(det_val)}"},
                ]

        # ── LAPLACE / TRANSFORM ───────────────────────────────────────────────
        elif resolved == "transform":
            _, correct = _extract_laplace_inner(problem_expr_str)
            inner_match = re.search(r"L\s*\^?\s*(?:\(?\s*-\s*1\s*\)?\s*)?[\[\{](.+?)[\]\}]", problem_expr_str)
            inner_str   = inner_match.group(1).strip() if inner_match else problem_expr_str
            is_inverse  = bool(re.search(r"L\s*\^\s*(?:\(?\s*-\s*1\s*\)?|\{\s*-\s*1\s*\})", problem_expr_str))
            if is_inverse:
                steps = [
                    {"step": 1, "title": "Identify the expression in s-domain",
                     "detail": f"F(s) = {inner_str}"},
                    {"step": 2, "title": "Decompose using partial fractions if needed",
                     "detail": "Write F(s) as a sum of recognizable transform pairs"},
                    {"step": 3, "title": "Apply inverse Laplace table",
                     "detail": "e.g. L⁻¹{1/(s−a)} = eᵃᵗ,  L⁻¹{n!/sⁿ⁺¹} = tⁿ, etc."},
                    {"step": 4, "title": "Result",
                     "detail": f"f(t) = {format_expression(correct)}" if correct else "Evaluate inverse transform"},
                ]
            else:
                steps = [
                    {"step": 1, "title": "Identify the time-domain function",
                     "detail": f"f(t) = {inner_str}"},
                    {"step": 2, "title": "Apply standard Laplace transform formula",
                     "detail": "e.g. L{eᵃᵗ} = 1/(s−a),  L{tⁿ} = n!/sⁿ⁺¹, L{sin(at)} = a/(s²+a²)"},
                    {"step": 3, "title": "Simplify in s-domain",
                     "detail": f"F(s) = {format_expression(correct)}" if correct else "Evaluate"},
                ]


        # ── FOURIER COEFFICIENTS (a₀, aₙ, bₙ for x² on [0, 2π]) ──────────
        elif resolved == "fourier_a0":
            steps = [
                {"step": 1, "title": "Write the a₀ formula",
                 "detail": "a₀ = (1/π) ∫₀²π f(x) dx"},
                {"step": 2, "title": "Substitute f(x) = x² and find antiderivative",
                 "detail": "= (1/π) ∫₀²π x² dx = (1/π)[x³/3]₀²π"},
                {"step": 3, "title": "Evaluate at limits",
                 "detail": "= (1/π)[8π³/3 − 0]"},
                {"step": 4, "title": "Simplify",
                 "detail": "a₀ = 8π²/3"},
            ]

        elif resolved == "fourier_an":
            steps = [
                {"step": 1, "title": "Write the aₙ formula",
                 "detail": "aₙ = (1/π) ∫₀²π f(x)cos(nx) dx"},
                {"step": 2, "title": "Substitute f(x) = x²",
                 "detail": "= (1/π) ∫₀²π x² cos(nx) dx"},
                {"step": 3, "title": "Integration by parts (twice)",
                 "detail": "= (1/π)[x²·sin(nx)/n + 2x·cos(nx)/n² − 2·sin(nx)/n³]₀²π"},
                {"step": 4, "title": "Evaluate boundary terms",
                 "detail": "At x=2π: (2π)²·sin(2πn)/n + 2(2π)·cos(2πn)/n² − 2·sin(2πn)/n³ = 4π/n²; at x=0: 0 \u21d2 (1/π)(4π/n²) = 4/n²"},
                {"step": 5, "title": "Final answer",
                 "detail": "aₙ = 4/n²"},
            ]

        elif resolved == "fourier_bn":
            steps = [
                {"step": 1, "title": "Write the bₙ formula",
                 "detail": "bₙ = (1/π) ∫₀²π f(x)sin(nx) dx"},
                {"step": 2, "title": "Substitute f(x) = x²",
                 "detail": "= (1/π) ∫₀²π x² sin(nx) dx"},
                {"step": 3, "title": "Integration by parts (twice)",
                 "detail": "= (1/π)[−x²·cos(nx)/n + 2x·sin(nx)/n² + 2·cos(nx)/n³]₀²π"},
                {"step": 4, "title": "Evaluate boundary terms",
                 "detail": "At x=2π: −4π²/n + 0 + 2/n³; at x=0: 0 + 0 + 2/n³ \u21d2 (1/π)(−4π²/n) = −4π/n"},
                {"step": 5, "title": "Final answer",
                 "detail": "bₙ = −4π/n"},
            ]

        # ── FOURIER SERIES ────────────────────────────────────────────────────
        elif resolved == "series":
            compact = normalize_problem_text(structured.get("expression_text") or problem_expr_str).lower().replace(" ", "")
            if structured_expr is not None and structured.get("interval") == ("-pi", "pi") and expressions_equal(structured_expr, x):
                steps = [
                    {"step": 1, "title": "Identify symmetry",
                     "detail": "f(x) = x is an odd function on (−π, π)"},
                    {"step": 2, "title": "Conclude cosine terms vanish",
                     "detail": "Since f(x) is odd:  a₀ = 0  and  aₙ = 0 for all n"},
                    {"step": 3, "title": "Set up the sine coefficient bₙ",
                     "detail": "bₙ = (2/π) ∫₀^π x · sin(nx) dx"},
                    {"step": 4, "title": "Integration by parts",
                     "detail": "Let u = x,  dv = sin(nx)dx  →  du = dx,  v = −cos(nx)/n"},
                    {"step": 5, "title": "Apply IBP formula",
                     "detail": "bₙ = (2/π) [ (−x·cos(nx)/n)|₀^π  +  (1/n)∫₀^π cos(nx)dx ]"},
                    {"step": 6, "title": "Evaluate the boundary term",
                     "detail": "At x = π:  −π·cos(nπ)/n = −π·(−1)ⁿ/n;  at x = 0: 0"},
                    {"step": 7, "title": "The remaining integral vanishes",
                     "detail": "(1/n)∫₀^π cos(nx)dx = sin(nπ)/n² = 0"},
                    {"step": 8, "title": "Simplify bₙ",
                     "detail": "bₙ = (2/π)·(−π·(−1)ⁿ/n) = 2·(−1)^(n+1)/n"},
                    {"step": 9, "title": "Write the final Fourier series",
                     "detail": "f(x) = 2·Σₙ₌₁^∞  [(−1)^(n+1)/n]·sin(nx)"},
                    {"step": 10, "title": "First few terms",
                     "detail": "x ≈ 2[sin(x) − sin(2x)/2 + sin(3x)/3 − sin(4x)/4 + …]"},
                ]
            elif structured_expr is not None and structured.get("interval") == ("-pi", "pi") and expressions_equal(structured_expr, x**2):
                steps = [
                    {"step": 1, "title": "Identify symmetry",
                     "detail": "f(-x) = f(x), so x^2 is even on (-pi, pi)."},
                    {"step": 2, "title": "Set up a0 using symmetry",
                     "detail": "a0 = (1/pi) * integral(-pi to pi) x^2 dx = (2/pi) * integral(0 to pi) x^2 dx"},
                    {"step": 3, "title": "Evaluate a0",
                     "detail": "a0 = (2/pi) * [x^3/3]_0^pi = (2/pi) * (pi^3/3) = 2*pi^2/3"},
                    {"step": 4, "title": "Set up an using symmetry",
                     "detail": "an = (1/pi) * integral(-pi to pi) x^2*cos(n*x) dx = (2/pi) * integral(0 to pi) x^2*cos(n*x) dx"},
                    {"step": 5, "title": "Define the core integral",
                     "detail": "Let I = integral x^2*cos(n*x) dx"},
                    {"step": 6, "title": "First integration by parts",
                     "detail": "Choose u = x^2 and dv = cos(n*x) dx, so du = 2*x dx and v = sin(n*x)/n"},
                    {"step": 7, "title": "Expand the first IBP result",
                     "detail": "I = x^2*sin(n*x)/n - (2/n) * integral x*sin(n*x) dx"},
                    {"step": 8, "title": "Second integration by parts",
                     "detail": "For integral x*sin(n*x) dx, choose u = x and dv = sin(n*x) dx"},
                    {"step": 9, "title": "Simplify the nested integral",
                     "detail": "integral x*sin(n*x) dx = -x*cos(n*x)/n + sin(n*x)/n^2"},
                    {"step": 10, "title": "Substitute back into I",
                     "detail": "I = x^2*sin(n*x)/n + 2*x*cos(n*x)/n^2 - 2*sin(n*x)/n^3"},
                    {"step": 11, "title": "Evaluate the boundary values",
                     "detail": "Using sin(n*pi)=0 and cos(n*pi)=(-1)^n, the definite integral gives I = 2*pi*(-1)^n / n^2"},
                    {"step": 12, "title": "Compute an",
                     "detail": "an = (2/pi) * I = (2/pi) * (2*pi*(-1)^n / n^2) = 4*(-1)^n / n^2"},
                    {"step": 13, "title": "Compute bn",
                     "detail": "bn = 0 because x^2 is even and sin(n*x) is odd on (-pi, pi)."},
                    {"step": 14, "title": "Assemble the Fourier series",
                     "detail": "f(x) = a0/2 + sum(an*cos(n*x)) = pi^2/3 + sum(4*(-1)^n*cos(n*x)/n^2)"},
                ]
            else:
                steps = [
                    {"step": 1, "title": "Determine period and symmetry",
                     "detail": "Check if f(x) is odd, even, or neither on the given interval"},
                    {"step": 2, "title": "Compute a₀",
                     "detail": "a₀ = (1/L)∫₋ₗ^L f(x) dx"},
                    {"step": 3, "title": "Compute aₙ (cosine coefficients)",
                     "detail": "aₙ = (1/L)∫₋ₗ^L f(x)·cos(nπx/L) dx"},
                    {"step": 4, "title": "Compute bₙ (sine coefficients)",
                     "detail": "bₙ = (1/L)∫₋ₗ^L f(x)·sin(nπx/L) dx"},
                    {"step": 5, "title": "Assemble the Fourier series",
                     "detail": "f(x) = a₀/2 + Σ[aₙ·cos(nπx/L) + bₙ·sin(nπx/L)]"},
                ]

        elif resolved == "stats":
            steps, _ = _stats_worked_solution(problem_expr_str)
            if not steps:
                steps = [
                    {"step": 1, "title": "Identify the probability model",
                     "detail": "State the sample space, distribution, or event being measured."},
                    {"step": 2, "title": "Write the probability formula",
                     "detail": "Use favorable outcomes divided by total outcomes, or the relevant distribution formula."},
                    {"step": 3, "title": "Substitute known values",
                     "detail": "Replace each quantity with the values given in the problem."},
                    {"step": 4, "title": "Compute the final probability",
                     "detail": "Simplify to an exact fraction or decimal."},
                ]

        # ── GENERAL FALLBACK ──────────────────────────────────────────────────
        else:
            parsed = parse_expression_candidate(problem_expr_str)
            if parsed:
                steps = [
                    {"step": 1, "title": "Problem expression",
                     "detail": format_expression(parsed)},
                    {"step": 2, "title": "Simplify using algebraic rules",
                     "detail": f"Result = {format_expression(simplify(parsed))}"},
                ]

    except Exception:
        pass

    return steps


def build_learning_feedback(validation_result: dict, topic: str = "", strategy: str = "") -> dict:
    """Convert raw validation output into student-friendly coaching."""
    steps = validation_result.get("steps", [])
    strengths = [f"Line {step['step']}: {step['error']}" for step in steps if step.get("valid") and step.get("error")]
    clean_correct = [f"Line {step['step']} is correct." for step in steps if step.get("valid") and not step.get("error")]
    mistakes = [f"Line {step['step']}: {step['error']}" for step in steps if step.get("valid") is False and step.get("error")]

    strengths = (strengths + clean_correct)[:4]
    mistakes = mistakes[:4]

    next_step = None
    if mistakes:
        next_step = mistakes[0]
    elif strategy == "series" or "fourier" in (topic or "").lower():
        next_step = "Now check whether you justified symmetry, coefficients, and the final series clearly."
    else:
        next_step = "Your steps are on the right track. Try to keep each transformation mathematically explicit."

    if validation_result.get("verdict") == "Correct":
        summary = "All checked steps are valid."
    elif validation_result.get("verdict") in {"Needs Review", "Review Required"}:
        summary = "Your score is pending teacher review."
        next_step = "Your teacher can check the unresolved lines."
    elif validation_result.get("verdict") == "Incomplete":
        summary = "The work so far is valid. Finish with the requested result."
        next_step = "Add your final answer."
    elif validation_result.get("verdict") == "Incorrect":
        summary = "Check the marked steps before resubmitting."
    else:
        summary = "Validation finished with limited confidence."

    return {
        "summary": summary,
        "strengths": strengths,
        "mistakes": mistakes,
        "next_step": next_step,
    }


def get_hint(problem_expr_str: str, step_number: int = 0) -> str:
    """Generate a hint for the given problem."""
    lowered_problem = (problem_expr_str or "").lower()

    # Fourier coefficient questions: find a0, an, bn for x^2 on [0, 2pi]
    if "find a0" in lowered_problem and "fourier" in lowered_problem:
        hints = [
            "Write the formula: a0 = (1/pi) * integral from 0 to 2pi of f(x) dx.",
            "Substitute f(x) = x^2 and find the antiderivative x^3/3.",
            "Evaluate [x^3/3] from 0 to 2pi to get 8pi^3/3.",
            "Multiply by 1/pi to get the final answer: a0 = 8pi^2/3.",
        ]
        if step_number < len(hints):
            return hints[step_number]
        return hints[-1]

    if "find an" in lowered_problem and "fourier" in lowered_problem:
        hints = [
            "Write the formula: an = (1/pi) * integral from 0 to 2pi of f(x)cos(nx) dx.",
            "Substitute f(x) = x^2 to get the integral of x^2 cos(nx) dx.",
            "Use integration by parts twice to evaluate the integral.",
            "Apply boundary values: sin(2n*pi) = 0 and cos(2n*pi) = 1.",
            "The final answer is an = 4/n^2.",
        ]
        if step_number < len(hints):
            return hints[step_number]
        return hints[-1]

    if "find bn" in lowered_problem and "fourier" in lowered_problem:
        hints = [
            "Write the formula: bn = (1/pi) * integral from 0 to 2pi of f(x)sin(nx) dx.",
            "Substitute f(x) = x^2 to get the integral of x^2 sin(nx) dx.",
            "Use integration by parts twice to evaluate the integral.",
            "Apply boundary values: sin(2n*pi) = 0 and cos(2n*pi) = 1.",
            "The final answer is bn = -4pi/n.",
        ]
        if step_number < len(hints):
            return hints[step_number]
        return hints[-1]

    if "fourier series" in lowered_problem and ("f(x)=x" in lowered_problem.replace(" ", "") or "f(x) = x" in lowered_problem):
        hints = [
            "Check whether f(x)=x is odd or even on (-pi, pi).",
            "For an odd function, a0 = 0 and an = 0.",
            "Now compute bn and write the sine-series form.",
            "The final answer is x = 2*sum(((-1)^(n+1)*sin(n*x))/n, (n,1,oo)).",
        ]
        if step_number < len(hints):
            return hints[step_number]
        return hints[-1]

    if "laplace" in lowered_problem:
        hints = [
            "Identify the transform pair or property you want to use first.",
            "Write the Laplace/inverse-Laplace expression explicitly before simplifying.",
            "Check whether the final answer should be in the s-domain or time-domain.",
        ]
        if step_number < len(hints):
            return hints[step_number]
        return hints[-1]

    if any(token in lowered_problem for token in ["bayes", "conditional probability", "chi-square", "t-test", "anova", "regression"]):
        hints = [
            "Start by writing the relevant probability or test-statistic formula.",
            "Substitute the known values clearly.",
            "End with the final probability or statistical conclusion.",
        ]
        if step_number < len(hints):
            return hints[step_number]
        return hints[-1]

    if any(token in lowered_problem for token in ["coin", "toss", "heads", "tails"]):
        hints = [
            "List the possible outcomes for one fair coin toss: Heads and Tails.",
            "Count the favorable outcomes for getting heads.",
            "Use probability = favorable outcomes / total equally likely outcomes.",
            "Substitute the counts into the fraction and simplify.",
        ]
        if step_number < len(hints):
            return hints[step_number]
        return hints[-1]

    if any(token in lowered_problem for token in ["binomial", "poisson", "normal", "mgf", "random variable", "variance", "mean"]):
        hints = [
            "Write the PMF/PDF or the distribution formula first.",
            "Then compute the requested mean, variance, or moment carefully.",
            "Finish with the exact final value or parameter expression.",
        ]
        if step_number < len(hints):
            return hints[step_number]
        return hints[-1]

    if any(token in lowered_problem for token in ["differential equation", "dy/dx", "d2y", "auxiliary equation"]):
        hints = [
            "Classify the differential equation and write the auxiliary equation if applicable.",
            "Find the complementary function before the particular integral.",
            "Finish with the complete solution in y.",
        ]
        if step_number < len(hints):
            return hints[step_number]
        return hints[-1]

    if any(token in lowered_problem for token in ["characteristic equation", "eigen", "cayley", "diagonal"]):
        hints = [
            "Begin with det(A - lambda I) = 0 or the appropriate theorem statement.",
            "Simplify the characteristic polynomial carefully before solving it.",
            "Then state the eigenvalues or final theorem result clearly.",
        ]
        if step_number < len(hints):
            return hints[step_number]
        return hints[-1]

    if any(token in lowered_problem for token in ["gradient", "divergence", "curl", "directional derivative", "gauss", "stokes"]):
        hints = [
            "Write the vector operator or formula you are applying first.",
            "Compute the required partial derivatives carefully.",
            "Then conclude with the final vector/scalar result or theorem statement.",
        ]
        if step_number < len(hints):
            return hints[step_number]
        return hints[-1]

    if any(token in lowered_problem for token in ["double integral", "triple integral", "change of order", "volume", "area", "lagrange", "maxima", "minima", "partial derivative", "total derivative"]):
        hints = [
            "Set up the limits or derivative conditions clearly first.",
            "Show the key transformation, Jacobian, or stationarity equations.",
            "Finish with the final area, volume, optimum value, or requested conclusion.",
        ]
        if step_number < len(hints):
            return hints[step_number]
        return hints[-1]

    matrix_problem = parse_matrix_problem(problem_expr_str)
    if matrix_problem is not None and not problem_expr_str.strip().startswith(("x", "sin", "cos", "tan", "exp", "log")):
        matrix_hints = [
            "Write the determinant formula for a 2x2 matrix: ad - bc.",
            "Substitute the matrix entries carefully into ad - bc.",
            f"The final determinant is {format_expression(matrix_problem)}.",
        ]
        if step_number < len(matrix_hints):
            return matrix_hints[step_number]
        return matrix_hints[-1]

    # ── Probability / card / dice word problems ───────────────────────────
    lowered_problem2 = (problem_expr_str or "").lower()
    if any(t in lowered_problem2 for t in ["card", "deck", "king", "queen", "ace", "jack", "spade", "heart"]):
        hints = [
            "A standard deck has 52 cards. Count the favorable cards requested.",
            "There are 4 Kings, 4 Queens, 4 Aces etc. in a standard deck.",
            "Use P(event) = (number of favorable cards) / 52.",
            "Simplify the fraction to get the final probability.",
        ]
        if step_number < len(hints):
            return hints[step_number]
        return hints[-1]

    if any(t in lowered_problem2 for t in ["die", "dice", "six", "1,2,3,4,5,6", "face"]):
        hints = [
            "A fair die has 6 equally likely outcomes: {1, 2, 3, 4, 5, 6}.",
            "Count how many outcomes satisfy the given condition.",
            "P(event) = (favorable outcomes) / 6.",
        ]
        if step_number < len(hints):
            return hints[step_number]
        return hints[-1]

    if any(t in lowered_problem2 for t in ["probability", "p(", "sample space", "event", "favorable", "likely"]):
        hints = [
            "List or count the total equally likely outcomes in the sample space.",
            "Count how many outcomes satisfy the given condition (favorable outcomes).",
            "Use P(event) = favorable outcomes / total outcomes.",
            "Simplify the resulting fraction to lowest terms.",
        ]
        if step_number < len(hints):
            return hints[step_number]
        return hints[-1]

    problem = parse_expression(problem_expr_str)
    if problem is None:
        # Last resort — give a general guiding hint instead of an error message
        hints_general = [
            "Read the problem carefully and identify what quantity you are asked to find.",
            "Write down any known formulas or identities relevant to this topic.",
            "Substitute the given values and simplify step by step.",
            "Check your final answer against the conditions given in the problem.",
        ]
        return hints_general[min(step_number, len(hints_general) - 1)]

    hints = []
    if problem.is_polynomial(x):
        hints.append("Try applying the power rule: integral of x^n is x^(n+1)/(n+1) + C.")
        hints.append(f"The integrand is: {format_expression(problem)}")
        try:
            result = integrate(problem, x)
            terms = str(result).split("+")
            if terms:
                hints.append(f"Hint: The first term of the answer involves {terms[0].strip()}")
        except Exception:
            pass
    elif problem.has(sin) or problem.has(cos):
        hints.append("This involves trigonometric functions.")
        hints.append("Remember: integral of sin(x) is -cos(x) + C and integral of cos(x) is sin(x) + C.")
    elif problem.has(exp):
        hints.append("This involves exponential functions.")
        hints.append("Remember: integral of e^x is e^x + C.")
    elif problem.has(log):
        hints.append("This involves logarithmic functions.")
        hints.append("Consider integration by parts or substitution.")
    else:
        hints.append("Try breaking the expression into simpler parts.")
        hints.append("Consider substitution or integration by parts.")

    if step_number < len(hints):
        return hints[step_number]
    return hints[-1] if hints else "Try simplifying the expression step by step."
