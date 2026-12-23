"""Small arithmetic grammar shared by teacher references and student checks.

Only construct SymPy objects from supported syntax. A parse failure means review.
"""
import ast
import re

import sympy as sp

from latex_steps import latex_to_sympy_str

FUNCTIONS = {name: getattr(sp, name) for name in
             ("sin", "cos", "tan", "sec", "csc", "cot", "exp", "log", "sqrt", "Abs",
              "asin", "acos", "atan", "sinh", "cosh", "Heaviside")}
FUNCTIONS["ln"] = sp.log
NAMES = {c: sp.Symbol(c) for c in "xyzutsnC"}
NAMES.update(pi=sp.pi, E=sp.E, e=sp.E)
x, u = NAMES["x"], NAMES["u"]


def expression(text: str) -> sp.Expr:
    text = text.strip().replace("−", "-").replace("π", "pi").replace("·", "*").replace("×", "*")
    text = text.replace("^", "**").replace("²", "**2").replace("³", "**3")
    if not text or len(text) > 500 or not re.fullmatch(r"[a-zA-Z0-9.()+*/\s-]+", text):
        raise ValueError
    text = re.sub(r"(?<=[0-9)])\s*(?=[A-Za-z(])", "*", text)
    text = re.sub(r"\b([xyzutsnC])\s*(?=\()", r"\1*", text)
    tree = ast.parse(text, mode="eval")

    def convert(node):
        if isinstance(node, ast.Name) and node.id in NAMES:
            return NAMES[node.id]
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            literal = ast.get_source_segment(text, node)
            if re.fullmatch(r"[\d.]{1,40}", literal):
                return sp.Rational(literal)
        if isinstance(node, ast.UnaryOp):
            if isinstance(node.op, ast.USub):
                return -convert(node.operand)
            if isinstance(node.op, ast.UAdd):
                return convert(node.operand)
        if isinstance(node, ast.BinOp):
            a, b = convert(node.left), convert(node.right)
            if isinstance(node.op, ast.Add):
                return a + b
            if isinstance(node.op, ast.Sub):
                return a - b
            if isinstance(node.op, ast.Mult):
                return a * b
            if isinstance(node.op, ast.Div) and b != 0:
                return a / b
            if isinstance(node.op, ast.Pow) and b.is_Rational and abs(b) <= 100 and b.q <= 100:
                if a.is_number and a.is_Rational and max(a.p.bit_length(), a.q.bit_length()) > 512:
                    raise ValueError
                return a ** b
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            if node.func.id in FUNCTIONS and len(node.args) == 1 and not node.keywords:
                return FUNCTIONS[node.func.id](convert(node.args[0]))
        raise ValueError

    result = convert(tree.body)
    if result.has(sp.zoo, sp.nan, sp.oo, -sp.oo):
        raise ValueError
    return result


def equivalent(left, right) -> bool | None:
    difference = sp.simplify(left - right)
    if difference == 0:
        return True
    if difference.is_zero is False or difference.is_polynomial(*difference.free_symbols):
        return False
    if difference.equals(0) is False:
        return False
    return None


def equation_roots(line: str, variable=x):
    # Keep possible domain exclusions from being lost to automatic cancellation.
    if re.search(r"/(?![\d.])|\*\*-|\^-", re.sub(r"\s+", "", line)):
        raise ValueError
    left, right = line.split("=")
    residual = expression(left) - expression(right)
    if residual.free_symbols - {variable} or not residual.is_polynomial(variable):
        raise ValueError
    if sp.degree(residual, variable) > 4:
        raise ValueError
    roots = sp.solveset(residual, variable, domain=sp.S.Reals)
    if roots not in (sp.S.Reals, sp.S.EmptySet) and not isinstance(roots, sp.FiniteSet):
        raise ValueError
    return roots


def integral_parts(text: str):
    """Preserve the integrand, integration variable and optional bounds."""
    text = text.strip()
    match = re.fullmatch(r"(?:integrate|Integral)\((.+),\s*(?:\(([xtu]),\s*([^,]+),\s*([^,]+)\)|([xtu]))\)", text)
    if match:
        body, var, lo, hi, single = match.groups()
        return expression(body), NAMES[var or single], (expression(lo), expression(hi)) if var else ()
    match = re.fullmatch(r"(?:∫|int\b)\s*(?:\(([^,]+),\s*([^)]+)\))?\s*(.*?)\s*\*?\s*d([xtu])", text)
    if match:
        lo, hi, body, var = match.groups()
        return expression(body), NAMES[var], (expression(lo), expression(hi)) if lo else ()
    return expression(text), x, ()


def math_text(text: str) -> str:
    return latex_to_sympy_str(text) if "\\" in text or "{" in text else text
